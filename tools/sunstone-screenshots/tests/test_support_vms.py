import ast
import contextlib
import io
import json
import os
from pathlib import Path
import subprocess
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from sunstone_screenshots import provision as lab, support_vms


class SupportVmTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.run = Path(self.temp.name)
        self.targets = [dict(role=role, template_id=80, vm_resources=dict(vcpu=2, memory_mb=4096))
                        for role in ('nfs-host', 'ssh-host')]
        self.state = dict(version=1, phase='ready', vm_id=10, vm_name='frontend', address='192.0.2.1',
                          config=dict(support_vms=self.targets, boot_timeout=30, oneform_token_env='TEST_ONEFORM_TOKEN'))

    def test_package_cache_refresh_stops_preparation_when_apt_fails(self):
        arguments = self.run / 'apt-arguments'
        binary = self.run / 'apt-get'
        binary.write_text('#!/bin/sh\nprintf "%s\\n" "$@" > "$LAB_APT_ARGUMENTS"\nexit "$LAB_APT_EXIT"\n')
        binary.chmod(0o700)
        for code in (0, 42):
            with self.subTest(exit_code=code):
                result = subprocess.run(['/bin/sh', '-eu'], input=support_vms.package_cache_setup() +
                    '\necho complete\n', text=True, capture_output=True,
                    env=dict(os.environ, PATH=str(self.run), LAB_APT_ARGUMENTS=str(arguments), LAB_APT_EXIT=str(code)))
                self.assertEqual(result.returncode, code)
                self.assertEqual('complete' in result.stdout, code == 0)
                self.assertIn('APT::Update::Error-Mode=any', arguments.read_text())

    def test_invalid_support_configuration_is_rejected(self):
        for targets in (None, {}, [dict(role='bad/name', template_id=80)],
                        [dict(role='node', template_id=-1)], [self.targets[0], self.targets[0]],
                        [dict(role='node', template_id=True)], [dict(role='node', template_id=80, password='secret')]):
            with self.subTest(targets=targets), self.assertRaises(lab.ProvisionError):
                support_vms.validate(dict(support_vms=targets))
        for value in ('/etc/shadow', '/root/screenshot-lab/../shadow'):
            with self.subTest(path=value), self.assertRaises(lab.ProvisionError):
                support_vms.validate(dict(capture_env_file=value))

    def test_allocation_failure_records_the_first_target_and_retains_the_lab(self):
        one = Mock()
        one.template.instantiate.side_effect = [20, RuntimeError('No capacity')]
        with contextlib.redirect_stdout(io.StringIO()):
            with self.assertRaisesRegex(RuntimeError, 'No capacity'):
                support_vms.provision(one, self.state, self.run)
        saved = lab.load(self.run / 'state.json')
        self.assertEqual([target['vm_id'] for target in saved['support_vms']], [20])
        self.assertEqual(saved['phase'], 'preparing-support-vms')
        one.vm.action.assert_not_called()

    def test_direct_provision_requires_oneform_token_before_cloud_access(self):
        for name in ('auth', 'key'):
            (self.run / name).write_text('fixture')
        config = self.run / 'provision.json'
        config.write_text(json.dumps(dict(self.state['config'], endpoint='http://localhost:2633/RPC2',
            auth_file='auth', ssh_key='key', ssh_user='root', provision_mode='preinstalled',
            opennebula_version='7.4.2', template_id=175)))
        with patch.dict('os.environ'), patch.object(lab, 'connect') as connect:
            import os
            os.environ.pop('TEST_ONEFORM_TOKEN', None)
            with self.assertRaisesRegex(lab.ProvisionError, 'TEST_ONEFORM_TOKEN'):
                lab.provision(config, self.run / 'new-lab')
        connect.assert_not_called()
        self.assertFalse((self.run / 'new-lab').exists())

    def test_preparation_copies_public_metadata_and_keeps_token_out_of_saved_state(self):
        one = Mock()
        one.template.instantiate.side_effect = [20, 21]
        scripts = []
        def ssh(state, run_dir, script, **kwargs):
            scripts.append(script)
            if script.startswith('cat /var/lib/one/.ssh/id_rsa.pub'):
                return SimpleNamespace(returncode=0, stdout='ssh-ed25519 public-fixture-key\n')
            if script.startswith('ip -j route'):
                return SimpleNamespace(returncode=0, stdout='[{"dev":"ens3"}]')
            return SimpleNamespace(returncode=0, stdout='')
        with (patch.dict('os.environ', TEST_ONEFORM_TOKEN='private-test-token'),
              patch.object(lab, 'ssh', side_effect=ssh), patch.object(lab, 'guest_ready', return_value=True),
              patch.object(lab, 'guest_setup', return_value=''),
              patch.object(lab, 'running_address', side_effect=lambda o, s: '192.0.2.' + str(s['vm_id'])),
              contextlib.redirect_stdout(io.StringIO())):
            support_vms.provision(one, self.state, self.run)
        saved = lab.load(self.run / 'state.json')
        self.assertEqual(saved['phase'], 'ready')
        self.assertEqual([node['interface'] for node in saved['support_vms']], ['ens3', 'ens3'])
        self.assertNotIn('private-test-token', (self.run / 'state.json').read_text())
        self.assertEqual(support_vms.capture_variables(saved)['LAB_NFS_HOST'], '192.0.2.20')
        target_scripts = [script for script in scripts if "<<'TARGET_HOST'" in script]
        self.assertEqual(len(target_scripts), 2)
        for script in target_scripts:
            source = script.split("<<'TARGET_HOST'\n", 1)[1].split('\nTARGET_HOST', 1)[0]
            ast.parse(source)
            self.assertIn('public-fixture-key', source)
            self.assertNotIn('private-test-token', source)
        metadata_script = scripts[-1]
        metadata = metadata_script.split("<<'TARGET_METADATA'\n", 1)[1].split('\nTARGET_METADATA', 1)[0]
        self.assertNotIn('private-test-token', metadata)
        self.assertNotIn('config', json.loads(metadata))
        auth_source = metadata_script.split("<<'ONEFORM_AUTH'\n", 1)[1].split('\nONEFORM_AUTH', 1)[0]
        ast.parse(auth_source)
        self.assertIn('private-test-token', auth_source)
        # A packaged root:root 0644 file must become root:oneadmin 0640
        # before the token is written, so the daemon retains access and other
        # users never receive access to the credential.
        config = self.run / 'oneform-server.conf'
        config.write_text(':host: 127.0.0.1\n#:ee_token:\n')
        config.chmod(0o644)
        original_write = type(config).write_text
        def write(path, text):
            chown.assert_called_once_with(config, user='root', group='oneadmin')
            self.assertEqual(config.stat().st_mode & 0o777, 0o640)
            return original_write(path, text)
        with (patch('pathlib.Path', return_value=config), patch('shutil.chown') as chown,
              patch.object(type(config), 'write_text', autospec=True, side_effect=write)):
            exec(compile(auth_source, 'configure-oneform.py', 'exec'), {})
        self.assertIn(':ee_token: "private-test-token"', config.read_text())
        self.assertIn(':host: 127.0.0.1', config.read_text())

    def test_changed_support_identity_blocks_cleanup_before_any_vm_is_terminated(self):
        self.state['support_vms'] = [dict(role='nfs-host', vm_id=20, vm_name='owned-node')]
        lab.save(self.run / 'state.json', self.state)
        one = Mock()
        one.vm.info.side_effect = lambda identity: SimpleNamespace(
            NAME='frontend' if identity == 10 else 'someone-elses-vm', STATE=3)
        with patch.object(lab, 'connect', return_value=one):
            with self.assertRaisesRegex(lab.ProvisionError, 'name no longer matches'):
                lab.destroy(self.run)
        one.vm.action.assert_not_called()

    def test_destroy_terminates_only_recorded_support_vms_and_frontend(self):
        self.state['support_vms'] = [dict(role='nfs-host', vm_id=20, vm_name='owned-node')]
        lab.save(self.run / 'state.json', self.state)
        records = {10: SimpleNamespace(NAME='frontend', STATE=3),
                   20: SimpleNamespace(NAME='owned-node', STATE=3),
                   99: SimpleNamespace(NAME='unrelated', STATE=3)}
        one = Mock()
        one.vm.info.side_effect = lambda identity: records[identity]
        one.vm.action.side_effect = lambda action, identity: setattr(records[identity], 'STATE', 6)
        with patch.object(lab, 'connect', return_value=one), contextlib.redirect_stdout(io.StringIO()):
            lab.destroy(self.run)
        self.assertEqual([call.args[1] for call in one.vm.action.call_args_list], [20, 10])
        self.assertEqual(records[99].STATE, 3)
        self.assertEqual(lab.load(self.run / 'state.json')['phase'], 'destroyed')

    def test_guest_variables_cannot_replace_sunstone_credentials(self):
        self.state['config']['capture_env_file'] = '/root/screenshot-lab/variables.json'
        for values in ({'SUNSTONE_PASSWORD': 'replacement'}, {'LAB_ID': 12}, {'LAB_ID': 'bad\x00value'}):
            with self.subTest(values=values), patch.object(lab, 'ssh', return_value=SimpleNamespace(
                    returncode=0, stdout=json.dumps(values))):
                with self.assertRaisesRegex(lab.ProvisionError, 'LAB_'):
                    support_vms.runtime_variables(self.state, self.run)
