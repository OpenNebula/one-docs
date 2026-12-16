import contextlib
import csv
import hashlib
import io
import json
import os
from pathlib import Path
import tempfile
import types
import unittest
from unittest.mock import patch
import xml.etree.ElementTree as ET

from sunstone_screenshots import cli, workflow
from sunstone_screenshots.catalogue import build_catalogue
from sunstone_screenshots.docs_scan import scan_document
from sunstone_screenshots.manifest import screenshot_variants

ROOT = Path(__file__).resolve().parents[3]
BASE = ROOT / 'tools/sunstone-screenshots'
GROUP = BASE / 'groups/7.6.0/vm-network-and-backups'
DOCS = ['virtual_machines/vm_templates.md', 'virtual_machines/vm_instances.md', 'virtual_machines/images.md',
        'virtual_machines_networking/vn_templates.md', 'virtual_machines_networking/security_groups.md',
        'virtual_machines_networking/vrouter.md', 'virtual_machine_backups/operations.md']


class VMNetworkBackupMappingTests(unittest.TestCase):
    def test_group_accounts_for_all_page_images_and_requested_deferrals(self):
        config, paths, destroy = workflow.load_group(GROUP / 'group.json', ROOT)
        self.assertTrue(destroy)
        self.assertEqual(len(paths), 7)
        counts = []
        all_deferred = []
        for path, doc in zip(paths, DOCS):
            manifest = json.loads(path.read_text())
            references = scan_document(ROOT, Path('content/product/virtual_machines_operation') / doc)
            expected = [v.asset_path for reference in references for v in reference.variants]
            outputs = [image for shot in manifest['screenshots'] for _, image in screenshot_variants(shot)]
            deferred = [entry['image'] for entry in manifest.get('deferredScreenshots', [])]
            self.assertEqual(outputs, [image for image in expected if image not in deferred])
            self.assertEqual(set(expected), set(outputs + deferred))
            self.assertEqual(manifest['defaults']['viewport'], dict(width=1600, height=900))
            all_deferred.extend(deferred)
            counts.append(len(outputs))
        self.assertEqual(counts, [18, 13, 4, 4, 4, 4, 10])
        self.assertEqual(len(all_deferred), 6)
        self.assertEqual(sum(image.endswith('.svg') for image in all_deferred), 1)
        self.assertTrue(all('rdp' in image.lower() for image in all_deferred if image.endswith('.png')))
        settings = json.loads(config.read_text())
        self.assertEqual(settings['template_id'], 176)
        self.assertEqual(settings['provision_mode'], 'preinstalled')
        self.assertNotIn('support_vms', settings)
        self.assertNotIn('oneform_token_env', settings)

    def test_inventory_connects_all_seven_pages_to_a_valid_group(self):
        with (BASE / 'groups/7.6.0/inventory.csv').open() as stream:
            reader = csv.DictReader(stream)
            fields = reader.fieldnames
            rows = [row for row in reader if row['group'] == 'vm-network-and-backups/group.json']
        self.assertEqual(len(rows), 7)
        self.assertEqual({row['section'] for row in rows}, {'Virtual Machines', 'Virtual Networks', 'Backups'})
        with tempfile.TemporaryDirectory(prefix='.vm-network-catalogue-', dir=ROOT) as folder:
            inventory = Path(folder) / 'inventory.csv'
            for row in rows:
                for key in ('group', 'manifest'):
                    row[key] = os.path.relpath(BASE / 'groups/7.6.0' / row[key], inventory.parent)
            with inventory.open('w', newline='') as stream:
                writer = csv.DictWriter(stream, fieldnames=fields)
                writer.writeheader()
                writer.writerows(rows)
            catalogue = build_catalogue(inventory, ROOT)
        self.assertTrue(catalogue['valid'], catalogue['diagnostics'])

    def test_group_check_does_not_contact_infrastructure(self):
        with patch.object(cli.lab, 'provision') as provision, contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(cli.main(['run-group', str(GROUP / 'group.json'), '--run-dir',
                                       '/tmp/vm-network-backups-check', '--check']), 0)
        provision.assert_not_called()


class VMNetworkBackupFixtureTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.folder = Path(self.temp.name)
        self.hooks = types.ModuleType('vm_operations_hooks')
        source = (GROUP / 'scripts/prepare-vm-operations.sh').read_text().split("<<'PY'\n", 1)[1].split('\nPY\n', 1)[0]
        exec(compile(source, 'vm-operations.py', 'exec'), self.hooks.__dict__)
        self.hooks.MARKER = self.folder / 'state.json'
        self.hooks.VARIABLES = self.folder / 'variables.json'
        self.state = dict(lab_id='lab-1', resources={})
        patches = [patch.object(self.hooks.socket, 'gethostname', return_value='lab-1'),
                   contextlib.redirect_stdout(io.StringIO())]
        for item in patches:
            item.__enter__()
            self.addCleanup(item.__exit__, None, None, None)

    def resource(self, tag, identity, name, uid='0'):
        node = ET.fromstring(f'<{tag}><ID>{identity}</ID><UID>{uid}</UID><NAME/></{tag}>')
        node.find('NAME').text = name
        return node

    def record(self, key, kind, identity, name=None):
        self.state['resources'][key] = dict(kind=kind, id=identity, name=name or self.hooks.NAMES.get(key, key))
        self.hooks.save(self.state)

    def test_each_allocation_is_saved_before_another_action_can_fail(self):
        with patch.object(self.hooks, 'pool', return_value=[]), patch.object(self.hooks, 'one', return_value='VM ID: 12\n'):
            self.hooks.ensure(self.state, 'vm', 'vms', 'onetemplate', 'instantiate', '8', '--name', 'application-server')
        self.assertEqual(json.loads(self.hooks.MARKER.read_text())['resources']['vm'],
                         dict(kind='vms', id='12', name='application-server'))

    def test_file_input_is_private_readable_by_oneadmin_and_removed_after_execution(self):
        for fail in (False, True):
            with self.subTest(fail=fail):
                paths = []
                account = types.SimpleNamespace(pw_uid=9869, pw_gid=9869)
                def execute(*args, **kwargs):
                    path = Path(args[-1])
                    paths.append(path)
                    self.assertEqual(args[:2], ('onesecgroup', 'create'))
                    self.assertEqual(path.read_text(), 'NAME="web-access"\n')
                    self.assertEqual(path.stat().st_mode & 0o777, 0o600)
                    self.assertEqual(kwargs, dict(timeout=300))
                    if fail:
                        raise RuntimeError('allocation failed')
                    return 'ID: 20\n'
                with patch.object(self.hooks.pwd, 'getpwnam', return_value=account), \
                     patch.object(self.hooks.os, 'fchown') as chown, patch.object(self.hooks, 'one', side_effect=execute):
                    if fail:
                        with self.assertRaisesRegex(RuntimeError, 'allocation failed'):
                            self.hooks.one_file('onesecgroup', 'create', input='NAME="web-access"\n', timeout=300)
                    else:
                        self.assertEqual(self.hooks.one_file('onesecgroup', 'create',
                            input='NAME="web-access"\n', timeout=300), 'ID: 20\n')
                self.assertEqual(chown.call_args.args[1:], (9869, 9869))
                self.assertFalse(paths[0].exists())

    def test_prepare_passes_required_security_group_filename_to_the_cli(self):
        templates = [self.resource('VMTEMPLATE', '1', 'Alpine Linux 3.20')]
        network = self.resource('VNET', '0', 'vnet')
        ET.SubElement(ET.SubElement(network, 'TEMPLATE'), 'BRIDGE').text = 'minionebr'
        store = self.resource('DATASTORE', '1', 'default')
        ET.SubElement(store, 'TYPE').text = '0'
        rows = dict(templates=templates, networks=[network], datastores=[store], security_groups=[])
        calls = []
        def execute(*args, **kwargs):
            self.assertEqual(args[:2], ('onesecgroup', 'create'))
            self.assertEqual(len(args), 3, 'onesecgroup create requires one filename argument')
            content = Path(args[2]).read_text()
            calls.append(content)
            if len(calls) == 2:
                raise RuntimeError('stop after security group creation')
            self.assertIn('NAME="web-access"', content)
            return 'ID: 20\n'
        with patch.object(self.hooks, 'pool', side_effect=lambda kind: rows[kind]), \
             patch.object(self.hooks, 'configure_charters'), patch.object(self.hooks.os, 'fchown'), \
             patch.object(self.hooks.pwd, 'getpwnam', return_value=types.SimpleNamespace(pw_uid=9869, pw_gid=9869)), \
             patch.object(self.hooks, 'one', side_effect=execute):
            with self.assertRaisesRegex(RuntimeError, 'stop after security group creation'):
                self.hooks.prepare()
        state = json.loads(self.hooks.MARKER.read_text())
        self.assertEqual(state['resources']['security_group']['id'], '20')
        self.assertEqual(len(calls), 2)

    def test_reuse_uses_recorded_identity_and_does_not_adopt_name_matches(self):
        self.record('template', 'templates', '10')
        expected = self.resource('VMTEMPLATE', '10', 'Alpine server')
        unrelated = self.resource('VMTEMPLATE', '11', 'Alpine server')
        with patch.object(self.hooks, 'pool', return_value=[unrelated, expected]), patch.object(self.hooks, 'one') as one:
            self.assertEqual(self.hooks.ensure(self.state, 'template', 'templates', 'onetemplate', 'clone', '0', 'Alpine server'), '10')
            one.assert_not_called()

    def test_template_configuration_preserves_the_cached_disk_and_builds_real_context(self):
        self.record('template', 'templates', '10')
        self.record('security_group', 'security_groups', '20')
        self.state['source_network'] = '0'
        current = ET.fromstring('<VMTEMPLATE><TEMPLATE><DISK><IMAGE_ID>1</IMAGE_ID></DISK>'
            '<NIC><NETWORK_ID>99</NETWORK_ID></NIC><SCHED_ACTION><ACTION>terminate</ACTION></SCHED_ACTION>'
            '<CONTEXT><SSH_PUBLIC_KEY>old</SSH_PUBLIC_KEY></CONTEXT></TEMPLATE></VMTEMPLATE>')
        public = types.SimpleNamespace(read_text=lambda: 'ssh-rsa public-test-key')
        with patch.object(self.hooks, 'info', return_value=current), patch.object(self.hooks, 'Path', return_value=public), \
             patch.object(self.hooks, 'one') as one:
            self.hooks.configure_template(self.state, 'template', self.hooks.GROUPED_INPUTS, metadata=True)
        template = ET.fromstring(one.call_args.kwargs['input'])
        self.assertEqual(template.findtext('DISK/IMAGE_ID'), '1')
        self.assertEqual(template.findtext('NIC/NETWORK_ID'), '0')
        self.assertEqual(template.findtext('NIC/SECURITY_GROUPS'), '20')
        self.assertEqual(template.findtext('NIC/SSH'), 'YES')
        self.assertIsNone(template.find('CONTEXT/SSH_PUBLIC_KEY'))
        self.assertIsNone(template.find('SCHED_ACTION'))
        self.assertEqual(len(template.findall('USER_INPUTS_METADATA')), 4)
        self.assertEqual(template.findtext('USER_INPUTS/ONEAPP_MYSQL_ADDITIONAL_ENABLED'),
                         'O|boolean|Define additional parameters')

    def test_missing_preinstalled_alpine_stops_before_resource_creation(self):
        with patch.object(self.hooks, 'pool', return_value=[]), patch.object(self.hooks, 'one') as one:
            with self.assertRaisesRegex(RuntimeError, 'Missing preinstalled Alpine'):
                self.hooks.prepare()
        one.assert_not_called()

    def test_cleanup_preflights_every_record_before_any_mutation(self):
        self.record('vm', 'vms', '1')
        self.record('template', 'templates', '2')
        nodes = {'vms': [self.resource('VM', '1', 'application-server')],
                 'templates': [self.resource('VMTEMPLATE', '2', 'Alpine server', uid='9')]}
        with patch.object(self.hooks, 'pool', side_effect=lambda kind: nodes[kind]), patch.object(self.hooks, 'one') as one:
            with self.assertRaisesRegex(RuntimeError, 'identity changed'):
                self.hooks.cleanup()
        one.assert_not_called()
        self.assertTrue(self.hooks.MARKER.exists())

    def test_cleanup_terminates_vm_before_images_and_datastores_and_keeps_baseline(self):
        for key, kind, identity in [('vm', 'vms', '1'), ('template', 'templates', '2'),
                                    ('encrypted_image', 'images', '3'), ('backup_datastore', 'datastores', '4')]:
            self.record(key, kind, identity)
        nodes = {record['kind']: [self.resource(self.hooks.COMMANDS[record['kind']][1], record['id'], record['name'])]
                 for record in self.state['resources'].values()}
        nodes['images'].append(self.resource('IMAGE', '0', 'Alpine base'))
        calls = []
        def action(*args):
            calls.append(args)
            kind = next(kind for kind, (command, _) in self.hooks.COMMANDS.items() if command == args[0])
            nodes[kind] = [row for row in nodes[kind] if row.findtext('ID') != args[-1]]
            return ''
        with patch.object(self.hooks, 'pool', side_effect=lambda kind: nodes[kind]), \
             patch.object(self.hooks, 'one', side_effect=action), \
             patch.object(self.hooks, 'wait_for') as wait:
            self.hooks.cleanup()
        self.assertEqual(calls, [('onevm', 'terminate', '--hard', '1'), ('onetemplate', 'delete', '2'),
                                 ('oneimage', 'delete', '3'), ('onedatastore', 'delete', '4')])
        self.assertEqual(wait.call_count, 2)
        self.assertEqual([row.findtext('ID') for row in nodes['images']], ['0'])
        self.assertFalse(self.hooks.MARKER.exists())

    def test_cleanup_can_resume_after_partial_deletion(self):
        self.record('encrypted_image', 'images', '3')
        self.record('backup_datastore', 'datastores', '4')
        store = self.resource('DATASTORE', '4', 'local-backups')
        with patch.object(self.hooks, 'pool', side_effect=lambda kind: [store] if kind == 'datastores' else []), \
             patch.object(self.hooks, 'one') as one:
            self.hooks.cleanup()
        one.assert_called_once_with('onedatastore', 'delete', '4')

    def test_cleanup_waits_for_asynchronous_image_deletion_before_datastore(self):
        self.record('encrypted_image', 'images', '3')
        self.record('backup_datastore', 'datastores', '4')
        images = [self.resource('IMAGE', '3', 'encrypted-data')]
        store = self.resource('DATASTORE', '4', 'local-backups')
        events = []
        def execute(*args):
            if args[0] == 'oneimage':
                events.append('delete requested')
                return ''  # Broker still has to remove the image.
            self.assertEqual(args, ('onedatastore', 'delete', '4'))
            self.assertEqual(images, [], 'Datastore deletion must wait for the broker')
            events.append('datastore deleted')
            return ''
        def wait(description, predicate, **kwargs):
            self.assertFalse(predicate())
            images.clear()
            self.assertTrue(predicate())
            events.append('image removed')
        with patch.object(self.hooks, 'pool', side_effect=lambda kind: images if kind == 'images' else [store]), \
             patch.object(self.hooks, 'one', side_effect=execute), patch.object(self.hooks, 'wait_for', side_effect=wait):
            self.hooks.cleanup()
        self.assertEqual(events, ['delete requested', 'image removed', 'datastore deleted'])

    def test_libvirt_secret_list_accepts_the_supported_table_format(self):
        first = '6b3b0d38-7c57-49f6-b437-17b8ca6c3e80'
        second = 'ec0c1a47-5846-429a-9ff1-a8fc5e354bf2'
        output = f' UUID                                  Usage\n' + '-' * 70 + '\n' + \
                 f' {first}  volume /var/tmp/example.luks\n {second}  Unused\n\n'
        with patch.object(self.hooks, 'one', return_value=output) as one:
            self.assertEqual(self.hooks.libvirt_secret_ids(), {first, second})
        one.assert_called_once_with('virsh', '-c', 'qemu:///system', 'secret-list')

    def test_cleanup_removes_only_the_matching_recorded_libvirt_secret(self):
        identity = '6b3b0d38-7c57-49f6-b437-17b8ca6c3e80'
        other = 'ec0c1a47-5846-429a-9ff1-a8fc5e354bf2'
        filename = '/var/tmp/operations-encrypted-' + identity + '.luks'
        self.state.update(luks_uuid=identity, encrypted_source=filename)
        self.hooks.save(self.state)
        calls = []
        def execute(*args):
            calls.append(args)
            if args[3] == 'secret-list':
                self.assertEqual(len(args), 4, 'secret-list has no --uuid flag')
                return f' UUID Usage\n----\n {identity} volume {filename}\n {other} Unused\n'
            if args[3] == 'secret-dumpxml':
                return f'<secret><uuid>{identity}</uuid><usage type="volume"><volume>{filename}</volume></usage></secret>'
            self.assertEqual(args, ('virsh', '-c', 'qemu:///system', 'secret-undefine', identity))
            return ''
        with patch.object(self.hooks, 'one', side_effect=execute), patch.object(Path, 'unlink') as unlink:
            self.hooks.cleanup()
        self.assertIn(('virsh', '-c', 'qemu:///system', 'secret-undefine', identity), calls)
        self.assertNotIn(('virsh', '-c', 'qemu:///system', 'secret-undefine', other), calls)
        self.assertEqual(unlink.call_count, 3)  # source disk, workflow marker and variables

    def test_cleanup_handles_an_already_removed_libvirt_secret(self):
        self.state['luks_uuid'] = '6b3b0d38-7c57-49f6-b437-17b8ca6c3e80'
        self.hooks.save(self.state)
        with patch.object(self.hooks, 'one', return_value=' UUID Usage\n---\n\n') as one:
            self.hooks.cleanup()
        one.assert_called_once_with('virsh', '-c', 'qemu:///system', 'secret-list')

    def test_cleanup_preserves_vms_added_to_the_router_outside_this_workflow(self):
        self.record('router', 'routers', '2')
        router = self.resource('VROUTER', '2', 'application-router')
        ET.SubElement(ET.SubElement(router, 'VMS'), 'ID').text = '99'
        with patch.object(self.hooks, 'pool', return_value=[router]), patch.object(self.hooks, 'one') as one:
            with self.assertRaisesRegex(RuntimeError, 'router has appliance VMs attached'):
                self.hooks.cleanup()
        one.assert_not_called()

    def test_configuration_restore_preserves_contents_and_permissions(self):
        path = self.folder / 'sunstone-server.conf'
        original, applied = 'leases: original\n', 'leases: fixture\n'
        path.write_text(applied)
        self.state['config_files'] = {str(path): dict(content=original, uid=os.getuid(), gid=os.getgid(),
            mode=0o640, applied_sha256=hashlib.sha256(applied.encode()).hexdigest())}
        self.hooks.save(self.state)
        with patch.object(self.hooks.os, 'chown') as chown, patch.object(self.hooks.subprocess, 'run'):
            self.hooks.cleanup()
        self.assertEqual(path.read_text(), original)
        self.assertEqual(path.stat().st_mode & 0o777, 0o640)
        chown.assert_called_once_with(path, os.getuid(), os.getgid())

    def test_external_configuration_change_stops_before_resource_deletion(self):
        self.record('template', 'templates', '2')
        path = self.folder / 'server.conf'
        path.write_text('manually changed')
        self.state['config_files'] = {str(path): dict(content='original', applied_sha256='different')}
        self.hooks.save(self.state)
        with patch.object(self.hooks, 'pool', return_value=[self.resource('VMTEMPLATE', '2', 'Alpine server')]), \
             patch.object(self.hooks, 'one') as one:
            with self.assertRaisesRegex(RuntimeError, 'configuration changed'):
                self.hooks.cleanup()
        one.assert_not_called()

    def test_backup_records_only_the_vms_images_in_its_own_datastore(self):
        self.record('backup_datastore', 'datastores', '4')
        vm = ET.fromstring('<VM><BACKUPS><BACKUP_IDS><ID>8</ID><ID>9</ID></BACKUP_IDS></BACKUPS></VM>')
        nodes = {}
        for identity, store in [('8', '4'), ('9', '99')]:
            nodes[identity] = self.resource('IMAGE', identity, 'backup-' + identity)
            ET.SubElement(nodes[identity], 'DATASTORE_ID').text = store
        with patch.object(self.hooks, 'info', side_effect=lambda kind, identity: nodes[identity]):
            self.hooks.capture_backup_images(self.state, vm)
        self.assertIn('backup_image_8', self.state['resources'])
        self.assertNotIn('backup_image_9', self.state['resources'])

    def test_existing_backup_must_be_ready_before_reuse(self):
        self.record('vm', 'vms', '1')
        self.record('backup_datastore', 'datastores', '4')
        self.record('backup_image_8', 'images', '8', 'backup-8')
        vm = self.resource('VM', '1', 'application-server')
        ET.SubElement(vm, 'LCM_STATE').text = '3'
        image = self.resource('IMAGE', '8', 'backup-8')
        ET.SubElement(image, 'STATE').text = '5'
        with patch.object(self.hooks, 'info', side_effect=lambda kind, identity: vm if kind == 'vms' else image), \
             patch.object(self.hooks, 'one') as one:
            with self.assertRaisesRegex(RuntimeError, 'backup image is in ERROR'):
                self.hooks.backup(self.state)
        one.assert_not_called()

    def test_backup_creation_passes_datastore_as_an_option_and_waits_for_ready(self):
        self.record('vm', 'vms', '1')
        self.record('backup_datastore', 'datastores', '4')
        vm = self.resource('VM', '1', 'application-server')
        ET.SubElement(vm, 'STATE').text = '3'
        ET.SubElement(vm, 'LCM_STATE').text = '3'
        image = self.resource('IMAGE', '8', 'backup-8')
        ET.SubElement(image, 'STATE').text = '4'
        ET.SubElement(image, 'DATASTORE_ID').text = '4'
        def execute(*args):
            if args[0] == 'ssh':
                return ''
            self.assertEqual(args, ('onevm', 'backup', '1', '--datastore', '4'))
            ids = ET.SubElement(ET.SubElement(vm, 'BACKUPS'), 'BACKUP_IDS')
            ET.SubElement(ids, 'ID').text = '8'
            return 'VM 1: Backup\n'
        def wait(description, predicate, **kwargs):
            self.assertFalse(predicate(), 'A LOCKED image is not a completed backup')
            image.find('STATE').text = '1'
            self.assertTrue(predicate())
        with patch.object(self.hooks, 'info', side_effect=lambda kind, identity: vm if kind == 'vms' else image), \
             patch.object(self.hooks, 'one', side_effect=execute) as one, \
             patch.object(self.hooks, 'wait_for', side_effect=wait):
            self.hooks.backup(self.state)
        self.assertEqual(one.call_count, 2)
        saved = json.loads(self.hooks.MARKER.read_text())
        self.assertEqual(saved['resources']['backup_image_8'], dict(kind='images', id='8', name='backup-8'))

    def test_guest_ssh_timeout_is_retried_as_readiness(self):
        with patch.object(self.hooks.subprocess, 'run', side_effect=self.hooks.subprocess.TimeoutExpired('ssh', 10)):
            self.assertFalse(self.hooks.ssh_ready(['ssh']))

    def test_locked_backup_waits_without_starting_another_backup(self):
        self.record('vm', 'vms', '1')
        self.record('backup_datastore', 'datastores', '4')
        self.record('backup_image_8', 'images', '8', 'backup-8')
        vm = self.resource('VM', '1', 'application-server')
        ET.SubElement(vm, 'STATE').text = '3'
        ET.SubElement(vm, 'LCM_STATE').text = '3'
        image = self.resource('IMAGE', '8', 'backup-8')
        ET.SubElement(image, 'STATE').text = '4'
        def wait(description, predicate, **kwargs):
            self.assertFalse(predicate())
            image.find('STATE').text = '1'
            self.assertTrue(predicate())
        with patch.object(self.hooks, 'info', side_effect=lambda kind, identity: vm if kind == 'vms' else image), \
             patch.object(self.hooks, 'one') as one, patch.object(self.hooks, 'wait_for', side_effect=wait):
            self.hooks.backup(self.state)
        one.assert_not_called()


if __name__ == '__main__':
    unittest.main()
