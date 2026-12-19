import contextlib
import copy
import csv
import io
import json
import os
from pathlib import Path
import shlex
import tempfile
import types
import unittest
from unittest.mock import patch

from sunstone_screenshots import cli
from sunstone_screenshots.catalogue import build_catalogue
from sunstone_screenshots.docs_scan import scan_document
from sunstone_screenshots.manifest import screenshot_variants
from sunstone_screenshots.workflow import load_group

ROOT = Path(__file__).resolve().parents[3]
BASE = ROOT / 'tools/sunstone-screenshots'
GROUP = BASE / 'groups/7.6.0/cluster-provisioning'
DOCS = ['cluster_providers/onprem_provider.md', 'cluster_provisions/onprem_nfs_cluster.md',
        'cluster_provisions/onprem_ssh_cluster.md', 'cluster_operations/provision_operations.md']


class ClusterProvisioningMappingTests(unittest.TestCase):
    def test_group_covers_every_document_image_in_order(self):
        config, paths, destroy = load_group(GROUP / 'group.json', ROOT)
        self.assertEqual(config, GROUP / 'provision.json')
        self.assertTrue(destroy)
        counts = []
        producers = 0
        for path, doc in zip(paths, DOCS):
            data = json.loads(path.read_text())
            references = scan_document(ROOT, Path('content/product/cluster_provisioning') / doc)
            expected = [v.asset_path for ref in references for v in ref.variants]
            captured = [asset for shot in data['screenshots'] for _, asset in screenshot_variants(shot)]
            deferred = [entry['image'] for entry in data.get('deferredScreenshots', [])]
            self.assertEqual(captured, [asset for asset in expected if asset not in deferred])
            self.assertCountEqual(captured + deferred, expected)
            self.assertEqual(data['defaults']['viewport'], dict(width=1600, height=900))
            counts.append(len(captured))
            producers += sum('sharedFrom' not in shot for shot in data['screenshots'])
        self.assertEqual(counts, [2, 22, 22, 6])
        self.assertEqual(producers, 17)

    def test_inventory_and_catalogue_keep_external_guides_separate(self):
        with (BASE / 'groups/7.6.0/inventory.csv').open() as stream:
            reader = csv.DictReader(stream)
            fields = reader.fieldnames
            rows = [row for row in reader if row['section'] == 'Cluster Provisioning']
        self.assertEqual(len(rows), 10)
        self.assertEqual(sum(row['automation_status'] == 'external' for row in rows), 6)
        self.assertTrue(all(row['group'] == 'cluster-provisioning/group.json'
                            for row in rows if row['doc']))
        with tempfile.TemporaryDirectory(prefix='.cluster-catalogue-', dir=ROOT) as folder:
            inventory = Path(folder) / 'inventory.csv'
            for row in rows:
                for key in ('group', 'manifest'):
                    if row[key]:
                        row[key] = os.path.relpath(BASE / 'groups/7.6.0' / row[key], inventory.parent)
            with inventory.open('w', newline='') as stream:
                writer = csv.DictWriter(stream, fieldnames=fields)
                writer.writeheader()
                writer.writerows(rows)
            result = build_catalogue(inventory, ROOT)
        self.assertTrue(result['valid'], result['diagnostics'])
        for document in result['documents']:
            if document['doc']:
                self.assertTrue(all(image['coverage'] in ('mapped', 'deferred') for image in document['images']))

    def test_group_check_is_offline(self):
        with patch.object(cli.lab, 'provision') as provision, contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(cli.main(['run-group', str(GROUP / 'group.json'), '--run-dir',
                                       '/tmp/cluster-provisioning-check', '--check']), 0)
        provision.assert_not_called()


class ClusterProvisioningFixtureTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        folder = Path(self.temp.name)
        self.hooks = types.ModuleType('cluster_hooks')
        source = (GROUP / 'scripts/prepare-clusters.sh').read_text().split("<<'PY'\n", 1)[1].split('\nPY\n', 1)[0]
        exec(compile(source, 'cluster-provisioning.py', 'exec'), self.hooks.__dict__)
        self.hooks.MARKER = folder / 'state.json'
        self.hooks.VARIABLES = folder / 'variables.json'
        self.hooks.EXPORTS = folder / 'exports.d/lab.exports'
        self.hooks.TARGETS = folder / 'targets.json'
        self.hooks.NFS_TEMPLATE = folder / 'nfs_cluster.j2'
        self.hooks.NFS_TEMPLATE.write_text('all:\n  vars:\n    fstab:\n'
            '      - src: "192.0.2.1:/srv/nfs"\n        path: /mnt/nfs\n'
            'frontend:\n  vars:\n    repos_enabled: []\n  hosts:\n    f1: {}\n'
            'node:\n  hosts:\n    n1: {}\n')
        self.hooks.TARGETS.write_text(json.dumps(dict(lab_id='lab-1', frontend='192.0.2.1', targets={
            role: dict(address='192.0.2.' + str(index), interface='ens3')
            for role, index in [('nfs-host', 10), ('ssh-host', 11), ('recovery-host', 12)]})))
        self.state = dict(lab_id='lab-1', active={'nfs': '1'}, seen_ids=['0', '1'],
                          resources={'1': dict(name='NFS cluster', kind='nfs')}, nfs_ready=True)
        self.hooks.save(self.state)

    def document(self, identity='1', name='NFS cluster', state='RUNNING', host='192.0.2.10'):
        return dict(ID=identity, NAME=name, UID='0', TEMPLATE=dict(PROVISION_BODY=dict(
            state=state, user_inputs_values=dict(oneform_onprem_hosts=[host]),
            one_objects=dict(cluster=dict(id=100)))))

    def test_nfs_override_scopes_mounts_to_nodes_and_is_idempotent(self):
        original = self.hooks.NFS_TEMPLATE.read_text()
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertTrue(self.hooks.scope_frontend_nfs_mounts())
        updated = self.hooks.NFS_TEMPLATE.read_text()
        self.assertIn('frontend:\n  vars:\n    # The screenshot lab prepares the frontend mount as root.\n'
                      '    fstab: []\n', updated)
        self.assertEqual(original.split('frontend:\n')[0], updated.split('frontend:\n')[0])
        self.assertFalse(self.hooks.scope_frontend_nfs_mounts())
        self.assertEqual(updated, self.hooks.NFS_TEMPLATE.read_text())

    def test_nfs_override_refuses_unexpected_inventory_without_changing_it(self):
        for source in ('frontend: {}\n', 'frontend:\n  vars:\n    fstab: [custom]\n'):
            with self.subTest(source=source):
                self.hooks.NFS_TEMPLATE.write_text(source)
                with self.assertRaises(RuntimeError):
                    self.hooks.scope_frontend_nfs_mounts()
                self.assertEqual(self.hooks.NFS_TEMPLATE.read_text(), source)

    def test_prepare_repairs_retained_config_permissions_before_starting_oneform(self):
        config = Path(self.temp.name) / 'oneform-server.conf'
        config.write_text(':host: 127.0.0.1\n:onedeploy_tags: stage2,stage3,network\n:ee_token: "fixture-token"\n')
        config.chmod(0o600)
        driver = dict(state='ENABLED', deployment_confs=[dict(inventory=name)
                      for name in ('nfs_cluster', 'ssh_cluster')])
        def run(*args, **kwargs):
            chown.assert_called_once_with(config, user='root', group='oneadmin')
            self.assertEqual(config.stat().st_mode & 0o777, 0o640)
        with (patch.object(self.hooks, 'Path', return_value=config),
              patch.object(self.hooks.shutil, 'chown') as chown,
              patch.object(self.hooks.subprocess, 'run', side_effect=run) as commands,
              patch.object(self.hooks, 'one', return_value=json.dumps(driver)),
              patch.object(self.hooks, 'pool', return_value=[]),
              contextlib.redirect_stdout(io.StringIO())):
            self.hooks.prepare()
        self.assertEqual([call.args[0] for call in commands.call_args_list], [
            ['systemctl', 'reset-failed', 'opennebula-form'],
            ['systemctl', 'restart', 'opennebula-form']])
        self.assertIn(':onedeploy_tags: stage2,stage3,network,fstab\n', config.read_text())
        self.assertIn(':ee_token: "fixture-token"\n', config.read_text())
        self.assertEqual(self.hooks.load(), self.state)

        # Subsequent pages keep the daemon running when its config is unchanged.
        with (patch.object(self.hooks, 'Path', return_value=config),
              patch.object(self.hooks.shutil, 'chown'),
              patch.object(self.hooks.subprocess, 'run') as commands,
              patch.object(self.hooks, 'one', return_value=json.dumps(driver)),
              patch.object(self.hooks, 'pool', return_value=[]),
              contextlib.redirect_stdout(io.StringIO())):
            self.hooks.prepare()
        self.assertEqual(commands.call_args.args[0], ['systemctl', 'start', 'opennebula-form'])

    def test_recovery_restriction_only_removes_the_new_hosts_nfs_access(self):
        with patch.object(self.hooks.subprocess, 'run'):
            self.hooks.set_exports(allow_recovery=False)
            text = self.hooks.EXPORTS.read_text()
            self.assertIn('192.0.2.1(', text)
            self.assertIn('192.0.2.10(', text)
            self.assertNotIn('192.0.2.12(', text)
            self.hooks.set_exports()
        self.assertIn('192.0.2.12(', self.hooks.EXPORTS.read_text())

    def test_wait_observes_native_failure_without_overwriting_documents(self):
        documents = [self.document(state='SCALING'), self.document(state='SCALING_FAILURE')]
        original = copy.deepcopy(documents)
        with (patch.object(self.hooks, 'document', side_effect=documents),
              patch.object(self.hooks.time, 'sleep'), contextlib.redirect_stdout(io.StringIO())):
            self.hooks.wait_state('nfs', failure=True)
        self.assertEqual(documents, original)
        with patch.object(self.hooks, 'document', return_value=documents[-1]):
            with self.assertRaisesRegex(RuntimeError, 'SCALING_FAILURE'):
                self.hooks.wait_state('nfs')

    def test_recovery_allows_the_previous_failure_while_the_job_starts(self):
        documents = [self.document(state='SCALING_FAILURE'), self.document(state='SCALING'), self.document()]
        with (patch.object(self.hooks, 'document', side_effect=documents),
              patch.object(self.hooks.time, 'sleep'), contextlib.redirect_stdout(io.StringIO())):
            self.hooks.wait_state('nfs', recovering=True)
        self.assertEqual(self.hooks.load()['resources']['1']['cluster_id'], 100)

    def test_cleanup_deletes_only_recorded_provisions_using_native_oneform(self):
        records = {'1': self.document(), '99': self.document('99', 'Unrelated cluster', host='192.0.2.99')}
        calls = []
        def one(*args):
            calls.append(args)
            if args[1] == 'list':
                return json.dumps(list(records.values()))
            if args[1] == 'show':
                if args[2] not in records:
                    raise self.hooks.OneCommandError(args[0], 'ONEFORM Error (404): Error getting Provision ' + args[2])
                return json.dumps(records[args[2]])
            if args[1] == 'delete':
                del records[args[2]]
                return ''
            self.fail('Unexpected OneForm action: ' + repr(args))
        with (patch.object(self.hooks, 'one', side_effect=one), patch.object(self.hooks, 'set_exports'),
              contextlib.redirect_stdout(io.StringIO())):
            self.hooks.cleanup()
        self.assertEqual(list(records), ['99'])
        self.assertIn(('oneprovision', 'delete', '1', '--force'), calls)
        self.assertFalse(self.hooks.MARKER.exists())

    def test_cleanup_accepts_not_found_after_native_delete(self):
        calls = []
        deleted = False
        def run(command, **kwargs):
            nonlocal deleted
            args = shlex.split(command[-1])
            calls.append(args)
            if args[1] == 'list':
                # The pool can still advertise an object that disappears before
                # the next show request, reproducing the live teardown race.
                return types.SimpleNamespace(returncode=0, stdout=json.dumps([self.document()]), stderr='')
            if args[1] == 'delete':
                deleted = True
                return types.SimpleNamespace(returncode=0, stdout='', stderr='')
            if args[1] == 'show':
                if deleted:
                    return types.SimpleNamespace(returncode=1, stdout='',
                        stderr='ONEFORM Error (404): Error getting Provision 1')
                return types.SimpleNamespace(returncode=0, stdout=json.dumps(self.document()), stderr='')
            self.fail('Unexpected OneForm action: ' + repr(args))
        with (patch.object(self.hooks.subprocess, 'run', side_effect=run),
              patch.object(self.hooks, 'set_exports'), contextlib.redirect_stdout(io.StringIO())):
            self.hooks.cleanup()
        self.assertTrue(deleted)
        self.assertEqual(sum(call[1] == 'delete' for call in calls), 1)
        self.assertFalse(self.hooks.MARKER.exists())
        self.assertFalse(self.hooks.VARIABLES.exists())

    def test_cleanup_keeps_state_on_authentication_or_server_failure(self):
        for status in (401, 500):
            with self.subTest(status=status):
                self.hooks.save(self.state)
                deleted = False
                def run(command, **kwargs):
                    nonlocal deleted
                    args = shlex.split(command[-1])
                    if args[1] == 'list':
                        return types.SimpleNamespace(returncode=0, stdout=json.dumps([self.document()]), stderr='')
                    if args[1] == 'delete':
                        deleted = True
                        return types.SimpleNamespace(returncode=0, stdout='', stderr='')
                    if args[1] == 'show':
                        if deleted:
                            return types.SimpleNamespace(returncode=1, stdout='',
                                stderr=f'ONEFORM Error ({status}): Request failed')
                        return types.SimpleNamespace(returncode=0, stdout=json.dumps(self.document()), stderr='')
                    self.fail('Unexpected OneForm action: ' + repr(args))
                with (patch.object(self.hooks.subprocess, 'run', side_effect=run),
                      patch.object(self.hooks, 'set_exports'), contextlib.redirect_stdout(io.StringIO())):
                    with self.assertRaisesRegex(RuntimeError, str(status)):
                        self.hooks.cleanup()
                self.assertTrue(self.hooks.MARKER.exists())
                self.assertTrue(self.hooks.VARIABLES.exists())

    def test_cleanup_accepts_resources_disappearing_before_delete(self):
        for stage in ('show', 'delete'):
            with self.subTest(stage=stage):
                self.hooks.save(self.state)
                missing = self.hooks.OneCommandError('oneprovision', 'ONEFORM Error (404): Error getting Provision 1')
                with (patch.object(self.hooks, 'pool', return_value=[self.document()]),
                      patch.object(self.hooks, 'set_exports'),
                      patch.object(self.hooks, 'document', side_effect=[self.document(), None]
                          if stage == 'show' else None, return_value=self.document()),
                      patch.object(self.hooks, 'one', side_effect=missing) as one,
                      contextlib.redirect_stdout(io.StringIO())):
                    self.hooks.cleanup()
                if stage == 'show':
                    one.assert_not_called()
                else:
                    one.assert_called_once_with('oneprovision', 'delete', '1', '--force')
                self.assertFalse(self.hooks.MARKER.exists())

    def test_document_not_found_is_strict_outside_cleanup(self):
        result = types.SimpleNamespace(returncode=1, stdout='',
            stderr='ONEFORM Error (404): Error getting Provision 1')
        with patch.object(self.hooks.subprocess, 'run', return_value=result):
            with self.assertRaisesRegex(RuntimeError, '404'):
                self.hooks.document('1')
            self.assertIsNone(self.hooks.document('1', missing_ok=True))

    def test_changed_identity_or_targets_prevent_any_deletion(self):
        for field, value in (('ID', '99'), ('NAME', 'unrelated'), ('UID', '1'),
                             ('hosts', []), ('hosts', ['', '192.0.2.10']),
                             ('hosts', ['192.0.2.99'])):
            with self.subTest(field=field, value=value):
                document = self.document()
                if field == 'hosts':
                    document['TEMPLATE']['PROVISION_BODY']['user_inputs_values']['oneform_onprem_hosts'] = value
                else:
                    document[field] = value
                with (patch.object(self.hooks, 'pool', return_value=[self.document()]),
                      patch.object(self.hooks, 'document', return_value=document),
                      patch.object(self.hooks, 'set_exports'), patch.object(self.hooks, 'one') as one):
                    with self.assertRaisesRegex(RuntimeError, 'identity/targets changed') as error:
                        self.hooks.cleanup()
                self.assertIn(f'{field}=', str(error.exception))
                one.assert_not_called()
                self.assertTrue(self.hooks.MARKER.exists())

    def test_record_reports_blank_default_host_and_keeps_resources_for_inspection(self):
        self.state.update(active={}, resources={}, seen_ids=['0'])
        self.hooks.save(self.state)
        document = self.document(name=self.hooks.NAMES['nfs'])
        document['TEMPLATE']['PROVISION_BODY']['user_inputs_values']['oneform_onprem_hosts'] = ['', '192.0.2.10']
        with (patch.object(self.hooks, 'pool', return_value=[document]),
              patch.object(self.hooks, 'document', return_value=document)):
            with self.assertRaisesRegex(RuntimeError, 'identity/targets changed') as error:
                self.hooks.record('nfs')
        self.assertIn("hosts=['', '192.0.2.10']", str(error.exception))
        self.assertEqual(self.hooks.load()['active'], {'nfs': '1'})

    def test_only_new_ui_allocations_are_recorded(self):
        self.state.update(active={}, resources={}, seen_ids=['0'])
        self.hooks.save(self.state)
        name = self.hooks.NAMES['nfs']
        with (patch.object(self.hooks, 'pool', return_value=[self.document('0', name), self.document('1', name)]),
              patch.object(self.hooks, 'document', return_value=self.document(name=name)),
              contextlib.redirect_stdout(io.StringIO())):
            self.hooks.record('nfs')
        state = self.hooks.load()
        self.assertEqual(state['active'], {'nfs': '1'})
        self.assertEqual(set(state['resources']), {'1'})
        self.assertEqual(json.loads(self.hooks.VARIABLES.read_text()), {'LAB_NFS_PROVISION_ID': '1'})
