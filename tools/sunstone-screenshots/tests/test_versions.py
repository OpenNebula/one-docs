from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import shlex
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from sunstone_screenshots import cli
from sunstone_screenshots.versions import DEFAULT_VERSION, release_directory


ROOT = Path(__file__).resolve().parents[3]


class VersionedReviewTests(unittest.TestCase):
    def test_review_uses_the_selected_release_inventory(self):
        for version in (DEFAULT_VERSION, '7.4.2'):
            with self.subTest(version=version), patch('sunstone_screenshots.review_server.serve_review') as serve:
                serve.return_value = 0
                options = ['--version', version] if version != DEFAULT_VERSION else []
                self.assertEqual(cli.main(['review', '--run-dir', '/tmp/release-review', *options]), 0)
                self.assertEqual(Path(serve.call_args.args[2]), release_directory(ROOT, version) / 'inventory.csv')

    def test_explicit_review_inventory_overrides_the_release(self):
        with patch('sunstone_screenshots.review_server.serve_review') as serve:
            serve.return_value = 0
            self.assertEqual(cli.main(['review', '--run-dir', '/tmp/release-review', '--version', '7.4.2',
                                       '--inventory', '/tmp/custom-inventory.csv']), 0)
            self.assertEqual(serve.call_args.args[2], '/tmp/custom-inventory.csv')

    def test_review_commit_uses_the_maintenance_inventory(self):
        with patch('sunstone_screenshots.review.ReviewSession') as session, redirect_stdout(StringIO()):
            session.return_value.commit.return_value = {'last_commit': {'commit': None}}
            self.assertEqual(cli.main(['review-commit', '--run-dir', '/tmp/release-review',
                                       '--version', '7.4.2', '--message', 'Reviewed screenshots']), 0)
            self.assertEqual(Path(session.call_args.args[2]), release_directory(ROOT, '7.4.2') / 'inventory.csv')

    def test_group_review_command_keeps_its_release_inventory(self):
        for version in ('7.4.2', '7.6.0'):
            with self.subTest(version=version), TemporaryDirectory() as folder:
                group = release_directory(ROOT, version) / 'getting-started/group.json'
                args = SimpleNamespace(group=str(group), run_dir=folder, reuse=False, check=False)
                output = StringIO()
                with patch.object(cli.workflow, 'load_group', return_value=(Path('config'), [], False)), \
                        patch.object(cli.lab, 'provision'), redirect_stdout(output):
                    self.assertEqual(cli._run_group(args, ROOT), 0)
                review = shlex.split(output.getvalue().split('Review images:\n')[1].strip())
                self.assertEqual(Path(review[review.index('--inventory') + 1]),
                                 release_directory(ROOT, version) / 'inventory.csv')
