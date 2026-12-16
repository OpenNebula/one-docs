from contextlib import redirect_stderr, redirect_stdout
from datetime import datetime
from io import StringIO
import csv
import json
import os
from pathlib import Path
import shlex
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from zoneinfo import ZoneInfo

from sunstone_screenshots import launcher, workflow


class PipelineLauncherTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.output = self.root / '.sunstone-screenshots'
        self.pipeline = self.root / 'tools/sunstone-screenshots/groups/7.6.0/pipeline.json'
        self.pipeline.parent.mkdir(parents=True)
        self.pipeline.write_text('{}')
        self.groups = [self.pipeline.parent / name / 'group.json' for name in ('first', 'second')]
        self.configs = []
        for group in self.groups:
            group.parent.mkdir(parents=True)
            group.write_text('{}')
            config = group.with_name('provision.json')
            config.write_text(json.dumps(dict(provision_mode='preinstalled', ssh_local_user='oneadmin')))
            self.configs.append(config)
        self.configs[1].write_text(json.dumps(dict(provision_mode='preinstalled',
            ssh_local_user='oneadmin', oneform_token_env='PIPELINE_TEST_TOKEN')))
        (self.root / '.env').write_text("PIPELINE_TEST_TOKEN='private-pipeline-token'\n")
        self.stdout, self.stderr = StringIO(), StringIO()
        for item in [patch.dict(os.environ),
                     patch.object(launcher.workflow, 'load_suite', return_value=self.groups),
                     patch.object(launcher.workflow, 'load_group', side_effect=lambda path, root:
                                  (self.configs[self.groups.index(path)], [], True)),
                     patch.object(launcher.cli, 'main', return_value=0),
                     patch.object(launcher.subprocess, 'run', return_value=SimpleNamespace(returncode=0)),
                     patch.object(launcher, 'datetime')]:
            item.start()
            self.addCleanup(item.stop)
        os.environ.pop('PIPELINE_TEST_TOKEN', None)
        launcher.datetime.now.return_value = datetime(2026, 12, 3, 16, 30, 45, tzinfo=ZoneInfo('Europe/Madrid'))

    def run_pipeline(self, *args):
        with redirect_stdout(self.stdout), redirect_stderr(self.stderr):
            return launcher.pipeline_main(list(args), repo_root=self.root,
                                          output_root=self.output, pipeline_path=self.pipeline)

    def command(self):
        return launcher.cli.main.call_args.args[0]

    def run_directory(self):
        command = self.command()
        return Path(command[command.index('--run-dir') + 1])

    def test_default_folder_uses_madrid_timestamp_and_forwards_debug_options(self):
        self.assertEqual(self.run_pipeline('--debug', '--keep-open-on-failure'), 0)
        self.assertEqual(self.run_directory(), self.output / 'pipelines/pipeline-20261203-163045')
        self.assertEqual(self.command()[:4], ['--repo-root', str(self.root), 'run-suite', str(self.pipeline)])
        for option in ('--debug', '--keep-open-on-failure', '--keep-sudo-alive'):
            self.assertIn(option, self.command())
        launcher.datetime.now.assert_called_once_with(ZoneInfo('Europe/Madrid'))
        launcher.subprocess.run.assert_called_once_with(['sudo', '-v'])
        self.assertEqual(os.environ['PIPELINE_TEST_TOKEN'], 'private-pipeline-token')
        self.assertNotIn('private-pipeline-token', str(self.command()) + self.stdout.getvalue() + self.stderr.getvalue())

    def test_explicit_folder_is_used_exactly_without_a_timestamp(self):
        self.assertEqual(self.run_pipeline('pipelines/documentation-review'), 0)
        self.assertEqual(self.run_directory(), self.output / 'pipelines/documentation-review')
        launcher.datetime.now.assert_not_called()

    def test_version_selects_maintenance_pipeline_and_matching_review_inventory(self):
        pipeline = self.pipeline.parent.parent / '7.4.2/pipeline.json'
        pipeline.parent.mkdir()
        pipeline.write_text('{}')
        self.assertEqual(self.run_pipeline('--version', '7.4.2', '--check'), 0)
        launcher.workflow.load_suite.assert_called_once_with(pipeline, self.root)
        self.assertEqual(self.command()[3], str(pipeline))

        def finish(command):
            run = Path(command[command.index('--run-dir') + 1])
            run.mkdir(parents=True)
            (run / 'suite.json').write_text('{}')
            return 0

        launcher.cli.main.side_effect = finish
        self.assertEqual(self.run_pipeline('--version', '7.4.2'), 0)
        review = shlex.split(self.stdout.getvalue().split('Review pipeline images:\n')[1].strip())
        self.assertEqual(review[review.index('--inventory') + 1], str(pipeline.with_name('inventory.csv')))

    def test_default_timestamp_collision_uses_a_suffix_without_changing_the_previous_run(self):
        previous = self.output / 'pipelines/pipeline-20261203-163045'
        previous.mkdir(parents=True)
        saved = previous / 'suite.json'
        saved.write_text('retained results')
        self.assertEqual(self.run_pipeline('--check'), 0)
        self.assertEqual(self.run_directory(), previous.with_name(previous.name + '-2'))
        self.assertEqual(saved.read_text(), 'retained results')

    def test_check_validates_every_group_without_env_sudo_or_output(self):
        (self.root / '.env').unlink()
        with patch.object(launcher, 'load_env') as env, patch.object(launcher.lab, 'load') as load:
            self.assertEqual(self.run_pipeline('--check', '--debug', '--keep-sudo-alive'), 0)
        launcher.workflow.load_suite.assert_called_once_with(self.pipeline, self.root)
        launcher.subprocess.run.assert_not_called()
        env.assert_not_called()
        load.assert_not_called()
        self.assertFalse(self.output.exists())
        self.assertIn('--check', self.command())
        self.assertNotIn('--keep-sudo-alive', self.command())

    def test_explicit_existing_folder_is_rejected_before_authentication(self):
        previous = self.output / 'pipelines/previous'
        previous.mkdir(parents=True)
        (previous / 'suite.json').write_text('retained results')
        with patch.object(launcher, 'load_env') as env:
            self.assertEqual(self.run_pipeline('pipelines/previous'), 1)
        self.assertIn('already exists', self.stderr.getvalue())
        launcher.subprocess.run.assert_not_called()
        launcher.cli.main.assert_not_called()
        env.assert_not_called()
        self.assertEqual((previous / 'suite.json').read_text(), 'retained results')

    def test_output_must_stay_inside_the_configured_root(self):
        self.output.mkdir()
        (self.output / 'escape').symlink_to(self.root, target_is_directory=True)
        for value in ('../outside', '/tmp', 'escape', ''):
            with self.subTest(folder=value):
                self.assertEqual(self.run_pipeline(value), 1)
        launcher.subprocess.run.assert_not_called()
        launcher.cli.main.assert_not_called()

    def test_invalid_pipeline_stops_before_authentication_or_backend_execution(self):
        launcher.workflow.load_suite.side_effect = workflow.ManifestError('last group is invalid')
        with patch.object(launcher, 'load_env') as env:
            self.assertEqual(self.run_pipeline(), 1)
        self.assertIn('last group is invalid', self.stderr.getvalue())
        launcher.subprocess.run.assert_not_called()
        launcher.cli.main.assert_not_called()
        env.assert_not_called()

    def test_missing_later_group_token_stops_before_sudo_or_provisioning(self):
        (self.root / '.env').unlink()
        self.assertEqual(self.run_pipeline(), 1)
        self.assertIn('PIPELINE_TEST_TOKEN', self.stderr.getvalue())
        launcher.subprocess.run.assert_not_called()
        launcher.cli.main.assert_not_called()
        self.assertFalse(self.output.exists())

    def test_token_is_loaded_once_and_exported_values_take_precedence(self):
        os.environ['PIPELINE_TEST_TOKEN'] = 'exported-pipeline-token'
        with patch.object(launcher, 'load_env', wraps=launcher.load_env) as env:
            self.assertEqual(self.run_pipeline(), 0)
        env.assert_called_once_with(self.root / '.env')
        self.assertEqual(os.environ['PIPELINE_TEST_TOKEN'], 'exported-pipeline-token')
        self.assertNotIn('exported-pipeline-token', str(self.command()) + self.stdout.getvalue() + self.stderr.getvalue())

    def test_preinstalled_pipeline_without_oneform_does_not_read_env(self):
        for config in self.configs:
            config.write_text(json.dumps(dict(provision_mode='preinstalled', ssh_local_user='oneadmin')))
        with patch.object(launcher, 'load_env') as env:
            self.assertEqual(self.run_pipeline(), 0)
        env.assert_not_called()

    def test_no_sudo_without_local_user_unless_explicitly_requested(self):
        for config in self.configs:
            config.write_text(json.dumps(dict(provision_mode='preinstalled')))
        self.assertEqual(self.run_pipeline(), 0)
        launcher.subprocess.run.assert_not_called()
        self.assertNotIn('--keep-sudo-alive', self.command())
        self.assertEqual(self.run_pipeline('--keep-sudo-alive'), 0)
        launcher.subprocess.run.assert_called_once_with(['sudo', '-v'])
        self.assertIn('--keep-sudo-alive', self.command())

    def test_sudo_failure_stops_before_the_backend(self):
        launcher.subprocess.run.return_value.returncode = 1
        self.assertEqual(self.run_pipeline(), 1)
        launcher.cli.main.assert_not_called()
        self.assertIn('Sudo authentication failed', self.stderr.getvalue())

    def test_partial_run_keeps_backend_status_and_prints_quoted_pipeline_review_command(self):
        self.output = self.root / 'output with spaces'
        def partial_run(command):
            run = Path(command[command.index('--run-dir') + 1])
            run.mkdir(parents=True)
            (run / 'suite.json').write_text('{}')
            return 7
        launcher.cli.main.side_effect = partial_run
        self.assertEqual(self.run_pipeline('--keep-open-on-failure'), 7)
        review = shlex.split(self.stdout.getvalue().split('Review pipeline images:\n')[1].strip())
        self.assertEqual(review[review.index('--run-dir') + 1], str(self.run_directory()))
        self.assertEqual(review[review.index('--repo-root') + 1], str(self.root))
        self.assertEqual(review[-2:], ['--port', '0'])


class PipelineDefinitionTests(unittest.TestCase):
    def test_each_release_pipeline_includes_its_groups_in_inventory_order(self):
        root = Path(__file__).resolve().parents[3]
        releases = root / 'tools/sunstone-screenshots/groups'
        for version in ('7.4.2', '7.6.0'):
            with self.subTest(version=version):
                base = releases / version
                groups = workflow.load_suite(base / 'pipeline.json', root)
                with (base / 'inventory.csv').open() as stream:
                    expected = list(dict.fromkeys(row['group'] for row in csv.DictReader(stream) if row['group']))
                self.assertEqual(groups, [(base / path).resolve() for path in expected])
                self.assertEqual(set(groups), {path.resolve() for path in base.glob('*/group.json')})
                self.assertEqual(len(groups), 10)
                for path in base.rglob('*.json'):
                    schema = json.loads(path.read_text()).get('$schema')
                    if schema:
                        self.assertTrue((path.parent / schema).is_file(), path)

    def test_real_pipeline_check_is_offline_and_creates_no_run_directory(self):
        root = Path(__file__).resolve().parents[3]
        base = root / 'tools/sunstone-screenshots/groups/7.6.0'
        with TemporaryDirectory() as folder:
            output = Path(folder) / 'pipeline-output'
            with patch.object(launcher.lab, 'provision') as provision, \
                    patch.object(launcher.lab, 'configuration') as configuration, \
                    patch.object(launcher, 'load_env') as env, \
                    patch.object(launcher.subprocess, 'run') as command, redirect_stdout(StringIO()):
                result = launcher.pipeline_main(['--check'], repo_root=root, output_root=output,
                                                pipeline_path=base / 'pipeline.json')
            self.assertEqual(result, 0)
            self.assertFalse(output.exists())
            provision.assert_not_called()
            configuration.assert_not_called()
            env.assert_not_called()
            command.assert_not_called()


if __name__ == '__main__':
    unittest.main()
