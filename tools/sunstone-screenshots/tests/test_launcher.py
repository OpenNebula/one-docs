from contextlib import redirect_stderr, redirect_stdout
from datetime import datetime
from io import StringIO
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from zoneinfo import ZoneInfo

from sunstone_screenshots import launcher


class LauncherTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.output = self.root / '.sunstone-screenshots'
        self.group = self.root / 'tools/sunstone-screenshots/groups/7.6.0/example/group.json'
        self.group.parent.mkdir(parents=True)
        self.group.write_text('{}')
        (self.group.parent.parent / 'pipeline.json').write_text('{}')
        self.config = self.group.with_name('provision.json')
        self.config.write_text(json.dumps({'ssh_local_user': 'oneadmin',
                                           'minione_token_env': 'LAUNCHER_TEST_TOKEN'}))
        (self.root / '.env').write_text("LAUNCHER_TEST_TOKEN='private-test-token'\n")
        patches = [
            patch.dict(os.environ),
            patch.object(launcher.workflow, 'load_group', return_value=(self.config, [], True)),
            patch.object(launcher.cli, 'main', return_value=0),
            patch.object(launcher.subprocess, 'run', return_value=SimpleNamespace(returncode=0)),
            patch.object(launcher, 'datetime'),
        ]
        for item in patches:
            item.start()
            self.addCleanup(item.stop)
        os.environ.pop('LAUNCHER_TEST_TOKEN', None)
        launcher.datetime.now.return_value = datetime(2026, 11, 25, 10, tzinfo=ZoneInfo('Europe/Madrid'))
        self.stdout = StringIO()
        self.stderr = StringIO()

    def run_launcher(self, *args):
        with redirect_stdout(self.stdout), redirect_stderr(self.stderr):
            return launcher.main(list(args), repo_root=self.root, output_root=self.output)

    def forwarded_path(self):
        command = launcher.cli.main.call_args.args[0]
        return Path(command[command.index('--run-dir') + 1])

    def test_new_run_uses_group_subfolder_and_timestamp_and_forwards_options(self):
        self.assertEqual(self.run_launcher('example', 'labs/enterprise', '--debug', '--keep-open-on-failure'), 0)
        self.assertEqual(self.forwarded_path(),
                         self.output / 'labs/enterprise/example-20261125-100000')
        command = launcher.cli.main.call_args.args[0]
        self.assertEqual(command[:4], ['--repo-root', str(self.root), 'run-group', str(self.group)])
        for option in ('--debug', '--keep-open-on-failure', '--keep-sudo-alive'):
            self.assertIn(option, command)
        launcher.subprocess.run.assert_called_once_with(['sudo', '-v'])
        self.assertEqual(os.environ['LAUNCHER_TEST_TOKEN'], 'private-test-token')
        self.assertNotIn('private-test-token', str(command) + self.stdout.getvalue() + self.stderr.getvalue())

    def test_offline_check_needs_no_env_or_sudo_and_creates_no_output(self):
        (self.root / '.env').unlink()
        with patch.object(launcher, 'load_env') as load_env, patch.object(launcher.lab, 'load') as load:
            self.assertEqual(self.run_launcher('example', 'checks', '--check', '--debug', '--keep-sudo-alive'), 0)
        load_env.assert_not_called()
        load.assert_not_called()
        launcher.subprocess.run.assert_not_called()
        self.assertFalse(self.output.exists())
        self.assertIn('--check', launcher.cli.main.call_args.args[0])

    def test_version_selects_the_maintenance_group_before_execution(self):
        release = self.group.parent.parent.parent / '7.4.2'
        release.mkdir()
        (release / 'pipeline.json').write_text('{}')
        self.assertEqual(self.run_launcher('example', 'checks', '--version', '7.4.2', '--check'), 0)
        expected = release / 'example/group.json'
        launcher.workflow.load_group.assert_called_once_with(expected, self.root)
        self.assertEqual(launcher.cli.main.call_args.args[0][3], str(expected))

    def test_unknown_version_is_rejected_before_backend_execution(self):
        with self.assertRaises(SystemExit):
            self.run_launcher('example', 'checks', '--version', '8.0.0', '--check')
        launcher.workflow.load_group.assert_not_called()
        launcher.cli.main.assert_not_called()

    def test_custom_output_root_is_used(self):
        self.output = self.root / 'alternate-output'
        self.assertEqual(self.run_launcher('example', 'labs', '--check'), 0)
        self.assertEqual(self.forwarded_path(), self.output / 'labs/example-20261125-100000')

    def test_existing_timestamp_is_preserved_and_gets_a_numeric_suffix(self):
        previous = self.output / 'labs/example-20261125-100000'
        previous.mkdir(parents=True)
        (previous / 'state.json').write_text('keep this run')
        self.assertEqual(self.run_launcher('example', 'labs', '--check'), 0)
        self.assertEqual(self.forwarded_path(), previous.with_name(previous.name + '-2'))
        self.assertEqual((previous / 'state.json').read_text(), 'keep this run')

    def test_output_must_stay_below_configured_root(self):
        self.output.mkdir()
        (self.output / 'outside').symlink_to(self.root, target_is_directory=True)
        for name in ('../outside', '/tmp', 'outside', ''):
            with self.subTest(subfolder=name):
                self.assertEqual(self.run_launcher('example', name), 1)
        launcher.cli.main.assert_not_called()
        launcher.subprocess.run.assert_not_called()

    def test_reuse_selects_existing_run_without_appending_a_timestamp(self):
        previous = self.output / 'labs/example-previous'
        previous.mkdir(parents=True)
        (previous / 'state.json').write_text('{}')
        self.assertEqual(self.run_launcher('example', 'labs/example-previous', '--reuse'), 0)
        self.assertEqual(self.forwarded_path(), previous)
        self.assertIn('--reuse', launcher.cli.main.call_args.args[0])
        launcher.datetime.now.assert_not_called()

    def test_reuse_requires_a_recorded_run_before_authentication(self):
        self.assertEqual(self.run_launcher('example', 'missing', '--reuse'), 1)
        launcher.cli.main.assert_not_called()
        launcher.subprocess.run.assert_not_called()

    def test_recipe_selection_and_skip_hooks_are_forwarded(self):
        manifest = self.group.with_name('page.json')
        manifest.write_text(json.dumps({'version': 1, 'screenshots': [
            {'id': 'example', 'recipe': 'recipes/example.json'}]}))
        with patch.object(launcher.workflow, 'load_group', return_value=(self.config, [manifest], True)):
            self.assertEqual(self.run_launcher('example', 'labs', '--recipe', 'example',
                                             '--recipe', 'recipes/example.json', '--skip-hooks'), 0)
        command = launcher.cli.main.call_args.args[0]
        self.assertEqual([command[index + 1] for index, value in enumerate(command) if value == '--recipe'],
                         ['example', 'recipes/example.json'])
        self.assertIn('--skip-hooks', command)

    def test_unknown_recipe_stops_before_sudo_and_dotenv(self):
        with patch.object(launcher, 'load_env') as load_env:
            self.assertEqual(self.run_launcher('example', 'labs', '--recipe', 'missing'), 1)
        load_env.assert_not_called()
        launcher.subprocess.run.assert_not_called()
        launcher.cli.main.assert_not_called()
        self.assertIn('Unknown recipe', self.stderr.getvalue())

    def test_sudo_failure_stops_before_group_execution(self):
        launcher.subprocess.run.return_value.returncode = 1
        self.assertEqual(self.run_launcher('example', 'labs'), 1)
        launcher.cli.main.assert_not_called()
        self.assertFalse(self.output.exists())

    def test_missing_token_stops_before_sudo_or_group_execution(self):
        (self.root / '.env').unlink()
        self.assertEqual(self.run_launcher('example', 'labs'), 1)
        launcher.subprocess.run.assert_not_called()
        launcher.cli.main.assert_not_called()

    def test_preinstalled_group_skips_dotenv_and_enterprise_token_validation(self):
        self.config.write_text(json.dumps({'provision_mode': 'preinstalled', 'ssh_local_user': 'oneadmin',
                                          'minione_token_env': 'LAUNCHER_TEST_TOKEN'}))
        (self.root / '.env').write_text('invalid dotenv that is irrelevant to preinstalled provisioning')
        with patch.object(launcher, 'load_env') as load_env, \
             patch.object(launcher.lab, 'enterprise_token') as token:
            self.assertEqual(self.run_launcher('example', 'labs'), 0)
        load_env.assert_not_called()
        token.assert_not_called()
        launcher.subprocess.run.assert_called_once_with(['sudo', '-v'])

    def test_preinstalled_oneform_group_loads_its_token_without_printing_it(self):
        self.config.write_text(json.dumps({'provision_mode': 'preinstalled',
                                          'oneform_token_env': 'LAUNCHER_TEST_TOKEN'}))
        self.assertEqual(self.run_launcher('example', 'labs'), 0)
        self.assertEqual(os.environ['LAUNCHER_TEST_TOKEN'], 'private-test-token')
        self.assertNotIn('private-test-token', str(launcher.cli.main.call_args)
                         + self.stdout.getvalue() + self.stderr.getvalue())

    def test_missing_oneform_token_stops_before_sudo_or_group_execution(self):
        self.config.write_text(json.dumps({'provision_mode': 'preinstalled', 'ssh_local_user': 'oneadmin',
                                          'oneform_token_env': 'LAUNCHER_TEST_TOKEN'}))
        (self.root / '.env').unlink()
        self.assertEqual(self.run_launcher('example', 'labs'), 1)
        launcher.subprocess.run.assert_not_called()
        launcher.cli.main.assert_not_called()

    def test_group_without_ssh_local_user_does_not_require_sudo(self):
        self.config.write_text('{}')
        self.assertEqual(self.run_launcher('example', 'labs'), 0)
        launcher.subprocess.run.assert_not_called()
        self.assertNotIn('--keep-sudo-alive', launcher.cli.main.call_args.args[0])

    def test_backend_failure_status_is_preserved(self):
        launcher.cli.main.return_value = 1
        self.assertEqual(self.run_launcher('example', 'labs', '--check'), 1)

    def test_invalid_group_or_option_is_rejected_before_sudo(self):
        for args in (('unknown', 'labs'), ('example', 'labs', '--debig')):
            with self.subTest(args=args), self.assertRaises(SystemExit) as error:
                self.run_launcher(*args)
            self.assertEqual(error.exception.code, 2)
        launcher.subprocess.run.assert_not_called()
        launcher.cli.main.assert_not_called()

    def test_dotenv_preserves_exported_values_and_does_not_expand_shell_code(self):
        env = self.root / '.env'
        env.write_text("# local settings\nexport LAUNCHER_TEST_TOKEN='from-file'\n"
                       "LAUNCHER_TEST_LITERAL='literal $HOME $(false) # value' # comment\n"
                       "LAUNCHER_TEST_EMPTY=\n")
        os.environ['LAUNCHER_TEST_TOKEN'] = 'from-shell'
        os.environ.pop('LAUNCHER_TEST_LITERAL', None)
        os.environ.pop('LAUNCHER_TEST_EMPTY', None)
        launcher.load_env(env)
        self.assertEqual(os.environ['LAUNCHER_TEST_TOKEN'], 'from-shell')
        self.assertEqual(os.environ['LAUNCHER_TEST_LITERAL'], 'literal $HOME $(false) # value')
        self.assertEqual(os.environ['LAUNCHER_TEST_EMPTY'], '')
        launcher.subprocess.run.assert_not_called()

    def test_bad_dotenv_reports_line_without_disclosing_value(self):
        secret = 'private secret value'
        for assignment in (f'LAUNCHER_TEST_TOKEN={secret}', "LAUNCHER_TEST_TOKEN='unclosed-secret", secret):
            with self.subTest(assignment=assignment):
                (self.root / '.env').write_text(assignment)
                self.assertEqual(self.run_launcher('example', 'labs'), 1)
                self.assertNotIn(secret, self.stderr.getvalue())
                self.assertNotIn('unclosed-secret', self.stderr.getvalue())
        launcher.subprocess.run.assert_not_called()
        launcher.cli.main.assert_not_called()


if __name__ == '__main__':
    unittest.main()
