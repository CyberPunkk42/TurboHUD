import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))

import run_tests

FILES = {
    'turbohud/__init__.py': '',
    'turbohud/core/__init__.py': '',
    'turbohud/core/numbers.py': 'VALUE = 1\n',
    'turbohud/core/laps.py': 'from turbohud.core import numbers\n',
    'turbohud/core/fuel.py': 'from .numbers import VALUE\n',
    'turbohud/overlay/__init__.py': '',
    'turbohud/overlay/window.py': 'from ..core.laps import numbers\n',
    'turbohud/app.py': 'import json\n',
    'tools/build_app.py': 'GUIDES = 1\n',
    'tests/test_laps.py': 'def test():\n    from turbohud.core.laps import numbers\n',
    'tests/test_fuel.py': 'from turbohud.core.fuel import VALUE\n',
    'tests/test_window.py': 'from turbohud.overlay import window\n',
    'tests/test_build.py': "sys.path.insert(0, 'tools')\nimport build_app\n",
    'tests/test_names.py': "SOURCE = ROOT / 'turbohud' / 'app.py'\n",
    'tests/test_guides.py': "GUIDES = ('USER_GUIDE.md', 'QUICK_START.md')\n",
    'tests/test_other.py': 'import json\n',
}


class AffectedTests(unittest.TestCase):
    """Which tests a change reaches (asked for by the user on 2026-12-10: not every test every time)."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        for name, text in FILES.items():
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text)

    def affected(self, *changed):
        return run_tests.affected(set(changed), self.root)[0]

    def test_a_module_reaches_the_tests_that_import_it_through_others_and_in_functions(self):
        self.assertEqual(
            self.affected('turbohud/core/numbers.py'),
            ['tests/test_fuel.py', 'tests/test_laps.py', 'tests/test_window.py'],
        )
        self.assertEqual(
            self.affected('turbohud/core/laps.py'), ['tests/test_laps.py', 'tests/test_window.py']
        )

    def test_relative_imports_count(self):
        self.assertEqual(self.affected('turbohud/core/fuel.py'), ['tests/test_fuel.py'])

    def test_a_package_init_reaches_those_importing_from_it(self):
        self.assertIn('tests/test_window.py', self.affected('turbohud/overlay/__init__.py'))

    def test_a_tool_imported_by_its_bare_name(self):
        self.assertEqual(self.affected('tools/build_app.py'), ['tests/test_build.py'])

    def test_a_file_a_test_names_reaches_it(self):
        # Such as a test reading the app's source.
        self.assertEqual(self.affected('turbohud/app.py'), ['tests/test_names.py'])

    def test_a_file_only_mentioned_does_not_reach_a_test(self):
        # Notes named in a comment or docstring made test_painter, half of all the work, run for nothing (2026-12-23).
        (self.root / 'tests/test_other.py').write_text(
            '"""See HOW_IT_WORKS.md."""\n# and app.py\ndef test():\n    """README.md too."""\n'
        )
        for path in ('docs/HOW_IT_WORKS.md', 'README.md', 'turbohud/app.py'):
            self.assertNotIn('tests/test_other.py', self.affected(path))
        (self.root / 'tests/test_other.py').write_text("def test():\n    open(f'{ROOT}/README.md')\n")
        self.assertIn('tests/test_other.py', self.affected('README.md'))

    def test_a_changed_test_runs_itself(self):
        self.assertEqual(self.affected('tests/test_other.py'), ['tests/test_other.py'])

    def test_a_document_runs_the_tests_that_name_it_and_the_guides_test(self):
        self.assertEqual(self.affected('USER_GUIDE.md'), ['tests/test_guides.py'])
        self.assertEqual(self.affected('docs/CHANGELOG.md'), ['tests/test_guides.py'])

    def test_anything_else_or_a_deleted_module_runs_every_test(self):
        self.assertEqual(self.affected('assets/presets/starting/1920x1080.json'), run_tests.ALL)
        self.assertEqual(self.affected('turbohud/core/gone.py'), run_tests.ALL)

    def test_a_python_file_no_test_reaches(self):
        (self.root / 'tools/make_layouts.py').write_text('import json\n')
        self.assertEqual(self.affected('tools/make_layouts.py'), [])

    def test_several_changes_add_up(self):
        self.assertEqual(
            self.affected('turbohud/core/fuel.py', 'tests/test_other.py'),
            ['tests/test_fuel.py', 'tests/test_other.py'],
        )


class PartsTests(unittest.TestCase):
    def test_in_order_and_about_even(self):
        ids = [f't{n}' for n in range(10)]
        runs = run_tests.parts(ids, 3)
        self.assertEqual([name for run in runs for name in run], ids)
        self.assertEqual([len(run) for run in runs], [3, 4, 3])

    def test_never_more_parts_than_tests(self):
        self.assertEqual(run_tests.parts(['a', 'b'], 5), [['a'], ['b']])
        self.assertEqual(run_tests.parts(['a', 'b'], 0), [['a', 'b']])


if __name__ == '__main__':
    unittest.main()
