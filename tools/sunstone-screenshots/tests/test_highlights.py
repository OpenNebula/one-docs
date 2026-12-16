from io import BytesIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock

from PIL import Image

from sunstone_screenshots.capture import CaptureError, _load_recipe, _take_screenshot
from sunstone_screenshots.highlights import render_highlights, validate_highlights
from sunstone_screenshots.manifest import validate_manifest


def image_bytes(size=(100, 80), color='white', mode='RGB', image_format='PNG'):
    output = BytesIO()
    Image.new(mode, size, color).save(output, format=image_format)
    return output.getvalue()


class HighlightTests(unittest.TestCase):
    def render(self, definitions, elements=None, region=None, data=None):
        validate_highlights(definitions)
        result = render_highlights(data or image_bytes(), definitions, elements or {},
                                   region or {'x': 0, 'y': 0, 'width': 100, 'height': 80})
        return Image.open(BytesIO(result))

    def test_pixel_and_percentage_corners_are_equivalent_with_default_red_three_pixel_border(self):
        definitions = [{'x1': 10, 'y1': 8, 'x2': 60, 'y2': 40},
                       {'x1Percent': 10, 'y1Percent': 10, 'x2Percent': 60, 'y2Percent': 50}]
        images = [self.render([item]) for item in definitions]
        self.assertEqual(images[0].tobytes(), images[1].tobytes())
        image = images[0]
        for position in ((10, 20), (11, 20), (12, 20), (59, 20), (40, 8), (40, 39)):
            self.assertEqual(image.getpixel(position), (255, 0, 0))
        for position in ((9, 20), (13, 20), (40, 11), (40, 36), (60, 20)):
            self.assertEqual(image.getpixel(position), (255, 255, 255))

    def test_multiple_boxes_support_independent_colors_and_widths(self):
        image = self.render([{'x1': 10, 'y1': 10, 'x2': 35, 'y2': 40, 'color': '#0088ff', 'width': 5},
                             {'x1': 50, 'y1': 10, 'x2': 90, 'y2': 60, 'color': 'lime', 'width': 1}])
        self.assertEqual(image.getpixel((14, 20)), (0, 136, 255))
        self.assertEqual(image.getpixel((15, 20)), (255, 255, 255))
        self.assertEqual(image.getpixel((50, 20)), (0, 255, 0))
        self.assertEqual(image.getpixel((51, 20)), (255, 255, 255))

    def test_element_box_accounts_for_crop_scale_and_pixel_buffer(self):
        image = self.render([{'selector': '#button', 'buffer': 4}],
                            elements={0: {'x': 60, 'y': 50, 'width': 20, 'height': 10}},
                            region={'x': 50, 'y': 40, 'width': 100, 'height': 60},
                            data=image_bytes((200, 120)))
        self.assertEqual(image.getpixel((16, 25)), (255, 0, 0))
        self.assertEqual(image.getpixel((18, 25)), (255, 0, 0))
        self.assertEqual(image.getpixel((19, 25)), (255, 255, 255))
        self.assertEqual(image.getpixel((63, 25)), (255, 0, 0))

    def test_element_box_uses_independent_buffers_after_crop_and_scaling(self):
        image = self.render([{'selector': '#button', 'buffer': [3, 8, 7, 5]}],
                            elements={0: {'x': 60, 'y': 50, 'width': 20, 'height': 10}},
                            region={'x': 50, 'y': 40, 'width': 100, 'height': 60},
                            data=image_bytes((200, 120)))
        for position in ((15, 25), (30, 17), (67, 25), (30, 46)):
            self.assertEqual(image.getpixel(position), (255, 0, 0))
        for position in ((14, 25), (18, 25), (30, 16), (30, 20), (68, 25), (30, 47)):
            self.assertEqual(image.getpixel(position), (255, 255, 255))

    def test_uniform_buffer_list_matches_single_value_including_fractional_values(self):
        for buffer in (0, 4, 2.5):
            with self.subTest(buffer=buffer):
                elements = {0: {'x': 20, 'y': 20, 'width': 40, 'height': 20}}
                scalar = self.render([{'selector': '#button', 'buffer': buffer}], elements)
                sides = self.render([{'selector': '#button', 'buffer': [buffer] * 4}], elements)
                self.assertEqual(scalar.tobytes(), sides.tobytes())

    def test_full_image_percentage_box_reaches_last_pixel(self):
        image = self.render([{'x1Percent': 0, 'y1Percent': 0, 'x2Percent': 100, 'y2Percent': 100}])
        self.assertEqual(image.getpixel((99, 79)), (255, 0, 0))
        self.assertEqual(image.getpixel((50, 50)), (255, 255, 255))

    def test_outside_parts_are_clipped_without_inventing_an_extra_border(self):
        image = self.render([{'x1': -5, 'y1': 10, 'x2': 20, 'y2': 30}])
        self.assertEqual(image.getpixel((0, 10)), (255, 0, 0))
        self.assertEqual(image.getpixel((0, 20)), (255, 255, 255))
        with self.assertRaisesRegex(ValueError, 'does not intersect'):
            self.render([{'x1': 110, 'y1': 10, 'x2': 120, 'y2': 30}])

    def test_transparency_and_image_dimensions_are_preserved(self):
        image = self.render([{'x1': 10, 'y1': 10, 'x2': 30, 'y2': 30}],
                            data=image_bytes(mode='RGBA', color=(0, 0, 0, 0)))
        self.assertEqual(image.size, (100, 80))
        self.assertEqual(image.getpixel((0, 0)), (0, 0, 0, 0))
        self.assertEqual(image.getpixel((10, 10)), (255, 0, 0, 255))

    def test_jpeg_format_is_preserved(self):
        image = self.render([{'x1': 10, 'y1': 10, 'x2': 30, 'y2': 30}],
                            data=image_bytes(image_format='JPEG'))
        self.assertEqual(image.format, 'JPEG')

    def test_invalid_definitions_are_rejected(self):
        valid = {'x1': 10, 'y1': 10, 'x2': 30, 'y2': 30}
        bad = [None, {}, [None], [{}], [{'x1': 10}],
               [dict(valid, x2=5)], [dict(valid, y1=True)], [dict(valid, y1=float('nan'))],
               [dict(valid, width=0)], [dict(valid, width=2.5)], [dict(valid, width=True)],
               [dict(valid, color='bad-color')], [dict(valid, color=123)], [dict(valid, buffer=4)],
               [dict(valid, selector='#button')], [dict(valid, colour='red')],
               [{'x1Percent': 0, 'y1Percent': 0, 'x2Percent': 101, 'y2Percent': 100}],
               [{'selector': ''}], [{'selector': '#button', 'dataCy': 'button'}],
               [{'selector': '#button', 'buffer': -1}], [{'selector': '#button', 'buffer': '4'}],
               [{'selector': '#button', 'name': 'Button'}], [{'role': 'button', 'exact': 'yes'}]]
        for definitions in bad:
            with self.subTest(definitions=definitions), self.assertRaisesRegex(ValueError, 'highlights'):
                validate_highlights(definitions)

    def test_missing_hidden_or_ambiguous_elements_publish_no_raw_image(self):
        for count, visible in ((0, False), (1, False), (2, True)):
            with self.subTest(count=count, visible=visible), TemporaryDirectory() as tmp:
                page = Mock(viewport_size={'width': 100, 'height': 80})
                page.screenshot.return_value = image_bytes()
                page.locator.return_value.count.return_value = count
                page.locator.return_value.is_visible.return_value = visible
                target = Path(tmp) / 'capture.png'
                with self.assertRaisesRegex(CaptureError, 'exactly one visible element'):
                    _take_screenshot(page, {'highlights': [{'selector': '#button'}]}, target, {})
                self.assertFalse(target.exists())
                self.assertNotIn('path', page.screenshot.call_args.kwargs)

    def test_bad_style_fails_before_screenshot(self):
        page = Mock()
        with self.assertRaisesRegex(CaptureError, 'width'):
            _take_screenshot(page, {'highlights': [{'selector': '#button', 'width': -1}]}, Path('unused.png'), {})
        page.screenshot.assert_not_called()

    def test_recipe_and_offline_manifest_validation_find_bad_highlights(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in ('doc.md', 'image.png'):
                (root / name).write_text('fixture')
            recipe = root / 'recipe.json'
            recipe.write_text(json.dumps({'captures': [{'id': 'button', 'screenshot': {
                'highlights': [{'selector': '#button', 'width': -1}]}}]}))
            manifest = {'version': 1, 'screenshots': [{'id': 'test', 'doc': 'doc.md', 'image': 'image.png',
                         'recipe': 'recipe.json', 'capture': 'button'}]}
            self.assertTrue(any('highlights[1]' in error for error in validate_manifest(manifest, root, root / 'manifest.json')))
            with self.assertRaisesRegex(CaptureError, 'capture button: highlights'):
                _load_recipe(recipe)


if __name__ == '__main__':
    unittest.main()
