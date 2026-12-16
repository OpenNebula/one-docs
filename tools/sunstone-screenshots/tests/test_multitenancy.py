import base64
import contextlib
import csv
import io
import json
from pathlib import Path
import tempfile
import types
import unittest
from unittest.mock import patch
import xml.etree.ElementTree as ET

from sunstone_screenshots import cli, workflow
from sunstone_screenshots.docs_scan import scan_document
from sunstone_screenshots.manifest import screenshot_variants

ROOT = Path(__file__).resolve().parents[3]
BASE = ROOT / 'tools/sunstone-screenshots'
GROUP = BASE / 'groups/7.6.0/multitenancy'
DOCS = ['manage_users', 'manage_groups', 'manage_vdcs', 'fireedge_sunstone_views',
        'chmod', 'accounting', 'showback']


class MultitenancyMappingTests(unittest.TestCase):
    def test_group_covers_users_through_showback_and_retains_the_vdc_diagram(self):
        config, paths, destroy = workflow.load_group(GROUP / 'group.json', ROOT)
        self.assertTrue(destroy)
        self.assertEqual(len(paths), 7)
        counts = []
        for path, doc in zip(paths, DOCS):
            manifest = json.loads(path.read_text())
            refs = scan_document(ROOT, Path('content/product/cloud_system_administration/multitenancy') / (doc + '.md'))
            expected = [v.asset_path for ref in refs for v in ref.variants]
            captured = [image for shot in manifest['screenshots'] for _, image in screenshot_variants(shot)]
            deferred = [entry['image'] for entry in manifest.get('deferredScreenshots', [])]
            self.assertEqual(captured, [image for image in expected if image.endswith('.png')])
            self.assertEqual(deferred, [image for image in expected if image.endswith('.svg')])
            counts.append(len(captured))
        self.assertEqual(counts, [4, 12, 2, 14, 24, 2, 10])
        self.assertEqual(json.loads(config.read_text())['template_id'], 176)
        with (BASE / 'groups/7.6.0/inventory.csv').open() as stream:
            rows = [r for r in csv.DictReader(stream) if r['section'] == 'Multitenancy']
        self.assertEqual(len(rows), 7)
        self.assertTrue(all(r['group'] == 'multitenancy/group.json' for r in rows))

    def test_offline_validation_and_single_recipe_selection_do_not_allocate_a_lab(self):
        with patch.object(cli.lab, 'provision') as provision, contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(cli.main(['run-group', str(GROUP / 'group.json'), '--run-dir',
                                       '/tmp/multitenancy-check', '--check', '--recipe', 'showback']), 0)
        provision.assert_not_called()
        _, manifests, _ = workflow.load_group(GROUP / 'group.json', ROOT)
        selection = workflow.select_group_recipes(GROUP / 'group.json', manifests, ['showback'])
        self.assertEqual(list(selection), [GROUP / 'showback.json'])
        self.assertEqual(len(next(iter(selection.values()))), 5)


class MultitenancyFixtureTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.hooks = types.ModuleType('multitenancy_hooks')
        source = (GROUP / 'scripts/prepare-multitenancy.sh').read_text().split("<<'PY'\n", 1)[1].split('\nPY\n', 1)[0]
        exec(compile(source, 'multitenancy.py', 'exec'), self.hooks.__dict__)
        self.hooks.MARKER = Path(self.folder.name) / 'state.json'
        self.hooks.VARIABLES = Path(self.folder.name) / 'variables.json'
        self.hooks.VIEWS = Path(self.folder.name) / 'views'
        self.hooks.VIEWS.mkdir()
        (self.hooks.VIEWS / 'sunstone-views.yaml').write_text('views: {}\n')
        self.configure_custom_view = self.hooks.configure_custom_view
        self.calls = []
        self.rows = {kind: [] for kind in self.hooks.COMMANDS}
        self.rows['templates'] = [ET.fromstring('<VMTEMPLATE><ID>0</ID><UID>0</UID><NAME>Alpine Linux</NAME><TEMPLATE><DISK><IMAGE_ID>1</IMAGE_ID></DISK><NIC/><CONTEXT/></TEMPLATE></VMTEMPLATE>')]
        self.extra = {'onecluster': [ET.fromstring('<CLUSTER><ID>0</ID></CLUSTER>')],
                      'onezone': [ET.fromstring('<ZONE><ID>0</ID></ZONE>')], 'oneacl': []}
        self.commands = {c: kind for kind, (c, _) in self.hooks.COMMANDS.items()}
        for item in [patch.object(self.hooks.socket, 'gethostname', return_value='lab-1'),
                     patch.object(self.hooks, 'one', side_effect=self.one),
                     patch.object(self.hooks, 'one_file', side_effect=lambda *a, **kw: self.one(*a, **kw)),
                     patch.object(self.hooks, 'pool_command', side_effect=self.pool),
                     patch.object(self.hooks, 'info', side_effect=self.info),
                     patch.object(self.hooks, 'configure_custom_view'),
                     patch.object(self.hooks.time, 'sleep'),
                     contextlib.redirect_stdout(io.StringIO())]:
            item.__enter__()
            self.addCleanup(item.__exit__, None, None, None)

    def pool(self, command, tag):
        return self.extra[command] if command in self.extra else self.rows[self.commands[command]]

    def info(self, kind, identity):
        return next(n for n in self.rows[kind] if n.findtext('ID') == identity)

    def child(self, node, tag, value):
        child = node.find(tag)
        if child is None:
            child = ET.SubElement(node, tag)
        child.text = value

    def one(self, *args, input=None, timeout=90):
        self.calls.append(args)
        command, action = args[:2]
        if command == 'oneshowback':
            if action == 'calculate':
                return ''
            return '<SHOWBACK_RECORDS><SHOWBACK><VMID>10</VMID></SHOWBACK></SHOWBACK_RECORDS>'
        if command == 'oneacl' and action == 'delete':
            self.extra['oneacl'] = [n for n in self.extra['oneacl'] if n.findtext('ID') != args[2]]
            return ''
        kind = 'vms' if action == 'instantiate' else self.commands[command]
        if action in ('create', 'clone', 'instantiate'):
            # Prior allocations must already be recorded if a later one fails.
            state = json.loads(self.hooks.MARKER.read_text())
            self.assertEqual(len(state['resources']), sum(len(v) for v in self.rows.values()) - 1)
            identity = str((100 if kind in ('groups', 'vdcs') else 10) + len(self.rows[kind]))
            name = args[3] if action == 'clone' else args[args.index('--name') + 1] if action == 'instantiate' else args[2]
            node = ET.fromstring(f'<{self.hooks.COMMANDS[kind][1]}><ID>{identity}</ID><NAME/><TEMPLATE/></{self.hooks.COMMANDS[kind][1]}>')
            node.find('NAME').text = name
            if kind in ('templates', 'vms'):
                self.child(node, 'UID', '0')
            if kind == 'vms':
                self.child(node, 'STATE', '3')
                self.child(node, 'LCM_STATE', '3')
            self.rows[kind].append(node)
            if kind == 'groups':
                self.extra['oneacl'].append(ET.fromstring(f'<ACL><ID>{identity}</ID><STRING>@{identity} VM/* CREATE</STRING></ACL>'))
            return 'ID: ' + identity
        if action == 'delete':
            if command == 'oneacl':
                self.extra['oneacl'] = [n for n in self.extra['oneacl'] if n.findtext('ID') != args[2]]
            else:
                self.rows[kind] = [n for n in self.rows[kind] if n.findtext('ID') != args[2]]
            return ''
        node = self.info(kind, args[2])
        if action == 'chown':
            self.child(node, 'UID', args[3])
        if action == 'update' and kind == 'templates':
            node.remove(node.find('TEMPLATE'))
            node.append(ET.fromstring(input))
        if action in ('poweroff', 'terminate'):
            self.child(node, 'STATE', '8' if action == 'poweroff' else '6')
        if action == 'addgroup' and kind == 'vdcs':
            ET.SubElement(ET.SubElement(node, 'GROUPS'), 'ID').text = args[3]
        if action == 'addcluster':
            entry = ET.SubElement(ET.SubElement(node, 'CLUSTERS'), 'CLUSTER')
            ET.SubElement(entry, 'ZONE_ID').text = args[3]
            ET.SubElement(entry, 'CLUSTER_ID').text = args[4]
        return ''

    def test_prepare_uses_native_allocations_real_usage_and_a_nonrecursive_clone(self):
        self.hooks.prepare()
        allocations = [c[:2] for c in self.calls if c[1] in ('create', 'clone', 'instantiate')]
        self.assertEqual(allocations, [('onegroup', 'create')] * 2 + [('oneuser', 'create')] * 3 +
                         [('onevdc', 'create'), ('onetemplate', 'clone'), ('onetemplate', 'instantiate')])
        self.assertFalse(any('--recursive' in c for c in self.calls))
        self.hooks.time.sleep.assert_called_once_with(60)
        poweroff = next(i for i, c in enumerate(self.calls) if c[:2] == ('onevm', 'poweroff'))
        calculation = next(i for i, c in enumerate(self.calls) if c[:2] == ('oneshowback', 'calculate'))
        self.assertLess(poweroff, calculation)
        template = self.rows['templates'][1].find('TEMPLATE')
        self.assertEqual(template.findtext('CPU_COST'), '0.2')
        self.assertIsNone(template.find('NIC'))
        variables = json.loads(self.hooks.VARIABLES.read_text())
        self.assertEqual(variables['LAB_ACL_RULE'], '#10 IMAGE+TEMPLATE/@100 USE+MANAGE #0')
        self.assertEqual(self.hooks.MARKER.stat().st_mode & 0o777, 0o600)

    def test_prepare_reuses_recorded_ids_and_does_not_repeat_usage_wait(self):
        self.hooks.prepare()
        self.calls.clear()
        self.hooks.time.sleep.reset_mock()
        self.hooks.prepare()
        self.assertFalse(any(c[1] in ('create', 'clone', 'instantiate', 'addcluster') for c in self.calls))
        self.hooks.time.sleep.assert_not_called()

    def test_setup_failure_preserves_completed_allocations_and_their_acl_records(self):
        original = self.one
        def fail(*args, **kwargs):
            if args[:2] == ('oneuser', 'create'):
                raise RuntimeError('allocation failed')
            return original(*args, **kwargs)
        with patch.object(self.hooks, 'one', side_effect=fail), self.assertRaisesRegex(RuntimeError, 'allocation failed'):
            self.hooks.prepare()
        state = json.loads(self.hooks.MARKER.read_text())
        self.assertEqual(set(state['resources']), {'group', 'second_group'})
        self.assertEqual(set(state['acls']), {'100', '101'})
        self.hooks.cleanup()
        self.assertEqual(self.rows['groups'], [])

    def test_cleanup_removes_vm_before_accounts_and_retains_the_source_template(self):
        self.hooks.prepare()
        self.calls.clear()
        self.hooks.cleanup()
        actions = [c[:2] for c in self.calls]
        self.assertLess(actions.index(('onevm', 'terminate')), actions.index(('oneuser', 'delete')))
        self.assertEqual([n.findtext('ID') for n in self.rows['templates']], ['0'])
        self.assertFalse(self.hooks.MARKER.exists())

    def test_cleanup_rejects_changed_ownership_before_any_deletion(self):
        self.hooks.prepare()
        self.child(self.rows['vms'][0], 'UID', '999')
        self.calls.clear()
        with self.assertRaisesRegex(RuntimeError, 'identity changed'):
            self.hooks.cleanup()
        self.assertFalse(any(c[1] in ('delete', 'terminate') for c in self.calls))

    def test_cleanup_rejects_changed_acl_and_additional_group_members(self):
        self.hooks.prepare()
        acl = self.extra['oneacl'][0].find('STRING')
        original = acl.text
        acl.text = '@100 VM/* ADMIN'
        self.calls.clear()
        with self.assertRaisesRegex(RuntimeError, 'ACL changed'):
            self.hooks.cleanup()
        acl.text = original
        ET.SubElement(ET.SubElement(self.rows['groups'][0], 'USERS'), 'ID').text = '999'
        with self.assertRaisesRegex(RuntimeError, 'additional users'):
            self.hooks.cleanup()
        self.assertFalse(any(c[1] in ('delete', 'terminate') for c in self.calls))

    def test_showback_must_include_the_native_workload_record(self):
        self.hooks.prepare()
        state = json.loads(self.hooks.MARKER.read_text())
        with patch.object(self.hooks, 'one', side_effect=['', '<SHOWBACK_RECORDS/>']):
            with self.assertRaisesRegex(RuntimeError, 'no record'):
                self.hooks.calculate_showback(state)

    def test_showback_verification_reads_native_vmid_field(self):
        state = dict(resources=dict(user=dict(id='10'), vm=dict(id='20')))
        # VirtualMachinePool emits VMID. The CLI's VM_ID column maps to it;
        # that column label is not an XML element name.
        native = ('<SHOWBACK_RECORDS><SHOWBACK><VMID>20</VMID><UID>10</UID>'
                  '<VMNAME>application-server</VMNAME><TOTAL_COST>0.01</TOTAL_COST>'
                  '</SHOWBACK></SHOWBACK_RECORDS>')
        with patch.object(self.hooks, 'one', side_effect=['', native]) as one:
            self.hooks.calculate_showback(state)
        self.assertEqual(one.call_args.args,
                         ('oneshowback', 'list', '--userfilter', '10', '-x'))
        for records in (native.replace('<VMID>20</VMID>', '<VMID>21</VMID>'),
                        native.replace('VMID', 'VM_ID')):
            with self.subTest(records=records), patch.object(self.hooks, 'one', side_effect=['', records]):
                with self.assertRaisesRegex(RuntimeError, 'no record'):
                    self.hooks.calculate_showback(state)

    def test_custom_view_preserves_service_read_access_and_restores_original_yaml(self):
        self.hooks.prepare()
        state = json.loads(self.hooks.MARKER.read_text())
        source = self.hooks.VIEWS / 'user'
        source.mkdir(mode=0o750)
        (source / 'dashboard.yaml').write_text('panels: {}\n')
        (source / 'dashboard.yaml').chmod(0o640)
        config = self.hooks.VIEWS / 'sunstone-views.yaml'
        original = config.read_bytes()
        def execute(args, **kwargs):
            if args[0] == 'ruby':
                config.write_text('views: {training: {name: Training view}}\n')
        with patch.object(self.hooks.subprocess, 'run', side_effect=execute) as run, \
                patch.object(self.hooks.os, 'chown') as chown, \
                patch.object(self.hooks, 'fireedge_ready', return_value=True):
            self.configure_custom_view(state)
            self.assertTrue(state['views_ready'])
            copied = self.hooks.VIEWS / 'training/dashboard.yaml'
            self.assertEqual(copied.stat().st_mode & 0o777, 0o640)
            chown.assert_any_call(copied, (source / 'dashboard.yaml').stat().st_uid,
                                  (source / 'dashboard.yaml').stat().st_gid)
            run.assert_any_call(['systemctl', 'restart', 'opennebula-fireedge'], check=True, timeout=90)
            self.hooks.cleanup()
        self.assertEqual(config.read_bytes(), original)
        self.assertFalse((self.hooks.VIEWS / 'training').exists())
        self.assertTrue(source.exists())

    def test_cleanup_rejects_foreign_view_changes_before_deleting_resources(self):
        self.hooks.prepare()
        state = json.loads(self.hooks.MARKER.read_text())
        state['views_backup'] = dict(content=base64.b64encode(b'original').decode(), modified_sha256='different')
        self.hooks.save(state)
        self.calls.clear()
        with self.assertRaisesRegex(RuntimeError, 'configuration changed externally'):
            self.hooks.cleanup()
        self.assertFalse(any(c[1] in ('delete', 'terminate') for c in self.calls))


if __name__ == '__main__':
    unittest.main()
