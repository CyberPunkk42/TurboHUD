"""The names trace replayed with names going up a line and without (experiments/names_trace_replay.py)."""

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'experiments'))

import names_trace_replay as replay


def trace(seconds=4.0):
    """Two cars side by side, one a little nearer, then far apart and close again, 60 reads a second."""
    lines = ['size,1600,900\n', 'read,0.1,Old,1,2,3\n']  # a line of an older trace: left out
    for step in range(int(seconds * 60)):
        at = step / 60
        apart = 30 if at < 1.0 or at >= 2.0 else 300
        for name, x, depth in (('Near', 800, 20.0), ('Far', 800 + apart, 20.5)):
            lines.append(f'read,{at:.6f},{name},{x},400,{depth},{depth},0,100,20,0\n')
    return lines


class ReplayTests(unittest.TestCase):
    def test_the_reads_are_parsed_in_order(self):
        reads = replay.parse(trace(1.0))
        self.assertEqual(len(reads), 60)
        self.assertEqual(reads[0].size, (1600.0, 900.0))
        self.assertEqual([spot.name for spot in reads[0].spots], ['Near', 'Far'])
        self.assertEqual(reads[0].sizes['Far'], (100, 20))
        self.assertFalse(reads[0].cockpit)

    def test_with_lines_both_show_and_one_moves_without_them_one_comes_and_goes(self):
        reads = replay.parse(trace())
        lines, flat = replay.replay(reads, 2), replay.replay(reads, 0)
        self.assertEqual((lines.came, lines.went), (2, 0))
        self.assertGreater(lines.moved, 0)
        self.assertEqual(flat.moved, 0)
        self.assertEqual(flat.came, 2)  # Far only once apart
        self.assertEqual(flat.went, 1)  # and left out again once close (after KEEP_MOST)

    def test_the_report_names_no_driver(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'trace.csv'
            path.write_text(''.join(trace()), encoding='utf-8')
            text = replay.report(replay.parse(path.read_text(encoding='utf-8').splitlines(True)))
        self.assertNotIn('Near', text)
        self.assertNotIn('Far', text)
        self.assertIn('none goes up', text)

    def test_an_old_trace_has_nothing_to_replay(self):
        self.assertEqual(replay.parse(['read,0.1,A,1,2,3\n']), [])


if __name__ == '__main__':
    unittest.main()
