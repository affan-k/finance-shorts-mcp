"""'mix' style: dark motion-graphics screen + stick figures that draw themselves in glowing chalk."""
import cairocffi as cairo, math, random
import numpy as np
W, H, FPS = 1920, 1080, 30
BG = "#0B1020"; INK = "#F1F5F9"; MUTED = "#94A3B8"
RED, YEL, CYAN, GRN, ORG, PNK, PUR = "#F87171", "#FBBF24", "#22D3EE", "#4ADE80", "#FB923C", "#F472B6", "#A78BFA"

def clamp(x, a=0, b=1): return max(a, min(b, x))
def ease(t): t = clamp(t); return 1 - (1 - t) ** 3
def back(t):
    t = clamp(t); s = 1.70158; t -= 1; return t * t * ((s + 1) * t + s) + 1
def hexc(h): return [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
def rgb(c, h, a=1): c.set_source_rgba(*hexc(h), a)
def rr(c, x, y, w, h, r):
    r = min(r, w / 2, h / 2); c.new_sub_path()
    c.arc(x + w - r, y + r, r, -math.pi / 2, 0); c.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    c.arc(x + r, y + h - r, r, math.pi / 2, math.pi); c.arc(x + r, y + r, r, math.pi, 1.5 * math.pi); c.close_path()
def tw(c, s, size, font="Poppins", bold=True):
    c.select_font_face(font, 0, 1 if bold else 0); c.set_font_size(size); return c.text_extents(s)[4]
def text(c, s, x, y, size, col, font="Poppins", bold=True, a=1, align="c", maxw=None):
    c.new_path(); c.select_font_face(font, 0, 1 if bold else 0)
    while maxw and size > 16 and tw(c, s, size, font, bold) > maxw: size -= 2
    c.set_font_size(size); rgb(c, col, a); e = c.text_extents(s)
    dx = {"c": -(e[2] / 2 + e[0]), "l": 0, "r": -e[4]}[align]
    c.move_to(x + dx, y); c.show_text(s); c.new_path(); return e[4], size

# ---------- strokes ----------
def circ(x, y, r, a0=0, a1=2 * math.pi, n=36): return [(x + r * math.cos(a0 + (a1 - a0) * i / n), y + r * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]
def plen(p): return sum(math.dist(p[i], p[i + 1]) for i in range(len(p) - 1))
def draw_partial(c, strokes, frac):
    left = sum(plen(p) for p in strokes) * clamp(frac)
    for p in strokes:
        if left <= 0: break
        c.new_path(); c.move_to(*p[0])
        for i in range(len(p) - 1):
            d = math.dist(p[i], p[i + 1])
            if left >= d: c.line_to(*p[i + 1]); left -= d
            else:
                f = left / max(d, 1e-6); c.line_to(p[i][0] + (p[i + 1][0] - p[i][0]) * f, p[i][1] + (p[i + 1][1] - p[i][1]) * f); left = 0; break
        c.stroke()
def glow_strokes(c, strokes, frac, col=INK, w=7):
    c.set_line_cap(1); c.set_line_join(1)
    rgb(c, col, 0.18); c.set_line_width(w * 3.2); draw_partial(c, strokes, frac)
    rgb(c, col, 1); c.set_line_width(w); draw_partial(c, strokes, frac)

def stick(x, y, s=1.0, face="h", arms="down", t=0, legs="stand"):
    """stick figure strokes; (x,y)=head centre"""
    S = []; r = 45 * s
    S.append(circ(x, y, r))
    S.append([(x, y + r), (x, y + 200 * s)])
    sh = (x, y + 80 * s)
    wav = math.sin(t * 9) * 25 * s
    A = {"down": [(-60, 150), (60, 150)], "up": [(-75, 5), (75, 5)], "wave": [(-60, 150), (80, -10 + wav / s)],
         "hold": [(-55, 140), (75, 110)], "head": [(-40, -10), (40, -10)], "shrug": [(-90, 60), (90, 60)], "point": [(-60, 150), (120, 70)]}[arms]
    for ax, ay in A: S.append([sh, (x + ax * s, y + ay * s)])
    if legs == "walk":
        k = math.sin(t * 8) * 30 * s
        S += [[(x, y + 200 * s), (x - 30 * s - k, y + 300 * s)], [(x, y + 200 * s), (x + 30 * s + k, y + 300 * s)]]
    else:
        S += [[(x, y + 200 * s), (x - 50 * s, y + 300 * s)], [(x, y + 200 * s), (x + 50 * s, y + 300 * s)]]
    S += [circ(x - 15 * s, y - 8 * s, 4 * s, n=10), circ(x + 15 * s, y - 8 * s, 4 * s, n=10)]
    if face == "h": S.append(circ(x, y + 5 * s, 20 * s, 0.2 * math.pi, 0.8 * math.pi, 14))
    elif face == "s": S.append(circ(x, y + 32 * s, 20 * s, 1.2 * math.pi, 1.8 * math.pi, 14))
    elif face == "o": S.append(circ(x, y + 18 * s, 9 * s, n=14))
    else: S.append([(x - 15 * s, y + 18 * s), (x + 15 * s, y + 18 * s)])
    return S

# ---------- props (filled, pop in) ----------
def prop(c, kind, x, y, s=1.0, t=0, label=None):
    c.save(); c.translate(x, y); c.scale(s, s)
    if kind == "note":
        rgb(c, GRN); rr(c, -55, -30, 110, 60, 8); c.fill(); rgb(c, "#14532D"); text(c, "₹", 0, 16, 40, "#14532D")
    elif kind == "coin":
        rgb(c, "#B7791F"); c.arc(0, 5, 34, 0, 7); c.fill(); rgb(c, YEL); c.arc(0, 0, 34, 0, 7); c.fill(); text(c, "₹", 0, 14, 38, "#92400E")
    elif kind == "bag":
        rgb(c, PNK); rr(c, -45, -45, 90, 95, 10); c.fill(); c.set_line_width(7); rgb(c, INK); c.new_path(); c.arc(0, -45, 22, math.pi, 2 * math.pi); c.stroke()
    elif kind == "phone":
        rgb(c, INK); rr(c, -38, -70, 76, 140, 14); c.fill(); rgb(c, CYAN); rr(c, -30, -58, 60, 112, 8); c.fill()
    elif kind == "car":
        rgb(c, RED); rr(c, -120, -40, 240, 70, 20); c.fill(); rr(c, -70, -85, 130, 55, 18); c.fill()
        rgb(c, BG); c.arc(-65, 35, 26, 0, 7); c.fill(); c.arc(65, 35, 26, 0, 7); c.fill(); rgb(c, INK); c.arc(-65, 35, 12, 0, 7); c.fill(); c.arc(65, 35, 12, 0, 7); c.fill()
    elif kind == "house":
        rgb(c, ORG); c.move_to(-110, -20); c.line_to(0, -110); c.line_to(110, -20); c.close_path(); c.fill()
        rgb(c, INK); c.rectangle(-85, -20, 170, 120); c.fill(); rgb(c, BG); c.rectangle(-22, 30, 44, 70); c.fill()
    elif kind == "coffee":
        rgb(c, INK); rr(c, -32, -40, 64, 80, 10); c.fill(); rgb(c, "#92400E"); c.rectangle(-26, -34, 52, 14); c.fill()
        c.set_line_width(5); rgb(c, INK, 0.6); c.new_path(); c.move_to(-8, -55); c.curve_to(-18, -70, 2, -80, -8, -95); c.stroke()
    elif kind == "calendar":
        rgb(c, INK); rr(c, -60, -55, 120, 115, 12); c.fill(); rgb(c, RED); rr(c, -60, -55, 120, 34, 12); c.fill(); text(c, label or "1", 0, 45, 56, BG)
    elif kind == "piggy":
        rgb(c, PNK); c.save(); c.scale(1.25, 1); c.arc(0, 0, 60, 0, 7); c.restore(); c.fill(); c.arc(62, -8, 22, 0, 7); c.fill()
        rgb(c, BG); c.rectangle(-20, -58, 40, 8); c.fill(); rgb(c, PNK); c.rectangle(-50, 40, 18, 30); c.fill(); c.rectangle(30, 40, 18, 30); c.fill()
    elif kind == "chat":
        rgb(c, INK); rr(c, -110, -50, 220, 90, 30); c.fill(); c.move_to(-50, 38); c.line_to(-70, 75); c.line_to(-20, 38); c.fill()
        text(c, label or "", 0, 10, 40, BG, maxw=200)
    c.restore()

# ---------- background ----------
_GRID = None
def background(c, t):
    rgb(c, BG); c.paint()
    off = (t * 30) % 80
    rgb(c, "#FFFFFF", 0.035)
    for i in range(-1, W // 80 + 2): c.rectangle(i * 80 + off, 0, 1.5, H); c.fill()
    for j in range(0, H // 80 + 2): c.rectangle(0, j * 80, W, 1.5); c.fill()
    g = cairo.RadialGradient(W / 2, H / 2, 200, W / 2, H / 2, 1200); g.add_color_stop_rgba(0, 0, 0, 0, 0); g.add_color_stop_rgba(1, 0, 0, 0, 0.55)
    c.set_source(g); c.paint()

# ---------- captions ----------
def words_timed(say, dur):
    ws = say.split(); tot = sum(len(w) + 2 for w in ws); t = 0.05 * dur; span = dur * 0.93; out = []
    for w in ws:
        d = span * (len(w) + 2) / tot; out.append((w, t, t + d)); t += d
    return out
def captions(c, say, lt, dur):
    wt = words_timed(say, dur); chunks = []; cur = []
    for w in wt:
        cur.append(w)
        if len(cur) >= 6 or w[0][-1] in ".?!,": chunks.append(cur); cur = []
    if cur: chunks.append(cur)
    ch = next((k for k in chunks if lt < k[-1][2]), chunks[-1])
    size = 44; c.select_font_face("Poppins", 0, 1); c.set_font_size(size)
    widths = [c.text_extents(w[0] + " ")[4] for w in ch]; total = sum(widths); x = W / 2 - total / 2; y = 1030
    rgb(c, "#000000", 0.55); rr(c, x - 24, y - 50, total + 36, 68, 18); c.fill()
    for (w, a, b), wd in zip(ch, widths):
        on = a <= lt
        if a <= lt < b:
            rgb(c, YEL); rr(c, x - 8, y - 42, wd - 6, 54, 10); c.fill(); text(c, w, x, y, size, BG, align="l")
        else:
            text(c, w, x, y, size, INK if on else MUTED, align="l")
        x += wd

# ---------- scenes ----------
def reveal_times(n, dur, start=0.15, end=0.72):
    if n <= 1: return [start * dur]
    return [dur * (start + (end - start) * i / (n - 1)) for i in range(n)]

def sc_title(c, sc, lt, dur):
    lines = sc.get("lines", []); hi = sc.get("highlight", len(lines) - 1)
    ts = reveal_times(len(lines), dur, 0.05, 0.45)
    sizes = [150 if i == hi else 84 for i in range(len(lines))]
    total = sum(sz * 1.25 for sz in sizes); y = 470 - total / 2 + sizes[0]
    for i, line in enumerate(lines):
        k = back((lt - ts[i]) / 0.35)
        if k > 0:
            c.save(); c.translate(W / 2, y); c.scale(k, k)
            if i == hi:
                wdt, _ = text(c, line, 0, 0, sizes[i], YEL, a=0, maxw=1650)
                rgb(c, YEL, 0.12); rr(c, -wdt / 2 - 30, -sizes[i] * 0.85, wdt + 60, sizes[i] * 1.1, 24); c.fill()
                text(c, line, 0, 0, sizes[i], sc.get("color", YEL), maxw=1650)
            else:
                text(c, line, 0, 0, sizes[i], INK, maxw=1650)
            c.restore()
        y += sizes[i] * 1.25 if i + 1 >= len(sizes) else sizes[i] * 0.6 + sizes[i + 1] * 0.65

def fmt_inr(v):
    v = int(round(v)); s = str(abs(v))
    if len(s) > 3:
        head, tail = s[:-3], s[-3:]; parts = []
        while len(head) > 2: parts.insert(0, head[-2:]); head = head[:-2]
        if head: parts.insert(0, head)
        s = ",".join(parts) + "," + tail
    return ("-" if v < 0 else "") + s

def sc_stat(c, sc, lt, dur):
    a = ease((lt - 0.05) / 0.4); text(c, sc.get("label", "").upper(), W / 2, 300 + 20 * (1 - a), 56, MUTED, a=a, maxw=1600)
    v = sc.get("value", 0); k = ease((lt - 0.25) / max(0.6, dur * 0.4))
    shown = sc.get("prefix", "₹") + fmt_inr(v * k) + sc.get("unit", "")
    punch = 1 + 0.12 * clamp(1 - abs(lt - (0.25 + max(0.6, dur * 0.4))) / 0.25)
    c.save(); c.translate(W / 2, 560); c.scale(punch, punch); text(c, shown, 0, 0, 210, sc.get("color", GRN), maxw=1700); c.restore()
    if sc.get("sub"):
        b = ease((lt - 0.25 - max(0.6, dur * 0.4)) / 0.4); text(c, sc["sub"], W / 2, 700, 52, INK, a=b, maxw=1600)
    if sc.get("icon"):
        kk = back((lt - 0.4) / 0.4)
        if kk > 0: prop(c, sc["icon"], 300, 520 + math.sin(lt * 3) * 8, 1.4 * kk, lt)

def sc_versus(c, sc, lt, dur):
    L, R = sc["left"], sc["right"]; mx = max(L["value"], R["value"], 1)
    for i, (side, cx) in enumerate([(L, 560), (R, 1360)]):
        t0 = 0.1 + i * dur * 0.3
        fr = (lt - t0) / 1.0
        glow_strokes(c, stick(cx, 215, 0.72, side.get("face", "h"), side.get("arms", "down"), lt), fr, side.get("color", INK), 6)
        a = ease((lt - t0 - 0.3) / 0.4)
        text(c, side["name"], cx, 470, 54, side.get("color", INK), a=a)
        hmax = 300; k = ease((lt - t0 - 0.5) / 1.0); bh = hmax * side["value"] / mx * k
        rgb(c, "#1E293B"); rr(c, cx - 110, 520, 220, hmax, 16); c.fill()
        rgb(c, side.get("color", INK)); rr(c, cx - 110, 520 + hmax - bh, 220, max(bh, 2), 16); c.fill()
        if k > 0: text(c, sc.get("prefix", "₹") + fmt_inr(side["value"] * k) + sc.get("unit", ""), cx, 900, 64, INK)
    a = ease((lt - dur * 0.2) / 0.4); text(c, "vs", W / 2, 680, 90, MUTED, a=a)
    if sc.get("title"): text(c, sc["title"], W / 2, 110, 58, YEL, a=ease(lt / 0.4), maxw=1700)

def sc_list(c, sc, lt, dur):
    items = sc.get("items", []); text(c, sc.get("title", ""), W / 2, 170, 76, YEL, a=ease(lt / 0.4), maxw=1700)
    ts = reveal_times(len(items), dur, 0.12, 0.7); y0 = 300; gap = min(150, 560 / max(1, len(items)))
    for i, it in enumerate(items):
        k = ease((lt - ts[i]) / 0.4)
        if k <= 0: continue
        y = y0 + i * gap; x = 420 + 200 * (1 - k)
        rgb(c, "#1E293B", k); rr(c, x - 30, y - 10, 1100, gap - 25, 20); c.fill()
        c.set_line_width(9); c.set_line_cap(1); rgb(c, sc.get("color", GRN), k)
        draw_partial(c, [[(x + 10, y + (gap - 25) / 2), (x + 30, y + (gap - 25) / 2 + 22), (x + 65, y + (gap - 25) / 2 - 22)]], (lt - ts[i] - 0.2) / 0.3)
        text(c, it, x + 110, y + (gap - 25) / 2 + 20, min(60, gap * 0.45), INK, align="l", a=k, maxw=950)

def sc_story(c, sc, lt, dur):
    figs = sc.get("figures", [{}]); n = len(figs)
    xs = sc.get("xs") or {1: [960], 2: [640, 1280], 3: [420, 960, 1500]}[n]
    if sc.get("caption"):
        k = ease((lt - 0.05) / 0.4); text(c, sc["caption"], W / 2, 150, 76, sc.get("caption_color", YEL), "Kalam", a=k, maxw=1700)
    for i, f in enumerate(figs):
        t0 = 0.15 + i * 0.35; x = xs[i]; s = f.get("scale", 1.15 if n == 1 else 1.0)
        bob = 0
        if f.get("anim") == "jump": bob = -abs(math.sin((lt - t0) * 6)) * 40
        elif f.get("anim") == "bob": bob = math.sin(lt * 3 + i) * 6
        y = 400 + bob + f.get("dy", 0)
        x += (f.get("walk", 0) * (1 - ease((lt - t0) / 1.2)))
        glow_strokes(c, stick(x, y, s, f.get("face", "h"), f.get("arms", "down"), lt, "walk" if f.get("walk") and lt - t0 < 1.2 else "stand"),
                     (lt - t0) / 0.9, f.get("color", INK), 7)
        if f.get("name"):
            text(c, f["name"], x, y + 360 * s, 46, f.get("color", INK), a=ease((lt - t0 - 0.6) / 0.4))
        if f.get("say"):
            kk = back((lt - t0 - 0.9) / 0.35)
            if kk > 0:
                c.save(); c.translate(x + 150 * s, y - 120 * s); c.scale(kk, kk); prop(c, "chat", 0, 0, 1.0, lt, f["say"]); c.restore()
    props = sc.get("props", []); ts = reveal_times(len(props), dur, 0.3, 0.75)
    for j, p in enumerate(props):
        kk = back((lt - ts[j]) / 0.35)
        if kk <= 0: continue
        fl = math.sin(lt * 3 + j) * 6 if p.get("float") else 0
        if p.get("fall"):
            ft = ease((lt - ts[j]) / 0.5); prop(c, p["kind"], p["x"], -100 + (p["y"] + 100) * ft, p.get("s", 1.0), lt, p.get("label")); continue
        prop(c, p["kind"], p["x"], p["y"] + fl, p.get("s", 1.0) * kk, lt, p.get("label"))
    if sc.get("tagline"):
        k = back((lt - dur * 0.55) / 0.4)
        if k > 0:
            c.save(); c.translate(W / 2, 900); c.scale(k, k)
            wdt = tw(c, sc["tagline"], 56); rgb(c, sc.get("tag_color", RED)); rr(c, -wdt / 2 - 34, -58, wdt + 68, 82, 41); c.fill()
            text(c, sc["tagline"], 0, 0, 56, BG); c.restore()

def sc_chart(c, sc, lt, dur):
    text(c, sc.get("title", ""), W / 2, 150, 68, YEL, a=ease(lt / 0.4), maxw=1700)
    x0, y0, x1, y1 = 300, 840, 1650, 260
    c.set_line_width(4); rgb(c, MUTED); c.new_path(); c.move_to(x0, y1); c.line_to(x0, y0); c.line_to(x1, y0); c.stroke()
    for xl, lab in sc.get("xlabels", []): text(c, lab, x0 + (x1 - x0) * xl, y0 + 50, 34, MUTED)
    series = sc["series"]; mx = max(max(s["points"]) for s in series)
    k = ease((lt - 0.4) / max(1.0, dur * 0.55))
    for s in series:
        pts = [(x0 + (x1 - x0) * i / (len(s["points"]) - 1), y0 - (y0 - y1) * v / mx) for i, v in enumerate(s["points"])]
        c.set_line_width(10); rgb(c, s["color"]); c.set_line_cap(1); c.set_line_join(1)
        draw_partial(c, [pts], k)
        if k >= 0.999:
            ex, ey = pts[-1]; text(c, s["label"], ex - 20, ey - 30, 46, s["color"], align="r")

def sc_cta(c, sc, lt, dur):
    lines = sc.get("lines", ["Subscribe"])
    for i, ln in enumerate(lines):
        k = back((lt - 0.1 - i * 0.35) / 0.35)
        if k > 0: c.save(); c.translate(W / 2, 330 + i * 120); c.scale(k, k); text(c, ln, 0, 0, 96, INK if i else YEL, maxw=1700); c.restore()
    glow_strokes(c, stick(400, 380, 0.8, "h", "wave", lt), lt / 0.9, CYAN, 6)
    k = back((lt - 1.0) / 0.4)
    if k > 0:
        g = 0.5 + 0.5 * math.sin(lt * 6); c.save(); c.translate(W / 2, 700); c.scale(k, k)
        rgb(c, RED, 0.25 * g); rr(c, -300, -75, 600, 150, 75); c.fill(); rgb(c, RED); rr(c, -270, -60, 540, 120, 60); c.fill()
        text(c, sc.get("button", "SUBSCRIBE"), 0, 22, 60, "#FFFFFF"); c.restore()

SCENES = {"title": sc_title, "headline": sc_title, "stat": sc_stat, "counter": sc_stat, "versus": sc_versus,
          "list": sc_list, "story": sc_story, "chart": sc_chart, "cta": sc_cta}

class RGBFrame:
    def __init__(self, b): self.b = b
    def tobytes(self): return self.b

def draw(c, spec, idx, lt, dur):
    sc = spec["scenes"][idx]
    background(c, lt + idx * 3)
    # slide-in transition
    c.save()
    if idx > 0:
        k = ease(lt / 0.35); c.translate((1 - k) * 260, 0)
    SCENES[sc.get("type", "title")](c, sc, lt, dur)
    c.restore()
    if spec.get("tag"):
        text(c, spec["tag"], 60, 70, 34, YEL, align="l")
    # progress bar
    starts = spec.get("_starts"); total = spec.get("_total")
    if starts and total:
        p = clamp((starts[idx] + lt) / total); rgb(c, "#1E293B"); c.rectangle(0, 0, W, 8); c.fill(); rgb(c, YEL); c.rectangle(0, 0, W * p, 8); c.fill()
    if spec.get("captions", True) and sc.get("say"): captions(c, sc["say"], lt, dur)

def frames(spec, idx, dur, n):
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    for i in range(n):
        c = cairo.Context(s); draw(c, spec, idx, i / FPS, dur); s.flush()
        a = np.frombuffer(s.get_data(), np.uint8).reshape(H, W, 4)
        yield RGBFrame(a[:, :, [2, 1, 0]].tobytes())
