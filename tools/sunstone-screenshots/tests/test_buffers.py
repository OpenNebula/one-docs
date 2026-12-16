import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock

from sunstone_screenshots.capture import CaptureError, _load_recipe, _take_screenshot
from sunstone_screenshots.manifest import validate_manifest


class BufferValidationTests(unittest.TestCase):
    def options(self, buffer):
        return ({'selector': '#panel', 'buffer': buffer},
                {'highlights': [{'selector': '#button', 'buffer': buffer}]})

    def fixture(self, root, options):
        for name in ('doc.md', 'image.png'):
            (root / name).write_text('fixture')
        recipe = root / 'recipe.json'
        recipe.write_text(json.dumps({'captures': [{'id': 'button', 'screenshot': options}]}))
        manifest = {'version': 1, 'screenshots': [{'id': 'test', 'doc': 'doc.md', 'image': 'image.png',
                     'recipe': 'recipe.json', 'capture': 'button'}]}
        return recipe, manifest

    def test_scalar_and_four_sided_buffers_pass_recipe_and_offline_validation(self):
        for buffer in (0, 6, 2.5, [15, 80, 15, 15], [0, 0, 0, 0], [0, 1.5, 2, 0]):
            for options in self.options(buffer):
                with self.subTest(options=options), TemporaryDirectory() as tmp:
                    root = Path(tmp)
                    recipe, manifest = self.fixture(root, options)
                    self.assertEqual(_load_recipe(recipe)['captures'][0]['screenshot'], options)
                    self.assertEqual(validate_manifest(manifest, root, root / 'manifest.json'), [])

    def test_bad_buffers_fail_offline_and_before_any_browser_capture(self):
        invalid = (-1, True, None, '4', {}, [], [1], [1, 2], [1, 2, 3], [1, 2, 3, 4, 5],
                   [1, 2, -3, 4], [1, 2, True, 4], [1, '2', 3, 4], [[1], 2, 3, 4],
                   float('nan'), float('inf'), [1, 2, float('nan'), 4], [1, 2, float('inf'), 4])
        for buffer in invalid:
            for options in self.options(buffer):
                with self.subTest(options=options), TemporaryDirectory() as tmp:
                    root = Path(tmp)
                    recipe, manifest = self.fixture(root, options)
                    self.assertTrue(any('buffer' in error for error in
                                        validate_manifest(manifest, root, root / 'manifest.json')))
                    with self.assertRaisesRegex(CaptureError, 'capture button: .*buffer'):
                        _load_recipe(recipe)
                    page = Mock()
                    with self.assertRaisesRegex(CaptureError, 'buffer'):
                        _take_screenshot(page, options, root / 'capture.png', {})
                    page.screenshot.assert_not_called()
                    page.locator.assert_not_called()
                    self.assertFalse((root / 'capture.png').exists())


if __name__ == '__main__':
    unittest.main()
