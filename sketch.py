"""Whiteboard "hand-drawn" style: a marker draws text, doodles and charts on paper while the voice speaks.

Used when the spec has "style": "sketch". Works with the same scene types as the normal style
(headline, counter, split, growth, list, cta), so any spec can switch style with one line.
Optional per scene: "icon" (house, coin, piggy, arrow_up, arrow_down, bank, clock, calendar, wallet,
document, person, chart, bulb, warning, phone). Footage is not used in this style.
"""
import math, os
import numpy as np
import cairocffi as cairo
from PIL import Image, ImageDraw, ImageFont

FONT_DIR = os.environ.get("FONT_DIR", os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts"))
PAPER = (250, 247, 240)
INK = (34, 34, 38)
RED = (214, 48, 49)
BLUE = (31, 97, 200)
GREEN = (24, 140, 72)
ORANGE = (235, 130, 10)
PURPLE = (120, 70, 180)
SEG_COLORS = [BLUE, ORANGE, GREEN, PURPLE, RED]
HIGHLIGHT = (255, 226, 77)
_fonts = {}


def kfont(size, bold=True):
    key = (max(10, int(size)), bold)
    if key not in _fonts:
        _fonts[key] = ImageFont.truetype(os.path.join(FONT_DIR, "Kalam-Bold.ttf" if bold else "Kalam-Regular.ttf"), key[0])
    return _fonts[key]


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def inr(n):
    s = str(int(round(n)))
    if len(s) <= 3:
        return s
    last3, rest, parts = s[-3:], s[:-3], []
    while len(rest) > 2:
        parts.insert(0, rest[-2:])
        rest = rest[:-2]
    if rest:
        parts.insert(0, rest)
    return ",".join(parts) + "," + last3


def money(n, cur="₹"):
    return cur + (inr(n) if cur == "₹" else f"{int(round(n)):,}")


# ---------------- wobbly geometry ----------------
class Wobble:
    def __init__(self, seed):
        self.r = np.random.default_rng(seed)

    def line(self, pts, amp=2.2, step=6.0):
        """Resample a polyline every few pixels and add a gentle hand wobble."""
        out = []
        ph = self.r.uniform(0, 6.28, 3)
        dist = 0.0
        for (x0, y0), (x1, y1) in zip(pts[:-1], pts[1:]):
            L = math.hypot(x1 - x0, y1 - y0)
            n = max(1, int(L / step))
            nx, ny = (-(y1 - y0) / L, (x1 - x0) / L) if L else (0, 0)
            for k in range(n):
                t = k / n
                d = dist + t * L
                off = amp * (math.sin(d * 0.021 + ph[0]) + 0.5 * math.sin(d * 0.057 + ph[1]) + 0.3 * math.sin(d * 0.13 + ph[2])) / 1.8
                out.append((x0 + (x1 - x0) * t + nx * off, y0 + (y1 - y0) * t + ny * off))
            dist += L
        out.append(pts[-1])
        return out

    def ellipse(self, cx, cy, rx, ry, start=-2.2, turns=1.08, amp=3.0):
        n = int(max(rx, ry) * turns * 0.9) + 20
        pts = []
        ph = self.r.uniform(0, 6.28)
        for k in range(n + 1):
            a = start + 2 * math.pi * turns * k / n
            g = 1 + 0.03 * math.sin(3 * a + ph) + amp / max(rx, ry) * math.sin(7 * a + ph)
            pts.append((cx + rx * g * math.cos(a), cy + ry * g * math.sin(a)))
        return pts

    def rect(self, x0, y0, x1, y1):
        return self.line([(x0, y0), (x1, y0 + 1), (x1 - 1, y1), (x0 + 1, y1 - 1), (x0, y0 + 2)])

    def hatch(self, x0, y0, x1, y1, gap=16):
        """Diagonal marker fill inside a box, drawn as one zig-zag."""
        pts, k, flip = [], -(y1 - y0), False
        while k < (x1 - x0):
            a = (x0 + max(k, 0), y0 + max(-k, 0))
            b_x = x0 + min(k + (y1 - y0), x1 - x0)
            b = (b_x, y0 + (b_x - x0 - k))
            pts += [b, a] if flip else [a, b]
            flip = not flip
            k += gap
        return [(clamp(x, x0 + 3, x1 - 3), clamp(y, y0 + 3, y1 - 3)) for x, y in pts]


def icon_strokes(w, name, cx, cy, s):
    """Simple doodle icons around (cx, cy), size s (about the icon's half width). Returns list of point lists."""
    L, E = w.line, w.ellipse
    if name == "house":
        return [L([(cx - s, cy), (cx, cy - s * 0.9), (cx + s, cy)]),
                L([(cx - s * 0.75, cy - s * 0.15), (cx - s * 0.75, cy + s * 0.8), (cx + s * 0.75, cy + s * 0.8), (cx + s * 0.75, cy - s * 0.15)]),
                L([(cx - s * 0.2, cy + s * 0.8), (cx - s * 0.2, cy + s * 0.3), (cx + s * 0.2, cy + s * 0.3), (cx + s * 0.2, cy + s * 0.8)])]
    if name == "coin":
        return [E(cx, cy, s * 0.8, s * 0.8), E(cx, cy, s * 0.62, s * 0.62, turns=1.0),
                L([(cx - s * 0.25, cy - s * 0.3), (cx + s * 0.25, cy - s * 0.3)]), L([(cx - s * 0.25, cy - s * 0.1), (cx + s * 0.25, cy - s * 0.1)]),
                L([(cx - s * 0.25, cy - s * 0.3), (cx, cy - s * 0.3), (cx + s * 0.12, cy - s * 0.18), (cx, cy + s * 0.02), (cx - s * 0.25, cy + s * 0.02), (cx + s * 0.2, cy + s * 0.4)])]
    if name == "piggy":
        return [E(cx, cy, s, s * 0.7), E(cx + s * 1.0, cy - s * 0.05, s * 0.22, s * 0.25, turns=1.0),
                L([(cx - s * 0.5, cy + s * 0.6), (cx - s * 0.5, cy + s * 0.95)]), L([(cx + s * 0.45, cy + s * 0.6), (cx + s * 0.45, cy + s * 0.95)]),
                L([(cx - s * 0.2, cy - s * 0.68), (cx + s * 0.2, cy - s * 0.68)]), E(cx + s * 0.5, cy - s * 0.25, 6, 6, turns=1.0),
                L([(cx - s, cy), (cx - s * 1.25, cy - s * 0.15), (cx - s * 1.1, cy - s * 0.35)])]
    if name in ("arrow_up", "chart"):
        pts = [(cx - s, cy + s * 0.6), (cx - s * 0.4, cy + s * 0.1), (cx, cy + s * 0.3), (cx + s * 0.8, cy - s * 0.6)]
        out = [L(pts), L([(cx + s * 0.35, cy - s * 0.62), (cx + s * 0.8, cy - s * 0.6), (cx + s * 0.75, cy - s * 0.15)])]
        if name == "chart":
            out.insert(0, L([(cx - s * 1.1, cy - s), (cx - s * 1.1, cy + s * 0.8), (cx + s, cy + s * 0.8)]))
        return out
    if name == "arrow_down":
        return [L([(cx - s, cy - s * 0.6), (cx - s * 0.4, cy - s * 0.1), (cx, cy - s * 0.3), (cx + s * 0.8, cy + s * 0.6)]),
                L([(cx + s * 0.35, cy + s * 0.62), (cx + s * 0.8, cy + s * 0.6), (cx + s * 0.75, cy + s * 0.15)])]
    if name == "bank":
        out = [L([(cx - s, cy - s * 0.35), (cx, cy - s), (cx + s, cy - s * 0.35), (cx - s, cy - s * 0.35)]),
               L([(cx - s, cy + s * 0.8), (cx + s, cy + s * 0.8)])]
        for k in range(4):
            x = cx - s * 0.7 + k * s * 0.47
            out.append(L([(x, cy - s * 0.2), (x, cy + s * 0.7)]))
        return out
    if name == "clock":
        return [E(cx, cy, s * 0.85, s * 0.85), L([(cx, cy - s * 0.55), (cx, cy), (cx + s * 0.4, cy + s * 0.2)])]
    if name == "calendar":
        out = [w.rect(cx - s, cy - s * 0.75, cx + s, cy + s * 0.85), L([(cx - s, cy - s * 0.35), (cx + s, cy - s * 0.35)]),
               L([(cx - s * 0.5, cy - s * 0.95), (cx - s * 0.5, cy - s * 0.6)]), L([(cx + s * 0.5, cy - s * 0.95), (cx + s * 0.5, cy - s * 0.6)])]
        out.append(L([(cx - s * 0.25, cy + s * 0.25), (cx - s * 0.05, cy + s * 0.5), (cx + s * 0.4, cy - s * 0.05)]))
        return out
    if name == "wallet":
        return [w.rect(cx - s, cy - s * 0.6, cx + s, cy + s * 0.7), w.rect(cx + s * 0.35, cy - s * 0.15, cx + s * 1.05, cy + s * 0.3),
                L([(cx - s * 0.9, cy - s * 0.6), (cx + s * 0.5, cy - s * 0.95), (cx + s * 0.7, cy - s * 0.6)])]
    if name == "document":
        out = [L([(cx - s * 0.7, cy - s), (cx + s * 0.35, cy - s), (cx + s * 0.7, cy - s * 0.6), (cx + s * 0.7, cy + s), (cx - s * 0.7, cy + s), (cx - s * 0.7, cy - s)])]
        for k in range(3):
            y = cy - s * 0.35 + k * s * 0.4
            out.append(L([(cx - s * 0.4, y), (cx + s * 0.4, y)]))
        return out
    if name == "person":
        return [E(cx, cy - s * 0.65, s * 0.3, s * 0.3), L([(cx, cy - s * 0.35), (cx, cy + s * 0.35)]),
                L([(cx - s * 0.5, cy - s * 0.05), (cx, cy - s * 0.15), (cx + s * 0.5, cy - s * 0.05)]),
                L([(cx - s * 0.4, cy + s * 0.95), (cx, cy + s * 0.35), (cx + s * 0.4, cy + s * 0.95)])]
    if name == "bulb":
        return [E(cx, cy - s * 0.2, s * 0.6, s * 0.6, start=2.2, turns=0.8), L([(cx - s * 0.3, cy + s * 0.35), (cx - s * 0.3, cy + s * 0.7), (cx + s * 0.3, cy + s * 0.7), (cx + s * 0.3, cy + s * 0.35)]),
                L([(cx - s * 0.2, cy + s * 0.9), (cx + s * 0.2, cy + s * 0.9)]),
                L([(cx - s, cy - s * 0.9), (cx - s * 0.8, cy - s * 0.7)]), L([(cx + s, cy - s * 0.9), (cx + s * 0.8, cy - s * 0.7)])]
    if name == "warning":
        return [L([(cx, cy - s), (cx + s, cy + s * 0.75), (cx - s, cy + s * 0.75), (cx, cy - s)]),
                L([(cx, cy - s * 0.4), (cx, cy + s * 0.2)]), E(cx, cy + s * 0.48, 5, 5, turns=1.0)]
    if name == "phone":
        return [w.rect(cx - s * 0.5, cy - s, cx + s * 0.5, cy + s), L([(cx - s * 0.12, cy + s * 0.8), (cx + s * 0.12, cy + s * 0.8)])]
    return []


def auto_icon(text):
    t = text.lower()
    for words, name in [(("emi", "loan", "home", "house", "rent"), "house"), (("save", "saving", "piggy"), "piggy"),
                        (("bank", "rbi", "fd", "deposit"), "bank"), (("tax", "itr", "form", "return"), "document"),
                        (("deadline", "date", "december", "january", "month"), "calendar"),
                        (("hike", "rise", "up", "grow", "increase", "inflation"), "arrow_up"),
                        (("fall", "drop", "down", "cut"), "arrow_down"), (("salary", "income", "rupee", "money", "₹"), "coin"),
                        (("spend", "wallet", "pay"), "wallet"), (("time", "year", "long"), "clock"),
                        (("mistake", "warning", "avoid", "risk"), "warning"), (("tip", "idea", "trick", "lesson"), "bulb")]:
        if any(w in t for w in words):
            return name
    return "coin"


# ---------------- building one scene's drawing ----------------
class Board:
    """Collects drawing items in order. Each item has a cost (how long the pen spends on it)."""

    def __init__(self, seed):
        self.w = Wobble(seed)
        self.items = []

    def stroke(self, pts, color=INK, width=7):
        if len(pts) < 2:
            return
        seg = [math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(pts[:-1], pts[1:])]
        cum = np.concatenate([[0], np.cumsum(seg)])
        self.items.append({"kind": "stroke", "pts": pts, "cum": cum, "len": cum[-1], "color": color, "width": width,
                           "cost": cum[-1] * 0.8})

    def text(self, txt, cx, y, size, color=INK, maxw=900, bold=True):
        f = kfont(size, bold)
        probe = ImageDraw.Draw(Image.new("L", (1, 1)))
        while probe.textlength(txt, font=f) > maxw and f.size > 24:
            f = kfont(f.size - 4, bold)
        tw = int(probe.textlength(txt, font=f)) + 12
        asc, desc = f.getmetrics()
        th = asc + desc + 10
        img = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
        ImageDraw.Draw(img).text((6, 4), txt, font=f, fill=color + (255,))
        x0 = int(cx - tw / 2)
        self.items.append({"kind": "text", "img": np.array(img), "x": x0, "y": int(y), "w": tw, "h": th,
                           "cost": tw * 1.3 + 40})
        return x0, int(y), tw, th


def build(sc, spec, box):
    """Turns a scene into drawing items inside box=(x0, y0, x1, y1)."""
    bx0, by0, bx1, by1 = box
    cx, bw = (bx0 + bx1) / 2, bx1 - bx0
    u = bw / 1000.0  # unit scale
    b = Board(abs(hash(sc.get("say", ""))) % (2 ** 31))
    w = b.w
    kind = sc.get("type", "headline")
    cur = spec.get("currency", "₹")

    if kind == "headline":
        lines = sc.get("lines", [])
        hi = sc.get("highlight", len(lines) - 1)
        name = sc.get("icon") or auto_icon(sc.get("say", "") + " " + " ".join(lines))
        for pts in icon_strokes(w, name, cx, by0 + 150 * u, 120 * u):
            b.stroke(pts, INK, 7 * u + 1)
        y = by0 + 360 * u
        for i, line in enumerate(lines):
            big = i == hi
            x, yy, tw, th = b.text(line, cx, y, (150 if big else 92) * u, RED if big else INK, bw - 40)
            if big:
                b.stroke(w.line([(x + 20, yy + th + 4), (x + tw - 20, yy + th - 4)], amp=3), RED, 9 * u + 1)
            y += (th + 40 * u) if big else (th + 15 * u)

    elif kind == "counter":
        b.text(sc.get("label", ""), cx, by0 + 160 * u, 92 * u, INK, bw - 40)
        val = money(sc["value"], cur)
        x, y, tw, th = b.text(val, cx, by0 + 330 * u, 190 * u, GREEN, bw - 60)
        b.stroke(w.ellipse(cx, y + th / 2, tw / 2 + 50 * u, th / 2 + 40 * u), GREEN, 8 * u + 1)
        if sc.get("suffix"):
            b.text(sc["suffix"], cx, y + th + 90 * u, 70 * u, INK, bw - 40, bold=False)
        for pts in icon_strokes(w, sc.get("icon") or "coin", bx1 - 120 * u, by0 + 120 * u, 70 * u):
            b.stroke(pts, INK, 6 * u + 1)

    elif kind == "split":
        segs, act, total = sc["segments"], sc["active"], sc["total"]
        b.text(f"Income {money(total, cur)}", cx, by0 + 20 * u, 90 * u, INK, bw - 40)
        top, rowh, x0, maxw = by0 + 190 * u, 150 * u, bx0 + 30 * u, bw * 0.58
        biggest = max(s["pct"] for s in segs)
        for i, sg in enumerate(segs[: act + 1]):
            col = tuple(sg.get("color", SEG_COLORS[i % len(SEG_COLORS)]))
            y = top + i * rowh
            x1 = x0 + maxw * sg["pct"] / biggest
            b.stroke(w.rect(x0, y, x1, y + 105 * u), INK, 6 * u + 1)
            b.stroke(w.hatch(x0, y, x1, y + 105 * u, gap=int(22 * u) + 4), col, 6 * u + 1)
            label = f"{sg['pct']}% {sg['name']}"
            probe = ImageDraw.Draw(Image.new("L", (1, 1)))
            lw = min(probe.textlength(label, font=kfont(62 * u)), bx1 - x1 - 40 * u)
            b.text(label, x1 + 25 * u + lw / 2, y + 14 * u, 62 * u, INK if i == act else (120, 118, 110), bx1 - x1 - 40 * u)
        sg = segs[act]
        col = tuple(sg.get("color", SEG_COLORS[act % len(SEG_COLORS)]))
        y = top + len(segs) * rowh + 60 * u
        x, yy, tw, th = b.text(money(total * sg["pct"] / 100, cur), cx, y, 170 * u, col, bw - 60)
        b.stroke(w.line([(x + 10, yy + th), (x + tw - 10, yy + th - 6)], amp=3), col, 9 * u + 1)
        if sg.get("sub"):
            b.text(sg["sub"], cx, yy + th + 40 * u, 70 * u, INK, bw - 40)
        if sg.get("items"):
            b.text(" · ".join(sg["items"]), cx, yy + th + 150 * u, 60 * u, INK, bw - 40, bold=False)

    elif kind == "growth":
        m, n = sc["monthly"], sc.get("months", 12)
        b.text(f"{money(m, cur)} × {n} months", cx, by0 + 10 * u, 78 * u, INK, bw - 40)
        gx0, gx1, gy1, gh = bx0 + 70 * u, bx1 - 40 * u, by0 + 860 * u, 520 * u
        b.stroke(w.line([(gx0, gy1 - gh - 20 * u), (gx0, gy1), (gx1, gy1)]), INK, 7 * u + 1)
        bwid = (gx1 - gx0 - 30 * u) / n
        for i in range(n):
            h = gh * (i + 1) / n
            x = gx0 + 20 * u + i * bwid
            b.stroke(w.rect(x, gy1 - h, x + bwid * 0.7, gy1), GREEN, 5 * u + 1)
        b.stroke(w.line([(gx0 + 30 * u, gy1 - 60 * u), (gx1 - 60 * u, gy1 - gh - 40 * u)], amp=2), RED, 8 * u + 1)
        b.stroke(w.line([(gx1 - 120 * u, gy1 - gh - 50 * u), (gx1 - 60 * u, gy1 - gh - 40 * u), (gx1 - 90 * u, gy1 - gh + 15 * u)]), RED, 8 * u + 1)
        x, y, tw, th = b.text(money(m * n, cur), cx, gy1 + 30 * u, 170 * u, GREEN, bw - 60)
        if sc.get("tagline"):
            b.text(sc["tagline"], cx, y + th + 10 * u, 70 * u, RED, bw - 40)

    elif kind == "list":
        x, y, tw, th = b.text(sc.get("title", ""), cx, by0 + 40 * u, 100 * u, INK, bw - 40)
        b.stroke(w.line([(x + 20, y + th + 2), (x + tw - 20, y + th - 6)], amp=3), RED, 8 * u + 1)
        yy = y + th + 70 * u
        items = sc.get("items", [])
        step = min(170 * u, (by1 - yy - 40 * u) / max(1, len(items)))
        for j, item in enumerate(items):
            col = SEG_COLORS[j % len(SEG_COLORS)]
            bx = bx0 + 50 * u
            b.stroke(w.rect(bx, yy + 10 * u, bx + 70 * u, yy + 80 * u), INK, 6 * u + 1)
            b.stroke(w.line([(bx + 12 * u, yy + 45 * u), (bx + 32 * u, yy + 70 * u), (bx + 85 * u, yy - 5 * u)], amp=1.5), col, 9 * u + 1)
            f_size = 68 * u
            probe = ImageDraw.Draw(Image.new("L", (1, 1)))
            tw2 = probe.textlength(item, font=kfont(f_size))
            maxw2 = bw - 200 * u
            b.text(item, bx + 120 * u + min(tw2, maxw2) / 2 + 6, yy, f_size, INK, maxw2)
            yy += step

    elif kind == "cta":
        y = by0 + 120 * u
        for line in sc.get("lines", ["Follow for daily", "money tips"]):
            x, y0, tw, th = b.text(line, cx, y, 100 * u, INK, bw - 40)
            y += th + 10 * u
        label = sc.get("button", "SUBSCRIBE")
        x, yb, tw, th = b.text(label, cx, y + 120 * u, 110 * u, RED, bw - 120)
        b.stroke(w.rect(x - 40 * u, yb - 20 * u, x + tw + 40 * u, yb + th + 20 * u), RED, 9 * u + 1)
        for pts in icon_strokes(w, "bulb" if "tip" in " ".join(sc.get("lines", [])).lower() else "person", cx, yb + th + 260 * u, 90 * u):
            b.stroke(pts, INK, 7 * u + 1)
    center_vertically(b, by0, by1)
    return b


def center_vertically(b, by0, by1):
    """Moves the whole drawing so it sits in the middle of the drawing area."""
    ys = []
    for it in b.items:
        if it["kind"] == "stroke":
            ys += [p[1] for p in it["pts"]]
        else:
            ys += [it["y"], it["y"] + it["h"]]
    if not ys:
        return
    lo, hi = min(ys), max(ys)
    dy = (by0 + by1) / 2 - (lo + hi) / 2
    dy = max(by0 - lo, min(dy, by1 - hi))
    for it in b.items:
        if it["kind"] == "stroke":
            it["pts"] = [(x, y + dy) for x, y in it["pts"]]
        else:
            it["y"] = int(it["y"] + dy)


# ---------------- drawing frames ----------------
_paper = {}


def paper(size):
    if size not in _paper:
        fw, fh = size
        rng = np.random.default_rng(5)
        base = np.empty((fh, fw, 3), np.uint8)
        noise = rng.integers(-6, 7, (fh // 4 + 1, fw // 4 + 1)).astype(np.int16)
        noise = np.kron(noise, np.ones((4, 4), np.int16))[:fh, :fw]
        for c in range(3):
            base[..., c] = np.clip(PAPER[c] + noise, 0, 255)
        _paper[size] = base
    return _paper[size]


class SceneDrawer:
    """Draws one scene frame by frame. Ink is added incrementally, so each frame only draws what is new."""

    def __init__(self, sc, spec, size, box, dur, first=False):
        self.size, self.dur = size, dur
        self.board = build(sc, spec, box)
        fw, fh = size
        self.surface = cairo.ImageSurface(cairo.FORMAT_RGB24, fw, fh)
        self.buf = np.ndarray((fh, fw, 4), np.uint8, buffer=self.surface.get_data())
        p = paper(size)
        self.buf[..., 0], self.buf[..., 1], self.buf[..., 2] = p[..., 2], p[..., 1], p[..., 0]  # BGRX
        self.ctx = cairo.Context(self.surface)
        self.ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        self.ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        total = sum(it["cost"] for it in self.board.items) or 1.0
        draw_time = clamp(dur * (0.45 if first else 0.62), 0.8, 6.0)
        self.speed = total / draw_time
        self.done = [0.0] * len(self.board.items)
        self.pen = (fw * 0.8, fh * 0.9)
        self.finished_at = None

    def _draw_stroke(self, it, a, b):
        pts, cum = it["pts"], it["cum"]
        L = it["len"]
        a, b = a * L, b * L
        i0 = int(np.searchsorted(cum, a, side="right") - 1)
        i1 = int(np.searchsorted(cum, b, side="right") - 1)
        ctx = self.ctx
        r, g, bl = [c / 255 for c in it["color"]]
        ctx.set_source_rgb(r, g, bl)
        ctx.set_line_width(it["width"])

        def at(d):
            k = int(clamp(np.searchsorted(cum, d, side="right") - 1, 0, len(pts) - 2))
            seg = cum[k + 1] - cum[k] or 1
            t = (d - cum[k]) / seg
            return (pts[k][0] + (pts[k + 1][0] - pts[k][0]) * t, pts[k][1] + (pts[k + 1][1] - pts[k][1]) * t)

        start = at(a)
        ctx.move_to(*start)
        for k in range(max(i0 + 1, 0), min(i1 + 1, len(pts))):
            ctx.line_to(*pts[k])
        end = at(b)
        ctx.line_to(*end)
        ctx.stroke()
        return end

    def _draw_text(self, it, a, b):
        x, y, w, h, img = it["x"], it["y"], it["w"], it["h"], it["img"]
        c0, c1 = int(a * w), int(b * w)
        if c1 <= c0:
            return (x + c1, y + h * 0.6)
        fw, fh = self.size
        xs0, xs1 = max(0, x + c0), min(fw, x + c1)
        ys0, ys1 = max(0, y), min(fh, y + h)
        if xs1 > xs0 and ys1 > ys0:
            src = img[ys0 - y: ys1 - y, xs0 - x: xs1 - x]
            al = src[..., 3:4].astype(np.uint16)
            dst = self.buf[ys0:ys1, xs0:xs1, :3]
            rgb = src[..., [2, 1, 0]].astype(np.uint16)  # to BGR
            dst[:] = ((rgb * al + dst.astype(np.uint16) * (255 - al)) // 255).astype(np.uint8)
        wig = math.sin(c1 * 0.15) * h * 0.18
        return (x + c1, y + h * 0.62 + wig)

    def frame(self, lt):
        budget = lt * self.speed
        acc = 0.0
        tip = None
        self.surface.flush()
        for i, it in enumerate(self.board.items):
            cost = it["cost"]
            target = clamp((budget - acc) / cost) if cost else 1.0
            acc += cost
            if target > self.done[i]:
                fn = self._draw_stroke if it["kind"] == "stroke" else self._draw_text
                tip = fn(it, self.done[i], target)
                self.done[i] = target
            if target < 1.0:
                break
        self.surface.mark_dirty()
        if tip is not None:
            self.pen = tip
        elif self.finished_at is None and all(d >= 1.0 for d in self.done):
            self.finished_at = lt
        img = Image.fromarray(self.buf[..., [2, 1, 0]].copy())
        px, py = self.pen
        if self.finished_at is not None:  # the pen leaves the paper
            k = clamp((lt - self.finished_at) / 0.5)
            px, py = px + k * 700, py + k * 900
        draw_pen(img, px, py)
        return img


def draw_pen(img, x, y):
    """A marker pen whose tip touches (x, y)."""
    d = ImageDraw.Draw(img)
    ang = math.radians(-58)
    ux, uy = math.cos(ang), math.sin(ang)  # along the pen, towards the top end
    nx, ny = -uy, ux

    def P(a, b):
        return (x + ux * a + nx * b, y - uy * a * -1 + ny * b) if False else (x + ux * a + nx * b, y + uy * a + ny * b)

    sh = 14  # soft shadow
    d.polygon([(px + sh, py + sh) for px, py in [P(30, -24), P(330, -24), P(330, 24), P(30, 24)]], fill=(205, 200, 190))
    d.polygon([P(0, 0), P(34, -11), P(34, 11)], fill=(30, 30, 34))           # tip
    d.polygon([P(34, -20), P(80, -26), P(80, 26), P(34, 20)], fill=(60, 60, 66))  # nose
    d.polygon([P(80, -26), P(300, -26), P(300, 26), P(80, 26)], fill=(235, 235, 238))  # barrel
    d.polygon([P(120, -26), P(150, -26), P(150, 26), P(120, 26)], fill=RED)  # band
    d.polygon([P(300, -28), P(345, -28), P(345, 28), P(300, 28)], fill=(40, 40, 46))  # cap end
    d.line([P(80, -26), P(300, -26)], fill=(150, 150, 155), width=3)


def karaoke(img, sc, lt, dur, cx, y, maxw, size):
    """Handwritten captions; the spoken word gets a yellow highlighter mark."""
    import render  # reuse word timing
    words, times, groups = render.word_timeline(sc["say"], dur)
    if not words:
        return
    cur = max(i for i in range(len(words)) if times[i] <= lt) if lt >= 0 else 0
    grp = next(g for g in groups if cur in g)
    d = ImageDraw.Draw(img)
    f = kfont(size)
    space = d.textlength(" ", font=f)
    widths = [d.textlength(words[i], font=f) for i in grp]
    total = sum(widths) + space * (len(grp) - 1)
    if total > maxw:
        f = kfont(size * maxw / total)
        space = d.textlength(" ", font=f)
        widths = [d.textlength(words[i], font=f) for i in grp]
        total = sum(widths) + space * (len(grp) - 1)
    x = cx - total / 2
    asc, desc = f.getmetrics()
    for k, i in enumerate(grp):
        if i == cur:
            grow = clamp((lt - times[i]) / 0.12)
            d.rounded_rectangle([x - 10, y + asc * 0.35, x + 10 + widths[k] * grow, y + asc + desc * 0.6], radius=10, fill=HIGHLIGHT)
        d.text((x, y), words[i], font=f, fill=INK)
        x += widths[k] + space
