import contextlib
import csv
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
GROUP = BASE / 'groups/7.6.0/networking-and-storage'
DOCS = ['networking_system/manage_vnets.md', 'storage_system/datastores.md',
        'storage_system/local_ds.md', 'backup_system/restic.md', 'backup_system/rsync.md']


class NetworkingStorageMappingTests(unittest.TestCase):
    def test_group_maps_all_screenshots_and_accounts_for_svg_diagrams(self):
        config, paths, destroy = workflow.load_group(GROUP / 'group.json', ROOT)
        self.assertTrue(destroy)
        self.assertEqual(len(paths), len(DOCS))
        counts = []
        for path, doc in zip(paths, DOCS):
            manifest = json.loads(path.read_text())
            references = scan_document(ROOT, Path('content/product/cluster_configuration') / doc)
            expected = [v.asset_path for reference in references for v in reference.variants]
            captures = [image for shot in manifest['screenshots'] for _, image in screenshot_variants(shot)]
            diagrams = [entry['image'] for entry in manifest.get('deferredScreenshots', [])]
            self.assertEqual(captures, [image for image in expected if not image.endswith('.svg')])
            self.assertEqual(diagrams, [image for image in expected if image.endswith('.svg')])
            self.assertEqual(manifest['defaults']['viewport'], dict(width=1600, height=900))
            counts.append(len(captures))
        self.assertEqual(counts, [10, 2, 2, 2, 2])
        settings = json.loads(config.read_text())
        self.assertEqual(settings['template_id'], 176)
        self.assertEqual(settings['provision_mode'], 'preinstalled')
        self.assertNotIn('support_vms', settings)
        self.assertNotIn('oneform_token_env', settings)

    def test_five_inventory_pages_share_one_valid_catalogue_group(self):
        with (BASE / 'groups/7.6.0/inventory.csv').open() as stream:
            reader = csv.DictReader(stream)
            fields = reader.fieldnames
            rows = [row for row in reader if row['group'] == 'networking-and-storage/group.json']
        self.assertEqual(len(rows), 5)
        self.assertEqual([row['section'] for row in rows],
                         ['Networking System', 'Storage System', 'Storage System', 'Backup System', 'Backup System'])
        with tempfile.TemporaryDirectory(prefix='.network-storage-catalogue-', dir=ROOT) as folder:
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

    def test_offline_group_check_does_not_provision(self):
        with patch.object(cli.lab, 'provision') as provision, contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(cli.main(['run-group', str(GROUP / 'group.json'), '--run-dir',
                                       '/tmp/network-storage-check', '--check']), 0)
        provision.assert_not_called()


class NetworkingStorageFixtureTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        folder = Path(self.temp.name)
        self.hooks = types.ModuleType('network_storage_hooks')
        source = (GROUP / 'scripts/prepare-network-storage.sh').read_text().split("<<'PY'\n", 1)[1].split('\nPY\n', 1)[0]
        exec(compile(source, 'network-storage.py', 'exec'), self.hooks.__dict__)
        self.hooks.MARKER = folder / 'state.json'
        self.hooks.VARIABLES = folder / 'variables.json'
        self.calls = []
        self.rows = {
            'onevnet': [ET.fromstring('<VNET><ID>0</ID><UID>0</UID><NAME>management</NAME>'
                                     '<BRIDGE>minionebr</BRIDGE></VNET>')],
            'onevntemplate': [],
            'onecluster': [ET.fromstring('<CLUSTER><ID>0</ID><NAME>default</NAME></CLUSTER>')],
            'onedatastore': [ET.fromstring('<DATASTORE><ID>1</ID><NAME>default</NAME><TYPE>0</TYPE></DATASTORE>')],
        }
        patches = [patch.object(self.hooks.socket, 'gethostname', return_value='lab-1'),
                   patch.object(self.hooks, 'pool', side_effect=lambda command, tag: self.rows[command]),
                   patch.object(self.hooks, 'one', side_effect=self.one),
                   contextlib.redirect_stdout(io.StringIO())]
        for item in patches:
            item.__enter__()
            self.addCleanup(item.__exit__, None, None, None)

    def one(self, *args, input=None):
        self.calls.append(args)
        if args[1] == 'create':
            kind = 'network' if args[0] == 'onevnet' else 'network_template'
            identity = str(100 + len(self.rows[args[0]]))
            tag = self.hooks.COMMANDS[kind][1]
            node = ET.fromstring(f'<{tag}><ID>{identity}</ID><UID>0</UID><NAME/></{tag}>')
            node.find('NAME').text = self.hooks.NAMES[kind]
            self.rows[args[0]].append(node)
            self.assertIn('BRIDGE = "minionebr"', input)
            self.assertIn('AR = [ TYPE = "IP4"', input)
            if kind == 'network_template':
                state = json.loads(self.hooks.MARKER.read_text())
                self.assertEqual(state['resources']['network']['id'], self.rows['onevnet'][-1].findtext('ID'))
            return f'ID: {identity}\n'
        self.assertEqual(args[1], 'delete')
        self.rows[args[0]] = [row for row in self.rows[args[0]] if row.findtext('ID') != args[2]]
        return ''

    def test_preparation_records_native_allocations_and_reuses_them_across_pages(self):
        self.hooks.prepare()
        self.assertEqual([call[:2] for call in self.calls],
                         [('onevnet', 'create'), ('onevntemplate', 'create')])
        self.assertEqual(self.calls[0][2:], ('--cluster', '0'))
        variables = json.loads(self.hooks.VARIABLES.read_text())
        self.assertEqual(variables['LAB_BRIDGE'], 'minionebr')
        self.assertEqual(variables['LAB_NETWORK_NAME'], 'private-network')
        self.assertEqual(variables['LAB_IMAGE_DATASTORE_NAME'], 'default')
        self.hooks.prepare()
        self.assertEqual(len(self.calls), 2)

    def test_partial_preparation_retries_only_the_missing_allocation(self):
        native = self.hooks.one
        def fail_template(*args, **kwargs):
            if args[0] == 'onevntemplate':
                raise RuntimeError('template allocation failed')
            return native(*args, **kwargs)
        with patch.object(self.hooks, 'one', side_effect=fail_template):
            with self.assertRaisesRegex(RuntimeError, 'template allocation failed'):
                self.hooks.prepare()
        self.assertEqual(list(json.loads(self.hooks.MARKER.read_text())['resources']), ['network'])
        self.hooks.prepare()
        self.assertEqual([call[0] for call in self.calls], ['onevnet', 'onevntemplate'])

    def test_cleanup_deletes_only_recorded_fixtures_and_is_safe_to_repeat(self):
        self.hooks.prepare()
        self.calls.clear()
        self.hooks.cleanup()
        self.assertEqual(self.calls, [('onevnet', 'delete', '101'), ('onevntemplate', 'delete', '100')])
        self.assertEqual([row.findtext('ID') for row in self.rows['onevnet']], ['0'])
        self.assertEqual(len(self.rows['onedatastore']), 1)
        self.assertFalse(self.hooks.MARKER.exists())
        self.assertFalse(self.hooks.VARIABLES.exists())
        self.hooks.cleanup()
        self.assertEqual(len(self.calls), 2)

    def test_cleanup_checks_all_identities_before_any_deletion(self):
        self.hooks.prepare()
        self.calls.clear()
        self.rows['onevntemplate'][0].find('UID').text = '9'
        with self.assertRaisesRegex(RuntimeError, 'identity changed'):
            self.hooks.cleanup()
        self.assertEqual(self.calls, [])
        self.assertTrue(self.hooks.MARKER.exists())

    def test_cleanup_preserves_a_network_with_active_leases(self):
        self.hooks.prepare()
        self.calls.clear()
        ET.SubElement(self.rows['onevnet'][-1], 'USED_LEASES').text = '1'
        with self.assertRaisesRegex(RuntimeError, 'network is in use'):
            self.hooks.cleanup()
        self.assertEqual(self.calls, [])

    def test_cleanup_can_resume_after_one_object_was_already_deleted(self):
        self.hooks.prepare()
        self.calls.clear()
        self.rows['onevnet'] = self.rows['onevnet'][:1]
        self.hooks.cleanup()
        self.assertEqual(self.calls, [('onevntemplate', 'delete', '100')])

    def test_stale_lab_marker_does_not_adopt_or_delete_unrelated_resources(self):
        self.hooks.save(dict(lab_id='older-lab', resources={'network': dict(id='0', name='management')}))
        self.hooks.prepare()
        self.hooks.cleanup()
        self.assertEqual([row.findtext('NAME') for row in self.rows['onevnet']], ['management'])


if __name__ == '__main__':
    unittest.main()
