from __future__ import annotations

import json
import math
import os
import re
import tempfile
import time
from collections import defaultdict
from pathlib import Path
from typing import Any

from .buffers import buffer_sides
from .manifest import manifest_defaults, recipe_entry_skipped, recipe_steps, screenshot_variants
from .highlights import LOCATORS, render_highlights, validate_highlights


VARIABLE_RE = re.compile(r"\$\{([A-Za-z_][A-Za-z0-9_]*)\}")


class CaptureError(RuntimeError):
    """Raised when a screenshot recipe cannot be executed."""


def capture_screenshots(
    manifest: dict[str, Any],
    manifest_path: Path,
    repo_root: Path,
    output_root: Path,
    selected_ids: set[str] | None = None,
    selected_tags: set[str] | None = None,
    headed: bool = False,
    browser_name: str = "chromium",
    debug: bool = False,
    slow_mo: int = 0,
    pause_before_step: bool = False,
    pause_after_step: bool = False,
    keep_open_on_failure: bool = False,
) -> None:
    try:
        from playwright.sync_api import sync_playwright
    except ImportError as exc:
        raise CaptureError(
            "Python Playwright is not installed. Run "
            "`python3 -m pip install -r tools/sunstone-screenshots/requirements.txt` "
            "and then `python3 -m playwright install chromium`."
        ) from exc

    repo_root = repo_root.resolve()
    output_root = output_root.resolve()
    manifest_dir = manifest_path.resolve().parent
    selected = _select_screenshots(manifest, selected_ids, selected_tags)
    if not selected:
        raise CaptureError(_empty_selection_message(manifest, selected_ids, selected_tags))

    by_recipe: dict[Path, list[dict[str, Any]]] = defaultdict(list)
    for screenshot in selected:
        by_recipe[manifest_dir / screenshot["recipe"]].append(screenshot)

    defaults = manifest_defaults(manifest)
    viewport = defaults.get("viewport", {"width": 1440, "height": 1000})

    visual_debug = headed or debug or pause_before_step or pause_after_step or keep_open_on_failure
    effective_slow_mo = slow_mo if slow_mo > 0 else (500 if debug else 0)

    with sync_playwright() as playwright:
        browser_type = getattr(playwright, browser_name)
        browser = browser_type.launch(headless=not visual_debug, slow_mo=effective_slow_mo)
        try:
            for recipe_path, screenshots in by_recipe.items():
                recipe = _load_recipe(recipe_path)
                wanted_capture_ids = {screenshot["capture"] for screenshot in screenshots}
                screenshot_by_capture = defaultdict(list)
                for screenshot in screenshots:
                    screenshot_by_capture[screenshot["capture"]].append(screenshot)

                context = browser.new_context(
                    viewport={
                        "width": int(viewport.get("width", 1440)),
                        "height": int(viewport.get("height", 1000)),
                    },
                    device_scale_factor=float(viewport.get("deviceScaleFactor", 1)),
                    locale=str(defaults.get("locale", "en-US")),
                )
                page = context.new_page()
                try:
                    for step_index, step in enumerate(recipe.get("setup", []), start=1):
                        page = _run_debug_step(
                            page,
                            step,
                            {},
                            label=f"{recipe_path.name} setup step {step_index}",
                            debug=debug,
                            pause_before_step=pause_before_step,
                            pause_after_step=pause_after_step,
                        )

                    for capture in recipe.get("captures", []):
                        capture_id = capture.get("id")
                        if not capture_id:
                            raise CaptureError(f"{recipe_path}: capture is missing id")
                        if _skip_recipe_entry(capture, f'{recipe_path.name} capture {capture_id}'):
                            continue

                        env = {"SCREENSHOT_CAPTURE": str(capture_id)}
                        for step_index, step in enumerate(capture.get("steps", []), start=1):
                            page = _run_debug_step(
                                page,
                                step,
                                env,
                                label=f"{recipe_path.name} capture {capture_id} step {step_index}",
                                debug=debug,
                                pause_before_step=pause_before_step,
                                pause_after_step=pause_after_step,
                            )

                        if capture_id not in wanted_capture_ids:
                            continue

                        for screenshot in screenshot_by_capture[capture_id]:
                            for variant, image_path in screenshot_variants(screenshot):
                                variant_env = {
                                    "SCREENSHOT_CAPTURE": str(capture_id),
                                    "SCREENSHOT_ID": str(screenshot.get("id", "")),
                                    "SCREENSHOT_THEME": variant,
                                }
                                target = output_root / image_path
                                target.parent.mkdir(parents=True, exist_ok=True)
                                _prepare_screenshot_variant(
                                    page,
                                    recipe,
                                    capture,
                                    screenshot,
                                    variant,
                                    variant_env,
                                    debug=debug,
                                    pause_before_step=pause_before_step,
                                    pause_after_step=pause_after_step,
                                )
                                _take_screenshot(page, capture.get("screenshot", {}), target, variant_env)
                                print(f"captured {screenshot.get('id')} {variant}: {target.relative_to(repo_root) if target.is_relative_to(repo_root) else target}")
                except Exception as exc:
                    if keep_open_on_failure:
                        print(f"\nRecipe failed: {exc}")
                        print("Browser is still open for inspection.")
                        page = _failure_debug_prompt(page)
                    raise
                finally:
                    try:
                        for step_index, step in enumerate(recipe.get('teardown', []), start=1):
                            page = _run_debug_step(
                                page, step, {}, label=f'{recipe_path.name} teardown step {step_index}',
                                debug=debug, pause_before_step=pause_before_step,
                                pause_after_step=pause_after_step,
                            )
                    finally:
                        context.close()
        finally:
            browser.close()


def _failure_debug_prompt(page):
    print('Enter a recipe step as JSON (or an array of steps) to run on this page.')
    print('Type inspect for Playwright Inspector. Press Enter to run teardown and close the browser.')
    print('Actions affect the live lab. The original run remains failed; edits are not saved to recipes.')
    while True:
        try:
            line = input('recipe-debug> ')
        except EOFError:
            return page
        if not line or not line.strip():
            return page
        try:
            if line.strip() == 'inspect':
                page.pause()
                continue
            value = json.loads(line)
            steps = value if isinstance(value, list) else [value]
            if not steps or any(not isinstance(step, dict) or not step.get('action') for step in steps):
                raise CaptureError('Enter an action object or a nonempty array of action objects.')
            for index, step in enumerate(steps, start=1):
                page = _run_debug_step(page, step, {}, label=f'debug step {index}',
                                       debug=False, pause_before_step=False, pause_after_step=False)
                if not recipe_entry_skipped(step):
                    print('Action completed: ' + str(step['action']))
        except Exception as exc:
            print('Debug action failed: ' + str(exc))


def _select_screenshots(
    manifest: dict[str, Any],
    selected_ids: set[str] | None,
    selected_tags: set[str] | None,
) -> list[dict[str, Any]]:
    screenshots: list[dict[str, Any]] = []
    for screenshot in manifest.get("screenshots", []):
        if not isinstance(screenshot, dict) or screenshot.get("status") == "disabled":
            continue

        screenshot_id = str(screenshot.get("id", ""))
        tags = {str(tag) for tag in screenshot.get("tags", [])}

        if selected_ids and screenshot_id not in selected_ids:
            continue
        if selected_tags and not tags.intersection(selected_tags):
            continue
        screenshots.append(screenshot)
    return screenshots


def _empty_selection_message(
    manifest: dict[str, Any],
    selected_ids: set[str] | None,
    selected_tags: set[str] | None,
) -> str:
    available_ids: list[str] = []
    available_tags: set[str] = set()

    for screenshot in manifest.get("screenshots", []):
        if not isinstance(screenshot, dict) or screenshot.get("status") == "disabled":
            continue
        if screenshot.get("id"):
            available_ids.append(str(screenshot["id"]))
        available_tags.update(str(tag) for tag in screenshot.get("tags", []))

    parts = ["No screenshots matched the selection."]
    if selected_ids:
        parts.append(f"Requested ids: {', '.join(sorted(selected_ids))}.")
    if selected_tags:
        parts.append(f"Requested tags: {', '.join(sorted(selected_tags))}.")
    if available_tags:
        parts.append(f"Available tags: {', '.join(sorted(available_tags))}.")
    if available_ids:
        parts.append(f"Available ids: {', '.join(sorted(available_ids))}.")
    return " ".join(parts)


def _load_recipe(path: Path) -> dict[str, Any]:
    if not path.exists():
        raise CaptureError(f"Recipe does not exist: {path}")
    try:
        recipe = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise CaptureError(f"{path}: invalid JSON: {exc}") from exc
    if not isinstance(recipe.get("captures"), list):
        raise CaptureError(f"{path}: captures must be a list")
    try:
        for entry in [*recipe_steps(recipe), *recipe['captures']]:
            recipe_entry_skipped(entry)
    except ValueError as exc:
        raise CaptureError(f'{path}: {exc}') from exc
    for capture in recipe['captures']:
        try:
            options = capture.get('screenshot', {})
            buffer_sides(options.get('buffer', 0), 'screenshot.buffer')
            validate_highlights(options.get('highlights', []))
        except ValueError as exc:
            raise CaptureError(f'{path}: capture {capture.get("id")}: {exc}') from exc
    return recipe


def _run_step(page: Any, step: dict[str, Any], variables: dict[str, str]) -> Any:
    if _skip_recipe_entry(step, 'recipe step'):
        return page
    action = step.get("action")
    if action == "guestCommand":
        from .workflow import run_guest
        run_guest(step)
        return page
    if not action:
        raise CaptureError(f"Recipe step is missing action: {step}")

    if action == "goto":
        page.goto(_expand(step["url"], variables), wait_until=step.get("waitUntil", "networkidle"))
        return page
    if action == "waitForSelector":
        _wait_for_selector(page, step, variables)
        return page
    if action == "waitForURL":
        page.wait_for_url(_expand(step["url"], variables), timeout=step.get("timeout", 30000))
        return page
    if action == "waitForLoadState":
        page.wait_for_load_state(step.get("state", "networkidle"))
        return page
    if action == "waitTime":
        page.wait_for_timeout(step.get("timeout", 5000))
        return page
    if action == "hover":
        _locator(page, step, variables).hover()
        return page
    if action == "moveMouse":
        x, y = _point_from_step(page, step, default_x_percent=50, default_y_percent=50)
        page.mouse.move(x, y)
        return page
    if action == "defocus":
        x, y = _point_from_step(page, step, default_x_percent=50, default_y_percent=50)
        page.mouse.move(x, y)
        return page
    if action == "setColorScheme":
        page.emulate_media(color_scheme=step.get("scheme", "light"))
        return page
    if action == "pause":
        page.pause()
        return page
    if action == "click":
        if step.get("opensPage"):
            return _run_action_that_opens_page(
                page,
                step,
                lambda: _locator(page, step, variables).click(),
            )
        _locator(page, step, variables).click()
        return page
    if action == "fill":
        _locator(page, step, variables).fill(_expand(step.get("value", ""), variables))
        return page
    if action == "press":
        _locator(page, step, variables).press(step["key"])
        return page
    if action == "evaluate":
        page.evaluate(_expand(step["script"], variables))
        return page
    if action == "switchToPage":
        return _switch_to_page(page, step)

    raise CaptureError(f"Unsupported recipe action: {action}")


def _skip_recipe_entry(entry: dict[str, Any], label: str) -> bool:
    try:
        skipped = recipe_entry_skipped(entry)
    except ValueError as exc:
        raise CaptureError(f'{label}: {exc}') from exc
    if skipped:
        action = ' ' + str(entry['action']) if entry.get('action') else ''
        print(f'{label}: skipped{action} (skip=true)')
    return skipped


def _wait_for_selector(page, step, variables):
    selector = _expand(step['selector'], variables)
    timeout = step.get('timeout', 30000)
    state = step.get('state', 'visible')
    if not step.get('refreshSelector'):
        page.wait_for_selector(selector, timeout=timeout, state=state)
        return
    from playwright.sync_api import TimeoutError as PlaywrightTimeoutError

    deadline = time.monotonic() + timeout / 1000
    while True:
        remaining = int((deadline - time.monotonic()) * 1000)
        if remaining <= 0:
            raise CaptureError(f'Timed out waiting for selector: {selector}')
        try:
            page.wait_for_selector(selector, timeout=min(5000, remaining), state=state)
            return
        except PlaywrightTimeoutError:
            remaining = int((deadline - time.monotonic()) * 1000)
            if remaining <= 0:
                raise CaptureError(f'Timed out waiting for selector: {selector}')
            try:
                page.locator(_expand(step['refreshSelector'], variables)).first.click(timeout=min(5000, remaining))
            except PlaywrightTimeoutError:
                # A busy or rerendered refresh control must not shorten the overall wait.
                continue


def _run_debug_step(
    page: Any,
    step: dict[str, Any],
    variables: dict[str, str],
    label: str,
    debug: bool,
    pause_before_step: bool,
    pause_after_step: bool,
) -> Any:
    if _skip_recipe_entry(step, label):
        return page
    if debug:
        print(f"{label}: {_step_summary(step, variables)}")

    if pause_before_step or step.get("pauseBefore"):
        print(f"Paused before {label}. Resume in Playwright Inspector.")
        page.pause()

    try:
        page = _run_step(page, step, variables)
    except Exception as exc:
        raise CaptureError(f'{label}: {exc}') from exc

    if pause_after_step or step.get("pauseAfter"):
        print(f"Paused after {label}. Resume in Playwright Inspector.")
        page.pause()

    return page


def _step_summary(step: dict[str, Any], variables: dict[str, str]) -> str:
    action = step.get("action", "<missing action>")
    for key in ("selector", "dataCy", "role", "label", "text", "url", "scheme"):
        if key in step:
            return f"{action} {key}={_expand(str(step[key]), variables)!r}"
    return str(action)


def _run_action_that_opens_page(page: Any, step: dict[str, Any], action: Any) -> Any:
    timeout = int(step.get("timeout", 30000))
    with page.context.expect_page(timeout=timeout) as page_info:
        action()

    new_page = page_info.value
    wait_state = step.get("newPageWaitForLoadState", "domcontentloaded")
    if wait_state:
        new_page.wait_for_load_state(wait_state, timeout=timeout)
    new_page.bring_to_front()
    return new_page


def _switch_to_page(page: Any, step: dict[str, Any]) -> Any:
    pages = page.context.pages
    if not pages:
        raise CaptureError("No browser pages are open.")

    if "index" in step:
        next_page = pages[int(step["index"])]
    else:
        target = step.get("target", "last")
        if target == "last":
            next_page = pages[-1]
        elif target == "first":
            next_page = pages[0]
        elif target == "previous":
            current_index = pages.index(page) if page in pages else len(pages) - 1
            next_page = pages[max(current_index - 1, 0)]
        else:
            raise CaptureError(f"Unsupported switchToPage target: {target}")

    wait_state = step.get("waitForLoadState")
    if wait_state:
        next_page.wait_for_load_state(wait_state, timeout=step.get("timeout", 30000))
    next_page.bring_to_front()
    return next_page


def _prepare_screenshot_variant(
    page: Any,
    recipe: dict[str, Any],
    capture: dict[str, Any],
    screenshot: dict[str, Any],
    variant: str,
    variables: dict[str, str],
    debug: bool,
    pause_before_step: bool,
    pause_after_step: bool,
) -> None:
    color_scheme = "dark" if variant == "dark" else "light"
    page.emulate_media(color_scheme=color_scheme)

    for source_name, source in (
        ("recipe", recipe),
        ("capture", capture),
        ("screenshot", capture.get("screenshot", {})),
    ):
        for step_index, step in enumerate(_theme_steps(source, variant), start=1):
            page = _run_debug_step(
                page,
                step,
                variables,
                label=f"{source_name} {variant} theme step {step_index}",
                debug=debug,
                pause_before_step=pause_before_step,
                pause_after_step=pause_after_step,
            )


def _theme_steps(source: Any, variant: str) -> list[dict[str, Any]]:
    if not isinstance(source, dict):
        return []

    theme_steps = source.get("themeSteps")
    if not isinstance(theme_steps, dict):
        return []

    steps = theme_steps.get(variant, [])
    if not isinstance(steps, list):
        raise CaptureError(f"themeSteps.{variant} must be a list")
    return [step for step in steps if isinstance(step, dict)]


def _take_screenshot(page: Any, options: dict[str, Any], target: Path, variables: dict[str, str]) -> None:
    highlights = options.get('highlights', [])
    try:
        validate_highlights(highlights)
        data, region = _capture_screenshot(page, options, target, variables, annotated=bool(highlights))
        if not highlights:
            return
        elements = {}
        for index, item in enumerate(highlights):
            if not any(name in item for name in LOCATORS):
                continue
            locator = _highlight_locator(page, item, variables)
            if locator.count() != 1 or not locator.is_visible():
                raise CaptureError(f'highlights[{index + 1}]: element locator must match exactly one visible element.')
            box = locator.bounding_box()
            if not box or box['width'] <= 0 or box['height'] <= 0:
                raise CaptureError(f'highlights[{index + 1}]: element has no visible bounding box.')
            elements[index] = box
        annotated = render_highlights(data, highlights, elements, region)
        # Publish only a fully annotated image; failed annotations leave no raw capture behind.
        with tempfile.NamedTemporaryFile(dir=target.parent, prefix=f'.{target.name}-', delete=False) as temporary:
            temporary_path = Path(temporary.name)
            try:
                temporary.write(annotated)
                temporary.close()
                temporary_path.replace(target)
            finally:
                temporary_path.unlink(missing_ok=True)
    except ValueError as exc:
        raise CaptureError(str(exc)) from exc


def _highlight_locator(page, item, variables):
    # Do not select .first: an ambiguous highlight should fail instead of marking the wrong control.
    if 'selector' in item:
        return page.locator(_expand(item['selector'], variables))
    if 'dataCy' in item:
        return page.locator(f"[data-cy={_css_string(_expand(item['dataCy'], variables))}]")
    return _locator(page, item, variables)


def _viewport_region(page, clip=None):
    viewport = page.viewport_size or page.evaluate('({width: innerWidth, height: innerHeight})')
    clip = clip or {'x': 0, 'y': 0, **viewport}
    return dict(clip, width=min(clip['width'], viewport['width'] - clip['x']),
                height=min(clip['height'], viewport['height'] - clip['y']))


def _element_region(page, locator):
    box = locator.bounding_box()
    if not box:
        raise CaptureError('Could not determine the captured element bounds for highlights.')
    scroll = page.evaluate('({x: scrollX, y: scrollY})')
    left = math.floor(box['x'] + scroll['x'])
    top = math.floor(box['y'] + scroll['y'])
    return {'x': left - scroll['x'], 'y': top - scroll['y'],
            'width': math.ceil(box['x'] + scroll['x'] + box['width']) - left,
            'height': math.ceil(box['y'] + scroll['y'] + box['height']) - top}


def _capture_screenshot(page, options, target, variables, annotated=False):
    selector = options.get("selector")
    omit_background = bool(options.get("omitBackground", False))
    top, right, bottom, left = buffer_sides(options.get('buffer', 0), 'screenshot.buffer')
    clip = _clip_from_options(page, options)
    destination = ({'type': 'jpeg' if target.suffix.lower() in ('.jpg', '.jpeg') else 'png'}
                   if annotated else {'path': str(target)})
    masking = {}
    if "maskSelectors" in options:
        selectors = options["maskSelectors"]
        if (not isinstance(selectors, list) or not selectors
                or any(not isinstance(s, str) or not s.strip() for s in selectors)):
            raise CaptureError('maskSelectors must be a nonempty list of selector strings.')
        masks = [page.locator(_expand(s, variables)) for s in selectors]
        # A stale selector must not silently produce a screenshot containing credentials.
        if any(not mask.count() or not mask.first.is_visible() for mask in masks):
            raise CaptureError('Screenshot mask is missing or hidden; refusing an unredacted capture.')
        masking = {"mask": masks, "mask_color": options.get("maskColor", "#dce5e7")}

    if clip:
        data = page.screenshot(
            **destination,
            omit_background=omit_background,
            clip=clip,
            **masking,
        )
        return data, _viewport_region(page, clip) if annotated else None

    if selector:
        if any((top, right, bottom, left)):
            box = page.locator(_expand(selector, variables)).first.bounding_box()
            if not box:
                raise CaptureError(f"Could not get bounding box for screenshot selector: {selector}")
            x = max(box['x'] - left, 0)
            y = max(box['y'] - top, 0)
            clip = {'x': x, 'y': y,
                    'width': box['x'] + box['width'] + right - x,
                    'height': box['y'] + box['height'] + bottom - y}
            data = page.screenshot(
                **destination,
                omit_background=omit_background,
                clip=clip,
                **masking,
            )
            return data, _viewport_region(page, clip) if annotated else None
        locator = page.locator(_expand(selector, variables)).first
        data = locator.screenshot(
            **destination,
            omit_background=omit_background,
            **masking,
        )
        return data, _element_region(page, locator) if annotated else None

    data = page.screenshot(
        **destination,
        full_page=bool(options.get("fullPage", False)),
        omit_background=omit_background,
        **masking,
    )
    region = None
    if annotated:
        region = (page.evaluate('''() => ({x: -scrollX, y: -scrollY,
            width: Math.max(document.body.scrollWidth, document.documentElement.scrollWidth,
                document.body.offsetWidth, document.documentElement.offsetWidth,
                document.body.clientWidth, document.documentElement.clientWidth),
            height: Math.max(document.body.scrollHeight, document.documentElement.scrollHeight,
                document.body.offsetHeight, document.documentElement.offsetHeight,
                document.body.clientHeight, document.documentElement.clientHeight)})''')
                  if options.get('fullPage', False) else _viewport_region(page))
    return data, region


def _point_from_step(
    page: Any,
    step: dict[str, Any],
    default_x_percent: float,
    default_y_percent: float,
) -> tuple[float, float]:
    viewport = page.viewport_size or {"width": 1440, "height": 1000}
    width = float(viewport["width"])
    height = float(viewport["height"])

    if "x" in step:
        x = float(step["x"])
    else:
        x = width * float(step.get("xPercent", default_x_percent)) / 100

    if "y" in step:
        y = float(step["y"])
    else:
        y = height * float(step.get("yPercent", default_y_percent)) / 100

    return _clamp(x, 0, width - 1), _clamp(y, 0, height - 1)


def _clip_from_options(page: Any, options: dict[str, Any]) -> dict[str, float] | None:
    raw_clip = options.get("clip")
    if not isinstance(raw_clip, dict):
        return None

    viewport = page.viewport_size or {"width": 1440, "height": 1000}
    viewport_width = float(viewport["width"])
    viewport_height = float(viewport["height"])

    left = _bound_value(raw_clip, "left", viewport_width, 0)
    right = _bound_value(raw_clip, "right", viewport_width, viewport_width)
    top = _bound_value(raw_clip, "top", viewport_height, 0)
    bottom = _bound_value(raw_clip, "bottom", viewport_height, viewport_height)

    if right <= left:
        raise CaptureError(f"Screenshot clip right must be greater than left: {raw_clip}")
    if bottom <= top:
        raise CaptureError(f"Screenshot clip bottom must be greater than top: {raw_clip}")

    return {
        "x": _clamp(left, 0, viewport_width - 1),
        "y": _clamp(top, 0, viewport_height - 1),
        "width": _clamp(right - left, 1, viewport_width - _clamp(left, 0, viewport_width - 1)),
        "height": _clamp(bottom - top, 1, viewport_height - _clamp(top, 0, viewport_height - 1)),
    }


def _bound_value(bounds: dict[str, Any], name: str, viewport_size: float, default: float) -> float:
    percent_name = f"{name}Percent"
    if percent_name in bounds:
        return viewport_size * float(bounds[percent_name]) / 100
    if name in bounds:
        return float(bounds[name])
    return default


def _clamp(value: float, minimum: float, maximum: float) -> float:
    return max(minimum, min(value, maximum))


def _locator(page: Any, step: dict[str, Any], variables: dict[str, str]) -> Any:
    if "selector" in step:
        return page.locator(_expand(step["selector"], variables)).first
    if "dataCy" in step:
        return page.locator(f"[data-cy={_css_string(_expand(step['dataCy'], variables))}]").first
    if "role" in step:
        name = step.get("name")
        return page.get_by_role(
            step["role"],
            name=_expand(name, variables) if name is not None else None,
            exact=bool(step.get("exact", False)),
        )
    if "label" in step:
        return page.get_by_label(_expand(step["label"], variables), exact=bool(step.get("exact", False)))
    if "text" in step:
        return page.get_by_text(_expand(step["text"], variables), exact=bool(step.get("exact", False)))
    raise CaptureError(f"Step needs selector, dataCy, role/name, label, or text: {step}")


def _expand(value: str, variables: dict[str, str]) -> str:
    def replace(match: re.Match[str]) -> str:
        name = match.group(1)
        if name in variables:
            return variables[name]
        return os.environ.get(name, match.group(0))

    return VARIABLE_RE.sub(replace, str(value))


def _css_string(value: str) -> str:
    escaped = value.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\a ")
    return f'"{escaped}"'
