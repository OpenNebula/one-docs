from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from sunstone_screenshots import cli, workflow
from sunstone_screenshots.capture import CaptureError


class GroupRecipeSelectionTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.group = self.root / 'group.json'
        self.config = self.root / 'provision.json'
        self.run = self.root / 'run'
        self.recipes = [self.root / name for name in ('recipes/alpha.json', 'recipes/beta.json', 'recipes/nested/gamma.json')]
        for path in self.recipes:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text('{}')
        self.manifests = []
        for name, shots in [('first', [('alpha', 0), ('beta.first', 1)]),
                            ('second', [('beta.second', 1)]), ('third', [('gamma', 2)])]:
            path = self.root / (name + '.json')
            path.write_text(json.dumps({'version': 1, 'screenshots': [
                {'id': identity, 'recipe': str(self.recipes[index].relative_to(self.root))}
                for identity, index in shots]}))
            self.manifests.append(path)
        self.stdout, self.stderr = StringIO(), StringIO()
        self.captures, self.reports = [], []
        patches = [
            patch.object(workflow, 'load_group', return_value=(self.config, self.manifests, True)),
            patch.object(cli.lab, 'provision', side_effect=lambda *args: self.run.mkdir()),
            patch.object(cli.lab, 'destroy'),
            patch.object(cli, '_capture', side_effect=self.capture),
            patch.object(cli, 'write_qa_report', side_effect=lambda manifest, root, output, report:
                         self.reports.append((manifest, report))),
        ]
        for item in patches:
            item.start()
            self.addCleanup(item.stop)

    def capture(self, args, root):
        self.captures.append((Path(args.manifest).name, args.ids, args.skip_hooks))
        return 0

    def execute(self, *options):
        with redirect_stdout(self.stdout), redirect_stderr(self.stderr):
            return cli.main(['--repo-root', str(self.root), 'run-group', str(self.group),
                             '--run-dir', str(self.run), *options])

    def test_recipe_names_and_paths_select_all_references_to_the_same_recipe(self):
        for value in ('beta', 'beta.json', './beta.json', 'recipes/beta', 'recipes/beta.json', str(self.recipes[1])):
            with self.subTest(value=value):
                selection = workflow.select_group_recipes(self.group, self.manifests, [value])
                self.assertEqual(selection, {self.manifests[0]: ['beta.first'], self.manifests[1]: ['beta.second']})

    def test_selected_recipes_preserve_group_order_and_filter_each_report(self):
        self.assertEqual(self.execute('--recipe', 'gamma', '--recipe', 'beta', '--skip-hooks'), 0)
        self.assertEqual(self.captures, [('first.json', ['beta.first'], True),
                                        ('second.json', ['beta.second'], True), ('third.json', ['gamma'], True)])
        self.assertEqual([[shot['id'] for shot in manifest['screenshots']] for manifest, _ in self.reports],
                         [['beta.first'], ['beta.second'], ['gamma']])
        cli.lab.destroy.assert_not_called()
        summary = cli.lab.load(self.run / 'workflow.json')
        self.assertEqual(summary['lab_status'], 'retained')
        self.assertIn('Review images:', self.stdout.getvalue())

    def test_single_recipe_skips_other_pages_and_keeps_original_report_number(self):
        self.assertEqual(self.execute('--recipe', 'gamma'), 0)
        self.assertEqual(self.captures, [('third.json', ['gamma'], False)])
        self.assertEqual(self.reports[0][1].name, '003.html')
        self.assertEqual([Path(page['manifest']).name for page in cli.lab.load(self.run / 'workflow.json')['pages']],
                         ['third.json'])
        cli.lab.destroy.assert_not_called()

    def test_unknown_recipe_stops_before_provision_and_lists_choices(self):
        self.assertEqual(self.execute('--recipe', 'typo'), 1)
        cli.lab.provision.assert_not_called()
        self.assertFalse(self.run.exists())
        self.assertIn('Unknown recipe', self.stderr.getvalue())
        self.assertIn('recipes/beta.json', self.stderr.getvalue())

    def test_ambiguous_basename_requires_a_specific_path(self):
        path = self.manifests[-1]
        data = json.loads(path.read_text())
        data['screenshots'][0]['recipe'] = 'another/beta.json'
        path.write_text(json.dumps(data))
        self.assertEqual(self.execute('--recipe', 'beta'), 1)
        cli.lab.provision.assert_not_called()
        self.assertIn('Ambiguous recipe', self.stderr.getvalue())
        self.assertEqual(workflow.select_group_recipes(self.group, self.manifests, ['recipes/beta.json']),
                         {self.manifests[0]: ['beta.first'], self.manifests[1]: ['beta.second']})

    def test_selection_check_is_offline_and_reports_selected_page_count(self):
        self.assertEqual(self.execute('--recipe', 'gamma', '--check'), 0)
        self.assertIn('1 page manifests; retain lab', self.stdout.getvalue())
        cli.lab.provision.assert_not_called()
        self.assertFalse(self.run.exists())

    def test_selected_recipe_failure_keeps_the_lab(self):
        cli._capture.side_effect = CaptureError('recipe failed')
        self.assertEqual(self.execute('--recipe', 'gamma'), 1)
        cli.lab.destroy.assert_not_called()
        summary = cli.lab.load(self.run / 'workflow.json')
        self.assertEqual(summary['pages'][0]['status'], 'failed')
        self.assertEqual(summary['lab_status'], 'retained')

    def test_reuse_with_selection_does_not_provision_or_destroy(self):
        self.run.mkdir()
        (self.run / 'state.json').write_text(json.dumps({'phase': 'ready', 'config': {'provision_mode': 'preinstalled'}}))
        with patch.object(cli.lab, 'configuration', return_value={'provision_mode': 'preinstalled'}):
            self.assertEqual(self.execute('--reuse', '--recipe', 'gamma', '--skip-hooks'), 0)
        cli.lab.provision.assert_not_called()
        cli.lab.destroy.assert_not_called()

    def test_default_still_runs_every_page_and_destroys_after_success(self):
        self.assertEqual(self.execute(), 0)
        self.assertEqual(self.captures, [('first.json', None, False), ('second.json', None, False), ('third.json', None, False)])
        cli.lab.destroy.assert_called_once_with(self.run)


if __name__ == '__main__':
    unittest.main()
