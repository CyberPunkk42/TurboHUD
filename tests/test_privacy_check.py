"""The privacy check's command line (tools/privacy_check.py): what it must not hand on to Git."""

import contextlib
import importlib.util
import io
import unittest
from pathlib import Path
from unittest import mock

PATH = Path(__file__).resolve().parents[1] / 'tools' / 'privacy_check.py'


class CommandLineTests(unittest.TestCase):
    def setUp(self):
        spec = importlib.util.spec_from_file_location('privacy_check', PATH)
        self.check = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.check)

    def run_main(self, *argv, git=None):
        """(exit code, what it printed, the Git commands it ran), with a made-up term and no real Git."""
        out = io.StringIO()
        with (
            mock.patch.object(self.check, 'git', side_effect=git or (lambda *_a, **_k: 'abc\n')) as ran,
            mock.patch.object(self.check, 'terms_path', return_value=Path('no-such-file')),
            mock.patch.object(self.check, 'personal_terms', return_value={'76561197960265728'}),
            mock.patch.object(self.check, 'findings', return_value=[]) as looked,
            contextlib.redirect_stdout(out),
            contextlib.redirect_stderr(out),
        ):
            code = self.check.main(list(argv))
        self.looked = looked
        return code, out.getvalue(), [call.args for call in ran.call_args_list]

    def test_help_is_its_own_and_never_gits(self):
        # Reported by the user on 2026-12-23: `git rev-parse --help` opened Git's manual in the browser.
        for option in ('--help', '-h'):
            code, said, ran = self.run_main(option)
            self.assertEqual((code, ran), (0, []))
            self.assertIn('--install', said)

    def test_an_unknown_option_never_reaches_git(self):
        for argv in (('--halp',), ('HEAD', '--help')):
            code, said, ran = self.run_main(*argv)
            self.assertEqual((code, ran), (2, []))
            self.assertIn(f'unknown option {argv[-1]}', said)

    def test_commits_and_ranges_are_still_checked(self):
        code, _said, ran = self.run_main('HEAD', 'main..HEAD')
        self.assertEqual((code, ran), (0, [('rev-parse', 'HEAD'), ('rev-list', 'main..HEAD')]))
        self.assertEqual(self.looked.call_args.args[0], ['abc', 'abc'])


if __name__ == '__main__':
    unittest.main()
