import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
import threading
import unittest
from unittest.mock import Mock
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from sunstone_screenshots.review import ReviewSession
from sunstone_screenshots.review_server import make_server, UI_DIRECTORY
from review_fixture import create_review_fixture


ENABLED = (os.environ.get('SUNSTONE_SCREENSHOTS_BROWSER_TESTS') == '1'
           and importlib.util.find_spec('skimage') is not None)


@unittest.skipUnless(ENABLED, 'Set SUNSTONE_SCREENSHOTS_BROWSER_TESTS=1 and install review dependencies.')
class ReviewHTTPTests(unittest.TestCase):
    def setUp(self):
        if not (UI_DIRECTORY / 'index.html').exists():
            self.skipTest('Build review-ui first.')
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.run = create_review_fixture(self.root)
        self.session = ReviewSession(self.root, self.run, self.root / 'inventory.csv')
        self.server = make_server(self.session, port=0)
        self.worker = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.worker.start()
        self.addCleanup(self.stop_server)
        self.url = f'http://127.0.0.1:{self.server.server_port}'

    def stop_server(self):
        self.server.shutdown()
        self.server.server_close()
        self.worker.join()

    def request(self, path, payload=None, headers=None):
        request = Request(self.url + path, headers=headers or {},
                          data=json.dumps(payload).encode() if payload is not None else None)
        try:
            with urlopen(request, timeout=10) as response:
                return response.status, response.read(), response.headers
        except HTTPError as response:
            return response.code, response.read(), response.headers

    def test_http_api_serves_only_registered_images_and_rejects_cross_origin_writes(self):
        status, body, _ = self.request('/api/review')
        self.assertEqual(status, 200)
        data = json.loads(body)
        item = next(i for i in data['comparisons'].values() if i['can_substitute'])
        payload = dict(id=item['id'], selected=True, baseline_sha256=item['baseline']['sha256'], candidate_sha256=item['candidate']['sha256'])
        self.assertEqual(self.request('/api/substitutions', payload, {'Content-Type': 'application/json'})[0], 403)
        headers = {'Content-Type': 'application/json', 'X-Review-Token': data['csrf_token']}
        self.assertEqual(self.request('/api/substitutions', payload, dict(headers, Origin='https://untrusted.example'))[0], 403)
        self.assertEqual(self.request('/api/review', headers={'Host': 'untrusted.example'})[0], 421)
        self.assertEqual(self.request('/api/substitutions', payload, headers)[0], 200)
        status, image, image_headers = self.request(f"/api/images/{item['id']}/baseline?thumbnail=1")
        self.assertEqual(status, 200)
        self.assertTrue(image.startswith(b'\x89PNG'))
        self.assertEqual(image_headers['Content-Type'], 'image/png')
        self.assertNotEqual(self.request('/api/images/unknown/baseline')[0], 200)
        self.assertNotEqual(self.request('/../inventory.csv')[0], 200)
        self.assertNotEqual(self.request('/state.json')[0], 200)
        status, exported, _ = self.request('/api/substitutions')
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(exported)['selections'][0]['asset'], item['asset'])

    def test_cancelled_image_responses_do_not_attempt_an_error_response(self):
        handler = object.__new__(self.server.RequestHandlerClass)
        for error in (BrokenPipeError, ConnectionResetError):
            with self.subTest(error=error.__name__):
                handler.write_response = Mock(side_effect=error())
                handler.close_connection = False
                handler.send_bytes(200, b'png', 'image/png')
                handler.write_response.assert_called_once()
                self.assertTrue(handler.close_connection)


@unittest.skipUnless(ENABLED, 'Set SUNSTONE_SCREENSHOTS_BROWSER_TESTS=1 and install review dependencies.')
class ReviewBrowserTests(ReviewHTTPTests):
    def test_selected_images_are_committed_to_target_clone_from_mobile_ui(self):
        from playwright.sync_api import sync_playwright, expect
        target = self.root / 'one docs'
        target.mkdir()
        for name in ('assets', 'content'):
            shutil.copytree(self.root / name, target / name)
        def git(*args):
            return subprocess.check_output(['git', '-C', str(target), *args], text=True).strip()
        git('init', '-q', '-b', 'reviewed-images')
        git('config', 'user.name', 'Screenshot Test')
        git('config', 'user.email', 'screenshots@example.invalid')
        git('add', '--', 'assets', 'content')
        git('commit', '-qm', 'Baseline')
        self.stop_server()
        self.session = ReviewSession(self.root, self.run, self.root / 'inventory.csv', target_repo=target)
        self.server = make_server(self.session, port=0)
        self.worker = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.worker.start()
        self.url = f'http://127.0.0.1:{self.server.server_port}'
        self.assertEqual(self.request('/api/commit', {'message': 'unauthorized'})[0], 403)
        source_before = (self.root / 'assets/images/changed.png').read_bytes()
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=True)
            try:
                page = browser.new_page(viewport={'width': 390, 'height': 844})
                errors = []
                page.on('pageerror', lambda error: errors.append(str(error)))
                page.goto(self.url)
                page.get_by_role('link', name='Sunstone first', exact=True).click()
                row = page.locator('.image-row').nth(1)
                row.get_by_role('button', name='Substitute', exact=True).click()
                page.get_by_role('button', name='Commit selected images', exact=True).click()
                dialog = page.get_by_role('dialog', name='Commit selected images', exact=True)
                expect(dialog.get_by_text(str(target), exact=True)).to_be_visible()
                expect(dialog.get_by_text('reviewed-images', exact=True)).to_be_visible()
                expect(dialog.get_by_text('assets/images/changed.png', exact=True)).to_be_visible()
                self.assertTrue(page.evaluate("document.querySelector('.commit-dialog').scrollWidth <= document.querySelector('.commit-dialog').clientWidth"))
                dialog.get_by_label('Commit message', exact=True).fill('docs: reviewed screenshot batch')
                dialog.get_by_role('button', name='Commit 1 image', exact=True).click()
                expect(dialog).to_have_count(0)
                expect(page.get_by_role('status')).to_contain_text('Committed 1 image to reviewed-images')
                self.assertEqual(git('diff-tree', '--no-commit-id', '--name-only', '-r', 'HEAD'), 'assets/images/changed.png')
                self.assertEqual(git('log', '-1', '--format=%s'), 'docs: reviewed screenshot batch')
                self.assertEqual((self.root / 'assets/images/changed.png').read_bytes(), source_before)
                self.assertEqual(self.session.view()['selected'], [])
                self.assertEqual(errors, [])
                self.assertTrue(page.evaluate('document.documentElement.scrollWidth <= innerWidth'))
            finally:
                browser.close()

    def open_measurement(self, page, title='Sunstone same', document='Sunstone first'):
        from playwright.sync_api import expect
        page.goto(self.url)
        page.get_by_role('link', name=document, exact=True).click()
        page.get_by_role('button', name='Enlarge ' + title, exact=True).click()
        dialog = page.get_by_role('dialog')
        dialog.get_by_role('button', name='Measure box', exact=True).click()
        expect(dialog.get_by_role('region', name='Image box coordinates')).to_be_visible()
        return dialog

    def draw_box(self, page, layer, start, end):
        bounds = layer.bounding_box()
        page.mouse.move(bounds['x'] + bounds['width'] * start[0], bounds['y'] + bounds['height'] * start[1])
        page.mouse.down()
        page.mouse.move(bounds['x'] + bounds['width'] * end[0], bounds['y'] + bounds['height'] * end[1], steps=5)
        page.mouse.up()

    def test_measurement_fit_reverse_drag_and_recipe_copy_formats(self):
        from playwright.sync_api import sync_playwright, expect
        from sunstone_screenshots.capture import _clip_from_options
        from sunstone_screenshots.highlights import validate_highlights
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=True)
            try:
                page = browser.new_page(viewport={'width': 1440, 'height': 1000}, device_scale_factor=2)
                page.add_init_script("Object.defineProperty(navigator, 'clipboard', {value: {writeText: async value => { window.copiedText = value; }}})")
                errors = []
                page.on('pageerror', lambda error: errors.append(str(error)))
                dialog = self.open_measurement(page)
                layer = dialog.get_by_role('group', name='Measure Replacement: assets/images/same.png', exact=True)
                expect(layer).to_be_visible()
                # The image element fills its pane, but only its painted image is selectable.
                image_bounds = dialog.locator('.image-pane').last.locator('img').bounding_box()
                bounds = layer.bounding_box()
                self.assertLess(bounds['height'], image_bounds['height'])
                self.draw_box(page, layer, (0.75, 0.75), (0.25, 0.25))
                pixels = dialog.get_by_role('textbox', name='Clip pixels JSON', exact=True)
                expect(pixels).to_have_value(json.dumps({'clip': {'left': 24, 'top': 16, 'right': 72, 'bottom': 48}}, indent=2))
                percentages = json.loads(dialog.get_by_role('textbox', name='Clip percentages JSON').input_value())
                self.assertEqual(percentages, {'clip': {'leftPercent': 25, 'topPercent': 25, 'rightPercent': 75, 'bottomPercent': 75}})
                self.assertEqual(_clip_from_options(type('Page', (), {'viewport_size': {'width': 96, 'height': 64}})(), percentages),
                                 dict(x=24, y=16, width=48, height=32))
                for label in ('Highlight pixels JSON', 'Highlight percentages JSON'):
                    validate_highlights(json.loads(dialog.get_by_role('textbox', name=label).input_value())['highlights'])
                for label in ('Clip pixels', 'Clip percentages', 'Highlight pixels', 'Highlight percentages'):
                    dialog.get_by_role('button', name='Copy ' + label.lower(), exact=True).click()
                    expected = dialog.get_by_role('textbox', name=label + ' JSON').input_value()
                    expect(page.locator('body')).to_be_visible()
                    self.assertEqual(page.evaluate('window.copiedText'), expected)
                pixels.focus()
                page.keyboard.press('ArrowRight')
                expect(dialog.get_by_role('heading', name='Sunstone same', exact=True)).to_be_visible()
                self.assertEqual(errors, [])
            finally:
                browser.close()

    def test_measurement_zoom_scroll_clamping_and_clear(self):
        from PIL import Image
        from playwright.sync_api import sync_playwright, expect
        # A large replacement exercises scrolling and differing source dimensions.
        Image.new('RGB', (1600, 900), 'white').save(self.run / 'screenshots/assets/images/same.png')
        self.session.refresh()
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=True)
            try:
                page = browser.new_page(viewport={'width': 1440, 'height': 1000})
                dialog = self.open_measurement(page)
                dialog.get_by_role('button', name='Fit', exact=True).click()  # 100%.
                pane = dialog.locator('.image-pane').last.locator('.pane-body')
                pane.evaluate('(element) => { element.scrollLeft = 300; element.scrollTop = 100; }')
                layer = dialog.get_by_role('group', name='Measure Replacement: assets/images/same.png', exact=True)
                bounds = layer.bounding_box()
                page.mouse.move(bounds['x'] + 400, bounds['y'] + 200)
                page.mouse.down()
                page.mouse.move(bounds['x'] + 600, bounds['y'] + 400, steps=4)
                page.mouse.up()
                field = dialog.get_by_role('textbox', name='Clip pixels JSON')
                expect(field).to_have_value(json.dumps({'clip': {'left': 400, 'top': 200, 'right': 600, 'bottom': 400}}, indent=2))
                # Changing zoom keeps coordinates in original image pixels.
                dialog.get_by_role('button', name='Zoom in', exact=True).click()
                expect(dialog.get_by_role('button', name='125%', exact=True)).to_be_visible()
                expect(field).to_have_value(json.dumps({'clip': {'left': 400, 'top': 200, 'right': 600, 'bottom': 400}}, indent=2))
                dialog.get_by_role('button', name='Fit images', exact=True).click()
                self.draw_box(page, layer, (0.5, 0.5), (-0.2, -0.2))
                expect(field).to_have_value(json.dumps({'clip': {'left': 0, 'top': 0, 'right': 800, 'bottom': 450}}, indent=2))
                dialog.get_by_role('button', name='Clear box', exact=True).click()
                expect(dialog.get_by_role('textbox', name='Clip pixels JSON')).to_have_count(0)
                expect(dialog.locator('.image-measure-box')).to_have_count(0)
            finally:
                browser.close()

    def test_measurement_resets_on_navigation_and_refresh_and_clipboard_denial_selects_text(self):
        from PIL import Image
        from playwright.sync_api import sync_playwright, expect
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=True)
            try:
                page = browser.new_page(viewport={'width': 1440, 'height': 1000})
                page.add_init_script("Object.defineProperty(navigator, 'clipboard', {value: {writeText: async () => { throw Error('denied'); }}})")
                dialog = self.open_measurement(page)
                repository = dialog.get_by_role('group', name='Measure Repository: assets/images/same.png', exact=True)
                self.draw_box(page, repository, (0.25, 0.25), (0.75, 0.75))
                dialog.get_by_role('button', name='Copy clip pixels', exact=True).click()
                field = dialog.get_by_role('textbox', name='Clip pixels JSON')
                expect(field).to_be_focused()
                self.assertEqual(field.evaluate('(field) => field.selectionEnd - field.selectionStart'), len(field.input_value()))
                expect(dialog.get_by_role('status').filter(has_text='Text selected.')).to_be_visible()
                dialog.get_by_role('button', name='Next image', exact=True).click()
                expect(dialog.get_by_role('textbox', name='Clip pixels JSON')).to_have_count(0)
                replacement = dialog.get_by_role('group', name='Measure Replacement: assets/images/changed.png', exact=True)
                self.draw_box(page, replacement, (0.25, 0.25), (0.75, 0.75))
                Image.new('RGB', (80, 60), 'black').save(self.run / 'screenshots/assets/images/changed.png')
                dialog.get_by_role('button', name='Refresh comparison', exact=True).click()
                expect(dialog.get_by_role('textbox', name='Clip pixels JSON')).to_have_count(0)
                expect(replacement).to_be_visible()
                self.draw_box(page, replacement, (0.25, 0.25), (0.75, 0.75))
                expect(dialog.get_by_role('textbox', name='Clip pixels JSON')).to_have_value(json.dumps(
                    {'clip': {'left': 20, 'top': 15, 'right': 60, 'bottom': 45}}, indent=2))
            finally:
                browser.close()

    def test_desktop_master_detail_modal_selection_and_reload(self):
        from playwright.sync_api import sync_playwright, expect
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=True)
            try:
                page = browser.new_page(viewport={'width': 1440, 'height': 1000})
                errors = []
                page.on('pageerror', lambda error: errors.append(str(error)))
                page.goto(self.url)
                expect(page.get_by_role('heading', name='Documents', exact=True)).to_be_visible()
                expect(page.get_by_role('link', name='Sunstone first', exact=True)).to_be_visible()
                page.get_by_role('button', name='Failed', exact=True).click()
                expect(page.get_by_role('link', name='Sunstone second', exact=True)).to_be_visible()
                expect(page.get_by_role('link', name='Sunstone first', exact=True)).to_have_count(0)
                page.get_by_role('button', name='All', exact=True).click()
                page.get_by_role('link', name='Sunstone first', exact=True).click()
                expect(page.get_by_role('heading', name='Sunstone first', exact=True)).to_be_visible()
                expect(page.locator('.image-row')).to_have_count(3)
                for image in page.locator('.image-row').first.locator('img').all():
                    expect(image).to_have_js_property('complete', True)
                    self.assertGreater(image.evaluate('(image) => image.naturalWidth'), 0)
                row = page.locator('.image-row').first
                row.get_by_role('button', name='Substitute', exact=True).click()
                expect(row.get_by_role('button', name='Substitute selected')).to_have_attribute('aria-pressed', 'true')
                page.reload()
                expect(page.locator('.image-row').first.get_by_role('button', name='Substitute selected')).to_be_visible()
                page.locator('.image-row').first.get_by_role('button', name='Enlarge Sunstone same', exact=True).click()
                dialog = page.get_by_role('dialog')
                expect(dialog).to_be_visible()
                expect(dialog.get_by_role('button', name='Substitute selected')).to_be_visible()
                dialog.get_by_role('button', name='Next image', exact=True).click()
                expect(dialog.get_by_role('heading', name='Sunstone changed', exact=True)).to_be_visible()
                dialog.get_by_role('button', name='Zoom in', exact=True).click()
                expect(dialog.get_by_role('button', name='125%', exact=True)).to_be_visible()
                from PIL import Image
                Image.new('RGB', (96, 64), 'black').save(self.run / 'screenshots/assets/images/changed.png')
                dialog.get_by_role('button', name='Substitute', exact=True).click()
                expect(dialog.get_by_role('alert')).to_contain_text('contents changed')
                dialog.get_by_role('button', name='Refresh comparison', exact=True).click()
                expect(dialog.get_by_role('alert')).to_have_count(0)
                dialog.get_by_role('button', name='Close comparison', exact=True).click()
                expect(dialog).to_have_count(0)
                self.assertEqual(errors, [])
                self.assertEqual(len(json.loads(self.session.selection_file.read_text())['selections']), 1)
            finally:
                browser.close()

    def test_mobile_layout_and_missing_image_comparison(self):
        from playwright.sync_api import sync_playwright, expect
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=True)
            try:
                page = browser.new_page(viewport={'width': 390, 'height': 844}, device_scale_factor=1)
                page.goto(self.url)
                expect(page.get_by_role('heading', name='Documents', exact=True)).to_be_visible()
                self.assertTrue(page.evaluate('document.documentElement.scrollWidth <= innerWidth'))
                page.get_by_role('link', name='Sunstone second', exact=True).click()
                expect(page.get_by_text('Workflow failed', exact=True)).to_be_visible()
                expect(page.get_by_text('Missing replacement', exact=True)).to_be_visible()
                expect(page.locator('.image-row').first.get_by_role('button', name='Substitute', exact=True)).to_be_disabled()
                page.locator('.image-row').first.get_by_role('button', name='Enlarge Sunstone missing-new', exact=True).click()
                dialog = page.get_by_role('dialog')
                expect(dialog).to_be_visible()
                expect(dialog.get_by_text('Missing replacement', exact=True)).to_be_visible()
                dialog.get_by_role('button', name='Measure box', exact=True).click()
                expect(dialog.locator('.image-measure-layer')).to_have_count(1)
                repository = dialog.get_by_role('group', name='Measure Repository: assets/images/missing-new.png', exact=True)
                self.draw_box(page, repository, (0.25, 0.25), (0.75, 0.75))
                expect(dialog.get_by_role('textbox', name='Clip pixels JSON')).to_have_value(json.dumps(
                    {'clip': {'left': 24, 'top': 16, 'right': 72, 'bottom': 48}}, indent=2))
                self.assertTrue(page.evaluate("document.querySelector('dialog').scrollWidth <= document.querySelector('dialog').clientWidth"))
                self.assertTrue(page.evaluate("document.querySelector('dialog').getBoundingClientRect().right <= innerWidth"))
                self.assertTrue(page.evaluate("document.querySelector('dialog').getBoundingClientRect().bottom <= innerHeight"))
                page.keyboard.press('Escape')
                expect(dialog).to_have_count(0)
                self.assertTrue(page.evaluate('document.documentElement.scrollWidth <= innerWidth'))
            finally:
                browser.close()


if __name__ == '__main__':
    unittest.main()
