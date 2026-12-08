"""Share cards: the image, drawn on our server with Pillow (no browser, no outside service).

Two sizes (rules.SIZES): square 1080 x 1080 and tall 1080 x 1920 (9:16, for stories). Three themes (rules.THEMES).
What a card shows, and nothing else (CardData has no field for anything more, so code, answers or test cases can
never reach a card): the photo (the profile photo, one uploaded only for this card, or the initials), the name, the
college only when "Show my college" was ticked, the activity streak, what was done ("Solved Two Sum (Medium) in 6
min"), the last 12 weeks of the activity grid, total points, the nm7 brand, a QR code and the short link.

The font is DejaVu Sans, which already ships with the backend for invoices (app/billing/fonts). The QR code is made
by segno (a small pure-Python package). `texts()` lists every piece of text a card draws, for the tests.
"""

import io
from dataclasses import dataclass, field
from functools import cache
from pathlib import Path

import segno
from PIL import Image, ImageDraw, ImageFont, ImageOps

from app.social.rules import SIZES

FONTS = Path(__file__).resolve().parent.parent / "billing" / "fonts"

# background top, background bottom, text, muted text, accent, grid shades 0..4, QR box
THEMES: dict[str, dict[str, object]] = {
    "violet": {
        "bg": ((76, 29, 149), (124, 58, 237)), "text": (255, 255, 255), "muted": (221, 214, 254),
        "accent": (250, 204, 21), "shades": ((255, 255, 255, 40), (196, 181, 253), (167, 139, 250), (139, 92, 246),
                                             (250, 204, 21)),
    },
    "night": {
        "bg": ((15, 23, 42), (30, 27, 75)), "text": (248, 250, 252), "muted": (148, 163, 184),
        "accent": (167, 139, 250), "shades": ((255, 255, 255, 28), (76, 29, 149), (109, 40, 217), (139, 92, 246),
                                             (196, 181, 253)),
    },
    "sunrise": {
        "bg": ((255, 247, 237), (254, 226, 226)), "text": (30, 27, 75), "muted": (100, 116, 139),
        "accent": (124, 58, 237), "shades": ((30, 27, 75, 22), (221, 214, 254), (167, 139, 250), (124, 58, 237),
                                             (76, 29, 149)),
    },
}  # fmt: skip


@dataclass(frozen=True)
class CardData:
    name: str
    initials: str
    streak: int
    action: str
    grid: list[list[int]]  # 12 weeks x 7 days of shade levels (0-4, -1 for days after today)
    total: int
    link: str  # the short link as printed ("nm7.si/s/abcd2345")
    url: str  # what the QR code opens (the short link with the referral code)
    theme: str = "violet"
    college: str | None = None  # only when "Show my college" was ticked
    photo: bytes | None = field(default=None, repr=False)  # an already re-encoded image (no EXIF), or None


@cache
def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(FONTS / ("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf")), size)


def plural(n: int, word: str) -> str:
    return f"{n:,} {word}" + ("" if n == 1 else "s")


def streak_line(n: int) -> str:
    return f"{n}-day streak"


def texts(c: CardData) -> list[str]:
    """Every piece of text the card draws, in order."""
    out = ["nm7", c.name]
    if c.college:
        out.append(c.college)
    out += [streak_line(c.streak), c.action, "Last 12 weeks", plural(c.total, "point"), c.link,
            "Practise free on nm7.si"]  # fmt: skip
    if not c.photo:
        out.insert(1, c.initials)
    return out


def _wrap(d: ImageDraw.ImageDraw, text: str, f: ImageFont.FreeTypeFont, width: int, lines: int) -> list[str]:
    words, out, cur = text.split(), [], ""
    for w in words:
        nxt = f"{cur} {w}".strip()
        if d.textlength(nxt, font=f) <= width:
            cur = nxt
            continue
        if cur:
            out.append(cur)
        cur = w
        while d.textlength(cur, font=f) > width and len(cur) > 1:  # one very long word: cut it
            cur = cur[:-1]
    if cur:
        out.append(cur)
    if len(out) > lines:
        out = out[:lines]
        last = out[-1]
        while last and d.textlength(last + "…", font=f) > width:
            last = last[:-1]
        out[-1] = last.rstrip() + "…"
    return out


def _fit(d: ImageDraw.ImageDraw, text: str, size: int, width: int, bold: bool = True) -> ImageFont.FreeTypeFont:
    while size > 24 and d.textlength(text, font=font(size, bold)) > width:
        size -= 4
    return font(size, bold)


def _background(w: int, h: int, top: tuple, bottom: tuple) -> Image.Image:
    grad = Image.linear_gradient("L").resize((w, h))
    a = Image.new("RGB", (w, h), top)
    b = Image.new("RGB", (w, h), bottom)
    return Image.composite(b, a, grad)


def _avatar(c: CardData, size: int, t: dict) -> Image.Image:
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, size - 1, size - 1), fill=255)
    if c.photo:
        try:
            img = ImageOps.fit(Image.open(io.BytesIO(c.photo)).convert("RGB"), (size, size), Image.Resampling.LANCZOS)
            out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
            out.paste(img, (0, 0), mask)
            return out
        except Exception:  # noqa: BLE001  a photo that can't be read: the initials instead
            pass
    out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(out)
    d.ellipse((0, 0, size - 1, size - 1), fill=t["accent"])
    f = font(int(size * 0.42), True)
    d.text((size / 2, size / 2), c.initials[:2], font=f, fill=t["bg"][0], anchor="mm")
    return out


def _qr(url: str, box: int) -> Image.Image:
    q = segno.make(url, error="m", micro=False)
    buf = io.BytesIO()
    q.save(buf, kind="png", scale=10, border=2, dark="#1e1b4b", light="#ffffff")
    img = Image.open(io.BytesIO(buf.getvalue())).convert("RGB")
    return img.resize((box, box), Image.Resampling.NEAREST)


def _grid(d: ImageDraw.ImageDraw, x: int, y: int, cell: int, gap: int, grid: list[list[int]], t: dict) -> None:
    shades = t["shades"]
    for wi, col in enumerate(grid[-12:]):
        for di, lvl in enumerate(col[:7]):
            if lvl is None or lvl < 0:
                continue
            fill = shades[max(0, min(4, int(lvl)))]
            x0, y0 = x + wi * (cell + gap), y + di * (cell + gap)
            d.rounded_rectangle((x0, y0, x0 + cell, y0 + cell), radius=max(3, cell // 6), fill=fill)


# the layout of each size: padding, brand top, avatar, gaps, fonts, grid cell and gap, QR box
LAYOUT = {
    "square": {"pad": 70, "top": 56, "av": 130, "av_gap": 94, "after_av": 36, "streak": 92, "after_streak": 118,
               "action": 42, "action_lh": 52, "action_lines": 2, "after_action": 20, "cell": 28, "gap": 7, "qr": 180},
    "tall": {"pad": 80, "top": 120, "av": 260, "av_gap": 170, "after_av": 100, "streak": 140, "after_streak": 180,
             "action": 52, "action_lh": 70, "action_lines": 3, "after_action": 50, "cell": 58, "gap": 12, "qr": 260},
}  # fmt: skip


def render(c: CardData, size: str = "square") -> bytes:
    """The card as a PNG."""
    w, h = SIZES[size]
    L = LAYOUT[size]
    t = THEMES.get(c.theme) or THEMES["violet"]
    tall = size == "tall"
    img = _background(w, h, *t["bg"]).convert("RGBA")
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    pad = L["pad"]
    inner = w - 2 * pad

    # the brand
    top = L["top"]
    d.text((pad, top), "nm7", font=font(64, True), fill=t["text"])
    d.text((w - pad, top + 14), "Practice streak", font=font(34), fill=t["muted"], anchor="ra")

    # photo, name, college
    av = L["av"]
    y = top + L["av_gap"]
    layer.alpha_composite(_avatar(c, av, t), (pad, y))
    nx = pad + av + 40
    name_f = _fit(d, c.name, 64 if tall else 54, w - pad - nx)
    ny = y + av // 2 - (50 if c.college else 32)
    d.text((nx, ny), c.name, font=name_f, fill=t["text"])
    if c.college:
        col_f = _fit(d, c.college, 34 if tall else 30, w - pad - nx, bold=False)
        d.text((nx, ny + (76 if tall else 66)), c.college, font=col_f, fill=t["muted"])
    y += av + L["after_av"]

    # the streak and what was done
    line = streak_line(c.streak)
    d.text((pad, y), line, font=_fit(d, line, L["streak"], inner), fill=t["accent"])
    y += L["after_streak"]
    af = font(L["action"], True)
    for part in _wrap(d, c.action, af, inner, L["action_lines"]):
        d.text((pad, y), part, font=af, fill=t["text"])
        y += L["action_lh"]
    y += L["after_action"]

    # the last 12 weeks, and total points beside the grid (square) or under it (tall)
    d.text((pad, y), "Last 12 weeks", font=font(32 if tall else 28), fill=t["muted"])
    y += 52 if tall else 44
    cell, gap = L["cell"], L["gap"]
    _grid(d, pad, y, cell, gap, c.grid, t)
    pts = plural(c.total, "point")
    if tall:
        d.text((pad, y + 7 * (cell + gap) + 50), pts, font=font(72, True), fill=t["text"])
    else:
        gx = pad + 12 * (cell + gap) + 40
        d.text((gx, y + 30), "Total", font=font(30), fill=t["muted"])
        d.text((gx, y + 72), pts, font=_fit(d, pts, 56, w - pad - gx), fill=t["text"])

    # the QR code and the short link
    q = L["qr"]
    qx, qy = w - pad - q, h - pad - q
    img.alpha_composite(layer)
    d2 = ImageDraw.Draw(img)
    d2.rounded_rectangle((qx - 14, qy - 14, qx + q + 14, qy + q + 14), radius=22, fill=(255, 255, 255))
    img.paste(_qr(c.url, q), (qx, qy))
    d2.text((pad, h - pad - (96 if tall else 86)), c.link, font=_fit(d2, c.link, 44 if tall else 40, qx - pad - 40),
            fill=t["text"])  # fmt: skip
    d2.text((pad, h - pad - (40 if tall else 34)), "Practise free on nm7.si", font=font(32 if tall else 28),
            fill=t["muted"])  # fmt: skip

    out = io.BytesIO()
    img.convert("RGB").save(out, "PNG", optimize=True)
    return out.getvalue()
