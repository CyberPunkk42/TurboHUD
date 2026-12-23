"""Run TurboHUD's tests: only those a change can reach, many at once.

    .buildtools/venv/bin/python -B tools/run_tests.py            (macOS, Linux)
    .buildtools\\venv\\Scripts\\python.exe -B tools/run_tests.py   (Windows)

With no options it runs the tests that what this branch changed can reach: its commits since it left
main, what is not committed yet and new files. --all runs every test (before a release tag, say).
--base REF compares with REF in place of main, --list only says which tests it would run, --jobs N
runs N at once (the number of cores if not given).

Which tests a change reaches:
- a changed test file: itself;
- a changed Python file: each test that imports it, directly or through other modules (imports inside
  functions count too), and each test that names the file in a string, such as one that reads the app's
  source (a comment or docstring that mentions it does not count);
- a changed guide or other document (.md, or anything under docs/): the tests that name it, and
  test_guides;
- anything else (an asset, a font, the Rust reader, pyproject.toml) or a deleted Python file: every
  test, as what reads it is not known.

The tests run as separate processes, each a test file or, for a slow one, part of it (whole classes
together where they fit). How long each file took is kept in .buildtools/test_times.json, so the
slowest start first and are split.
"""

import argparse
import ast
import json
import math
import os
import re
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# Where imports are found: the root (turbohud, tests.*), and the folders tests put on sys.path themselves.
SEARCH = ('', 'tools', 'experiments', 'tests')
CODE_FOLDERS = ('turbohud', 'tools', 'experiments', 'tests')
TIMES = Path('.buildtools') / 'test_times.json'
GUIDES_TEST = 'tests/test_guides.py'
SPLIT_OVER = 6.0  # seconds: a test file slower than this is run in parts
PART = 3.0  # seconds: about how long each part takes
LINES_A_SECOND = 300  # a guess for a file never timed: so many lines of tests a second

ALL = 'all'  # what `affected` gives when every test is to run


def code_files(root):
    """Every Python file the tests may import, as root-relative POSIX paths."""
    found = {path.name for path in root.glob('*.py')}
    for folder in CODE_FOLDERS:
        found.update(
            path.relative_to(root).as_posix()
            for path in (root / folder).rglob('*.py')
            if '__pycache__' not in path.parts
        )
    return found


def test_files(root):
    return sorted(path.relative_to(root).as_posix() for path in (root / 'tests').glob('test_*.py'))


def resolve(dotted, files):
    """The file that module `dotted` is in, and its packages' __init__ files (a list; empty if not ours)."""
    parts = dotted.split('.')
    for base in SEARCH:
        prefix = f'{base}/' if base else ''
        for size in range(len(parts), 0, -1):
            path = prefix + '/'.join(parts[:size])
            for candidate in (f'{path}.py', f'{path}/__init__.py'):
                if candidate in files:
                    packages = [prefix + '/'.join(parts[:n]) + '/__init__.py' for n in range(1, size)]
                    return [candidate, *(p for p in packages if p in files)]
    return []


def imports_of(path, root, files):
    """The files `path` imports, anywhere in it (in functions too), as far as they are ours."""
    try:
        tree = ast.parse((root / path).read_bytes(), path)
    except (SyntaxError, ValueError):
        return set()
    package = path.rsplit('/', 1)[0].replace('/', '.') if '/' in path else ''
    found = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                found.update(resolve(alias.name, files))
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                base = package.split('.')[: len(package.split('.')) - node.level + 1] if package else []
                module = '.'.join([*base, *([node.module] if node.module else [])])
            else:
                module = node.module or ''
            for alias in node.names:  # `from a import b`: b may be a module of its own
                found.update(resolve(f'{module}.{alias.name}', files) or resolve(module, files))
    found.discard(path)
    return found


def reached(start, graph):
    """Every file `start` imports, through any number of other files."""
    seen, todo = set(), [start]
    while todo:
        for path in graph.get(todo.pop(), ()):
            if path not in seen:
                seen.add(path)
                todo.append(path)
    return seen


def strings_of(path, root):
    """The strings in `path`, a line each, without its docstrings (and so its comments): what it can open by name."""
    text = (root / path).read_text(encoding='utf-8', errors='replace')
    try:
        tree = ast.parse(text, path)
    except (SyntaxError, ValueError):
        return text
    said = {id(node.value) for node in ast.walk(tree) if isinstance(node, ast.Expr)}
    return '\n'.join(
        node.value
        for node in ast.walk(tree)
        if isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in said
    )


def is_document(path):
    return path.endswith('.md') or path.startswith('docs/')


def affected(changed, root=ROOT):
    """The test files `changed` (root-relative POSIX paths) can reach, or ALL; and why, as lines."""
    tests = test_files(root)
    files = code_files(root)
    graph = {path: imports_of(path, root, files) for path in files}
    reach = {test: reached(test, graph) for test in tests}
    texts = {test: strings_of(test, root) for test in tests}
    chosen, why = set(), []
    for path in sorted(changed):
        name = path.rsplit('/', 1)[-1]
        if path in texts:
            found = {path}
        elif path.endswith('.py'):
            if not (root / path).exists():
                return ALL, [f'{path} was deleted: every test']
            found = {test for test in tests if path in reach[test] or name in texts[test]}
        elif is_document(path):
            stem = name.rsplit('.', 1)[0]
            found = {test for test in tests if name in texts[test] or stem in texts[test]}
            found.add(GUIDES_TEST)
        else:
            return ALL, [f'{path} is not code nor a document: every test']
        chosen |= found
        why.append(f'{path}: {len(found)} test file(s)')
    return sorted(chosen & set(tests)), why


def changed_files(base, root=ROOT):
    """What this branch changed since it left `base`: committed, not committed and new files."""

    def git(*args):
        return subprocess.run(
            ['git', *args], cwd=root, check=True, capture_output=True, text=True
        ).stdout.splitlines()

    fork = git('merge-base', base, 'HEAD')[0]
    return set(git('diff', '--name-only', '--no-renames', fork)) | set(
        git('ls-files', '--others', '--exclude-standard')
    )


def module_of(test):
    return test[: -len('.py')].replace('/', '.')


def parts(ids, count):
    """`ids` in `count` runs of about the same length, in their order (a class's tests stay together
    where they fit, so its setUpClass runs once per part)."""
    count = max(1, min(count, len(ids)))
    size = len(ids) / count
    return [ids[round(n * size) : round((n + 1) * size)] for n in range(count)]


LIST_IDS = (
    'import sys, unittest\n'
    'def walk(suite):\n'
    '    for item in suite:\n'
    '        yield from walk(item) if isinstance(item, unittest.TestSuite) else [item.id()]\n'
    'print("\\n".join(walk(unittest.defaultTestLoader.loadTestsFromName(sys.argv[1]))))\n'
)


def test_ids(module, root=ROOT):
    """Every test in `module`, by name; None if it does not load (then it runs whole and says why)."""
    result = subprocess.run(
        [sys.executable, '-B', '-c', LIST_IDS, module], check=False, cwd=root, capture_output=True, text=True
    )
    ids = result.stdout.split()
    if result.returncode or not ids or any(name.startswith('unittest.loader.') for name in ids):
        return None
    return ids


def jobs_for(tests, times, workers, root=ROOT):
    """(test file, unittest names, label, seconds expected) for each process, slowest first."""
    jobs = []
    for test in tests:
        module = module_of(test)
        guess = times.get(test)
        if guess is None:
            guess = len((root / test).read_bytes().splitlines()) / LINES_A_SECOND
        ids = test_ids(module, root) if guess > SPLIT_OVER else None
        if ids:
            runs = parts(ids, min(math.ceil(guess / PART), workers))
            jobs += [
                (test, run, f'{module} [{n}/{len(runs)}]', guess / len(runs)) for n, run in enumerate(runs, 1)
            ]
        else:
            jobs.append((test, [module], module, guess))
    return sorted(jobs, key=lambda job: -job[3])


SUMMARY = re.compile(r'^Ran (\d+) tests? in', re.MULTILINE)


def run_job(job, root=ROOT):
    test, names, label, _guess = job
    start = time.monotonic()
    result = subprocess.run(
        [sys.executable, '-B', '-m', 'unittest', *names],
        check=False,
        cwd=root,
        capture_output=True,
        text=True,
        encoding='utf-8',
        errors='replace',
    )
    ran = SUMMARY.search(result.stderr)
    return test, label, time.monotonic() - start, result.returncode, int(ran[1]) if ran else 0, result.stderr


def load_times(root=ROOT):
    try:
        return json.loads((root / TIMES).read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return {}


def save_times(times, root=ROOT):
    try:
        (root / TIMES).parent.mkdir(exist_ok=True)
        (root / TIMES).write_text(json.dumps(times, indent=1, sort_keys=True) + '\n', encoding='utf-8')
    except OSError:
        pass  # only a guide for the next run


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    parser.add_argument('--all', action='store_true', help='run every test')
    parser.add_argument('--base', default='main', help='compare with this branch or commit (main)')
    parser.add_argument('--list', action='store_true', help='say which tests would run, run none')
    parser.add_argument('--jobs', type=int, default=os.cpu_count() or 4, help='processes at once')
    options = parser.parse_args(argv)

    if options.all:
        tests, why = test_files(ROOT), ['--all']
    else:
        try:
            changed = changed_files(options.base)
        except subprocess.CalledProcessError as error:
            print(f'Could not compare with {options.base}: {error.stderr.strip()}', file=sys.stderr)
            return 2
        tests, why = affected(changed)
        if tests == ALL:
            tests = test_files(ROOT)
    for line in why:
        print(line)
    if not tests:
        print('No test reaches what changed (--all runs every test).')
        return 0
    if options.list:
        print('\n'.join(tests))
        return 0

    workers = max(1, options.jobs)
    times = load_times()
    start = time.monotonic()
    jobs = jobs_for(tests, times, workers)
    print(f'Running {len(tests)} test file(s) as {len(jobs)} process(es), {workers} at once')
    spent, failed, count, failures = {}, set(), 0, []
    with ThreadPoolExecutor(workers) as pool:
        for future in as_completed([pool.submit(run_job, job) for job in jobs]):
            test, label, seconds, code, ran, output = future.result()
            spent[test] = spent.get(test, 0.0) + seconds
            count += ran
            if code:
                failed.add(test)
                failures.append((label, output))
            print(f'  {"FAIL" if code else "ok  "} {seconds:6.1f} s  {label}', flush=True)
    for label, output in failures:
        print(f'\n===== {label} =====\n{output.rstrip()}')
    times.update({test: round(seconds, 2) for test, seconds in spent.items()})
    save_times(times)
    took = time.monotonic() - start
    if failed:
        print(f'\nFAILED: {", ".join(sorted(failed))} ({count} tests ran in {took:.1f} s)')
        return 1
    print(f'\nOK: {count} tests in {len(tests)} file(s), {took:.1f} s')
    return 0


if __name__ == '__main__':
    sys.exit(main())
