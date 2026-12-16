import contextlib
import csv
import io
import json
import os
from pathlib import Path
import tempfile
import types
import unittest
from unittest.mock import call, patch
import xml.etree.ElementTree as ET

from sunstone_screenshots import cli
from sunstone_screenshots.catalogue import build_catalogue
from sunstone_screenshots.docs_scan import scan_document
from sunstone_screenshots.manifest import screenshot_variants
from sunstone_screenshots.workflow import load_group


ROOT = Path(__file__).resolve().parents[3]
BASE = ROOT / 'tools/sunstone-screenshots'
GROUP = BASE / 'groups/7.6.0/gui-views'


def guest_hooks():
    hooks = types.ModuleType('gui_views_hooks')
    source = (GROUP / 'scripts/prepare-views.sh').read_text().split("<<'PY'\n", 1)[1].split('\nPY\n', 1)[0]
    exec(compile(source, str(GROUP / 'scripts/prepare-views.sh'), 'exec'), hooks.__dict__)
    return hooks


class GuiViewsFlowPoolTests(unittest.TestCase):
    def test_empty_cli_and_document_pool_responses(self):
        hooks = guest_hooks()
        for output in ('', '\n', '[]', '{"DOCUMENT_POOL": {}}',
                       '{"DOCUMENT_POOL": {"DOCUMENT": null}}',
                       '{"DOCUMENT_POOL": {"DOCUMENT": []}}'):
            with self.subTest(output=output), patch.object(hooks, 'one', return_value=output):
                self.assertEqual(hooks.flow_pool('oneflow-template'), [])

    def test_populated_pools_preserve_ids_and_names(self):
        hooks = guest_hooks()
        rows = [dict(ID=12, NAME='existing-service')]
        for data in (rows, dict(DOCUMENT_POOL=dict(DOCUMENT=rows))):
            with self.subTest(data=data), patch.object(hooks, 'one', return_value=json.dumps(data)):
                self.assertEqual(hooks.flow_pool('oneflow-template'), rows)

    def test_malformed_pools_are_not_treated_as_empty(self):
        hooks = guest_hooks()
        for data in ({}, dict(error='API unavailable'), dict(DOCUMENT_POOL=None),
                     dict(DOCUMENT_POOL=dict(DOCUMENT={})), [None], [dict(ID=1)]):
            with self.subTest(data=data), patch.object(hooks, 'one', return_value=json.dumps(data)):
                with self.assertRaisesRegex(RuntimeError, 'Unexpected OneFlow pool format'):
                    hooks.flow_pool('oneflow-template')


class GuiViewsSetupTests(unittest.TestCase):
    @staticmethod
    def resource(name, identity='1'):
        record = ET.Element('RESOURCE')
        ET.SubElement(record, 'ID').text = identity
        ET.SubElement(record, 'NAME').text = name
        return record

    def test_source_lookup_accepts_case_variants_and_clones_from_previous_attempts(self):
        hooks = guest_hooks()
        for name in ('Alpine Linux', 'alpine_edge', 'ALPINE Linux'):
            with self.subTest(name=name), patch.object(hooks, 'pool', return_value=[
                    self.resource('Alpine copy', '42'), self.resource(name, '1')]):
                self.assertEqual(hooks.source_template('Alpine'), '1')
        with patch.object(hooks, 'pool', return_value=[
                self.resource('Ubuntu server', '1'), self.resource('Ubuntu', '2')]):
            self.assertEqual(hooks.source_template('Ubuntu'), '2')
        with patch.object(hooks, 'pool', return_value=[]):
            with self.assertRaisesRegex(RuntimeError, 'Missing source VM template'):
                hooks.source_template('Alpine')

    def test_setup_replaces_stale_marker_and_launches_named_vms_without_collision_scans(self):
        hooks = guest_hooks()
        with tempfile.TemporaryDirectory() as directory:
            hooks.MARKER = Path(directory) / 'workflow.json'
            hooks.MARKER.write_text('stale marker')
            with (patch.dict(os.environ, SUNSTONE_WORKFLOW_ID='new-attempt'),
                  patch.object(hooks, 'prepare_accounts', side_effect=lambda s: s.update(admin='10', cloud='11', group='12')),
                  patch.object(hooks, 'prepare_network', side_effect=lambda s: s.update(network='13')),
                  patch.object(hooks, 'source_template', return_value='1'),
                  patch.object(hooks, 'clone_template', return_value='20'),
                  patch.object(hooks, 'import_template', return_value='21'),
                  patch.object(hooks, 'launch_vm', side_effect=lambda s, **kw: 'vm:' + kw['name']) as launch,
                  patch.object(hooks, 'prepare_example_templates'),
                  patch.object(hooks, 'prepare_service'),
                  patch.object(hooks, 'pool') as pool,
                  patch.object(hooks, 'flow_pool') as flow_pool,
                  contextlib.redirect_stdout(io.StringIO())):
                hooks.prepare()
            state = json.loads(hooks.MARKER.read_text())
            self.assertEqual(state['workflow_id'], 'new-attempt')
            self.assertEqual(state['template'], '20')
            self.assertEqual(state['cloud_vm'], 'vm:' + hooks.NAMES['cloud_vm'])
            self.assertIn(dict(template='20', name=hooks.NAMES['cloud_vm'], owner='11'),
                          [c.kwargs for c in launch.call_args_list])
            pool.assert_not_called()
            flow_pool.assert_not_called()

    def test_marketplace_export_tracks_image_and_template_ids_separately(self):
        hooks = guest_hooks()
        state = dict(workflow_id='new-attempt', admin='10', group='12')
        output = 'IMAGE\n    ID: 40\n    ID: 41\nVMTEMPLATE\n    ID: 50\n'
        with (patch.object(hooks, 'one', return_value=output) as one,
              patch.object(hooks, 'record') as record,
              patch.object(hooks, 'update'), patch.object(hooks, 'ownership'),
              patch.object(hooks, 'template_images') as images,
              patch.object(hooks, 'configure_template') as configure):
            identity = hooks.import_template(state, app='Ubuntu 24.04', name='Ubuntu', cpu=1, memory=1024)
        self.assertEqual(identity, '50')
        one.assert_called_once_with('onemarketapp', 'export', 'Ubuntu 24.04', 'Ubuntu',
                                    '--datastore', 'default', timeout=900)
        self.assertEqual(record.call_args_list, [call(state, 'images', '40'), call(state, 'images', '41'),
                                               call(state, 'templates', '50')])
        images.assert_called_once_with(state, '50', timeout=1800)
        configure.assert_called_once_with(state, '50', 1, 1024)

    def test_configured_template_uses_requested_size_and_network(self):
        hooks = guest_hooks()
        template = ET.fromstring('<VMTEMPLATE><TEMPLATE><CPU>2</CPU><MEMORY>2048</MEMORY>'
                                '<NIC><NETWORK_ID>0</NETWORK_ID></NIC><CONTEXT><OLD>yes</OLD></CONTEXT>'
                                '<SCREENSHOT_WORKFLOW_ID>old</SCREENSHOT_WORKFLOW_ID>'
                                '<DISK><IMAGE_ID>40</IMAGE_ID></DISK></TEMPLATE></VMTEMPLATE>')
        state = dict(workflow_id='current', network='13', admin='10', group='12')
        with (patch.object(hooks, 'info', return_value=template), patch.object(hooks, 'one') as one,
              patch.object(hooks, 'ownership')):
            hooks.configure_template(state, '50', cpu=1, memory=1024)
        updated = ET.fromstring(one.call_args.kwargs['input'])
        self.assertEqual(updated.findtext('CPU'), '1')
        self.assertEqual(updated.findtext('MEMORY'), '1024')
        self.assertEqual(updated.findtext('DISK/IMAGE_ID'), '40')
        self.assertEqual(updated.findtext('NIC/NETWORK_ID'), '13')
        self.assertEqual(updated.findtext('CONTEXT/NETWORK'), 'YES')
        self.assertIsNone(updated.find('CONTEXT/OLD'))
        self.assertEqual([node.text for node in updated.findall('SCREENSHOT_WORKFLOW_ID')], ['current'])

    def test_import_wait_reports_locked_image_and_ignores_other_templates_disks(self):
        hooks = guest_hooks()
        template = ET.fromstring('<VMTEMPLATE><TEMPLATE><DISK><IMAGE_ID>40</IMAGE_ID></DISK>'
                                 '</TEMPLATE></VMTEMPLATE>')
        locked = ET.fromstring('<IMAGE><NAME>Ubuntu</NAME><STATE>4</STATE></IMAGE>')
        ready = ET.fromstring('<IMAGE><NAME>Ubuntu</NAME><STATE>1</STATE></IMAGE>')
        state = dict(resources=dict(images={'40': 'Ubuntu', '41': 'running-disk'}))
        output = io.StringIO()
        with (patch.object(hooks, 'info', side_effect=[template, locked, ready]) as info,
              patch.object(hooks.time, 'sleep'), contextlib.redirect_stdout(output)):
            hooks.template_images(state, '50')
        self.assertEqual(info.call_args_list, [call('templates', '50'), call('images', '40'), call('images', '40')])
        self.assertIn('LOCKED', output.getvalue())
        self.assertIn('Waiting for image 40 (Ubuntu)', output.getvalue())
        self.assertIn('READY', output.getvalue())

    def test_failed_import_reports_image_error_without_waiting_for_timeout(self):
        hooks = guest_hooks()
        template = ET.fromstring('<VMTEMPLATE><TEMPLATE><DISK><IMAGE_ID>40</IMAGE_ID></DISK>'
                                 '</TEMPLATE></VMTEMPLATE>')
        error = ET.fromstring('<IMAGE><NAME>Ubuntu</NAME><STATE>5</STATE>'
                              '<TEMPLATE><ERROR>Download failed</ERROR></TEMPLATE></IMAGE>')
        state = dict(resources=dict(images={'40': 'Ubuntu'}))
        with (patch.object(hooks, 'info', side_effect=[template, error]),
              patch.object(hooks.time, 'sleep') as sleep, contextlib.redirect_stdout(io.StringIO())):
            with self.assertRaisesRegex(RuntimeError, 'Image 40 is ERROR: Download failed'):
                hooks.template_images(state, '50')
        sleep.assert_not_called()

    def test_shared_image_already_in_use_is_usable(self):
        hooks = guest_hooks()
        template = ET.fromstring('<VMTEMPLATE><TEMPLATE><DISK><IMAGE_ID>40</IMAGE_ID></DISK>'
                                 '</TEMPLATE></VMTEMPLATE>')
        used = ET.fromstring('<IMAGE><NAME>Alpine</NAME><STATE>2</STATE></IMAGE>')
        state = dict(resources=dict(images={'40': 'Alpine'}))
        with (patch.object(hooks, 'info', side_effect=[template, used]),
              patch.object(hooks.time, 'sleep') as sleep, contextlib.redirect_stdout(io.StringIO())):
            hooks.template_images(state, '50')
        sleep.assert_not_called()


class GuiViewsMappingTests(unittest.TestCase):
    def test_all_document_images_are_mapped_or_explicitly_deferred(self):
        provision, paths, destroy = load_group(GROUP / 'group.json', ROOT)
        self.assertEqual(provision, BASE / 'groups/7.6.0/getting-started/provision.json')
        self.assertTrue(destroy)
        self.assertEqual(len(paths), 3)
        counts = []
        for path in paths:
            manifest = json.loads(path.read_text())
            doc = manifest['screenshots'][0]['doc']
            references = scan_document(ROOT, Path(doc))
            expected = [v.asset_path for reference in references for v in reference.variants]
            mapped = [asset for shot in manifest['screenshots'] for _, asset in screenshot_variants(shot)]
            deferred = [item['image'] for item in manifest.get('deferredScreenshots', [])]
            self.assertEqual(mapped, [asset for asset in expected if asset not in deferred])
            self.assertCountEqual(mapped + deferred, expected)
            self.assertEqual(len(set(mapped + deferred)), len(expected))
            recipe = json.loads((path.parent / manifest['screenshots'][0]['recipe']).read_text())
            self.assertEqual([shot['capture'] for shot in manifest['screenshots']],
                             [capture['id'] for capture in recipe['captures']])
            counts.append(len(mapped))
        self.assertEqual(counts, [24, 24, 10])

    def test_inventory_catalogue_for_the_three_pages_has_no_errors_or_unmapped_images(self):
        with (BASE / 'groups/7.6.0/inventory.csv').open() as stream:
            reader = csv.DictReader(stream)
            fields = reader.fieldnames
            rows = [r for r in reader if r['group'] == 'gui-views/group.json']
        self.assertEqual(len(rows), 3)
        with tempfile.TemporaryDirectory(prefix='.gui-views-check-', dir=ROOT) as directory:
            inventory = Path(directory) / 'inventory.csv'
            for row in rows:
                self.assertEqual(row['automation_status'], 'draft')
                for key in ('group', 'manifest'):
                    row[key] = os.path.relpath(BASE / 'groups/7.6.0' / row[key], inventory.parent)
            with inventory.open('w', newline='') as stream:
                writer = csv.DictWriter(stream, fieldnames=fields)
                writer.writeheader()
                writer.writerows(rows)
            result = build_catalogue(inventory, ROOT)
        self.assertTrue(result['valid'], result['diagnostics'])
        self.assertEqual(result['summary']['screenshots'], 29)
        for document in result['documents']:
            self.assertTrue(all(reference['coverage'] in ('mapped', 'deferred')
                                for reference in document['images']))

    def test_group_preflight_does_not_contact_infrastructure(self):
        with patch.object(cli.lab, 'provision') as provision, contextlib.redirect_stdout(io.StringIO()):
            result = cli.main(['run-group', str(GROUP / 'group.json'), '--run-dir',
                               '/tmp/gui-views-preflight-only', '--check'])
        self.assertEqual(result, 0)
        provision.assert_not_called()

    def test_recipe_accounts_and_template_names_match_setup(self):
        names = guest_hooks().NAMES
        cloud = json.loads((GROUP / 'recipes/cloud-view.json').read_text())
        admin = json.loads((GROUP / 'recipes/groupadmin-view.json').read_text())
        for recipe, account in ((cloud, 'cloud'), (admin, 'admin')):
            self.assertEqual(recipe['setup'][1]['value'], names[account])
            selectors = [step.get('selector', '') for capture in recipe['captures'] for step in capture['steps']]
            self.assertTrue(any(names['template'] in selector for selector in selectors))
            self.assertTrue(any(names['cloud_vm'] in selector for selector in selectors))
        group_selectors = [s.get('selector', '') for c in admin['captures'] if c['id'] == 'showback' for s in c['steps']]
        self.assertTrue(any(names['group'] in selector for selector in group_selectors))


class GuiViewsCleanupTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.hooks = guest_hooks()
        self.hooks.MARKER = Path(self.directory.name) / 'workflow.json'
        self.environment = patch.dict(os.environ, SUNSTONE_WORKFLOW_ID='this-invocation')
        self.environment.start()
        self.addCleanup(self.environment.stop)
        self.records = {}
        self.calls = []
        self.state = dict(version=1, workflow_id='this-invocation',
                          previous={kind: ['1'] for kind in self.hooks.COMMANDS},
                          resources={kind: {} for kind in self.hooks.COMMANDS},
                          acls={}, group='100', service=None, service_template=None)
        for index, kind in enumerate(self.hooks.COMMANDS, 100):
            identity = str(index)
            name = 'test-' + kind
            self.state['resources'][kind][identity] = name
            self.records[kind] = {
                identity: self.resource(kind, identity, name, 'this-invocation'),
                '1': self.resource(kind, '1', 'pre-existing', 'another-invocation'),
            }
        self.hooks.pool = lambda kind: list(self.records[kind].values())
        self.hooks.info = lambda kind, identity: self.records[kind][identity]
        self.hooks.one = self.one
        self.hooks.save(self.state)

    @staticmethod
    def resource(kind, identity, name, workflow):
        element = ET.Element('RESOURCE')
        ET.SubElement(element, 'ID').text = identity
        ET.SubElement(element, 'NAME').text = name
        template = ET.SubElement(element, 'USER_TEMPLATE' if kind == 'vms' else 'TEMPLATE')
        ET.SubElement(template, 'SCREENSHOT_WORKFLOW_ID').text = workflow
        ET.SubElement(element, 'STATE').text = '3'
        return element

    def one(self, command, action, *args, **kwargs):
        self.calls.append((command, action, *args))
        if command == 'oneacl':
            return '<ACL_POOL/>'
        kind = next(k for k, value in self.hooks.COMMANDS.items() if value[0] == command)
        if action == 'terminate':
            self.records[kind][args[0]].find('STATE').text = '6'
        elif action == 'delete':
            del self.records[kind][args[0]]
        else:
            self.fail('Unexpected guest command: ' + repr((command, action, args)))
        return ''

    def cleanup(self):
        with contextlib.redirect_stdout(io.StringIO()):
            self.hooks.cleanup()

    def test_cleanup_preserves_existing_resources_and_orders_dependencies(self):
        self.cleanup()
        self.assertFalse(self.hooks.MARKER.exists())
        for kind, records in self.records.items():
            self.assertIn('1', records)
            if kind != 'vms':
                self.assertEqual(list(records), ['1'])
        mutations = [(command, action) for command, action, *_ in self.calls]
        self.assertLess(mutations.index(('onevm', 'terminate')), mutations.index(('onetemplate', 'delete')))
        self.assertLess(mutations.index(('onetemplate', 'delete')), mutations.index(('oneimage', 'delete')))
        self.assertLess(mutations.index(('oneuser', 'delete')), mutations.index(('onegroup', 'delete')))
        before = self.calls[:]
        self.cleanup()
        self.assertEqual(self.calls, before)

    def test_additional_launched_vm_is_tracked_and_removed_by_cleanup(self):
        original = self.hooks.one

        def launch_commands(command, action, *args, **kwargs):
            if (command, action) == ('onetemplate', 'instantiate'):
                vm = self.resource('vms', '250', args[-1], 'this-invocation')
                ET.SubElement(vm, 'LCM_STATE').text = '3'
                self.records['vms']['250'] = vm
                return 'VM ID: 250'
            if (command, action) == ('onevm', 'chown'):
                return ''
            return original(command, action, *args, **kwargs)

        self.hooks.one = launch_commands
        with contextlib.redirect_stdout(io.StringIO()):
            identity = self.hooks.launch_vm(self.state, template='102', name='Web server', owner='101')
        self.assertEqual(identity, '250')
        self.assertEqual(json.loads(self.hooks.MARKER.read_text())['resources']['vms']['250'], 'Web server')
        self.cleanup()
        self.assertEqual(self.records['vms']['250'].findtext('STATE'), '6')
        self.assertIn('1', self.records['vms'])

    def test_cleanup_refuses_other_invocations_and_changed_resource_markers(self):
        self.state['workflow_id'] = 'another-invocation'
        self.hooks.save(self.state)
        with self.assertRaisesRegex(RuntimeError, 'another invocation'):
            self.cleanup()
        self.assertEqual(self.calls, [])
        self.state['workflow_id'] = 'this-invocation'
        self.hooks.save(self.state)
        self.records['images']['103'].find('TEMPLATE/SCREENSHOT_WORKFLOW_ID').text = 'changed'
        with self.assertRaisesRegex(RuntimeError, 'marker changed'):
            self.cleanup()
        self.assertEqual(self.calls, [])
        self.assertTrue(self.hooks.MARKER.exists())

    def test_failed_cleanup_can_resume_without_deleting_unrelated_resources(self):
        original = self.hooks.one

        def fail_image_delete(command, action, *args, **kwargs):
            if command == 'oneimage' and action == 'delete':
                raise RuntimeError('temporary image driver failure')
            return original(command, action, *args, **kwargs)

        self.hooks.one = fail_image_delete
        with self.assertRaisesRegex(RuntimeError, 'driver failure'):
            self.cleanup()
        self.assertTrue(self.hooks.MARKER.exists())
        self.hooks.one = original
        self.cleanup()
        self.assertFalse(self.hooks.MARKER.exists())
        self.assertTrue(all('1' in records for records in self.records.values()))

    def test_changed_oneflow_template_is_detected_before_deleting_any_resources(self):
        self.state['service_template'] = '99'
        self.hooks.save(self.state)
        original = self.hooks.one

        def altered_template(command, action, *args, **kwargs):
            if command == 'oneflow-template' and action == 'show':
                return json.dumps(dict(DOCUMENT=dict(NAME=self.hooks.NAMES['service_template'],
                    TEMPLATE=dict(BODY=dict(screenshot_workflow_id='changed')))))
            return original(command, action, *args, **kwargs)

        self.hooks.one = altered_template
        with self.assertRaisesRegex(RuntimeError, 'OneFlow template identity changed'):
            self.cleanup()
        self.assertTrue(all(call[1] in ('list', 'show') for call in self.calls))
        self.assertTrue(self.hooks.MARKER.exists())

    def test_changed_or_added_group_acl_blocks_cleanup_before_resource_deletion(self):
        original = self.hooks.one

        def new_acl(command, action, *args, **kwargs):
            if command == 'oneacl' and action == 'list':
                return '<ACL_POOL><ACL><ID>88</ID><STRING>@100 VM/* USE</STRING></ACL></ACL_POOL>'
            return original(command, action, *args, **kwargs)

        self.hooks.one = new_acl
        with self.assertRaisesRegex(RuntimeError, 'Group ACLs changed'):
            self.cleanup()
        self.assertEqual(self.calls, [])
        self.assertTrue(self.hooks.MARKER.exists())

    def test_async_service_deletion_finishes_before_templates_and_users_are_removed(self):
        self.state['service'] = '200'
        self.hooks.save(self.state)
        original = self.hooks.one
        delete_requested = False
        document = dict(ID=200, NAME=self.hooks.NAMES['service'], TEMPLATE=dict(BODY=dict(
            screenshot_workflow_id='this-invocation', roles=[dict(nodes=[dict(deploy_id=105)])])))

        def service_commands(command, action, *args, **kwargs):
            nonlocal delete_requested
            if command == 'oneflow':
                self.calls.append((command, action, *args))
                if action == 'list':
                    done = delete_requested and self.records['vms']['105'].findtext('STATE') == '6'
                    return json.dumps([] if done else [document])
                if action == 'show':
                    return json.dumps(dict(DOCUMENT=document))
                if action == 'delete':
                    delete_requested = True
                    return ''
                self.fail('Unexpected service action: ' + action)
            return original(command, action, *args, **kwargs)

        self.hooks.one = service_commands
        self.cleanup()
        operations = [(command, action) for command, action, *_ in self.calls]
        self.assertLess(operations.index(('oneflow', 'delete')), operations.index(('onevm', 'terminate')))
        last_flow_check = max(i for i, value in enumerate(operations) if value == ('oneflow', 'list'))
        self.assertLess(last_flow_check, operations.index(('onetemplate', 'delete')))
        self.assertFalse(self.hooks.MARKER.exists())
