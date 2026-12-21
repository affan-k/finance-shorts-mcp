"""Video engine for finance Shorts (1080x1920, 30 fps).

A spec is a list of scenes. Each scene has the line the voice says, optional
background footage, and one on-screen graphic type:
  headline : big text lines (one may be highlighted)
  counter  : a number counting up, e.g. salary
  split    : budget bars (50/30/20 style) with one segment active
  growth   : monthly savings piling up into a yearly total
  list     : a title with item chips
  cta      : follow call to action
Timing comes from the voice: each scene lasts as long as its audio line.
"""
import math, os, subprocess
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1080, 1920, 30
BG = (10, 16, 34)
CARD = (20, 28, 54)
WHITE = (245, 247, 250)
MUTED = (175, 185, 205)
YELLOW = (255, 214, 10)
RED = (255, 82, 82)
GREEN = (46, 204, 113)
PALETTE = [(74, 144, 226), (245, 166, 35), (46, 204, 113), (186, 104, 200), (255, 112, 67)]
FONT_DIR = os.environ.get("FONT_DIR", "/usr/share/fonts/truetype/google-fonts/")
_fonts = {}


def font(size, weight="Bold"):
    key = (max(8, int(size)), weight)
    if key not in _fonts:
        _fonts[key] = ImageFont.truetype(os.path.join(FONT_DIR, f"Poppins-{weight}.ttf"), key[0])
    return _fonts[key]


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def ease_out(x):
    return 1 - (1 - clamp(x)) ** 3


def ease_back(x):
    x = clamp(x)
    return 1 + 2.70158 * (x - 1) ** 3 + 1.70158 * (x - 1) ** 2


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


def mix(c, bg, a):
    return tuple(int(bg[i] + (c[i] - bg[i]) * a) for i in range(3))


def text_c(d, txt, cx, y, f, fill, shadow=True):
    w = d.textlength(txt, font=f)
    if shadow:
        d.text((cx - w / 2 + 3, y + 4), txt, font=f, fill=(0, 0, 0))
    d.text((cx - w / 2, y), txt, font=f, fill=fill)
    return w


def fit(d, txt, size, maxw, weight="Bold"):
    f = font(size, weight)
    while d.textlength(txt, font=f) > maxw and f.size > 20:
        f = font(f.size - 4, weight)
    return f


def pill(d, cx, y, txt, f, fg, bg, padx=34, pady=14):
    w = d.textlength(txt, font=f)
    asc, desc = f.getmetrics()
    h = asc + desc
    d.rounded_rectangle([cx - w / 2 - padx, y, cx + w / 2 + padx, y + h + pady * 2],
                        radius=(h + pady * 2) // 2, fill=bg)
    d.text((cx - w / 2, y + pady), txt, font=f, fill=fg)


# ---------------- graphics per scene type ----------------
def g_headline(d, sc, lt, spec):
    lines, hi = sc.get("lines", []), sc.get("highlight", len(sc.get("lines", [])) - 1)
    y = sc.get("y", 620)
    for i, line in enumerate(lines):
        a = ease_back((lt - i * 0.35) / 0.45)
        if a <= 0:
            continue
        big = i == hi
        f = fit(d, line, (150 if big else 86) * a, W - 120)
        shake = math.sin(lt * 40) * 6 * clamp(1 - (lt - i * 0.35)) if big else 0
        text_c(d, line, W / 2 + shake, y, f, YELLOW if big else WHITE)
        y += (190 if big else 120)


def g_counter(d, sc, lt, spec):
    cur = spec.get("currency", "₹")
    text_c(d, sc.get("label", ""), W / 2, 620, fit(d, sc.get("label", ""), 70, W - 120, "Medium"), WHITE)
    v = sc["value"] * ease_out(lt / 1.6)
    s = ease_back(lt / 0.5)
    txt = money(v, cur)
    text_c(d, txt, W / 2, 740, fit(d, money(sc["value"], cur), 190 * s, W - 100), GREEN)
    if sc.get("suffix"):
        text_c(d, sc["suffix"], W / 2, 990, font(60, "Medium"), WHITE)


def g_split(d, sc, lt, spec):
    cur = spec.get("currency", "₹")
    segs, act, total = sc["segments"], sc["active"], sc["total"]
    text_c(d, f"Income {money(total, cur)}", W / 2, 250, font(64), WHITE)
    x0, maxw, rowh, top = 90, W - 180, 140, 380
    biggest = max(s["pct"] for s in segs)
    for i, sg in enumerate(segs):
        if i > act:
            continue
        y, col = top + i * rowh, tuple(sg.get("color", PALETTE[i % len(PALETTE)]))
        dim = 1.0 if i == act else 0.45
        grow = ease_out(lt / 0.8) if i == act else 1.0
        bw = maxw * sg["pct"] / biggest * grow
        d.rounded_rectangle([x0, y, x0 + maxw, y + 105], radius=24, fill=mix(CARD, BG, 0.9))
        if bw > 48:
            d.rounded_rectangle([x0, y, x0 + bw, y + 105], radius=24, fill=mix(col, BG, dim))
        d.text((x0 + 30, y + 20), f"{sg['pct']}%", font=font(56), fill=BG if bw > 220 else WHITE)
        lw = d.textlength(sg["name"], font=font(44))
        d.text((x0 + maxw - lw - 30, y + 28), sg["name"], font=font(44), fill=mix(WHITE, BG, dim))
    sg = segs[act]
    col = tuple(sg.get("color", PALETTE[act % len(PALETTE)]))
    e = ease_out((lt - 0.4) / 0.6)
    cy = 860 + (1 - e) * 80
    d.rounded_rectangle([70, cy, W - 70, cy + 520], radius=40, fill=mix(CARD, BG, e), outline=mix(col, BG, e), width=6)
    text_c(d, money(total * sg["pct"] / 100, cur), W / 2, cy + 40, font(140), mix(col, BG, e))
    if sg.get("sub"):
        text_c(d, sg["sub"], W / 2, cy + 220, fit(d, sg["sub"], 52, W - 200, "Medium"), mix(WHITE, BG, e))
    chips(d, sg.get("items", []), cy + 330, lt - 1.2, col)


def chips(d, items, y, t0, col):
    f = font(42, "Medium")
    widths = [d.textlength(t, font=f) + 60 for t in items]
    gap = 20
    x = W / 2 - (sum(widths) + gap * (len(items) - 1)) / 2
    for j, t in enumerate(items):
        a = ease_back((t0 - j * 0.4) / 0.35)
        if a > 0:
            pill(d, x + widths[j] / 2, y + (1 - a) * 30, t, f, BG, col, padx=30, pady=12)
        x += widths[j] + gap


def g_growth(d, sc, lt, spec):
    cur = spec.get("currency", "₹")
    m, n = sc["monthly"], sc.get("months", 12)
    shown = ease_out(lt / 3.0) * n
    text_c(d, f"{money(m, cur)} × {n} months", W / 2, 280, font(64, "Medium"), WHITE)
    text_c(d, money(m * shown, cur), W / 2, 380, fit(d, money(m * n, cur), 170, W - 100), GREEN)
    base, maxh, x0 = 1430, 650, 110
    bw = (W - 2 * x0) / n
    for i in range(n):
        f = clamp(shown - i)
        if f > 0:
            h = maxh * (i + 1) / n * ease_out(f)
            d.rounded_rectangle([x0 + i * bw + 8, base - h, x0 + (i + 1) * bw - 8, base], radius=12,
                                fill=mix(GREEN, BG, 0.5 + 0.5 * (i + 1) / n))
    if sc.get("tagline") and lt > 3.1:
        text_c(d, sc["tagline"], W / 2, 640, font(70 * ease_back((lt - 3.1) / 0.4)), WHITE)


def g_list(d, sc, lt, spec):
    text_c(d, sc.get("title", ""), W / 2, 560, fit(d, sc.get("title", ""), 96, W - 120), WHITE)
    y = 760
    for j, t in enumerate(sc.get("items", [])):
        a = ease_out((lt - 0.4 - j * 0.5) / 0.4)
        if a <= 0:
            continue
        col = PALETTE[j % len(PALETTE)]
        x = 110 + (1 - a) * 60
        d.rounded_rectangle([x, y, W - 110, y + 110], radius=28, fill=mix(CARD, BG, a), outline=mix(col, BG, a), width=4)
        d.text((x + 36, y + 24), f"{j + 1}", font=font(56), fill=mix(col, BG, a))
        d.text((x + 110, y + 28), t, font=fit(d, t, 52, W - 360, "Medium"), fill=mix(WHITE, BG, a))
        y += 140


def g_cta(d, sc, lt, spec):
    for i, line in enumerate(sc.get("lines", ["Follow for daily", "money tips"])):
        a = ease_out((lt - i * 0.25) / 0.5)
        text_c(d, line, W / 2, 620 + i * 110 + (1 - a) * 40, fit(d, line, 80, W - 120), mix(WHITE, BG, a))
    a = ease_back((lt - 0.6) / 0.5)
    if a > 0:
        s = a * (1 + 0.06 * math.sin(lt * 6))
        cx, cy = W / 2, 1060
        label = sc.get("button", "FOLLOW")
        fb = font(80 * s)
        hw = max(260 * s, d.textlength(label, font=fb) / 2 + 70 * s)
        d.rounded_rectangle([cx - hw, cy - 80 * s, cx + hw, cy + 80 * s], radius=int(80 * s), fill=RED)
        text_c(d, label, cx, cy - 52 * s, fb, WHITE, shadow=False)


GRAPHICS = {"headline": g_headline, "counter": g_counter, "split": g_split,
            "growth": g_growth, "list": g_list, "cta": g_cta}


# ---------------- chrome + captions ----------------
def chrome(d, spec):
    if spec.get("tag"):
        pill(d, W / 2, 110, spec["tag"], font(34), BG, YELLOW)
    if spec.get("channel"):
        text_c(d, spec["channel"], W / 2, 1790, font(30, "Medium"), WHITE)
    text_c(d, "Educational only · Not financial advice", W / 2, 1850, font(26, "Regular"), MUTED)


def caption_chunks(text):
    chunks, cur = [], []
    for w in text.split():
        cur.append(w)
        if len(cur) >= 4 or w.endswith((".", "?", "!", ":", ",")):
            chunks.append(" ".join(cur))
            cur = []
    if cur:
        chunks.append(" ".join(cur))
    return chunks


def word_timeline(text, dur):
    """Splits the spoken line into short groups (max 3 words) and gives each word a start time."""
    words = text.split()
    weights = [len(w) + 2 for w in words]
    total = sum(weights) or 1
    t, times = 0.0, []
    for wt in weights:
        times.append(t)
        t += wt / total * dur * 0.94
    groups, cur = [], []
    for i, w in enumerate(words):
        cur.append(i)
        if len(cur) >= 3 or w.endswith((".", "?", "!", ":", ",")):
            groups.append(cur)
            cur = []
    if cur:
        groups.append(cur)
    return words, times, groups


def karaoke(d, sc, lt, dur, cx, y, maxw, size):
    """Big captions, three words at a time; the word being spoken pops in yellow."""
    words, times, groups = word_timeline(sc["say"], dur)
    if not words:
        return
    cur = max(i for i in range(len(words)) if times[i] <= lt) if lt >= 0 else 0
    grp = next(g for g in groups if cur in g)
    f = font(size)
    space = d.textlength(" ", font=f)
    widths = [d.textlength(words[i], font=f) for i in grp]
    total = sum(widths) + space * (len(grp) - 1)
    if total > maxw:
        f = font(size * maxw / total)
        space = d.textlength(" ", font=f)
        widths = [d.textlength(words[i], font=f) for i in grp]
        total = sum(widths) + space * (len(grp) - 1)
    x = cx - total / 2
    stroke = max(4, int(f.size * 0.09))
    for k, i in enumerate(grp):
        active = i == cur
        ff = f
        if active:
            pop = 1 + 0.18 * (1 - ease_out((lt - times[i]) / 0.14))
            ff = font(f.size * pop)
        wv = d.textlength(words[i], font=ff)
        yy = y - (ff.size - f.size) * 0.6
        d.text((x + widths[k] / 2 - wv / 2, yy), words[i], font=ff, fill=YELLOW if active else WHITE,
               stroke_width=stroke, stroke_fill=(0, 0, 0))
        x += widths[k] + space


def captions(d, sc, lt, dur):
    karaoke(d, sc, lt, dur, W / 2, 1540, W - 120, 84)


def progress_bar(d, spec, idx, lt, width):
    starts, total = spec.get("_starts"), spec.get("_total")
    if not starts or not total:
        return
    frac = clamp((starts[idx] + lt) / total)
    d.rectangle([0, 0, width, 9], fill=(40, 48, 75))
    d.rectangle([0, 0, width * frac, 9], fill=YELLOW)


_masks = {}


def shade_mask(size, mid):
    """Darkens the top and bottom of the footage more than the middle, so it stays vivid but text stays readable."""
    key = (size, round(mid, 2))
    if key not in _masks:
        fw, fh = size
        col = Image.new("L", (1, fh))
        for yy in range(fh):
            p = yy / fh
            edge = max(0.0, (0.18 - p) / 0.18, (p - 0.70) / 0.30)
            a = mid + (0.85 - mid) * clamp(edge)
            col.putpixel((0, yy), int(255 * a))
        _masks[key] = col.resize((fw, fh))
    return _masks[key]


def move_footage(bg, lt, dur, size):
    """Punch-in at the cut, then a slow zoom: keeps the eye moving."""
    fw, fh = size
    z = 1.0 + 0.12 * (1 - ease_out(lt / 0.35)) + 0.06 * clamp(lt / max(dur, 0.1))
    cw, ch = fw / z, fh / z
    x0, y0 = (fw - cw) / 2, (fh - ch) / 2
    return bg.resize((fw, fh), Image.BILINEAR, box=(x0, y0, x0 + cw, y0 + ch))


# ---------------- rendering ----------------
def footage_reader(path, dur, size=(W, H)):
    if not path:
        return None
    fw, fh = size
    vf = f"scale={fw}:{fh}:force_original_aspect_ratio=increase,crop={fw}:{fh},fps={FPS}"
    return subprocess.Popen(["ffmpeg", "-loglevel", "error", "-stream_loop", "-1", "-i", path, "-t", f"{dur:.3f}",
                             "-vf", vf, "-an", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)


def draw_frame(spec, sc, lt, dur, bg_img, is_first, idx=0):
    if bg_img is not None:
        bg = move_footage(bg_img, lt, dur, (W, H))
        img = Image.composite(Image.new("RGB", (W, H), BG), bg, shade_mask((W, H), sc.get("darken", 0.5)))
    else:
        img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    glt = lt * 1.8 if is_first else lt          # the hook appears almost instantly
    GRAPHICS[sc.get("type", "headline")](d, sc, glt, spec)
    chrome(d, spec)
    captions(d, sc, lt, dur)
    progress_bar(d, spec, idx, lt, W)
    return img


LW, LH = 1920, 1080          # landscape (normal YouTube video) size
PANEL_W = int(W * LH / H)     # portrait graphics panel scaled to full height: 607 px


def frame_size(spec):
    return (LW, LH) if spec.get("format") == "landscape" else (W, H)


def draw_frame_landscape(spec, sc, lt, dur, bg_img, is_first, idx=0):
    """Footage fills the left side; the animated graphics panel sits on the right."""
    if bg_img is not None:
        bg = move_footage(bg_img, lt, dur, (LW, LH))
        img = Image.composite(Image.new("RGB", (LW, LH), BG), bg, shade_mask((LW, LH), sc.get("darken_l", 0.3)))
    else:
        img = Image.new("RGB", (LW, LH), BG)
    panel = Image.new("RGB", (W, H), BG)
    GRAPHICS[sc.get("type", "headline")](ImageDraw.Draw(panel), sc, lt * 1.8 if is_first else lt, spec)
    img.paste(panel.resize((PANEL_W, LH), Image.LANCZOS), (LW - PANEL_W, 0))
    d = ImageDraw.Draw(img)
    left_w = LW - PANEL_W
    if spec.get("tag"):
        f = font(30)
        tw = d.textlength(spec["tag"], font=f)
        pill(d, 50 + tw / 2 + 28, 40, spec["tag"], f, BG, YELLOW, padx=28, pady=10)
    if spec.get("channel"):
        d.text((50, 105), spec["channel"], font=font(28, "Medium"), fill=WHITE)
    karaoke(d, sc, lt, dur, left_w / 2, 860, left_w - 120, 72)
    text_c(d, "Educational only · Not financial advice", left_w / 2, 1030, font(24, "Regular"), MUTED)
    progress_bar(d, spec, idx, lt, LW)
    return img


def sketch_frames(spec, idx, dur, n):
    """Frames for the hand-drawn whiteboard style."""
    import sketch
    sc = spec["scenes"][idx]
    land = spec.get("format") == "landscape"
    size = (LW, LH) if land else (W, H)
    box = (120, 120, 1800, 830) if land else (70, 230, 1010, 1440)
    drawer = sketch.SceneDrawer(sc, spec, size, box, dur, first=idx == 0)
    fw, fh = size
    paper_img = Image.fromarray(sketch.paper(size))
    for i in range(n):
        lt = i / FPS
        img = drawer.frame(lt)
        # camera: new page slides in from the right, then a slow push-in while drawing
        z = 1.0 + 0.045 * clamp(lt / max(dur, 0.1))
        slide = 0 if idx == 0 else (1 - ease_out(lt / 0.32)) * fw * 0.35
        zw, zh = int(fw * z), int(fh * z)
        zimg = img.resize((zw, zh), Image.BILINEAR) if z > 1.001 else img
        ox, oy = int(-(zw - fw) / 2 + slide), int(-(zh - fh) / 2)
        if slide > 0.5:
            canvas = paper_img.copy()
            canvas.paste(zimg, (ox, oy))
            img = canvas
        else:
            img = zimg.crop((-ox, -oy, -ox + fw, -oy + fh)) if z > 1.001 else zimg
        d = ImageDraw.Draw(img)
        if spec.get("tag"):
            f = sketch.kfont(40 if not land else 34)
            tw = d.textlength(spec["tag"], font=f)
            x0 = fw / 2 - tw / 2 if not land else 60
            y0 = 80 if not land else 40
            d.text((x0, y0), spec["tag"], font=f, fill=sketch.RED)
            d.line([(x0, y0 + f.size * 1.25), (x0 + tw, y0 + f.size * 1.2)], fill=sketch.RED, width=4)
        if land:
            sketch.karaoke(img, sc, lt, dur, fw / 2, 900, fw - 400, 64)
        else:
            sketch.karaoke(img, sc, lt, dur, fw / 2, 1530, fw - 120, 84)
        f = sketch.kfont(26 if not land else 22, bold=False)
        txt = "Educational only · Not financial advice"
        d.text((fw / 2 - d.textlength(txt, font=f) / 2, fh - 70 if not land else fh - 45), txt, font=f, fill=(120, 118, 110))
        starts, total = spec.get("_starts"), spec.get("_total")
        if starts and total:
            frac = clamp((starts[idx] + lt) / total)
            d.rectangle([0, 0, fw, 9], fill=(225, 220, 208))
            d.rectangle([0, 0, fw * frac, 9], fill=sketch.INK)
        yield img


def render_scene(spec, idx, dur, out):
    sc = spec["scenes"][idx]
    n = max(1, int(round(dur * FPS)))
    fw, fh = frame_size(spec)
    land = spec.get("format") == "landscape"
    if spec.get("style") in ("sketch", "3d", "mix", "toon"):
        tmp = out[:-4] + ".part.mp4"
        enc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                                "-s", f"{fw}x{fh}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "20",
                                "-preset", "veryfast", "-pix_fmt", "yuv420p", tmp], stdin=subprocess.PIPE)
        if spec.get("style") == "3d":
            import threed
            gen = threed.frames(spec, idx, dur, n)
        elif spec.get("style") == "toon":
            import toon
            gen = toon.frames(spec, idx, dur, n)
        elif spec.get("style") == "mix":
            import mix
            gen = mix.frames(spec, idx, dur, n)
        else:
            gen = sketch_frames(spec, idx, dur, n)
        for img in gen:
            enc.stdin.write(img.tobytes())
        enc.stdin.close()
        if enc.wait() != 0:
            raise RuntimeError(f"encode failed for scene {idx}")
        os.replace(tmp, out)
        return
    reader = footage_reader(sc.get("footage_path"), n / FPS + 0.5, (fw, fh))
    tmp = out[:-4] + ".part.mp4"
    enc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                            "-s", f"{fw}x{fh}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "20",
                            "-preset", "veryfast", "-pix_fmt", "yuv420p", tmp], stdin=subprocess.PIPE)
    last_bg = None
    for i in range(n):
        bg = None
        if reader:
            raw = reader.stdout.read(fw * fh * 3)
            if len(raw) == fw * fh * 3:
                last_bg = Image.frombytes("RGB", (fw, fh), raw)
            bg = last_bg
        draw = draw_frame_landscape if land else draw_frame
        enc.stdin.write(draw(spec, sc, i / FPS, dur, bg, idx == 0, idx).tobytes())
    enc.stdin.close()
    if reader:
        reader.kill()
    if enc.wait() != 0:
        raise RuntimeError(f"encode failed for scene {idx}")
    os.replace(tmp, out)


def render(spec, durations, audio_path, out, workdir):
    """durations: seconds per scene (voice length + pad). audio_path: full narration."""
    starts, t = [], 0.0
    for dsec in durations:
        starts.append(t)
        t += dsec
    spec["_starts"], spec["_total"] = starts, t
    parts = []
    for i, dur in enumerate(durations):
        p = os.path.join(workdir, f"scene_{i:02d}.mp4")
        render_scene(spec, i, dur, p)
        parts.append(p)
    lst = os.path.join(workdir, "list.txt")
    with open(lst, "w") as f:
        f.writelines(f"file '{p}'\n" for p in parts)
    silent = os.path.join(workdir, "joined.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst,
                    "-c", "copy", silent], check=True)
    tmp = out[:-4] + ".part.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", silent, "-i", audio_path, "-map", "0:v",
                    "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", tmp], check=True)
    os.replace(tmp, out)
    return out


def preview(spec, idx, t, bg_path=None, out="preview.png"):
    sc = spec["scenes"][idx]
    fw, fh = frame_size(spec)
    bg = None
    if bg_path:
        raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-ss", "1", "-i", bg_path, "-frames:v", "1", "-vf",
                              f"scale={fw}:{fh}:force_original_aspect_ratio=increase,crop={fw}:{fh}",
                              "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
        bg = Image.frombytes("RGB", (fw, fh), raw)
    draw = draw_frame_landscape if spec.get("format") == "landscape" else draw_frame
    draw(spec, sc, t, sc.get("_dur", 5), bg, idx == 0, idx).save(out)
    return out
