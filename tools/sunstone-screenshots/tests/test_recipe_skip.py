from contextlib import redirect_stderr, redirect_stdout
from copy import deepcopy
from io import StringIO
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, call, patch

from sunstone_screenshots import capture, cli, workflow
from sunstone_screenshots.manifest import validate_manifest


class RecipeSkipTests(unittest.TestCase):
    def test_skipped_step_never_resolves_locators_variables_tabs_or_pauses(self):
        steps = [dict(action='click', selector='${UNDEFINED_SKIP_VARIABLE}', opensPage=True),
                 dict(action='goto', url='${UNDEFINED_SKIP_VARIABLE}'),
                 dict(action='waitForSelector', selector='#missing', refreshSelector='#refresh'),
                 dict(action='pause'), dict(action='switchToPage', index=99)]
        for step in steps:
            for debug in (False, True):
                with self.subTest(step=step, debug=debug):
                    page = Mock()
                    output = StringIO()
                    skipped = dict(step, skip=True, pauseBefore=True, pauseAfter=True)
                    with patch.object(capture, '_expand', side_effect=AssertionError('expanded')), \
                            redirect_stdout(output):
                        self.assertIs(capture._run_debug_step(page, skipped, {}, 'recipe step 3',
                                                             debug, True, True), page)
                    self.assertEqual(page.mock_calls, [])
                    self.assertIn('recipe step 3: skipped ' + step['action'], output.getvalue())

    def test_direct_and_interactive_guest_steps_honor_skip_without_contacting_the_lab(self):
        page = Mock()
        skipped = dict(action='guestCommand', command='must not run', skip=True)
        output = StringIO()
        with patch.object(workflow, 'run_guest') as guest, redirect_stdout(output):
            self.assertIs(capture._run_step(page, skipped, {}), page)
            commands = json.dumps([skipped, dict(action='goto', url='http://example.test/next')])
            with patch('builtins.input', side_effect=[commands, '']):
                self.assertIs(capture._failure_debug_prompt(page), page)
        guest.assert_not_called()
        page.goto.assert_called_once_with('http://example.test/next', wait_until='networkidle')
        self.assertIn('debug step 1: skipped guestCommand', output.getvalue())
        self.assertNotIn('Action completed: guestCommand', output.getvalue())
        self.assertIn('Action completed: goto', output.getvalue())

    def test_false_or_absent_skip_preserves_actions_pauses_and_failures(self):
        for options in ({}, dict(skip=False)):
            with self.subTest(options=options), redirect_stdout(StringIO()):
                page = Mock()
                step = dict(action='goto', url='http://example.test', **options)
                self.assertIs(capture._run_debug_step(page, step, {}, 'step 2', True, True, True), page)
                page.goto.assert_called_once()
                self.assertEqual(page.pause.call_count, 2)
                page.goto.side_effect = RuntimeError('known failure')
                with self.assertRaisesRegex(capture.CaptureError, 'step 2: known failure'):
                    capture._run_debug_step(page, step, {}, 'step 2', False, False, False)

    def run_recipe(self, recipe):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'recipe.json').write_text(json.dumps(recipe))
            shots = [dict(id=entry['id'], recipe='recipe.json', capture=entry['id'],
                          image=entry['id'] + '.png', darkImage=entry['id'] + '-dark.png')
                     for entry in recipe['captures']]
            browser = Mock()
            context = browser.new_context.return_value
            page = context.new_page.return_value
            playwright = Mock()
            playwright.chromium.launch.return_value = browser
            manager = Mock()
            manager.__enter__ = Mock(return_value=playwright)
            manager.__exit__ = Mock(return_value=False)
            api = SimpleNamespace(sync_playwright=lambda: manager)
            output = StringIO()
            with patch.dict(sys.modules, {'playwright.sync_api': api}), \
                    patch.object(capture, '_take_screenshot') as screenshot, \
                    patch.object(workflow, 'run_guest') as guest, redirect_stdout(output):
                capture.capture_screenshots(dict(screenshots=shots), root / 'manifest.json', root, root / 'out')
            context.close.assert_called_once()
            browser.close.assert_called_once()
            return page, screenshot, guest, output.getvalue()

    def test_skipped_capture_bypasses_steps_all_themes_and_images_but_keeps_later_captures(self):
        skip_guest = dict(action='guestCommand', command='must not run', skip=True)
        skip_goto = dict(action='goto', url='${UNDEFINED_SKIP_VARIABLE}', skip=True)
        recipe = dict(
            setup=[skip_goto, dict(action='goto', url='http://example.test/setup', skip=False)],
            themeSteps=dict(light=[skip_guest], dark=[skip_goto]),
            captures=[
                dict(id='broken', skip=True,
                     steps=[dict(action='guestCommand', command='must not run'),
                            dict(action='goto', url='${UNDEFINED_SKIP_VARIABLE}')],
                     themeSteps=dict(light=[dict(action='guestCommand', command='must not run')]),
                     screenshot=dict(themeSteps=dict(dark=[dict(action='pause')]))),
                dict(id='working', skip=False,
                     steps=[skip_goto, dict(action='goto', url='http://example.test/working')],
                     themeSteps=dict(light=[skip_guest], dark=[skip_goto]),
                     screenshot=dict(themeSteps=dict(light=[skip_guest], dark=[skip_goto])))],
            teardown=[skip_guest, dict(action='goto', url='http://example.test/logout')])
        page, screenshot, guest, output = self.run_recipe(recipe)
        self.assertEqual(page.goto.call_args_list, [
            call('http://example.test/setup', wait_until='networkidle'),
            call('http://example.test/working', wait_until='networkidle'),
            call('http://example.test/logout', wait_until='networkidle')])
        page.pause.assert_not_called()
        guest.assert_not_called()
        self.assertEqual([c.args[2].name for c in screenshot.call_args_list],
                         ['working.png', 'working-dark.png'])
        self.assertIn('recipe.json capture broken: skipped (skip=true)', output)
        self.assertIn('recipe.json capture working step 1: skipped goto', output)
        self.assertIn('recipe.json teardown step 1: skipped guestCommand', output)

    def test_recipe_with_all_captures_skipped_still_runs_setup_and_teardown(self):
        recipe = dict(setup=[dict(action='goto', url='http://example.test/setup')],
                      captures=[dict(id='broken', skip=True, steps=[dict(action='pause')])],
                      teardown=[dict(action='goto', url='http://example.test/logout')])
        page, screenshot, guest, output = self.run_recipe(recipe)
        screenshot.assert_not_called()
        guest.assert_not_called()
        page.emulate_media.assert_not_called()
        page.pause.assert_not_called()
        self.assertEqual(page.goto.call_count, 2)
        self.assertIn('capture broken: skipped', output)


class RecipeSkipValidationTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.path = self.root / 'recipe.json'
        self.recipe = dict(
            setup=[dict(action='goto', url='http://example.test')],
            teardown=[dict(action='pause')],
            themeSteps=dict(light=[dict(action='pause')]),
            captures=[dict(id='example', steps=[dict(action='pause')],
                           themeSteps=dict(dark=[dict(action='pause')]),
                           screenshot=dict(themeSteps=dict(light=[dict(action='pause')])))]
        )
        self.manifest = dict(version=1, group='group.json', screenshots=[dict(
            id='example', doc='doc.md', image='image.png', recipe='recipe.json', capture='example')])
        (self.root / 'doc.md').write_text('Example')
        (self.root / 'image.png').touch()
        (self.root / 'provision.json').write_text('{}')
        (self.root / 'group.json').write_text(json.dumps(dict(
            version=1, provision='provision.json', manifests=['manifest.json'])))
        (self.root / 'manifest.json').write_text(json.dumps(self.manifest))

    def entries(self, recipe):
        entry = recipe['captures'][0]
        return [recipe['setup'][0], recipe['teardown'][0], entry, entry['steps'][0],
                recipe['themeSteps']['light'][0], entry['themeSteps']['dark'][0],
                entry['screenshot']['themeSteps']['light'][0]]

    def test_boolean_flags_validate_in_every_step_stage_and_on_captures(self):
        for value in (True, False):
            with self.subTest(value=value):
                recipe = deepcopy(self.recipe)
                for entry in self.entries(recipe):
                    entry['skip'] = value
                self.path.write_text(json.dumps(recipe))
                self.assertEqual(capture._load_recipe(self.path), recipe)
                self.assertEqual(validate_manifest(self.manifest, self.root, self.root / 'manifest.json'), [])

    def test_nonboolean_skip_is_rejected_by_recipe_loading_and_manifest_validation(self):
        for index in range(len(self.entries(self.recipe))):
            for value in ('true', 'false', 0, 1, None):
                with self.subTest(entry=index, value=value):
                    recipe = deepcopy(self.recipe)
                    self.entries(recipe)[index]['skip'] = value
                    self.path.write_text(json.dumps(recipe))
                    with self.assertRaisesRegex(capture.CaptureError, 'skip must be a boolean'):
                        capture._load_recipe(self.path)
                    errors = validate_manifest(self.manifest, self.root, self.root / 'manifest.json')
                    self.assertTrue(any('skip must be a boolean' in error for error in errors), errors)

    def test_invalid_skip_stops_a_group_before_provisioning(self):
        self.recipe['captures'][0]['skip'] = 'true'
        self.path.write_text(json.dumps(self.recipe))
        with patch.object(cli.lab, 'provision') as provision, redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            status = cli.main(['--repo-root', str(self.root), 'run-group', str(self.root / 'group.json'),
                               '--run-dir', str(self.root / 'run')])
        self.assertEqual(status, 1)
        provision.assert_not_called()


if __name__ == '__main__':
    unittest.main()
