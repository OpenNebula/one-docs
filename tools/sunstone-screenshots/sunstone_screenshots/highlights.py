"""Validate and draw screenshot highlight outlines in output-image pixels."""

from io import BytesIO
import math


PIXELS = ('x1', 'y1', 'x2', 'y2')
PERCENTAGES = tuple(name + 'Percent' for name in PIXELS)
LOCATORS = ('selector', 'dataCy', 'role', 'label', 'text')
STYLE = {'color', 'width', 'buffer', 'name', 'exact'}


def _pillow():
    try:
        from PIL import Image, ImageColor, ImageDraw
    except ImportError as exc:
        raise ValueError('Screenshot highlights require Pillow; install requirements.txt.') from exc
    return Image, ImageColor, ImageDraw


def _number(value):
    return type(value) in (int, float) and math.isfinite(value)


def validate_highlights(highlights):
    if not isinstance(highlights, list):
        raise ValueError('highlights must be a list of highlight box objects.')
    for index, item in enumerate(highlights, 1):
        prefix = f'highlights[{index}]'
        if not isinstance(item, dict):
            raise ValueError(f'{prefix}: expected a highlight box object.')
        keys = set(item)
        if keys - set(PIXELS + PERCENTAGES + LOCATORS) - STYLE:
            raise ValueError(f'{prefix}: unknown highlight option.')
        modes = [names for names in (PIXELS, PERCENTAGES, LOCATORS) if keys.intersection(names)]
        if len(modes) != 1:
            raise ValueError(f'{prefix}: use pixel corners, percentage corners, or one element locator.')
        mode = modes[0]
        if mode in (PIXELS, PERCENTAGES):
            if not set(mode).issubset(keys) or any(not _number(item[name]) for name in mode):
                raise ValueError(f'{prefix}: all four corner coordinates must be finite numbers.')
            x1, y1, x2, y2 = (item[name] for name in mode)
            if x2 <= x1 or y2 <= y1:
                raise ValueError(f'{prefix}: bottom-right must be below and to the right of top-left.')
            if mode == PERCENTAGES and any(not 0 <= item[name] <= 100 for name in mode):
                raise ValueError(f'{prefix}: percentage coordinates must be between 0 and 100.')
            if keys.intersection({'buffer', 'name', 'exact'}):
                raise ValueError(f'{prefix}: buffer, name and exact apply only to element locators.')
        else:
            locators = keys.intersection(LOCATORS)
            if len(locators) != 1 or any(not isinstance(item[name], str) or not item[name].strip() for name in locators):
                raise ValueError(f'{prefix}: provide exactly one nonempty element locator.')
            if 'name' in item and ('role' not in item or not isinstance(item['name'], str)):
                raise ValueError(f'{prefix}: name must be a string used with role.')
            if 'exact' in item and (type(item['exact']) is not bool or not locators.intersection({'role', 'label', 'text'})):
                raise ValueError(f'{prefix}: exact must be a boolean used with role, label or text.')
            if not _number(item.get('buffer', 0)) or item.get('buffer', 0) < 0:
                raise ValueError(f'{prefix}: buffer must be a nonnegative finite pixel count.')
        if type(item.get('width', 3)) is not int or item.get('width', 3) <= 0:
            raise ValueError(f'{prefix}: width must be a positive integer pixel count.')
        color = item.get('color', 'red')
        if not isinstance(color, str):
            raise ValueError(f'{prefix}: color must be a color name or hex string.')
        ImageColor = _pillow()[1]
        try:
            ImageColor.getrgb(color)
        except ValueError as exc:
            raise ValueError(f'{prefix}: invalid color; use a color name or hex string.') from exc


def render_highlights(data, highlights, elements, region):
    """Return annotated image bytes; element boxes and region use viewport CSS pixels."""
    Image, ImageColor, ImageDraw = _pillow()
    with Image.open(BytesIO(data)) as source:
        image_format = source.format
        image = source.convert('RGBA' if 'A' in source.getbands() else 'RGB')
    draw = ImageDraw.Draw(image)
    scale_x = image.width / region['width']
    scale_y = image.height / region['height']
    for index, item in enumerate(highlights):
        if 'x1' in item:
            corners = [item[name] for name in PIXELS]
        elif 'x1Percent' in item:
            corners = [item[name] * size / 100 for name, size in zip(
                PERCENTAGES, (image.width, image.height, image.width, image.height))]
        else:
            box = elements[index]
            buffer = item.get('buffer', 0)
            corners = [(box['x'] - region['x']) * scale_x - buffer,
                       (box['y'] - region['y']) * scale_y - buffer,
                       (box['x'] + box['width'] - region['x']) * scale_x + buffer,
                       (box['y'] + box['height'] - region['y']) * scale_y + buffer]
        x1, y1, x2, y2 = corners
        if x2 <= 0 or y2 <= 0 or x1 >= image.width or y1 >= image.height:
            raise ValueError(f'highlights[{index + 1}]: box does not intersect the captured image.')
        # Treat bottom-right as the outer edge; 100% reaches the last image pixel.
        bounds = (math.floor(x1), math.floor(y1), math.ceil(x2) - 1, math.ceil(y2) - 1)
        draw.rectangle(bounds, outline=ImageColor.getrgb(item.get('color', 'red')), width=item.get('width', 3))
    output = BytesIO()
    image.save(output, format=image_format)
    return output.getvalue()
