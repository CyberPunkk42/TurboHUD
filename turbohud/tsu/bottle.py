"""TSU's live race on the Mac, through a reader inside its CrossOver bottle.

macOS refuses a Mac program access to TSU's memory (CrossOver's Wine loader is signed
with the hardened runtime), so TurboHUD looks for TSU among the running programs, finds
CrossOver and the bottle, and starts a reader there: the Rust one (`reader/`, built by
`tools/get_rust.sh`) where it is, else `turbohud/tsu/bottle_reader.py` with a portable
Windows Python; both answer the same questions in the same way. `Bottle.connect` then gives `LiveRace` a race reader, as the
Linux probe's `connect` does. The page cache is on this side: a question through the pipe
costs about 15 µs, a read of the game about 250 µs. Each race read starts with one
question for all the pages the read before used (`Pipe.read_pages`), which the reader
reads in as few calls as it can.

Nothing here changes the bottle: the reader is run from outside it, and installs nothing,
and the bottle's settings are only read, to warn about a graphics setting that makes TSU stutter.
"""

import json
import logging
import math
import os
import queue
import re
import select
import statistics
import struct
import subprocess
import sys
import threading
import time
from collections import deque
from pathlib import Path

from turbohud.core.il2cpp import Il2Cpp, Memory, NotFound, ReadError
from turbohud.core.race import LapReader
from turbohud.core.settings import settings_dir
from turbohud.tsu.bottle_reader import HEADER, READY, pack
from turbohud.tsu.gamelog import LevelWatch, RecordingWatch
from turbohud.tsu.winmemory import PAGE, CachedReader, PageCache, near, search_start, searchable, tsu_data

START_TIMEOUT = 30.0  # seconds for a reader to start: a sleeping bottle wakes up slowly
TIMEOUT = 5.0  # seconds before a silent reader counts as stuck
PUMP_END = 2.0  # seconds a closing Pipe waits for its pump to read the reader's end
PAGES_LOG_EVERY = 600  # questions for many pages between two `race pages` log lines (30 s at 20 reads)
SEARCH_TIMEOUT = 300.0  # a paced search of all the game's data takes under a minute
# A search nobody waits for (a replay looked for on a timer) reads this share of the time, half the
# reader's own pace: on a tester's Mac TSU crashed or hung about 2 s after such a search began
# (2026-12-10, not shown to be the cause). It asks every STOP_LOOK seconds whether to stop, so a race
# beginning is not held up by it.
IDLE_SEARCH_SHARE = 0.25
STOP_LOOK = 1.0
# The timed replay searches: the first this long after TSU's log says no event runs, the wait then
# doubling up to the most (LapReader's replay_waits; elsewhere 10 s and 60 s). A recording just
# opened still brings a search on at once.
REPLAY_WAITS = (30.0, 120.0)
RETRY_START = 10.0  # seconds before trying again after a reader failed to start: each try wakes Wine
READER_LOG = 'bottle_reader.log'  # beside the settings: the reader's errors from the bottle
RUST_READER = 'turbohud-reader.exe'
PYTHON_READER_SWITCH = 'TURBOHUD_PY_READER'  # set to 1: the Python reader, even with the Rust one there
WINE = 'Contents/SharedSupport/CrossOver/bin/wine'
BOTTLES = Path('Library') / 'Application Support' / 'CrossOver' / 'Bottles'
TSU_PROCESS = re.compile(r'^\s*(\d+)\s+[A-Za-z]:\\.*\\TSU\.exe(\s|$)', re.IGNORECASE | re.MULTILINE)
BOTTLE_PATH = re.compile(r'/Bottles/([^/\n]+)/')
BOTTLE_SETTINGS = 'cxbottle.conf'
GRAPHICS_SETTING = re.compile(r'^\s*"CX_GRAPHICS_BACKEND"\s*=\s*"([^"]*)"', re.MULTILINE)
SMOOTH_GRAPHICS = 'd3dmetal'  # TSU stuttered on CrossOver's default, and ran well on this
GRAPHICS_WARNING = "CrossOver's graphics setting is not D3DMetal: TSU may stutter"

log = logging.getLogger(__name__)


def tsu_pid(listing):
    """The process ID of TSU in `ps -axo pid=,args=` text, or None. Wine shows a Windows
    program by its Windows path, so only the game itself matches, not what mentions it."""
    found = TSU_PROCESS.search(listing)
    return int(found.group(1)) if found else None


def bottle_named_in(files):
    """The bottle in a process's list of open files (`lsof -Fn`), or None."""
    found = BOTTLE_PATH.search(files)
    return found.group(1) if found else None


def graphics_warning(settings):
    """The warning for the text of a bottle's settings file, or None. Without the setting the
    bottle is on CrossOver's default, which also counts."""
    found = GRAPHICS_SETTING.search(settings)
    backend = found.group(1) if found else ''
    return None if backend.strip().lower() == SMOOTH_GRAPHICS else GRAPHICS_WARNING


def windows_path(path):
    """A Mac path as Wine sees it: the whole disk is drive Z:."""
    return 'Z:' + str(path).replace('/', '\\')


def find_crossover(home=None, spotlight=None):
    """CrossOver's `wine` launcher: in the usual places, then wherever Spotlight knows."""
    home = Path(home or Path.home())
    for app in (home / 'Applications' / 'CrossOver.app', Path('/Applications/CrossOver.app')):
        if (app / WINE).exists():
            return app / WINE
    spotlight = spotlight or _spotlight
    for line in spotlight().splitlines():
        if line and (Path(line) / WINE).exists():
            return Path(line) / WINE
    return None


def _spotlight():
    query = "kMDItemCFBundleIdentifier == 'com.codeweavers.CrossOver'"
    return _output(['mdfind', query])


def _output(command):
    try:
        return subprocess.run(
            command,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            text=True,
            errors='replace',
            timeout=TIMEOUT,
            check=False,
        ).stdout
    except subprocess.TimeoutExpired:
        raise TimeoutError(f'{command[0]} does not answer') from None


def app_files(bundle=None):
    """(Windows Python, the Python reader's file), for TURBOHUD_PY_READER=1 in a start from
    the source: `.buildtools/win-python`, set up by hand with `tools/get_windows_python.sh`.
    The bundled app ships neither since 2026-11-11 (the Rust reader only)."""
    bundle = getattr(sys, '_MEIPASS', None) if bundle is None else bundle
    if bundle:
        return Path(bundle) / 'win-python' / 'python.exe', Path(
            bundle
        ) / 'turbohud' / 'tsu' / 'bottle_reader.py'
    root = Path(__file__).resolve().parents[2]
    return root / '.buildtools' / 'win-python' / 'python.exe', root / 'turbohud' / 'tsu' / 'bottle_reader.py'


def rust_reader(bundle=None):
    """The Rust reader: inside the bundled app, or for a start from the source in
    `.buildtools/reader` (built by `tools/get_rust.sh`)."""
    bundle = getattr(sys, '_MEIPASS', None) if bundle is None else bundle
    if bundle:
        return Path(bundle) / 'reader' / RUST_READER
    return Path(__file__).resolve().parents[2] / '.buildtools' / 'reader' / RUST_READER


def reader_command(environ, bundle=None):
    """(which reader, what to run in the bottle): the Rust reader, unless
    TURBOHUD_PY_READER=1 asks for the Python one (a start from the source, with the Windows
    Python set up by hand)."""
    if environ.get(PYTHON_READER_SWITCH) != '1':
        rust = rust_reader(bundle)
        if not rust.exists():
            raise OSError(f'the reader is missing: {rust} (sh tools/get_rust.sh builds it)')
        return 'Rust', [str(rust)]
    python, reader = app_files(bundle)
    if not python.exists():
        raise OSError(f'the Windows Python is missing: {python} (sh tools/get_windows_python.sh)')
    return 'Python', [str(python), '-I', '-B', windows_path(reader)]


READ_AHEAD = 64 * 1024  # bytes asked for at a time from the reader in the bottle
NO_WINDOW = 0x08000000  # Windows' CREATE_NO_WINDOW: the reader opens no console window


NAMES_MATRICES = 128  # the camera's two matrices in a names_frame answer
# Frames whose way here sets the reader's clock against ours (Pipe.names_frame): about 2 s. The fastest of them is taken, the
# others having waited in the pipe or for this thread's turn (the GIL) on the way.
SEEN_FRAMES = 120
LATE_LOG_EVERY = 1800  # frames between two log lines on how late they came, about 30 s


class Pipe:
    """Questions to a reader over its standard input and output. Raises ConnectionError
    when it has ended, TimeoutError when it has gone silent, ReadError when it refuses."""

    def __init__(self, sink, source_fd, on_close=None, threaded=None):
        self.sink = sink
        self.source_fd = source_fd
        self.on_close = on_close
        # Windows cannot wait on a pipe with select: there a thread reads the answers.
        self.chunks = None
        self.pump = None
        if threaded is None:
            threaded = sys.platform == 'win32'
        if threaded:
            self.chunks = queue.Queue()
            self.pump = threading.Thread(target=self._pump, name='reader answers', daemon=True)
            self.pump.start()
        self.metadata = None  # (base, bytes), kept while this reader lasts
        self.in_game = 0.0  # seconds its reads have spent on the game's memory, for the log
        self.game_reads = 0  # reads of the game's memory it asked for, for the log
        self._page_reads = 0  # questions for many pages, for a log line now and then
        self._received = b''  # what has come but was not asked for yet
        # Whether the reader finds several values in one search (find_pointers_any): None until asked.
        self.many_values = None
        self._offsets = deque(
            maxlen=SEEN_FRAMES
        )  # our clock less the reader's, as each recent frame came (names_frame)
        self._late = []  # how much later than the fastest each frame came, for the log
        self._reading = []  # how long the reader took over each frame's cars, for the log

    def _pump(self):
        """Hand on what the reader writes, chunk by chunk; b'' once it has ended."""
        while True:
            try:
                chunk = os.read(self.source_fd, READ_AHEAD)
            except OSError:
                chunk = b''
            self.chunks.put(chunk)
            if not chunk:
                return

    def _chunk(self, size, timeout):
        if self.chunks is not None:
            try:
                return self.chunks.get(timeout=timeout)
            except queue.Empty:
                raise TimeoutError('the reader does not answer') from None
        ready, _, _ = select.select([self.source_fd], [], [], timeout)
        if not ready:
            raise TimeoutError('the reader in the bottle does not answer')
        return os.read(self.source_fd, max(size - len(self._received), READ_AHEAD))

    def _take(self, size, timeout):
        """`size` bytes of the answer. An answer comes in one piece, so one wait is enough
        for all its parts: each wait lets go of Python's lock, and when the overlay is busy
        drawing it can take a while to get it back (see LiveRace.start)."""
        while len(self._received) < size:
            chunk = self._chunk(size, timeout)
            if not chunk:
                raise ConnectionError('the reader in the bottle has ended')
            self._received += chunk
        taken, self._received = self._received[:size], self._received[size:]
        return taken

    def receive(self, timeout=TIMEOUT):
        body_size, payload_size = HEADER.unpack(self._take(HEADER.size, timeout))
        header = json.loads(self._take(body_size, timeout))
        return header, self._take(payload_size, timeout)

    def ask(self, request, timeout=TIMEOUT):
        try:
            self.sink.write(pack(request))
            self.sink.flush()
        except BrokenPipeError:
            raise ConnectionError('the reader in the bottle has ended') from None
        header, payload = self.receive(timeout)
        if not header.get('ok'):
            if header.get('not_ready'):
                raise NotFound(header.get('error'))
            raise ReadError(header.get('error'))
        return header, payload

    def read(self, address, size):
        header, payload = self.ask({'op': 'read', 'address': address, 'size': size})
        self.in_game += header.get('took', 0.0)
        self.game_reads += 1
        return payload

    def names_frame(self, camera, transforms, pace):
        """The next frame's camera (128 bytes) and each transform's place (x, y, z, then its rotation's quaternion x, y, z,
        w from a reader since 2026-12-21; or None), read in one go by the Rust
        reader (reader/src/names.rs), and when the frame was seen (time.perf_counter), or None with a still camera.
        `pace`: (wait, poll, settled, tries). ReadError from a reader without it ('unknown op')."""
        wait, poll, settled, tries = pace
        request = {'op': 'names_frame', 'camera': camera, 'transforms': list(transforms)}
        request.update(wait=wait, poll=poll, settled=settled, tries=tries)
        header, payload = self.ask(request)
        now = time.perf_counter()
        fields = header.get('fields', 3)  # 7: the place, then the rotation (since 2026-12-21)
        if fields not in (3, 7) or len(payload) != NAMES_MATRICES + 4 * fields * len(transforms):
            raise ReadError("the names' frame from the reader does not add up")
        values = struct.unpack(f'<{fields * len(transforms)}f', payload[NAMES_MATRICES:])
        places = [values[fields * i : fields * i + fields] for i in range(len(transforms))]
        places = [None if any(math.isnan(v) for v in place) else place for place in places]
        return payload[:NAMES_MATRICES], places, self._seen(header, now)

    def _seen(self, header, now):
        """When a names_frame answer's frame was seen, on time.perf_counter, or None with a still camera. The reader's
        "seen" on its own clock, set against ours by the fastest of the last frames: from "age" alone, the frames read in
        step with TSU's own came here up to milliseconds later by turns (in Wine and while the HUD drew), and the names went
        on from them unevenly, shaking round the cars (on the Mac, 2026-12-21). A reader without "seen": its "age"."""
        if not header.get('changed'):
            return None
        seen = header.get('seen')
        if not isinstance(seen, float):
            return now - header.get('age', 0.0)
        self._offsets.append(now - seen)
        fastest = min(self._offsets)
        self._late.append(now - seen - fastest)
        reading = header.get('reading')
        if isinstance(reading, float):
            self._reading.append(reading)
        if len(self._late) >= LATE_LOG_EVERY:
            log.info(
                'names above the cars: frames came %.1f ms after the fastest in the middle, %.1f ms at most (set right)',
                statistics.median(self._late) * 1000,
                max(self._late) * 1000,
            )
            if self._reading:
                # The cars must all be read before TSU's next frame begins (about 8 ms at 120 frames a second).
                log.info(
                    'names above the cars: the cars read %.1f ms after the camera changed in the middle, %.1f ms at most',
                    statistics.median(self._reading) * 1000,
                    max(self._reading) * 1000,
                )
            self._late, self._reading = [], []
        return seen + fastest

    def read_pages(self, pages):
        """{page number: its 4 KiB} for those of `pages` the reader could read, in one question."""
        pages = list(pages)
        header, payload = self.ask({'op': 'read_pages', 'pages': pages})
        self.in_game += header.get('took', 0.0)
        self.game_reads += header.get('calls', 0)
        got = header['got']
        self._page_reads += 1
        if self._page_reads % PAGES_LOG_EVERY == 0:
            # How the pages of a race read lie, for setting MERGE_GAP and SPAN_MOST.
            log.info(
                'race pages: %d pages across %.1f MiB, %d read, in %d reads of the game',
                len(pages),
                (max(pages) - min(pages) + 1) * PAGE / (1 << 20),
                len(got),
                header.get('calls', 0),
            )
        if len(payload) != len(got) * PAGE:
            raise ReadError('the pages from the reader do not add up')
        return {number: payload[i * PAGE : (i + 1) * PAGE] for i, number in enumerate(got)}

    def maps(self):
        """The game's memory as it is now: it grows as the game goes from menu to race."""
        return [tuple(item) for item in self.ask({'op': 'maps'})[0]['regions']]

    def event_running(self):
        return self.ask({'op': 'event_running'})[0]['running']

    def search(self, regions, value, first=None, share=None, stop=None):
        """Addresses holding the 64-bit `value`, lowest first, or with `first` from that
        address on and round to it. Asks for one hit at a time, so a lookup that stops at
        its first good hit leaves the rest of the game unread. `share`: a gentler pace than
        the reader's own. `stop`: asked about every STOP_LOOK seconds of searching without
        a hit; once it says True the search ends there (a reader from before 2026-12-10
        answers only with hits, so it is not asked then)."""
        request = {'op': 'search', 'regions': [list(r[:2]) for r in regions], 'value': value}
        if first is not None:
            request['first'] = first
        if share is not None:
            request['share'] = share
        self.ask(request)
        step = {'op': 'search_next'} if stop is None else {'op': 'search_next', 'most': STOP_LOOK}
        while True:
            answer = self.ask(step, SEARCH_TIMEOUT)[0]
            if answer.get('more'):
                if stop():
                    return
                continue
            if answer['hit'] is None:
                return
            yield answer['hit']

    def find_pointers_idle(self, value, stop):
        """As find_pointers, at IDLE_SEARCH_SHARE, and ending once `stop()` says True: a
        search nobody waits for (a replay looked for on a timer)."""
        regions = [r for r in self.maps() if searchable(r)]
        return self.search(regions, value, share=IDLE_SEARCH_SHARE, stop=stop)

    def find_pointers(self, value):
        return self.search([r for r in self.maps() if searchable(r)], value)

    def find_pointers_from(self, value, address):
        """The same, beginning a little below `address`: where the last race was."""
        return self.search([r for r in self.maps() if searchable(r)], value, search_start(address))

    def find_pointers_any(self, values, address=None):
        """(address, value) of each of the 64-bit `values` found, in one pass through the game's
        data (from about `address`, where given): an online race's, a hosted race's and a replay
        player's class took a pass each, a search 12 to 15 s in CrossOver (2026-11-18). A reader
        built before then knows one value a search: then a pass per value, in their order."""
        values = tuple(values)
        regions = [r for r in self.maps() if searchable(r)]
        first = None if address is None else search_start(address)
        if self.many_values is not False:
            request = {'op': 'search', 'regions': [list(r[:2]) for r in regions], 'values': list(values)}
            if first is not None:
                request['first'] = first
            try:
                self.ask(request)
            except ReadError as error:
                self.many_values = False
                log.info('the reader searches for one value at a time (%s): an older build of it', error)
            else:
                self.many_values = True
                while True:
                    answer = self.ask({'op': 'search_next'}, SEARCH_TIMEOUT)[0]
                    if answer['hit'] is None:
                        return
                    yield answer['hit'], answer['value']
        for value in values:
            for hit in self.search(regions, value, first):
                yield hit, value

    def find_pointers_near(self, value, address):
        """The same, only within winmemory.NEAR_SPAN of there: a quick look."""
        return self.search(near([r for r in self.maps() if searchable(r)], address), value)

    def game_metadata(self):
        """(where it is mapped, its bytes)."""
        if self.metadata is None:
            header, payload = self.ask({'op': 'metadata'}, START_TIMEOUT)
            self.metadata = header['base'], payload
        return self.metadata

    def close(self):
        """End the reader. Threaded, its questions' pipe is closed first, so the reader ends and the pump reads
        its end, before on_close closes the answers' pipe: closed while the pump still read it, its number could
        be the next reader's, whose first answer the old pump then took (the next reader not answering)."""
        if self.on_close is None:
            return
        if self.pump is not None:
            try:
                self.sink.close()
            except OSError:
                pass
            self.pump.join(PUMP_END)
        self.on_close()
        self.on_close = None


def spawn_reader(command, env):
    """Start a reader (`command`, environment `env`), its errors going to READER_LOG beside
    the settings; its Pipe. Closing the Pipe ends the reader."""
    try:
        folder = settings_dir()
        folder.mkdir(parents=True, exist_ok=True)
        errors = (folder / READER_LOG).open('wb')
    except OSError:
        errors = subprocess.DEVNULL
    try:
        process = subprocess.Popen(
            command,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=errors,
            bufsize=0,
            env=env,
            creationflags=NO_WINDOW if sys.platform == 'win32' else 0,
        )
    finally:
        if errors is not subprocess.DEVNULL:
            errors.close()

    def finish():
        # The pipe closing ends the reader, however TurboHUD ends.
        for stream in (process.stdin, process.stdout):
            stream.close()
        try:
            process.wait(2)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()

    return Pipe(process.stdin, process.stdout.fileno(), finish)


class Bottle:
    """Starts the reader for the running TSU and connects to it. Its reader stays up
    while a game loads, so each new try does not start another."""

    def __init__(self, environ=None, home=None, output=_output, start=None, clock=time.monotonic):
        self.environ = os.environ if environ is None else environ
        self.home = Path(home or Path.home())
        self.output = output
        self.start = start or self._start
        self.clock = clock
        self.pipe = None
        self.bottle = None  # the bottle the reader was started in
        self.failed = None  # (when to try again, why the last start failed)
        self.warning = None  # what to tell the player about the bottle, for the tray icon
        self.reader_kind = None  # 'Rust' or 'Python', once a reader was started

    def _check_graphics(self, bottle):
        """Note what the bottle's settings say. A file that cannot be read says nothing."""
        try:
            settings = (self.home / BOTTLES / bottle / BOTTLE_SETTINGS).read_text(errors='replace')
        except OSError:
            return
        self.warning = graphics_warning(settings)
        if self.warning:
            log.warning('%s (bottle %s)', self.warning, bottle)

    def bottle_of(self, pid):
        """The bottle TSU runs in: as asked for, else from its open files, else the only
        one there is."""
        name = self.environ.get('TURBOHUD_BOTTLE')
        if name:
            return name
        name = bottle_named_in(self.output(['lsof', '-p', str(pid), '-Fn']))
        if name:
            return name
        try:
            bottles = sorted(path.name for path in (self.home / BOTTLES).iterdir() if path.is_dir())
        except OSError:
            bottles = []
        if len(bottles) == 1:
            return bottles[0]
        raise OSError('cannot tell which CrossOver bottle TSU runs in (set TURBOHUD_BOTTLE)')

    def _start(self, bottle):
        """A new reader in `bottle`: Popen, its Pipe."""
        wine = find_crossover(self.home)
        if wine is None:
            raise OSError('CrossOver was not found')
        self.reader_kind, reader = reader_command(self.environ)
        # WINEDEBUG: Wine's own notes would fill the log with lines about the bottle.
        return spawn_reader([str(wine), '--bottle', bottle, *reader], {**self.environ, 'WINEDEBUG': '-all'})

    def _handshake(self, pipe):
        """Wait for a new reader to say it is ready; it says why when it is not."""
        try:
            header, _payload = pipe.receive(START_TIMEOUT)
            if not header.get('ok') or header.get('ready') != READY:
                raise OSError(header.get('error') or 'an unknown answer from the reader')
        except BaseException:
            pipe.close()
            raise

    def _open(self):
        if self.pipe is not None:
            return self.pipe
        pid = tsu_pid(self.output(['ps', '-axww', '-o', 'pid=,args=']))
        if pid is None:
            self.failed = None  # a game started later starts afresh
            raise OSError('TSU is not running in CrossOver')
        if self.failed is not None and self.clock() < self.failed[0]:
            raise OSError(self.failed[1])
        started = self.clock()
        try:
            bottle = self.bottle_of(pid)
            pipe = self.start(bottle)
            self._handshake(pipe)
        except OSError as error:
            log.warning('the reader in the bottle did not start: %s', error)
            self.failed = self.clock() + RETRY_START, str(error)
            raise
        log.info(
            'reading TSU through a reader in the CrossOver bottle %s, started in %.1f s%s',
            bottle,
            self.clock() - started,
            f' (the {self.reader_kind} reader)' if self.reader_kind else '',
        )
        self.failed = None
        self.pipe = pipe
        self.bottle = bottle
        self._check_graphics(bottle)
        return pipe

    def tsu_data(self):
        """TSU's data folder inside the bottle (one folder per Steam account), for its
        recordings; None where it is not found."""
        if self.bottle is None:
            return None
        users = self.home / BOTTLES / self.bottle / 'drive_c' / 'users'
        try:
            found = sorted(users.glob('*/AppData/LocalLow/Turbo Sliders/Unlimited'))
        except OSError:
            return None
        return found[0] if found else None

    def connect(self):
        """(race reader, this Bottle) for `LiveRace`. Raises OSError while TSU does not
        run or the reader cannot start, NotFound while the game is still loading."""
        pipe = self._open()
        try:
            base, metadata = pipe.game_metadata()
            cache = PageCache(pipe.read, fetch_many=pipe.read_pages)
            memory = Memory(
                cache.read,
                pipe.maps,  # listed anew for each search: see Pipe.maps
                find_pointers=pipe.find_pointers,
                searcher=pipe.search,
                find_pointers_from=pipe.find_pointers_from,
                find_pointers_near=pipe.find_pointers_near,
                find_pointers_any=pipe.find_pointers_any,
                find_pointers_idle=pipe.find_pointers_idle,
            )
            memory.forget = cache.forget
            reader = LapReader(
                Il2Cpp(memory, metadata, base),
                event_running=pipe.event_running,
                recording_opened=RecordingWatch(self.tsu_data(), clock=self.clock).opened,
                level_loaded=LevelWatch(self.tsu_data(), clock=self.clock).loaded,
                replay_waits=REPLAY_WAITS,
            )
            reads = CachedReader(reader, cache, lambda: pipe.in_game, lambda: pipe.game_reads)
            reads.names_frame = pipe.names_frame
            return reads, self
        except (NotFound, ReadError):
            raise  # the game is loading: the same reader tries again
        except BaseException as error:
            log.warning('the reader in the bottle failed: %s', error)
            self.close()
            raise

    def close(self):
        if self.pipe is not None:
            log.info('closing the reader in the bottle')
            self.pipe.close()
            self.pipe = None
            self.warning = None


LOCAL_RETRY = 2.0  # seconds between tries while TSU does not run (on Windows a start is cheap)


class LocalReader(Bottle):
    """On Windows: the Rust reader started straight beside TSU, without CrossOver or a
    bottle (Windows lets a program read another of the same user). The same reader and
    questions as on the Mac, so the race is read the same way; while TSU does not run, the
    reader says so and ends, and the next try comes LOCAL_RETRY seconds later."""

    def __init__(self, environ=None, start=None, clock=time.monotonic, reader=None):
        super().__init__(environ=environ, start=start, clock=clock)
        self.reader = Path(reader) if reader is not None else rust_reader()
        self.reader_kind = 'Rust'

    def _start(self, _bottle=None):
        return spawn_reader([str(self.reader)], dict(self.environ))

    def tsu_data(self):
        return tsu_data(self.environ)

    def _open(self):
        if self.pipe is not None:
            return self.pipe
        if self.failed is not None and self.clock() < self.failed[0]:
            raise OSError(self.failed[1])
        started = self.clock()
        try:
            pipe = self.start(None)
            self._handshake(pipe)
        except OSError as error:
            why = 'TSU is not running' if 'not running' in str(error) else str(error)
            if self.failed is None or self.failed[1] != why:
                log.info('the Rust reader: %s', why)
            self.failed = self.clock() + LOCAL_RETRY, why
            raise OSError(why) from None
        log.info('reading TSU through the Rust reader, started in %.1f s', self.clock() - started)
        self.failed = None
        self.pipe = pipe
        return pipe
