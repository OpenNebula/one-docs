import argparse
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from sunstone_screenshots import cli, workflow


class PipelineFailureTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.calls = 0

    def run_pipeline(self, stage='capture', *, debug=False, keep_open=False,
                     cleanup='ok', failed_vms=(1001,)):
        self.calls += 1
        self.run = self.root / f'run-{self.calls}'
        self.events = []
        self.output, self.errors = StringIO(), StringIO()
        groups = [self.root / name / 'group.json' for name in ('first', 'second')]
        args = argparse.Namespace(suite=str(self.root / 'pipeline.json'), run_dir=str(self.run),
                                  check=False, debug=debug, keep_open_on_failure=keep_open,
                                  reuse=False, resume=False)
        attempts = []

        def provision(config, run_dir):
            vm_id = 1001 + len(attempts)
            attempts.append(vm_id)
            self.events.append(('provision', vm_id))
            failing = vm_id in failed_vms
            if failing and stage == 'connection':
                raise cli.lab.ProvisionError('Outer cloud connection failed before allocation')
            run_dir.mkdir(parents=True)
            cli.lab.save(run_dir / 'state.json', dict(phase='ready', vm_id=None
                if failing and stage == 'allocation' else vm_id))
            if failing and stage in ('provision', 'allocation'):
                raise cli.lab.ProvisionError('Lab provisioning failed')

        def capture(args, repo_root):
            run_dir = Path(args.run_dir)
            vm_id = cli.lab.load(run_dir / 'state.json')['vm_id']
            self.events.append(('capture', vm_id))
            screenshots = run_dir / 'screenshots'
            screenshots.mkdir(exist_ok=True)
            (screenshots / 'partial.txt').write_text('keep screenshots already captured')
            if vm_id in failed_vms:
                if stage == 'interrupt':
                    raise KeyboardInterrupt()
                if stage == 'teardown':
                    raise cli.lab.ProvisionError('Guest teardown hook 1 failed')
                if stage == 'capture':
                    raise cli.CaptureError('menu capture: highlighted element is missing')
            return 0

        def destroy(run_dir):
            state = cli.lab.load(run_dir / 'state.json')
            vm_id = state['vm_id']
            self.events.append(('destroy', vm_id))
            if vm_id is None:
                raise cli.lab.ProvisionError('No recorded VM ID; inspect the cloud before cleanup')
            if vm_id in failed_vms:
                if cleanup == 'error':
                    raise cli.lab.ProvisionError('VM termination failed')
                if cleanup == 'interrupt':
                    raise KeyboardInterrupt()
            state['phase'] = 'terminating' if vm_id in failed_vms and cleanup == 'unconfirmed' else 'destroyed'
            cli.lab.save(run_dir / 'state.json', state)

        with patch.object(workflow, 'load_suite', return_value=groups), \
             patch.object(workflow, 'load_group', return_value=(Path('config'), [Path('page-a'), Path('page-b')], True)), \
             patch.object(cli.lab, 'configuration'), \
             patch.object(cli.lab, 'provision', side_effect=provision), \
             patch.object(cli.lab, 'destroy', side_effect=destroy), \
             patch.object(cli, '_capture', side_effect=capture), \
             patch.object(cli, 'load_manifest', return_value={}), \
             patch.object(cli, 'write_qa_report'), \
             redirect_stdout(self.output), redirect_stderr(self.errors):
            return cli._run_suite(args, self.root)

    def summary(self):
        return cli.lab.load(self.run / 'suite.json')

    def test_failed_recipe_abandons_remaining_pages_and_cleans_before_next_group(self):
        self.assertEqual(self.run_pipeline(), 1)
        self.assertEqual(self.events, [('provision', 1001), ('capture', 1001), ('destroy', 1001),
                                      ('provision', 1002), ('capture', 1002), ('capture', 1002), ('destroy', 1002)])
        summary = self.summary()
        self.assertEqual([g['status'] for g in summary['groups']], ['failed', 'complete'])
        self.assertEqual([g['lab_status'] for g in summary['groups']], ['destroyed', 'destroyed'])
        self.assertEqual((summary['completed_groups'], summary['failed_groups'], summary['pending_groups']), (1, 1, 0))
        self.assertEqual(summary['status'], 'failed')
        first = self.run / '01-first'
        saved = cli.lab.load(first / 'workflow.json')
        self.assertEqual(len(saved['pages']), 1)
        self.assertEqual(saved['pages'][0]['status'], 'failed')
        self.assertIn('highlighted element is missing', saved['pages'][0]['error'])
        self.assertIn('highlighted element is missing', summary['groups'][0]['error'])
        self.assertTrue((first / 'screenshots/partial.txt').is_file())
        self.assertIn('1 completed, 1 failed, 0 pending', self.output.getvalue())

    def test_guest_teardown_failure_also_destroys_and_continues(self):
        self.assertEqual(self.run_pipeline(stage='teardown'), 1)
        self.assertEqual(self.events[:4], [('provision', 1001), ('capture', 1001), ('destroy', 1001), ('provision', 1002)])
        self.assertIn('Guest teardown hook 1 failed', self.summary()['groups'][0]['error'])

    def test_provisioning_failure_cleans_the_allocated_vm_before_continuing(self):
        self.assertEqual(self.run_pipeline(stage='provision'), 1)
        self.assertEqual(self.events[:3], [('provision', 1001), ('destroy', 1001), ('provision', 1002)])
        workflow = cli.lab.load(self.run / '01-first/workflow.json')
        self.assertEqual(workflow['pages'], [])
        self.assertEqual(workflow['lab_status'], 'destroyed')
        self.assertIn('Lab provisioning failed', workflow['error'])

    def test_failure_before_allocation_continues_without_destroying_an_unrecorded_vm(self):
        self.assertEqual(self.run_pipeline(stage='connection'), 1)
        self.assertEqual(self.events[:2], [('provision', 1001), ('provision', 1002)])
        self.assertNotIn(('destroy', 1001), self.events)
        self.assertEqual(self.summary()['groups'][0]['lab_status'], 'not-created')

    def test_debug_or_keep_open_retains_the_failed_lab_and_stops(self):
        for flags in ({'debug': True}, {'keep_open': True}):
            with self.subTest(flags=flags), self.assertRaisesRegex(cli.CaptureError, 'highlighted element'):
                self.run_pipeline(**flags)
            self.assertEqual(self.events, [('provision', 1001), ('capture', 1001)])
            self.assertEqual([g['status'] for g in self.summary()['groups']], ['failed', 'pending'])
            self.assertEqual(cli.lab.load(self.run / '01-first/workflow.json')['lab_status'], 'retained')

    def test_failed_or_unconfirmed_destruction_stops_without_a_second_cleanup_attempt(self):
        for cleanup in ('error', 'unconfirmed'):
            with self.subTest(cleanup=cleanup), self.assertRaisesRegex(cli.lab.ProvisionError, 'destruction'):
                self.run_pipeline(cleanup=cleanup)
            self.assertEqual(self.events, [('provision', 1001), ('capture', 1001), ('destroy', 1001)])
            summary = self.summary()
            self.assertEqual([g['status'] for g in summary['groups']], ['failed', 'pending'])
            self.assertEqual(summary['groups'][0]['lab_status'], 'destroy-failed')
            saved = cli.lab.load(self.run / '01-first/workflow.json')
            self.assertEqual(saved['lab_status'], 'destroy-failed')
            self.assertIn('highlighted element', saved['error'])
            self.assertTrue(saved['cleanup_error'])

    def test_ambiguous_allocation_stops_without_allocating_another_vm(self):
        with self.assertRaisesRegex(cli.lab.ProvisionError, 'No recorded VM ID'):
            self.run_pipeline(stage='allocation')
        self.assertEqual(self.events, [('provision', 1001), ('destroy', None)])
        self.assertEqual([g['status'] for g in self.summary()['groups']], ['failed', 'pending'])

    def test_multiple_failed_groups_are_all_attempted_and_counted(self):
        self.assertEqual(self.run_pipeline(failed_vms=(1001, 1002)), 1)
        summary = self.summary()
        self.assertEqual([g['status'] for g in summary['groups']], ['failed', 'failed'])
        self.assertEqual([g['lab_status'] for g in summary['groups']], ['destroyed', 'destroyed'])
        self.assertEqual(summary['failed_groups'], 2)
        self.assertEqual(summary['pending_groups'], 0)

    def test_user_interrupt_stops_without_destroying_or_starting_another_group(self):
        with self.assertRaises(KeyboardInterrupt):
            self.run_pipeline(stage='interrupt')
        self.assertEqual(self.events, [('provision', 1001), ('capture', 1001)])
        self.assertEqual(self.summary()['groups'][1]['status'], 'pending')

    def test_user_interrupt_during_destruction_still_stops_the_pipeline(self):
        with self.assertRaises(KeyboardInterrupt):
            self.run_pipeline(cleanup='interrupt')
        self.assertEqual(self.events, [('provision', 1001), ('capture', 1001), ('destroy', 1001)])
        self.assertEqual(self.summary()['groups'][1]['status'], 'pending')


if __name__ == '__main__':
    unittest.main()
