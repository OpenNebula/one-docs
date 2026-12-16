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

from sunstone_screenshots import cli
from sunstone_screenshots import support_vms, workflow
from sunstone_screenshots.catalogue import build_catalogue
from sunstone_screenshots.docs_scan import scan_document
from sunstone_screenshots.manifest import screenshot_variants
from sunstone_screenshots.workflow import load_group

ROOT = Path(__file__).resolve().parents[3]
BASE = ROOT / 'tools/sunstone-screenshots'
GROUP = BASE / 'groups/7.6.0/hosts-and-clusters'
DOCS = ['hosts_and_clusters/hosts.md', 'hosts_and_clusters/cluster_guide.md',
        'pci_passthrough_sriov/generic_devices.md']


class HostsClustersMappingTests(unittest.TestCase):
    def test_group_covers_every_document_image_in_order(self):
        config, paths, destroy = load_group(GROUP / 'group.json', ROOT)
        self.assertEqual(config, GROUP / 'provision.json')
        self.assertTrue(destroy)
        counts = []
        for path, doc in zip(paths, DOCS):
            data = json.loads(path.read_text())
            references = scan_document(ROOT, Path('content/product/cluster_configuration') / doc)
            expected = [variant.asset_path for reference in references for variant in reference.variants]
            outputs = [asset for shot in data['screenshots'] for _, asset in screenshot_variants(shot)]
            self.assertEqual(outputs, expected)
            self.assertEqual(data['defaults']['viewport'], dict(width=1600, height=900))
            counts.append(len(outputs))
        self.assertEqual(counts, [4, 10, 4])
        settings = json.loads(config.read_text())
        self.assertEqual(settings['template_id'], 176)
        self.assertEqual(settings['opennebula_version'], '7.4.2')
        self.assertNotIn('support_vms', settings)
        self.assertNotIn('oneform_token_env', settings)

    def test_inventory_migrates_pci_to_its_current_document_and_single_group(self):
        with (BASE / 'groups/7.6.0/inventory.csv').open() as stream:
            reader = csv.DictReader(stream)
            fields = reader.fieldnames
            rows = [row for row in reader if row['section'] == 'Hosts and Clusters']
        self.assertEqual(len(rows), 3)
        self.assertTrue(all(row['group'] == 'hosts-and-clusters/group.json' for row in rows))
        with tempfile.TemporaryDirectory(prefix='.hosts-catalogue-', dir=ROOT) as folder:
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
        _, services, _ = load_group(BASE / 'groups/7.6.0/service-and-hosts/group.json', ROOT)
        self.assertEqual([path.name for path in services], ['oneslurm.json'])

    def test_offline_check_never_contacts_infrastructure(self):
        with patch.object(cli.lab, 'provision') as provision, contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(cli.main(['run-group', str(GROUP / 'group.json'), '--run-dir',
                                       '/tmp/hosts-clusters-check', '--check']), 0)
        provision.assert_not_called()

    def test_setup_variables_reach_first_capture_and_are_restored_even_on_failure(self):
        for failed in (False, True):
            with self.subTest(failed=failed), tempfile.TemporaryDirectory() as folder:
                run = Path(folder)
                state = dict(phase='ready', config=dict(capture_env_file='/root/screenshot-lab/capture-env.json'))
                (run / 'state.json').write_text(json.dumps(state))
                events = []
                def hooks(manifest, capture, path):
                    events.append('setup')
                    return capture()
                def variables(*args):
                    self.assertEqual(events, ['setup'])
                    return dict(LAB_HOST_NAME='localhost', LAB_EVC_MODEL='qemu64')
                def capture(**kwargs):
                    events.append('capture')
                    self.assertEqual(os.environ['LAB_HOST_NAME'], 'localhost')
                    self.assertEqual(os.environ['LAB_EVC_MODEL'], 'qemu64')
                    if failed:
                        raise cli.CaptureError('fixture browser failure')
                with (patch.dict(os.environ, LAB_HOST_NAME='original'),
                      patch.object(cli.lab, 'capture_environment', return_value=dict(SUNSTONE_URL='http://lab.test')),
                      patch.object(workflow, 'guest_session', return_value=contextlib.nullcontext()),
                      patch.object(workflow, 'capture_with_hooks', side_effect=hooks),
                      patch.object(support_vms, 'runtime_variables', side_effect=variables),
                      patch.object(cli, 'capture_screenshots', side_effect=capture),
                      contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO())):
                    os.environ.pop('LAB_EVC_MODEL', None)
                    result = cli.main(['--repo-root', str(ROOT), 'capture', str(GROUP / 'hosts.json'),
                        '--run-dir', str(run), '--output-root', str(run / 'screenshots')])
                    self.assertEqual(result, 1 if failed else 0)
                    self.assertEqual(os.environ['LAB_HOST_NAME'], 'original')
                    self.assertNotIn('LAB_EVC_MODEL', os.environ)
                self.assertEqual(events, ['setup', 'capture'])


class HostsClustersFixtureTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        folder = Path(self.temp.name)
        self.hooks = types.ModuleType('hosts_clusters_hooks')
        source = (GROUP / 'scripts/prepare-hosts-clusters.sh').read_text().split("<<'PY'\n", 1)[1].split('\nPY\n', 1)[0]
        exec(compile(source, 'hosts-clusters.py', 'exec'), self.hooks.__dict__)
        self.hooks.MARKER = folder / 'state.json'
        self.hooks.VARIABLES = folder / 'variables.json'
        self.hostname = patch.object(self.hooks.socket, 'gethostname', return_value='lab-1')
        self.hostname.start()
        self.addCleanup(self.hostname.stop)
        self.state = dict(lab_id='lab-1', cluster_id='100', cluster_name='production', host_id='0',
                          host_name='localhost', original_cluster='0', datastores=['0', '1'],
                          networks=['0'], evc_model='qemu64')
        self.hooks.save(self.state)

    def host(self, cluster='100', models='qemu64 SandyBridge'):
        host = ET.fromstring('<HOST><ID>0</ID><NAME>localhost</NAME><STATE>2</STATE><VM_MAD>kvm</VM_MAD>'
                             '<CLUSTER_ID/><TEMPLATE><KVM_CPU_MODELS/></TEMPLATE></HOST>')
        host.find('CLUSTER_ID').text = cluster
        host.find('TEMPLATE/KVM_CPU_MODELS').text = models
        return host

    def cluster(self, identity='100', name='production', evc=None):
        cluster = ET.fromstring('<CLUSTER><ID/><NAME/><HOSTS><ID>0</ID></HOSTS>'
            '<DATASTORES><ID>0</ID><ID>1</ID></DATASTORES><VNETS><ID>0</ID></VNETS><TEMPLATE/></CLUSTER>')
        cluster.find('ID').text = identity
        cluster.find('NAME').text = name
        if evc:
            ET.SubElement(cluster.find('TEMPLATE'), 'EVC_MODE').text = evc
        return cluster

    def test_preparation_records_allocation_before_moving_the_real_host(self):
        self.hooks.MARKER.unlink()
        original = self.cluster('0', 'default')
        ET.SubElement(original.find('DATASTORES'), 'ID').text = '2'
        created = self.cluster()
        for key in ('HOSTS', 'DATASTORES', 'VNETS'):
            created.find(key).clear()
        host = self.host('0')
        stores = [ET.fromstring(f'<DATASTORE><ID>{i}</ID><TYPE>{kind}</TYPE></DATASTORE>')
                  for i, kind in [('0', '1'), ('1', '0'), ('2', '2')]]
        calls = []
        def pool(kind):
            return dict(clusters=[original], hosts=[host], datastores=stores)[kind]
        def info(kind, identity):
            return host if kind == 'hosts' else created
        def one(*args):
            calls.append(args)
            if args[1] == 'create':
                return 'ID: 100\n'
            self.assertEqual(json.loads(self.hooks.MARKER.read_text())['cluster_id'], '100')
            if args[1] == 'addhost':
                host.find('CLUSTER_ID').text = '100'
                ET.SubElement(created.find('HOSTS'), 'ID').text = args[3]
            elif args[1] in ('adddatastore', 'addvnet'):
                section = 'DATASTORES' if args[1] == 'adddatastore' else 'VNETS'
                ET.SubElement(created.find(section), 'ID').text = args[3]
            else:
                self.fail('Unexpected native action: ' + repr(args))
            return ''
        with (patch.object(self.hooks, 'pool', side_effect=pool), patch.object(self.hooks, 'info', side_effect=info),
              patch.object(self.hooks, 'one', side_effect=one), contextlib.redirect_stdout(io.StringIO())):
            self.hooks.prepare()
        self.assertEqual(json.loads(self.hooks.MARKER.read_text()), self.state)
        self.assertEqual(host.findtext('CLUSTER_ID'), '100')
        self.assertNotIn(('onecluster', 'adddatastore', '100', '2'), calls)
        self.assertTrue(all(call[0] == 'onecluster' for call in calls))

    def test_subsequent_pages_reuse_only_the_recorded_cluster(self):
        with (patch.object(self.hooks, 'pool', return_value=[self.cluster()]),
              patch.object(self.hooks, 'info', side_effect=lambda kind, _: self.host() if kind == 'hosts' else self.cluster()),
              patch.object(self.hooks, 'one') as one, contextlib.redirect_stdout(io.StringIO())):
            self.hooks.prepare()
        one.assert_not_called()

    def test_partial_preparation_finishes_recorded_cluster_without_allocating_again(self):
        cluster = self.cluster()
        for key in ('HOSTS', 'DATASTORES', 'VNETS'):
            cluster.find(key).clear()
        host = self.host('0')
        with (patch.object(self.hooks, 'pool', return_value=[cluster]),
              patch.object(self.hooks, 'info', side_effect=lambda kind, _: host if kind == 'hosts' else cluster),
              patch.object(self.hooks, 'one') as one, contextlib.redirect_stdout(io.StringIO())):
            self.hooks.prepare()
        self.assertEqual([call.args for call in one.call_args_list], [
            ('onecluster', 'addhost', '100', '0'), ('onecluster', 'adddatastore', '100', '0'),
            ('onecluster', 'adddatastore', '100', '1'), ('onecluster', 'addvnet', '100', '0')])
        self.assertEqual(json.loads(self.hooks.MARKER.read_text())['original_cluster'], '0')

    def test_cleanup_restores_host_and_removes_only_created_cluster_associations(self):
        host = self.host()
        cluster = self.cluster()
        calls = []
        def info(kind, identity):
            return host if kind == 'hosts' else cluster
        def one(*args):
            calls.append(args)
            if args[1] == 'addhost':
                host.find('CLUSTER_ID').text = args[2]
                cluster.find('HOSTS').clear()
            return ''
        with (patch.object(self.hooks, 'pool', return_value=[cluster]),
              patch.object(self.hooks, 'info', side_effect=info), patch.object(self.hooks, 'one', side_effect=one),
              contextlib.redirect_stdout(io.StringIO())):
            self.hooks.cleanup()
        self.assertEqual(calls, [('onecluster', 'addhost', '0', '0'), ('onecluster', 'delvnet', '100', '0'),
            ('onecluster', 'deldatastore', '100', '0'), ('onecluster', 'deldatastore', '100', '1'),
            ('onecluster', 'delete', '100')])
        self.assertEqual(host.findtext('CLUSTER_ID'), '0')
        self.assertFalse(self.hooks.MARKER.exists())
        self.assertFalse(self.hooks.VARIABLES.exists())

    def test_changed_cluster_identity_or_membership_stops_cleanup_before_mutation(self):
        cases = [('NAME', 'unrelated'), ('ID', '999'), ('HOSTS/ID', '9'),
                 ('DATASTORES/ID', '99'), ('VNETS/ID', '99')]
        for key, value in cases:
            with self.subTest(key=key):
                self.hooks.save(self.state)
                cluster = self.cluster()
                cluster.find(key).text = value
                with (patch.object(self.hooks, 'pool', return_value=[self.cluster()]),
                      patch.object(self.hooks, 'info', side_effect=lambda kind, _: self.host() if kind == 'hosts' else cluster),
                      patch.object(self.hooks, 'one') as one):
                    with self.assertRaisesRegex(RuntimeError, 'identity or membership changed'):
                        self.hooks.cleanup()
                one.assert_not_called()
                self.assertTrue(self.hooks.MARKER.exists())

    def test_foreign_host_assignment_is_preserved(self):
        with (patch.object(self.hooks, 'pool', return_value=[self.cluster()]),
              patch.object(self.hooks, 'info', return_value=self.host('999')),
              patch.object(self.hooks, 'one') as one):
            with self.assertRaisesRegex(RuntimeError, 'Baseline host identity or cluster changed'):
                self.hooks.cleanup()
        one.assert_not_called()

    def test_cleanup_is_safe_when_cluster_already_removed(self):
        with (patch.object(self.hooks, 'pool', return_value=[]),
              patch.object(self.hooks, 'info', return_value=self.host('0')),
              patch.object(self.hooks, 'one') as one, contextlib.redirect_stdout(io.StringIO())):
            self.hooks.cleanup()
        one.assert_not_called()
        self.assertFalse(self.hooks.MARKER.exists())

    def test_evc_verification_reads_the_value_saved_by_the_ui(self):
        for mode, valid in [('qemu64', True), ('SandyBridge', False)]:
            with self.subTest(mode=mode), patch.object(self.hooks, 'info', return_value=self.cluster(evc=mode)):
                if valid:
                    with contextlib.redirect_stdout(io.StringIO()):
                        self.hooks.verify_evc()
                else:
                    with self.assertRaisesRegex(RuntimeError, 'Sunstone did not save'):
                        self.hooks.verify_evc()

    def test_evc_model_comes_from_monitoring(self):
        host = self.host(models='Nehalem SandyBridge')
        with patch.object(self.hooks, 'pool', return_value=[host]), patch.object(self.hooks, 'info', return_value=host):
            actual, model = self.hooks.monitored_host()
        self.assertIs(actual, host)
        self.assertEqual(model, 'SandyBridge')
