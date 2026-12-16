import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from sunstone_screenshots import cli, provision as lab


GUEST = Path(lab.__file__).parent / 'guest/prepare-preinstalled.py'
spec = importlib.util.spec_from_file_location('prepare_preinstalled_guest', GUEST)
guest = importlib.util.module_from_spec(spec)
spec.loader.exec_module(guest)
BASE = Path(__file__).resolve().parents[1]
BACKUP = BASE / 'backups/provisioning-20261125-153822'


class PreinstalledProvisionTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        for name in ('auth', 'key'):
            (self.root / name).write_text('fixture')
        self.config = self.root / 'provision.json'
        self.settings = {'endpoint': 'http://localhost:2633/RPC2', 'auth_file': 'auth',
                         'ssh_key': 'key', 'ssh_user': 'root', 'template_id': 175,
                         'provision_mode': 'preinstalled', 'opennebula_version': '7.4.2',
                         'minione_token_env': 'MISSING_PREINSTALLED_TOKEN',
                         'vm_resources': {'cpu': 6, 'vcpu': 6, 'memory_mb': 16384}}
        self.config.write_text(json.dumps(self.settings))
        self.run = self.root / 'run'

    def test_preinstalled_configuration_needs_no_installer_or_enterprise_token(self):
        with patch.dict(os.environ), patch.object(lab, 'urlopen') as download:
            os.environ.pop('MISSING_PREINSTALLED_TOKEN', None)
            cfg = lab.configuration(self.config)
        self.assertEqual(cfg['template_id'], 175)
        self.assertNotIn('installer_sha256', cfg)
        download.assert_not_called()

    def test_bad_mode_is_rejected_before_infrastructure_access(self):
        for mode in ('installed', '', None, True, 175, {}):
            with self.subTest(mode=mode), patch.object(lab, 'connect') as connect:
                self.config.write_text(json.dumps(dict(self.settings, provision_mode=mode)))
                with self.assertRaisesRegex(lab.ProvisionError, 'provision_mode'):
                    lab.provision(self.config, self.run)
                connect.assert_not_called()
                self.assertFalse(self.run.exists())

    def test_bad_expected_version_is_rejected_before_creating_a_vm(self):
        self.settings['opennebula_version'] = '7.4.2; false'
        self.config.write_text(json.dumps(self.settings))
        with patch.object(lab, 'connect') as connect:
            with self.assertRaisesRegex(lab.ProvisionError, 'opennebula_version'):
                lab.provision(self.config, self.run)
        connect.assert_not_called()
        self.assertFalse(self.run.exists())

    def test_preinstalled_lifecycle_skips_installation_and_refreshes_the_clone(self):
        one = Mock()
        one.template.instantiate.return_value = 17
        with patch.object(lab, 'connect', return_value=one), \
             patch.object(lab, 'running_address', return_value='192.0.2.9'), \
             patch.object(lab, 'guest_ready', return_value=True), \
             patch.object(lab, 'services_ready', return_value=True), \
             patch.object(lab, 'http_ready', return_value=True), \
             patch.object(lab, 'ssh', return_value=SimpleNamespace(returncode=0)) as ssh, \
             patch.object(lab, 'install') as install, \
             patch.object(lab, 'prepare_installer') as download:
            lab.provision(self.config, self.run)
        state = lab.load(self.run / 'state.json')
        self.assertEqual(state['phase'], 'ready')
        self.assertEqual(state['sunstone_url'], 'http://192.0.2.9:80')
        self.assertEqual(one.template.instantiate.call_args.args[:3], (175, state['vm_name'], False))
        self.assertEqual(ssh.call_count, 2)
        script = ssh.call_args_list[0].args[2]
        self.assertIn("python3 - 192.0.2.9 7.4.2 80 <<'SUNSTONE_PREINSTALLED'", script)
        self.assertIn('test -c /dev/kvm', script)
        self.assertIn('cloud-init status --wait', script)
        self.assertNotIn('bash /root/screenshot-lab/minione', script)
        self.assertIn('onehost sync -f', ssh.call_args_list[1].args[2])
        self.assertEqual((self.run / 'prepare.log').stat().st_mode & 0o777, 0o600)
        self.assertFalse((self.run / 'install.log').exists())
        self.assertFalse((self.run / 'minione').exists())
        install.assert_not_called()
        download.assert_not_called()
        one.template.update.assert_not_called()

    def test_failed_preparation_retains_vm_without_falling_back_to_installation(self):
        one = Mock()
        one.template.instantiate.return_value = 17
        with patch.object(lab, 'connect', return_value=one), \
             patch.object(lab, 'running_address', return_value='192.0.2.9'), \
             patch.object(lab, 'guest_ready', return_value=True), \
             patch.object(lab, 'ssh', return_value=SimpleNamespace(returncode=1)), \
             patch.object(lab, 'install') as install:
            with self.assertRaisesRegex(lab.ProvisionError, 'Preinstalled lab preparation failed'):
                lab.provision(self.config, self.run)
        state = lab.load(self.run / 'state.json')
        self.assertEqual(state['vm_id'], 17)
        self.assertEqual(state['phase'], 'failed')
        self.assertEqual(state['failed_phase'], 'preparing-preinstalled')
        install.assert_not_called()
        one.vm.action.assert_not_called()

    def test_host_sync_failure_does_not_mark_clone_ready(self):
        self.run.mkdir()
        state = {'config': lab.configuration(self.config), 'address': '192.0.2.9'}
        with patch.object(lab, 'services_ready', return_value=True), \
             patch.object(lab, 'ssh', return_value=SimpleNamespace(returncode=1)), \
             patch.object(lab, 'http_ready') as http:
            with self.assertRaisesRegex(lab.ProvisionError, 'synchronize'):
                lab.check_services(state, self.run)
        self.assertEqual(lab.load(self.run / 'state.json')['phase'], 'checking-services')
        http.assert_not_called()

    def test_preinstalled_group_can_be_reused_without_a_minione_script(self):
        self.run.mkdir()
        lab.save(self.run / 'state.json', {'phase': 'ready', 'config': lab.configuration(self.config)})
        args = argparse.Namespace(group='group.json', run_dir=str(self.run), check=False, reuse=True)
        with patch.object(cli.workflow, 'load_group', return_value=(self.config, [], False)), \
             patch.object(lab, 'provision') as provision:
            self.assertEqual(cli._run_group(args, self.root), 0)
        provision.assert_not_called()

    def test_backups_are_unchanged_and_active_configs_only_change_template_and_mode(self):
        manifest = json.loads((BACKUP / 'SHA256.json').read_text())
        self.assertEqual(len(manifest), 4)
        for name, digest in manifest.items():
            with self.subTest(config=name):
                saved = BACKUP / name
                self.assertEqual(hashlib.sha256(saved.read_bytes()).hexdigest(), digest)
                old = json.loads(saved.read_text())
                active_path = BASE / name
                if name.startswith('groups/'):
                    active_path = BASE / 'groups/7.6.0' / name.removeprefix('groups/')
                active = json.loads(active_path.read_text())
                self.assertEqual(old['template_id'], 80)
                self.assertEqual(lab.provision_mode(old), 'minione')
                self.assertEqual(active, dict(old, template_id=176, provision_mode='preinstalled'))


class PreinstalledGuestTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.network = self.root / 'var/lib/one/remotes/etc/vnm/OpenNebulaNetwork.conf'
        self.hosts = self.root / 'etc/hosts'
        self.fireedge = self.root / 'etc/one/fireedge-server.conf'
        contents = {
            self.network: ':tproxy:\n  - :remote_addr: 172.16.100.1\n    :remote_port: 5030\n'
                          '    :service_port: 5030\n  - :remote_addr: 192.0.2.4\n    :remote_port: 2633\n'
                          '    :service_port: 2633\n  - :remote_addr: 192.0.2.4\n    :remote_port: 10780\n'
                          '    :service_port: 10780\n',
            self.hosts: '127.0.0.1 localhost\n::1 localhost ip6-localhost\n'
                        '192.0.2.4 new-lab.example new-lab unrelated # existing names\n',
            self.fireedge: '# FireEdge\nport: 80\nhost: 0.0.0.0\n',
        }
        for path, text in contents.items():
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text)
        self.original = {path: path.read_text() for path in contents}

    def prepare(self):
        with patch.object(guest.shutil, 'which', return_value='/usr/bin/dpkg-query'), \
             patch.object(guest.subprocess, 'check_output', return_value='1:7.4.2-1'), \
             patch.object(guest.socket, 'gethostname', return_value='new-lab.example'):
            guest.prepare('192.0.2.9', '7.4.2', '8080', root=self.root)

    def test_refreshes_management_ip_and_port_preserving_inner_gateway_and_other_hosts(self):
        self.prepare()
        self.assertEqual(self.network.read_text().count(':remote_addr: 192.0.2.9'), 2)
        self.assertIn(':remote_addr: 172.16.100.1', self.network.read_text())
        self.assertIn('127.0.0.1 localhost', self.hosts.read_text())
        self.assertIn('::1 localhost ip6-localhost', self.hosts.read_text())
        self.assertIn('192.0.2.4\tunrelated # existing names', self.hosts.read_text())
        self.assertIn('192.0.2.9\tnew-lab new-lab.example', self.hosts.read_text())
        self.assertIn('port: 8080', self.fireedge.read_text())
        first = {path: path.read_text() for path in self.original}
        self.prepare()
        self.assertEqual(first, {path: path.read_text() for path in first})

    def test_dirty_baseline_is_rejected_without_changing_configuration(self):
        marker = self.root / 'root/screenshot-lab/theme-workflow.json'
        marker.parent.mkdir(parents=True)
        marker.write_text('{}')
        with self.assertRaisesRegex(ValueError, 'workflow markers'):
            self.prepare()
        self.assertEqual(self.original, {path: path.read_text() for path in self.original})

    def test_incomplete_proxy_configuration_is_rejected_before_writing_files(self):
        self.network.write_text(':tproxy: []\n')
        before = {path: path.read_text() for path in self.original}
        with self.assertRaisesRegex(ValueError, 'TPROXY'):
            self.prepare()
        self.assertEqual(before, {path: path.read_text() for path in before})

    def test_version_matching_accepts_epoch_and_patch_releases_without_matching_other_versions(self):
        for expected, actual, valid in [('7.4.2', '1:7.4.2-1', True), ('7.4', '7.4.2-1', True),
                                        ('7.4.2', '7.4.20-1', False), ('7.4.2', '7.2.0-1', False)]:
            with self.subTest(expected=expected, actual=actual), \
                 patch.object(guest.shutil, 'which', return_value='/usr/bin/dpkg-query'), \
                 patch.object(guest.subprocess, 'check_output', return_value=actual):
                if valid:
                    guest.verify_version(expected)
                else:
                    with self.assertRaisesRegex(ValueError, 'Expected OpenNebula'):
                        guest.verify_version(expected)


if __name__ == '__main__':
    unittest.main()
