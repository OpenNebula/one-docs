import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from PIL import Image

from sunstone_screenshots.capture import CaptureError, _take_screenshot


HTML = '''<!doctype html><style>
    body { margin:0; width:320px; height:1000px; background:white }
    #panel { position:absolute; left:40px; top:50px; width:220px; height:150px; background:white }
    #button { position:absolute; left:70px; top:90px; width:80px; height:30px; background:#ddd }
    #secret { position:absolute; left:160px; top:100px; width:60px; height:20px; background:black; color:white }
    #far-panel { position:absolute; left:40px; top:600px; width:220px; height:150px; background:white }
    #far-button { position:absolute; left:30px; top:40px; width:80px; height:30px; background:#ddd }
    #hidden { display:none }
</style><div id="panel"></div><div id="button" data-cy="button" role="button" aria-label="Save">Save</div>
<div id="secret">SECRET</div><div id="far-panel"><div id="far-button">Save</div></div><div id="hidden">Hidden</div>'''


@unittest.skipUnless(os.environ.get('SUNSTONE_SCREENSHOTS_BROWSER_TESTS') == '1',
                     'Set SUNSTONE_SCREENSHOTS_BROWSER_TESTS=1 for local Chromium highlight tests.')
class HighlightBrowserTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from playwright.sync_api import sync_playwright
        cls.playwright = sync_playwright().start()
        cls.browser = cls.playwright.chromium.launch(headless=True)

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.playwright.stop()

    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.target = Path(self.temp.name) / 'capture.png'
        self.page = self.browser.new_page(viewport={'width': 320, 'height': 240})
        self.addCleanup(self.page.close)
        self.page.set_content(HTML)

    def test_pixel_and_percentage_boxes_are_relative_to_final_crop(self):
        options = {'clip': {'left': 40, 'top': 50, 'right': 260, 'bottom': 200}, 'highlights': [
            {'x1': 10, 'y1': 10, 'x2': 40, 'y2': 30},
            {'x1Percent': 50, 'y1Percent': 10, 'x2Percent': 90, 'y2Percent': 30, 'color': '#0088ff', 'width': 5}]}
        _take_screenshot(self.page, options, self.target, {})
        with Image.open(self.target) as image:
            self.assertEqual(image.size, (220, 150))
            self.assertEqual(image.getpixel((10, 20)), (255, 0, 0))
            self.assertEqual(image.getpixel((114, 20)), (0, 136, 255))
            self.assertEqual(image.getpixel((115, 20)), (255, 255, 255))

    def test_element_buffer_works_with_viewport_crop_element_and_buffered_element_captures(self):
        cases = [({}, (66, 86)),
                 ({'clip': {'left': 40, 'top': 50, 'right': 260, 'bottom': 200}}, (26, 36)),
                 ({'selector': '#panel'}, (26, 36)),
                 ({'selector': '#panel', 'buffer': 10}, (36, 46))]
        for options, corner in cases:
            with self.subTest(options=options):
                _take_screenshot(self.page, dict(options, highlights=[{'selector': '#button', 'buffer': 4}]), self.target, {})
                with Image.open(self.target) as image:
                    self.assertEqual(image.getpixel(corner), (255, 0, 0))
                    self.assertEqual(image.getpixel((corner[0] + 2, corner[1] + 10)), (255, 0, 0))
                    self.assertEqual(image.getpixel((corner[0] + 3, corner[1] + 10)), (255, 255, 255))

    def test_element_capture_scrolls_without_misplacing_highlights(self):
        _take_screenshot(self.page, {'selector': '#far-panel', 'highlights': [
            {'selector': '#far-button', 'buffer': 4}]}, self.target, {})
        with Image.open(self.target) as image:
            self.assertEqual(image.size, (220, 150))
            self.assertEqual(image.getpixel((26, 36)), (255, 0, 0))

    def test_full_page_after_scrolling_uses_document_position(self):
        self.page.evaluate('scrollTo(0,500)')
        _take_screenshot(self.page, {'fullPage': True, 'highlights': [
            {'selector': '#far-button', 'buffer': 4}]}, self.target, {})
        with Image.open(self.target) as image:
            self.assertEqual(image.size, (320, 1000))
            self.assertEqual(image.getpixel((66, 636)), (255, 0, 0))

    def test_device_scale_keeps_outline_width_and_buffer_in_output_pixels(self):
        page = self.browser.new_page(viewport={'width': 320, 'height': 240}, device_scale_factor=2)
        try:
            page.set_content(HTML)
            _take_screenshot(page, {'highlights': [{'dataCy': 'button', 'buffer': 4}]}, self.target, {})
            with Image.open(self.target) as image:
                self.assertEqual(image.size, (640, 480))
                for x in (136, 137, 138):
                    self.assertEqual(image.getpixel((x, 200)), (255, 0, 0))
                self.assertEqual(image.getpixel((139, 200)), (255, 255, 255))
        finally:
            page.close()

    def test_masks_remain_redacted_and_page_dom_is_unchanged(self):
        before = self.page.content()
        _take_screenshot(self.page, {'maskSelectors': ['#secret'], 'highlights': [
            {'selector': '#secret', 'buffer': 4}, {'role': 'button', 'name': 'Save', 'exact': True}]}, self.target, {})
        with Image.open(self.target) as image:
            self.assertEqual(image.getpixel((170, 110)), (220, 229, 231))
            self.assertEqual(image.getpixel((156, 110)), (255, 0, 0))
        self.assertEqual(self.page.content(), before)

    def test_locator_variables_expand_and_bad_targets_leave_no_image(self):
        _take_screenshot(self.page, {'highlights': [{'selector': '${BUTTON}'}]}, self.target, {'BUTTON': '#button'})
        self.target.unlink()
        for selector in ('#missing', '#hidden', 'div'):
            with self.subTest(selector=selector), self.assertRaisesRegex(CaptureError, 'exactly one visible element'):
                _take_screenshot(self.page, {'highlights': [{'selector': selector}]}, self.target, {})
            self.assertFalse(self.target.exists())


if __name__ == '__main__':
    unittest.main()
