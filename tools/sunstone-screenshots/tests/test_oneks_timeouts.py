from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch


BASE = Path(__file__).resolve().parents[1]
GROUP = BASE / 'groups/7.6.0/oneks-quickstart'
CONFIG = '''name: General Purpose
supported_k8s_versions: [v1.34.2]
dependencies:
  - object: seed_vm
    options:
      creation_timeout: 2000
      appliance_id: cached-appliance
      appliance_ds: 1
  - object: cluster_router
    options:
      creation_timeout: 500
      destroy_on_running: false
'''


@unittest.skipUnless(shutil.which('ruby'), 'Guest YAML transformations require Ruby')
class OneKSDependencyTimeoutTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        root = Path(self.temp.name)
        source = (GROUP / 'scripts/prepare-oneks.sh').read_text().split("<<'PY'\n", 1)[1].split('\nPY\n', 1)[0]
        self.ns = {'__name__': 'oneks_timeout_fixture'}
        exec(compile(source, 'oneks-workflow.py', 'exec'), self.ns)
        self.path = root / 'controlplane.conf'
        self.path.write_text(CONFIG)
        self.path.chmod(0o640)
        self.ns['CONTROLPLANE_CONFIG'] = self.path
        self.ns['MARKER'] = root / 'workflow.json'
        self.restart = self.ns['restart_oneks_for_config'] = Mock()
        self.state = dict(version=1, workflow_id='current')
        self.ns['save'](self.state)
        for item in (patch.dict(self.ns['os'].environ, SUNSTONE_WORKFLOW_ID='current'), redirect_stdout(StringIO())):
            item.__enter__()
            self.addCleanup(item.__exit__, None, None, None)

    def test_native_yaml_transform_preserves_appliance_and_larger_timeouts(self):
        result = self.ns['dependency_configuration'](CONFIG)
        self.assertEqual(result['timeouts'], dict(seed_vm=2000, cluster_router=2000))
        self.assertTrue(result['changed'])
        self.assertIn('appliance_id: cached-appliance', result['text'])
        self.assertIn('destroy_on_running: false', result['text'])
        self.assertIn('v1.34.2', result['text'])
        larger = CONFIG.replace('creation_timeout: 2000', 'creation_timeout: 3000').replace(
            'creation_timeout: 500', 'creation_timeout: 4000')
        result = self.ns['dependency_configuration'](larger)
        self.assertEqual(result['timeouts'], dict(seed_vm=3000, cluster_router=4000))
        self.assertFalse(result['changed'])

    def test_backup_is_saved_and_config_updated_before_service_restart(self):
        def verify():
            saved = json.loads(self.ns['MARKER'].read_text())
            self.assertIn('dependency_config', saved)
            self.assertIn('creation_timeout: 2000', self.path.read_text())
            self.assertNotIn('creation_timeout: 500', self.path.read_text())
        self.restart.side_effect = verify
        self.ns['configure_dependency_timeouts'](self.state)
        self.restart.assert_called_once()
        self.assertEqual(self.path.stat().st_mode & 0o777, 0o640)
        self.assertEqual(self.ns['MARKER'].stat().st_mode & 0o777, 0o600)

    def test_existing_larger_limits_are_left_intact_without_restart(self):
        original = CONFIG.replace('creation_timeout: 500', 'creation_timeout: 3000')
        self.path.write_text(original)
        self.ns['configure_dependency_timeouts'](self.state)
        self.assertEqual(self.path.read_text(), original)
        self.assertNotIn('dependency_config', self.state)
        self.restart.assert_not_called()

    def test_cleanup_restores_exact_original_and_owner_before_reloading(self):
        self.ns['configure_dependency_timeouts'](self.state)
        backup = self.state['dependency_config']
        self.restart.reset_mock()
        self.restart.side_effect = lambda: self.assertEqual(self.path.read_text(), CONFIG)
        with patch.object(self.ns['os'], 'chown') as chown:
            self.ns['restore_dependency_timeouts'](self.state)
        chown.assert_called_once_with(self.path, backup['uid'], backup['gid'])
        self.assertEqual(self.path.stat().st_mode & 0o777, 0o640)
        self.restart.assert_called_once()
        self.assertNotIn('dependency_config', json.loads(self.ns['MARKER'].read_text()))

    def test_foreign_config_change_blocks_cleanup_before_any_resource_deletion(self):
        self.ns['configure_dependency_timeouts'](self.state)
        self.path.write_text(self.path.read_text() + '# manual change\n')
        one = self.ns['one'] = Mock()
        with self.assertRaisesRegex(SystemExit, 'changed outside this workflow'):
            self.ns['cleanup']()
        one.assert_not_called()
        self.assertTrue(self.ns['MARKER'].exists())

    def test_restart_failure_keeps_original_available_for_recovery(self):
        self.restart.side_effect = RuntimeError('restart failed')
        with self.assertRaisesRegex(RuntimeError, 'restart failed'):
            self.ns['configure_dependency_timeouts'](self.state)
        saved = json.loads(self.ns['MARKER'].read_text())
        self.assertEqual(self.ns['original_dependency_configuration'](saved).decode(), CONFIG)
        self.restart.side_effect = None
        with patch.object(self.ns['os'], 'chown'):
            self.ns['restore_dependency_timeouts'](saved)
        self.assertEqual(self.path.read_text(), CONFIG)

    def test_missing_or_invalid_dependency_options_are_rejected_before_writing(self):
        for config in (CONFIG.replace('cluster_router', 'different_dependency'),
                       CONFIG.replace('creation_timeout: 500', 'creation_timeout: -1')):
            with self.subTest(config=config):
                self.path.write_text(config)
                with self.assertRaisesRegex(SystemExit, 'Could not read OneKS dependency configuration'):
                    self.ns['configure_dependency_timeouts'](self.state)
                self.assertEqual(self.path.read_text(), config)
                self.assertNotIn('dependency_config', self.state)
                self.restart.assert_not_called()

    def test_recipe_wait_outlasts_native_dependencies(self):
        recipe = json.loads((GROUP / 'recipes/oneks-quickstart.json').read_text())
        logs = next(entry for entry in recipe['captures'] if entry['id'] == 'cluster-logs')
        wait = next(step for step in logs['steps'] if step.get('selector') == "[data-cy='state']:has-text('RUNNING')")
        self.assertEqual(wait['timeout'], self.ns['CLUSTER_READY_TIMEOUT'] * 1000)
        self.assertGreater(self.ns['CLUSTER_READY_TIMEOUT'], self.ns['DEPENDENCY_TIMEOUT'])


if __name__ == '__main__':
    unittest.main()
