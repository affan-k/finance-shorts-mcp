"""3D style: glossy coin stacks in a dark 3D space, one continuous camera, numbers that count up.

Used when the spec has "style": "3d". Spec layout:
  "objects": [{"id": "a", "x": -1.6, "z": 0, "name": "Riya", "sub": "starts at 25", "metal": "gold"}, ...]
  "value_per_unit": 2000000   (rupees per 1 unit of stack height; stacks have radius 1)
  each scene:
    "say": spoken line
    "values": {"a": 2100000, ...}      stack values at the END of this scene (omit = unchanged)
    "grow": [0.1, 0.8]                 part of the scene during which stacks change
    "cam": [[x, y, z], [x, y, z]]      camera position at scene start and end
    "look": [[x, y, z], [x, y, z]]     point the camera looks at, start and end
    "lines": ["Same savings.", "3x the money?"], "highlight": 1   big text at the top (optional)
    "labels": true                     show names under stacks; "values_shown": true shows counters on top
"""
import math, os
import numpy as np
import cairocffi as cairo
from PIL import Image

W, H, FPS = 1080, 1920, 30
FONT = "Poppins"
METALS = {
    "gold": [(0.40, 0.25, 0.02), (0.98, 0.78, 0.25), (1.0, 0.93, 0.62), (0.55, 0.36, 0.04)],
    "silver": [(0.32, 0.36, 0.42), (0.80, 0.84, 0.90), (0.97, 0.98, 1.0), (0.42, 0.46, 0.52)],
}
COIN = 0.11  # coin thickness in world units


def ease(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def ease_out(x):
    x = max(0.0, min(1.0, x))
    return 1 - (1 - x) ** 3


class Camera:
    def __init__(self, pos, look, fov=42):
        self.p = np.array(pos, float)
        f = np.array(look, float) - self.p
        self.f = f / np.linalg.norm(f)
        r = np.cross(self.f, [0, 1, 0])
        self.r = r / np.linalg.norm(r)
        self.u = np.cross(self.r, self.f)
        self.F = (H / 2) / math.tan(math.radians(fov) / 2)

    def proj(self, X):
        d = np.asarray(X, float) - self.p
        z = d @ self.f
        z = np.maximum(z, 0.05)
        return W / 2 + (d @ self.r) / z * self.F, H * 0.5 - (d @ self.u) / z * self.F, z


def hull(pts):
    pts = sorted(map(tuple, pts))
    if len(pts) < 3:
        return pts

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo, up = [], []
    for p in pts:
        while len(lo) >= 2 and cross(lo[-2], lo[-1], p) <= 0:
            lo.pop()
        lo.append(p)
    for p in reversed(pts):
        while len(up) >= 2 and cross(up[-2], up[-1], p) <= 0:
            up.pop()
        up.append(p)
    return lo[:-1] + up[:-1]


ANG = np.linspace(0, 2 * math.pi, 72, endpoint=False)
CIRC = np.stack([np.cos(ANG), np.zeros_like(ANG), np.sin(ANG)], 1)


def poly(ctx, xs, ys):
    ctx.move_to(xs[0], ys[0])
    for x, y in zip(xs[1:], ys[1:]):
        ctx.line_to(x, y)
    ctx.close_path()


def draw_background(ctx, cam, t):
    g = cairo.LinearGradient(0, 0, 0, H)
    g.add_color_stop_rgb(0, 0.04, 0.05, 0.13)
    g.add_color_stop_rgb(0.55, 0.09, 0.06, 0.22)
    g.add_color_stop_rgb(1, 0.03, 0.03, 0.08)
    ctx.set_source(g)
    ctx.paint()
    # glowing floor grid
    ctx.set_line_width(2)
    for k in range(-12, 13):
        for a, b in (((k, 0, -12), (k, 0, 12)), ((-12, 0, k), (12, 0, k))):
            pa, pb = np.array(a, float), np.array(b, float)
            seg = np.linspace(0, 1, 25)[:, None]
            P = pa + (pb - pa) * seg
            x, y, z = cam.proj(P)
            for i in range(len(seg) - 1):
                if z[i] < 0.3 or z[i + 1] < 0.3:
                    continue
                dist = (z[i] + z[i + 1]) / 2
                al = max(0.0, 0.22 - dist * 0.009)
                if al <= 0.01:
                    continue
                ctx.set_source_rgba(0.55, 0.45, 1.0, al)
                ctx.move_to(x[i], y[i])
                ctx.line_to(x[i + 1], y[i + 1])
                ctx.stroke()
    # floor glow under the stacks
    x, y, z = cam.proj(np.array([[0, 0, 0]]))
    rg = cairo.RadialGradient(x[0], y[0], 10, x[0], y[0], 900)
    rg.add_color_stop_rgba(0, 0.6, 0.45, 1.0, 0.25)
    rg.add_color_stop_rgba(1, 0.6, 0.45, 1.0, 0.0)
    ctx.set_source(rg)
    ctx.paint()


_parts = np.random.default_rng(4).uniform([-14, 0.3, -14], [14, 14, 14], (90, 3))


def draw_particles(ctx, cam, t):
    P = _parts + np.stack([np.sin(t * 0.3 + _parts[:, 0]) * 0.3, np.full(len(_parts), (t * 0.15) % 3.0), np.cos(t * 0.25 + _parts[:, 2]) * 0.3], 1)
    x, y, z = cam.proj(P)
    for i in np.argsort(-z):
        if z[i] < 0.5:
            continue
        r = max(1.5, 60 / z[i])
        al = max(0.0, min(0.35, 2.5 / z[i]))
        g = cairo.RadialGradient(x[i], y[i], 0, x[i], y[i], r)
        g.add_color_stop_rgba(0, 1.0, 0.85, 0.5, al)
        g.add_color_stop_rgba(1, 1.0, 0.85, 0.5, 0)
        ctx.set_source(g)
        ctx.arc(x[i], y[i], r, 0, 2 * math.pi)
        ctx.fill()


def draw_stack(ctx, cam, cx, cz, h, metal):
    c = np.array([cx, 0, cz])
    cols = METALS[metal]
    # soft shadow
    for k, (rad, al) in enumerate([(1.9, 0.10), (1.55, 0.14), (1.25, 0.18)]):
        x, y, z = cam.proj(c + CIRC * rad)
        ctx.set_source_rgba(0, 0, 0, al)
        poly(ctx, x, y)
        ctx.fill()
    h = max(h, COIN)
    bx, by, bz = cam.proj(c + CIRC)
    top = c + CIRC + np.array([0, h, 0])
    tx, ty, tz = cam.proj(top)
    outline = hull(np.concatenate([np.stack([bx, by], 1), np.stack([tx, ty], 1)]))
    xs = [p[0] for p in outline]
    left, right = min(xs), max(xs)
    g = cairo.LinearGradient(left, 0, right, 0)
    g.add_color_stop_rgb(0.0, *cols[0])
    g.add_color_stop_rgb(0.33, *cols[1])
    g.add_color_stop_rgb(0.47, *cols[2])
    g.add_color_stop_rgb(0.62, *cols[1])
    g.add_color_stop_rgb(1.0, *cols[3])
    ctx.set_source(g)
    poly(ctx, [p[0] for p in outline], [p[1] for p in outline])
    ctx.fill()
    # coin edges on the side (front half only)
    to_cam = cam.p - c
    front = (CIRC[:, 0] * to_cam[0] + CIRC[:, 2] * to_cam[2]) > 0
    n = int(h / COIN)
    _, y0s, _ = cam.proj(np.array([c, c + [0, COIN, 0]]))
    step = max(1, int(math.ceil(3.5 / max(abs(y0s[0] - y0s[1]), 0.01))))
    ctx.set_line_width(1.6)
    ctx.set_source_rgba(cols[0][0], cols[0][1], cols[0][2], 0.55)
    idx = np.where(front)[0]
    order = np.argsort((ANG[idx] - ANG[idx][0]) % (2 * math.pi))
    idx = idx[order]
    for k in range(step, n, step):
        x, y, z = cam.proj(c + CIRC[idx] + np.array([0, k * COIN, 0]))
        # front arc as one path (break where the angle jumps)
        ctx.move_to(x[0], y[0])
        for i in range(1, len(x)):
            if abs(x[i] - x[i - 1]) > 200:
                ctx.move_to(x[i], y[i])
            else:
                ctx.line_to(x[i], y[i])
        ctx.stroke()
    # top face
    pcx, pcy, _ = cam.proj(c + [0, h, 0])
    rg = cairo.RadialGradient(pcx - 30, pcy - 20, 5, pcx, pcy, max(abs(max(tx) - min(tx)), 10) * 0.7)
    rg.add_color_stop_rgb(0, *cols[2])
    rg.add_color_stop_rgb(0.6, *cols[1])
    rg.add_color_stop_rgb(1, *cols[0])
    ctx.set_source(rg)
    poly(ctx, tx, ty)
    ctx.fill()
    ctx.set_source_rgba(*cols[3], 0.9)
    ctx.set_line_width(3)
    poly(ctx, tx, ty)
    ctx.stroke()
    # embossed rupee sign on the top face (drawn in the face's perspective)
    rr = np.array([cam.r[0], 0, cam.r[2]]); rr /= np.linalg.norm(rr) or 1
    tw = -np.array([cam.f[0], 0, cam.f[2]]); tw /= np.linalg.norm(tw) or 1   # towards the viewer
    ax, ay, _ = cam.proj(c + [0, h, 0] + rr * 0.62)
    bxp, byp, _ = cam.proj(c + [0, h, 0] + tw * 0.62)
    m = cairo.Matrix(ax - pcx, ay - pcy, bxp - pcx, byp - pcy, pcx, pcy)
    ctx.save()
    try:
        ctx.transform(m)
        ctx.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        ctx.set_font_size(1.3)
        ext = ctx.text_extents("₹")
        ctx.move_to(-ext[2] / 2 - ext[0], ext[3] / 2)
        ctx.text_path("₹")
        ctx.restore()
        ctx.set_source_rgba(*cols[3], 0.75)
        ctx.fill()
    except cairo.Error:
        ctx.restore()
    return pcx, pcy


def falling_coin(ctx, cam, cx, cz, y, metal):
    """A single coin dropping onto a stack."""
    draw_stack_part = METALS[metal]
    c = np.array([cx, y, cz])
    tx, ty, _ = cam.proj(c + CIRC + [0, COIN, 0])
    bx, by, _ = cam.proj(c + CIRC)
    outline = hull(np.concatenate([np.stack([bx, by], 1), np.stack([tx, ty], 1)]))
    ctx.set_source_rgb(*draw_stack_part[1])
    poly(ctx, [p[0] for p in outline], [p[1] for p in outline])
    ctx.fill()
    ctx.set_source_rgb(*draw_stack_part[2])
    poly(ctx, tx, ty)
    ctx.fill()


def text(ctx, s, x, y, size, rgb=(1, 1, 1), anchor="center", weight=cairo.FONT_WEIGHT_BOLD, alpha=1.0, glow=True):
    ctx.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, weight)
    ctx.set_font_size(size)
    ext = ctx.text_extents(s)
    w = ext[4]
    while w > W - 80 and size > 20:
        size *= 0.92
        ctx.set_font_size(size)
        ext = ctx.text_extents(s)
        w = ext[4]
    x0 = x - w / 2 if anchor == "center" else x
    if glow:
        for k, a in [(10, 0.10), (5, 0.18)]:
            ctx.set_source_rgba(0, 0, 0, a * alpha)
            ctx.set_line_width(k * 2)
            ctx.move_to(x0, y)
            ctx.text_path(s)
            ctx.stroke()
    ctx.set_source_rgba(*rgb, alpha)
    ctx.move_to(x0, y)
    ctx.show_text(s)
    return w


def pill(ctx, s, x, y, size, bg, fg=(0.05, 0.05, 0.1), alpha=1.0):
    ctx.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(size)
    ext = ctx.text_extents(s)
    w, h = ext[4] + size * 1.2, size * 1.6
    r = h / 2
    x0, y0 = x - w / 2, y - h / 2
    ctx.new_sub_path()
    ctx.arc(x0 + w - r, y0 + r, r, -math.pi / 2, math.pi / 2)
    ctx.arc(x0 + r, y0 + r, r, math.pi / 2, 3 * math.pi / 2)
    ctx.close_path()
    ctx.set_source_rgba(*bg, alpha)
    ctx.fill()
    ctx.set_source_rgba(*fg, alpha)
    ctx.move_to(x - ext[4] / 2, y + size * 0.36)
    ctx.show_text(s)


def money_short(v):
    if v >= 1e7:
        return f"₹{v / 1e7:.2f} crore"
    if v >= 1e5:
        return f"₹{v / 1e5:.1f} lakh"
    return f"₹{int(v):,}"


def timeline(spec):
    """Stack values at the start and end of every scene."""
    ids = [o["id"] for o in spec["objects"]]
    cur = {i: 0.0 for i in ids}
    out = []
    for sc in spec["scenes"]:
        start = dict(cur)
        for k, v in sc.get("values", {}).items():
            cur[k] = float(v)
        out.append((start, dict(cur)))
    return out


def frames(spec, idx, dur, n):
    sc = spec["scenes"][idx]
    tl = timeline(spec)[idx]
    vpu = spec.get("value_per_unit", 2000000)
    objs = spec["objects"]
    starts = spec.get("_starts", [0] * len(spec["scenes"]))
    total = spec.get("_total", dur)
    g0, g1 = sc.get("grow", [0.15, 0.85])
    cam_a, cam_b = sc.get("cam", [[0, 5, 14], [0, 5, 14]])
    look_a, look_b = sc.get("look", [[0, 2, 0], [0, 2, 0]])
    surface = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H)
    ctx = cairo.Context(surface)
    import render
    for fi in range(n):
        lt = fi / FPS
        T = starts[idx] + lt
        k = ease(lt / max(dur, 0.1))
        cam = Camera(np.array(cam_a) + (np.array(cam_b) - np.array(cam_a)) * k,
                     np.array(look_a) + (np.array(look_b) - np.array(look_a)) * k)
        draw_background(ctx, cam, T)
        draw_particles(ctx, cam, T)
        gk = ease((lt / max(dur, 0.1) - g0) / max(g1 - g0, 0.01))
        vals = {o["id"]: tl[0][o["id"]] + (tl[1][o["id"]] - tl[0][o["id"]]) * gk for o in objs}
        # far stacks first
        order = sorted(objs, key=lambda o: -np.linalg.norm(cam.p - np.array([o["x"], 0, o["z"]])))
        tops = {}
        for o in order:
            h = vals[o["id"]] / vpu
            tops[o["id"]] = draw_stack(ctx, cam, o["x"], o["z"], h, o.get("metal", "gold"))
            growing = 0 < gk < 1 and tl[1][o["id"]] > tl[0][o["id"]]
            if growing:  # coins raining onto the stack
                for j in range(3):
                    ph = (lt * 2.2 + j / 3) % 1.0
                    falling_coin(ctx, cam, o["x"] + 0.05 * math.sin(j * 7), o["z"], h + (1 - ph) * 4.0, o.get("metal", "gold"))
        # labels under stacks, counters above
        for o in objs:
            if sc.get("labels", True):
                x, y, z = cam.proj(np.array([[o["x"], 0, o["z"] + 1.7]]))
                if 90 < x[0] < W - 90 and y[0] < 1440:
                    pill(ctx, o["name"], x[0], y[0], 46, (1, 1, 1), alpha=0.95)
                    if o.get("sub"):
                        text(ctx, o["sub"], x[0], y[0] + 78, 34, (0.85, 0.85, 1.0), weight=cairo.FONT_WEIGHT_NORMAL)
            if sc.get("values_shown", False) and vals[o["id"]] > 0:
                h = vals[o["id"]] / vpu
                x, y, z = cam.proj(np.array([[o["x"], h + 0.5, o["z"]]]))
                if not (120 < x[0] < W - 120):
                    continue
                y = [max(y[0], 300 if not sc.get("lines") else 640)]
                col = (1.0, 0.85, 0.3) if o.get("metal", "gold") == "gold" else (0.85, 0.9, 1.0)
                text(ctx, money_short(vals[o["id"]]), x[0], y[0], 64, col)
        # big title lines
        lines, hi = sc.get("lines", []), sc.get("highlight", -1)
        y = 330
        for i, line in enumerate(lines):
            a = ease_out((lt - 0.1 - i * 0.3) / 0.4)
            if a <= 0:
                continue
            big = i == hi
            text(ctx, line, W / 2, y + (1 - a) * 40, 120 if big else 78, (1.0, 0.84, 0.2) if big else (1, 1, 1), alpha=a)
            y += 150 if big else 105
        if spec.get("tag"):
            pill(ctx, spec["tag"], W / 2, 150, 34, (1.0, 0.84, 0.2))
        band = cairo.LinearGradient(0, 1420, 0, 1760)
        band.add_color_stop_rgba(0, 0.02, 0.02, 0.06, 0)
        band.add_color_stop_rgba(0.5, 0.02, 0.02, 0.06, 0.45)
        band.add_color_stop_rgba(1, 0.02, 0.02, 0.06, 0)
        ctx.set_source(band)
        ctx.rectangle(0, 1420, W, 340)
        ctx.fill()
        surface.flush()
        buf = np.ndarray((H, W, 4), np.uint8, buffer=surface.get_data())
        img = Image.fromarray(buf[..., [2, 1, 0]].copy())
        from PIL import ImageDraw
        d = ImageDraw.Draw(img)
        render.karaoke(d, sc, lt, dur, W / 2, 1560, W - 120, 80)
        note = spec.get("footnote", "Illustration at an assumed return · Not guaranteed · Not financial advice")
        f = render.font(24, "Regular")
        d.text((W / 2 - d.textlength(note, font=f) / 2, 1850), note, font=f, fill=(170, 170, 200))
        frac = min(1.0, T / max(total, 0.1))
        d.rectangle([0, 0, W, 9], fill=(40, 40, 70))
        d.rectangle([0, 0, W * frac, 9], fill=(255, 214, 10))
        yield img
