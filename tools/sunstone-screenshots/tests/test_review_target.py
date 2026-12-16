from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from PIL import Image

from sunstone_screenshots import cli
from sunstone_screenshots import review_git
from sunstone_screenshots.catalogue import build_catalogue
from sunstone_screenshots.review import ReviewError, ReviewSession, digest
from review_fixture import create_review_fixture


class TargetRepositoryTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.folder = Path(self.temp.name)
        self.source = self.folder / 'tool'
        self.source.mkdir()
        self.run = create_review_fixture(self.source)
        self.target = self.folder / 'one docs'
        self.target.mkdir()
        for name in ('assets', 'content'):
            shutil.copytree(self.source / name, self.target / name)
        self.git('init', '-q', '-b', 'screenshot-review')
        self.git('config', 'user.name', 'Screenshot Test')
        self.git('config', 'user.email', 'screenshots@example.invalid')
        self.git('add', '--', 'assets', 'content')
        self.git('commit', '-qm', 'Baseline documentation')

    def git(self, *args):
        return subprocess.check_output(['git', '-C', str(self.target), *args], text=True).strip()

    def session(self):
        return ReviewSession(self.source, self.run, self.source / 'inventory.csv', target_repo=self.target)

    def nominate(self, session, name='changed'):
        item = next(i for i in session.data['comparisons'].values() if i['asset'] == f'assets/images/{name}.png')
        session.nominate(item['id'], True, item['baseline']['sha256'], item['candidate']['sha256'])
        return item

    def test_baselines_and_markdown_order_come_from_target_without_docs_in_tool_repo(self):
        Image.new('RGB', (96, 64), 'navy').save(self.target / 'assets/images/changed.png')
        (self.target / 'content/first.md').write_text(
            '# Sunstone\n![Resized](/images/resized.png)\n![Changed](/images/changed.png)\n![Same](/images/same.png)\n')
        self.git('add', '--', 'assets', 'content')
        self.git('commit', '-qm', 'Different documentation branch')
        shutil.rmtree(self.source / 'assets')
        shutil.rmtree(self.source / 'content')
        session = self.session()
        item = self.nominate(session)
        self.assertEqual(item['baseline']['sha256'], digest(self.target / item['asset']))
        self.assertEqual(session.image_path(item['id'], 'baseline'), self.target / item['asset'])
        self.assertEqual(session.image_path(item['id'], 'candidate'), self.run / 'screenshots' / item['asset'])
        first = session.data['documents'][0]
        self.assertTrue(first['exists'])
        self.assertEqual([session.data['comparisons'][r['id']]['asset'] for r in first['images']],
                         ['assets/images/resized.png', 'assets/images/changed.png', 'assets/images/same.png'])
        self.assertEqual(session.data['target']['branch'], 'screenshot-review')

    def test_commit_updates_only_selected_images_in_target_and_preserves_other_changes(self):
        source_before = (self.source / 'assets/images/changed.png').read_bytes()
        (self.target / 'unrelated.txt').write_text('already staged')
        self.git('add', '--', 'unrelated.txt')
        (self.target / 'content/first.md').write_text('unstaged user documentation edit')
        staged_before = self.git('diff', '--cached', '--binary')
        session = self.session()
        for name in ('changed', 'resized', 'same'):
            self.nominate(session, name)
        message = 'docs: replace selected images\n\nOnly the reviewed batch.'
        result = session.commit(message)
        commit = result['last_commit']
        self.assertEqual(commit['commit'], self.git('rev-parse', 'HEAD'))
        self.assertEqual(commit['branch'], 'screenshot-review')
        self.assertEqual(commit['repository'], str(self.target))
        self.assertEqual(set(self.git('diff-tree', '--no-commit-id', '--name-only', '-r', 'HEAD').splitlines()),
                         {'assets/images/changed.png', 'assets/images/resized.png'})
        self.assertEqual(self.git('log', '-1', '--format=%B'), message)
        self.assertEqual(self.git('diff', '--cached', '--binary'), staged_before)
        self.assertEqual((self.target / 'content/first.md').read_text(), 'unstaged user documentation edit')
        self.assertEqual((self.source / 'assets/images/changed.png').read_bytes(), source_before)
        for name in ('changed', 'resized'):
            relative = f'assets/images/{name}.png'
            self.assertEqual((self.target / relative).read_bytes(), (self.run / 'screenshots' / relative).read_bytes())
        self.assertEqual(result['selected'], [])
        self.assertEqual(commit['unchanged'], 1)
        self.assertEqual(json.loads(session.selection_file.read_text())['target'],
                         dict(path=str(self.target), branch='screenshot-review'))

    def test_cli_uses_the_same_target_and_saved_selections_as_ui(self):
        session = self.session()
        self.nominate(session)
        output = StringIO()
        with redirect_stdout(output):
            status = cli.main(['--repo-root', str(self.source), 'review-commit', '--run-dir', str(self.run),
                               '--inventory', str(self.source / 'inventory.csv'), '--target-repo', str(self.target),
                               '--message', 'docs: CLI image batch'])
        self.assertEqual(status, 0)
        self.assertEqual(self.git('log', '-1', '--format=%s'), 'docs: CLI image batch')
        self.assertIn(str(self.target), output.getvalue())
        self.assertEqual(self.session().view()['selected'], [])

    def test_review_cli_forwards_target_argument_to_server(self):
        with patch('sunstone_screenshots.review_server.serve_review', return_value=0) as server:
            self.assertEqual(cli.main(['--repo-root', str(self.source), 'review', '--run-dir', str(self.run),
                                       '--target-repo', str(self.target), '--no-browser']), 0)
        self.assertEqual(server.call_args.kwargs['target_repo'], str(self.target))

    def test_failed_commit_restores_images_and_preserves_index_and_selections(self):
        (self.target / 'unrelated.txt').write_text('staged')
        self.git('add', '--', 'unrelated.txt')
        staged_before = self.git('diff', '--cached', '--binary')
        hook = self.target / '.git/hooks/pre-commit'
        hook.write_text('#!/bin/sh\necho "test commit hook failure" >&2\nexit 1\n')
        hook.chmod(0o700)
        session = self.session()
        item = self.nominate(session)
        head = self.git('rev-parse', 'HEAD')
        with self.assertRaisesRegex(ReviewError, 'test commit hook failure'):
            session.commit('docs: rejected batch')
        self.assertEqual(self.git('rev-parse', 'HEAD'), head)
        self.assertEqual(digest(self.target / item['asset']), item['baseline']['sha256'])
        self.assertEqual(self.git('diff', '--cached', '--binary'), staged_before)
        self.assertIn(item['id'], session.view()['selected'])
        self.assertFalse(list((self.target / 'assets/images').glob('.screenshot-*')))

    def test_changed_candidate_or_baseline_is_not_applied(self):
        for side in ('candidate', 'baseline'):
            with self.subTest(side=side):
                session = self.session()
                item = self.nominate(session)
                path = session.image_path(item['id'], side)
                before = path.read_bytes()
                Image.new('RGB', (96, 64), 'black').save(path)
                with self.assertRaisesRegex(ReviewError, 'changed'):
                    session.commit('docs: stale selection')
                path.write_bytes(before)
        self.assertEqual(self.git('log', '-1', '--format=%s'), 'Baseline documentation')

    def test_uncommitted_selected_image_is_not_overwritten(self):
        image = self.target / 'assets/images/changed.png'
        Image.new('RGB', (96, 64), 'blue').save(image)
        session = self.session()
        item = self.nominate(session)
        with self.assertRaisesRegex(ReviewError, 'uncommitted changes'):
            session.commit('docs: image batch')
        self.assertEqual(digest(image), item['baseline']['sha256'])

    def test_branch_changes_are_rejected_and_selections_are_separate_for_each_target_branch(self):
        session = self.session()
        self.nominate(session)
        self.git('checkout', '-qb', 'another-branch')
        with self.assertRaisesRegex(ReviewError, 'branch changed'):
            session.commit('docs: wrong branch')
        other = self.session()
        self.assertNotEqual(other.selection_file, session.selection_file)
        self.assertEqual(other.view()['selected'], [])
        self.git('checkout', '-q', 'screenshot-review')
        self.assertEqual(len(self.session().view()['selected']), 1)

    def test_detached_head_can_be_compared_but_not_committed(self):
        self.git('checkout', '-q', '--detach', 'HEAD')
        session = self.session()
        self.nominate(session)
        self.assertFalse(session.data['target']['can_commit'])
        with self.assertRaisesRegex(ReviewError, 'Check out a branch'):
            session.commit('docs: detached batch')

    def test_selections_are_separate_for_distinct_clones_on_the_same_branch(self):
        session = self.session()
        self.nominate(session)
        other = self.folder / 'another clone'
        shutil.copytree(self.target, other)
        separate = ReviewSession(self.source, self.run, self.source / 'inventory.csv', target_repo=other)
        self.assertNotEqual(separate.selection_file, session.selection_file)
        self.assertEqual(separate.view()['selected'], [])

    def test_image_replaced_by_a_symlink_after_approval_is_rejected(self):
        session = self.session()
        item = self.nominate(session)
        path = self.target / item['asset']
        alias = path.with_name('alias.png')
        shutil.copy2(path, alias)
        path.unlink()
        path.symlink_to(alias.name)
        with self.assertRaisesRegex(ReviewError, 'symbolic links'):
            session.commit('docs: symlink batch')
        self.assertTrue(path.is_symlink())

    def test_checkout_change_during_commit_keeps_originals_for_recovery(self):
        session = self.session()
        item = self.nominate(session)
        original_git = review_git.git
        def change_branch(root, *args, **kwargs):
            if args[0] == 'commit':
                original_git(root, 'checkout', '-qb', 'concurrent-checkout')
                raise ReviewError('Simulated concurrent checkout')
            return original_git(root, *args, **kwargs)
        with patch.object(review_git, 'git', side_effect=change_branch), \
             self.assertRaisesRegex(ReviewError, 'Original images are saved'):
            session.commit('docs: interrupted batch')
        recovery = next(session.directory.glob('commit-recovery-*'))
        self.assertEqual(digest(recovery / '0'), item['baseline']['sha256'])
        self.assertEqual(json.loads((recovery / 'images.json').read_text()), {'0': item['asset']})
        self.assertTrue(json.loads(session.selection_file.read_text())['selections'])

    def test_identical_images_do_not_create_empty_commits(self):
        session = self.session()
        self.nominate(session, 'same')
        head = self.git('rev-parse', 'HEAD')
        result = session.commit('docs: unchanged batch')
        self.assertIsNone(result['last_commit']['commit'])
        self.assertEqual(self.git('rev-parse', 'HEAD'), head)
        self.assertEqual(result['selected'], [])

    def test_target_paths_do_not_allow_metadata_to_escape_the_tool_repository(self):
        (self.target / 'recipe.json').write_text('{"captures": []}')
        manifest = self.source / 'first.json'
        data = json.loads(manifest.read_text())
        data['screenshots'][0]['recipe'] = '../one docs/recipe.json'
        manifest.write_text(json.dumps(data))
        catalogue = build_catalogue(self.source / 'inventory.csv', self.source, documentation_root=self.target)
        self.assertIn('path.outside-repository', {d['code'] for d in catalogue['diagnostics']})


if __name__ == '__main__':
    unittest.main()
