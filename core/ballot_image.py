"""Draw the practice ballot with INVENTED symbols only (no real party logos).

Ported from the Sahi Mat app; box labels are omitted so the image needs no
Devanagari font (Nepali text is rendered by the browser in the page and
buttons instead).

Rendering is supersampled 4x and downscaled with Lanczos so lines and symbols
come out smooth rather than jagged. Stamped boxes can optionally be outlined
and tinted so the user can see exactly where a mark landed.
"""

from __future__ import annotations

from PIL import Image, ImageDraw

from core.ballot_rules import BOXES, RADIUS, SIZE

# Button labels (Nepali) matching the four invented symbols, in box order.
SYMBOL_LABELS = ["वृत्त", "त्रिकोण", "चौकोन", "हीरा"]
SYMBOL_NAMES_EN = ["circle", "triangle", "square", "diamond"]

INK = "#111827"          # symbol ink (matches the app's near-black theme)
STAMP_COLOR = "#C0265B"  # official voting stamp
THUMB_COLOR = "#1F3A93"  # thumbprint (a wrong mark)
BOX_LINE = "#111827"

_SS = 4  # supersampling factor


def _rgba(hex_color: str, alpha: int) -> tuple[int, int, int, int]:
    h = hex_color.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return (r, g, b, alpha)


def _stamp(draw: ImageDraw.ImageDraw, x: float, y: float, kind: str) -> None:
    """Draw one mark (stamp or thumbprint) at supersampled coordinates."""
    r = RADIUS * _SS
    circle = (x - r, y - r, x + r, y + r)
    if kind == "thumb":
        draw.ellipse(circle, fill=THUMB_COLOR)
        return
    draw.ellipse(circle, outline=STAMP_COLOR, width=4 * _SS)
    a = 12 * _SS
    for start, end in [((0, -a), (0, a)), ((-a, 0), (a, 0)),
                       ((0, -a), (a, -a)), ((a, 0), (a, a)),
                       ((0, a), (-a, a)), ((-a, 0), (-a, -a))]:
        draw.line((x + start[0], y + start[1], x + end[0], y + end[1]),
                  fill=STAMP_COLOR, width=3 * _SS)


def draw_ballot(marks, *, highlight_boxes=None, highlight_color="#16A34A"):
    """Return a PIL image of the ballot with the user's marks drawn on it.

    ``marks``          list of ``(x, y, kind)`` tuples in ballot coordinates.
    ``highlight_boxes`` optional box indices to outline and tint (e.g. the
                       boxes a stamp landed in).
    ``highlight_color`` colour used for the highlight outline and tint.
    """
    s = _SS
    size = SIZE * s
    image = Image.new("RGBA", (size, size), "white")
    highlight = set(highlight_boxes or ())

    # Soft tint under the highlighted boxes.
    if highlight:
        overlay = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        od = ImageDraw.Draw(overlay)
        tint = _rgba(highlight_color, 34)
        for i in highlight:
            l, t, r, b = BOXES[i]
            od.rectangle((l * s, t * s, r * s, b * s), fill=tint)
        image = Image.alpha_composite(image, overlay)

    d = ImageDraw.Draw(image)

    for i, (l, t, r, b) in enumerate(BOXES):
        box = (l * s, t * s, r * s, b * s)
        if i in highlight:
            d.rectangle(box, outline=highlight_color, width=6 * s)
        else:
            d.rectangle(box, outline=BOX_LINE, width=3 * s)

    for i, (l, t, r, b) in enumerate(BOXES):
        cx, cy = (l + r) / 2 * s, (t + b) / 2 * s
        if i == 0:  # circle
            rr = 42 * s
            d.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), fill=INK)
        elif i == 1:  # triangle
            d.polygon([(cx, cy - 46 * s), (cx - 46 * s, cy + 40 * s),
                       (cx + 46 * s, cy + 40 * s)], fill=INK)
        elif i == 2:  # square
            rr = 40 * s
            d.rectangle((cx - rr, cy - rr, cx + rr, cy + rr), fill=INK)
        else:  # diamond
            d.polygon([(cx, cy - 48 * s), (cx + 48 * s, cy),
                       (cx, cy + 48 * s), (cx - 48 * s, cy)], fill=INK)

    for x, y, kind in marks:
        _stamp(d, x * s, y * s, kind)

    return image.convert("RGB").resize((SIZE, SIZE), Image.Resampling.LANCZOS)
