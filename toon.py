"""'toon' style: polished flat-cartoon characters + bright motion graphics."""
import cairocffi as cairo, math
import numpy as np
from mix import clamp, ease, back, rr, tw, circ, draw_partial, fmt_inr, words_timed, reveal_times, RGBFrame
W, H, FPS = 1920, 1080, 30
INK = "#1F2A44"; MUTED = "#64748B"; OL = "#1F2A44"
GRN, RED, YEL, CYAN, ORG, PNK, PUR = "#16A34A", "#E11D48", "#F59E0B", "#0891B2", "#EA580C", "#DB2777", "#7C3AED"
# map legacy (dark-theme) colours from older specs to this theme
REMAP = {"#4ADE80": GRN, "#F87171": RED, "#22D3EE": CYAN, "#FBBF24": YEL, "#FB923C": ORG, "#F472B6": PNK, "#A78BFA": PUR, "#F1F5F9": INK}
def col(h): return REMAP.get(h, h)
def hexc(h): h = col(h); return [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
def rgb(c, h, a=1): c.set_source_rgba(*hexc(h), a)
def shade(h, f):
    r, g, b = hexc(h); return "#%02X%02X%02X" % tuple(int(clamp(v * f) * 255) for v in (r, g, b))
def text(c, s, x, y, size, color, font="Poppins", bold=True, a=1, align="c", maxw=None):
    c.new_path(); c.select_font_face(font, 0, 1 if bold else 0)
    while maxw and size > 16 and tw(c, s, size, font, bold) > maxw: size -= 2
    c.set_font_size(size); rgb(c, color, a); e = c.text_extents(s)
    dx = {"c": -(e[2] / 2 + e[0]), "l": 0, "r": -e[4]}[align]
    c.move_to(x + dx, y); c.show_text(s); c.new_path(); return e[4], size
def fill_ol(c, color, lw=5, a=1):
    rgb(c, color, a); c.fill_preserve(); rgb(c, OL, a); c.set_line_width(lw); c.stroke()
def card(c, x, y, w, h, r=28, color="#FFFFFF", a=1):
    rgb(c, "#0F172A", 0.10 * a); rr(c, x + 6, y + 12, w, h, r); c.fill(); rgb(c, color, a); rr(c, x, y, w, h, r); c.fill()

# ---------------- characters ----------------
LOOKS = {
    "ravi":  dict(skin="#E3A97C", hair="#2B1B12", style="spiky", shirt="#F97316", pants="#334155", shoes="#1F2937"),
    "arjun": dict(skin="#C68A5E", hair="#1A120C", style="side", shirt="#22C55E", pants="#1E3A5F", shoes="#3F2A1D", beard=True),
    "priya": dict(skin="#F1C29A", hair="#3B2416", style="long", shirt="#EC4899", pants="#4C1D95", shoes="#1F2937", female=True),
    "kabir": dict(skin="#D49A6A", hair="#111111", style="curly", shirt="#06B6D4", pants="#1F2937", shoes="#F8FAFC"),
    "you":   dict(skin="#DDA373", hair="#2A1A10", style="side", shirt="#6366F1", pants="#334155", shoes="#1F2937"),
}
COLOR2LOOK = {"#F87171": "ravi", "#4ADE80": "arjun", "#F472B6": "priya", "#22D3EE": "kabir", "#F1F5F9": "ravi"}
POSES = {  # (upper, fore) degrees from straight-down, positive = outward; per arm (back/left, front/right)
    "down": ((8, 4), (8, 4)), "wave": ((8, 4), (150, 175)), "up": ((150, 168), (150, 168)),
    "hold": ((8, 4), (35, 95)), "shrug": ((40, 115), (40, 115)), "point": ((8, 4), (80, 88)),
    "head": ((150, 215), (150, 215)), "sad": ((4, 0), (4, 0)), "cheer": ((150, 168), (150, 168))}

def limb(c, p0, p1, w, color, lw=5):
    c.set_line_cap(1); c.new_path(); c.move_to(*p0); c.line_to(*p1)
    rgb(c, OL); c.set_line_width(w + 2 * lw); c.stroke_preserve(); rgb(c, color); c.set_line_width(w); c.stroke()

def arm(c, sx, sy, side, ang, s, look, t, pose):
    up, fo = ang
    if pose == "wave" and side > 0: fo += math.sin(t * 9) * 18
    a1 = math.radians(up); a2 = math.radians(fo)
    L1, L2 = 105 * s, 95 * s
    ex, ey = sx + side * math.sin(a1) * L1, sy + math.cos(a1) * L1
    hx, hy = ex + side * math.sin(a2) * L2, ey + math.cos(a2) * L2
    limb(c, (sx, sy), (ex, ey), 40 * s, look["shirt"])
    limb(c, (ex, ey), (hx, hy), 30 * s, look["skin"])
    c.new_path(); c.arc(hx, hy, 21 * s, 0, 7); fill_ol(c, look["skin"], 5)
    return hx, hy

def hair(c, look, hx, hy, R, s, back_layer):
    hc = look["hair"]; st = look["style"]
    if back_layer:
        if st == "long":
            c.new_path(); rr(c, hx - R * 1.08, hy - R * 0.6, R * 2.16, R * 2.2, R * 0.6); fill_ol(c, hc, 5)
        return
    c.new_path()
    if st == "spiky":
        c.move_to(hx - R * 1.02, hy - R * 0.05)
        pts = [(-1.04, -0.55), (-0.92, -1.0), (-0.7, -0.92), (-0.5, -1.22), (-0.25, -1.02), (0.0, -1.28), (0.25, -1.03), (0.5, -1.22), (0.72, -0.94), (0.95, -1.02), (1.04, -0.55), (1.02, -0.05)]
        for px, py in pts: c.line_to(hx + px * R, hy + py * R)
        c.curve_to(hx + R * 0.85, hy - R * 0.42, hx + R * 0.3, hy - R * 0.62, hx - R * 0.2, hy - R * 0.5); c.curve_to(hx - R * 0.6, hy - R * 0.45, hx - R * 0.9, hy - R * 0.3, hx - R * 1.02, hy - R * 0.05)
    elif st == "side":
        c.move_to(hx - R * 1.03, hy + R * 0.05)
        c.curve_to(hx - R * 1.15, hy - R * 1.3, hx + R * 1.2, hy - R * 1.4, hx + R * 1.03, hy - R * 0.05)
        c.curve_to(hx + R * 0.7, hy - R * 0.75, hx - R * 0.1, hy - R * 0.9, hx - R * 0.55, hy - R * 0.45)
        c.curve_to(hx - R * 0.75, hy - R * 0.3, hx - R * 0.95, hy - R * 0.1, hx - R * 1.03, hy + R * 0.05)
    elif st == "curly":
        for i in range(9):
            a = math.pi + i * math.pi / 8; c.new_sub_path(); c.arc(hx + math.cos(a) * R * 0.92, hy + math.sin(a) * R * 0.92 - R * 0.1, R * 0.36, 0, 7)
    elif st == "long":
        c.move_to(hx - R * 1.05, hy + R * 0.3)
        c.curve_to(hx - R * 1.2, hy - R * 1.35, hx + R * 1.2, hy - R * 1.35, hx + R * 1.05, hy + R * 0.3)
        c.curve_to(hx + R * 0.8, hy - R * 0.5, hx + R * 0.2, hy - R * 0.75, hx - R * 0.1, hy - R * 0.55)
        c.curve_to(hx - R * 0.5, hy - R * 0.4, hx - R * 0.85, hy - R * 0.2, hx - R * 1.05, hy + R * 0.3)
    c.close_path(); fill_ol(c, hc, 5)

def face(c, hx, hy, R, s, expr, t, blink_off, talk):
    blink = ((t + blink_off) % 3.3) < 0.11
    brow_y = hy - R * 0.38; lift = {"happy": -4, "big": -8, "shock": -14, "sad": 0, "worried": 0}.get(expr, 0) * s
    c.set_line_cap(1); rgb(c, OL); c.set_line_width(7 * s)
    for side in (-1, 1):
        ex = hx + side * R * 0.38
        c.new_path()
        if expr in ("sad", "worried"):
            c.move_to(ex - side * R * 0.18, brow_y - 2 * s); c.line_to(ex + side * R * 0.16, brow_y + 10 * s)
        else:
            c.move_to(ex - R * 0.17, brow_y + lift + 4 * s); c.curve_to(ex - R * 0.05, brow_y + lift - 6 * s, ex + R * 0.05, brow_y + lift - 6 * s, ex + R * 0.17, brow_y + lift + 4 * s)
        c.stroke()
        ey = hy - R * 0.08
        if blink:
            c.new_path(); c.move_to(ex - R * 0.14, ey); c.curve_to(ex - R * 0.05, ey + 6 * s, ex + R * 0.05, ey + 6 * s, ex + R * 0.14, ey); c.stroke()
        else:
            c.new_path(); c.save(); c.translate(ex, ey); c.scale(1, 1.18); c.arc(0, 0, R * 0.17, 0, 7); c.restore(); fill_ol(c, "#FFFFFF", 4 * s)
            rgb(c, "#2A1A10"); c.new_path(); c.arc(ex + R * 0.02, ey + R * 0.03, R * 0.095, 0, 7); c.fill()
            rgb(c, "#FFFFFF"); c.new_path(); c.arc(ex + R * 0.06, ey - R * 0.02, R * 0.035, 0, 7); c.fill()
    # nose
    rgb(c, OL, 0.6); c.set_line_width(5 * s); c.new_path(); c.move_to(hx + R * 0.02, hy + R * 0.05); c.curve_to(hx + R * 0.12, hy + R * 0.18, hx + R * 0.08, hy + R * 0.25, hx - R * 0.04, hy + R * 0.25); c.stroke()
    # blush
    rgb(c, "#F43F5E", 0.18); c.new_path(); c.arc(hx - R * 0.55, hy + R * 0.25, R * 0.15, 0, 7); c.fill(); c.new_path(); c.arc(hx + R * 0.55, hy + R * 0.25, R * 0.15, 0, 7); c.fill()
    my = hy + R * 0.48; open_ = talk and (math.sin(t * 22) > -0.2)
    rgb(c, OL); c.set_line_width(6 * s); c.new_path()
    if expr == "big" or (expr == "happy" and open_):
        c.move_to(hx - R * 0.32, my - R * 0.05); c.curve_to(hx - R * 0.2, my + R * 0.32, hx + R * 0.2, my + R * 0.32, hx + R * 0.32, my - R * 0.05); c.close_path()
        rgb(c, "#7F1D1D"); c.fill_preserve(); rgb(c, OL); c.stroke()
        rgb(c, "#FFFFFF"); c.new_path(); rr(c, hx - R * 0.24, my - R * 0.04, R * 0.48, R * 0.09, 3); c.fill()
    elif expr == "happy":
        c.move_to(hx - R * 0.28, my - R * 0.02); c.curve_to(hx - R * 0.12, my + R * 0.18, hx + R * 0.12, my + R * 0.18, hx + R * 0.28, my - R * 0.02); c.stroke()
    elif expr in ("sad", "worried"):
        c.move_to(hx - R * 0.24, my + R * 0.12); c.curve_to(hx - R * 0.1, my - R * 0.06, hx + R * 0.1, my - R * 0.06, hx + R * 0.24, my + R * 0.12); c.stroke()
        if expr == "sad":
            ty = hy + R * 0.1 + ((t * 40) % (R * 0.6)); rgb(c, "#38BDF8"); c.new_path(); c.arc(hx + R * 0.42, ty, 7 * s, 0, 7); c.fill()
    elif expr == "shock":
        c.new_path(); c.save(); c.translate(hx, my + R * 0.04); c.scale(1, 1.3); c.arc(0, 0, R * 0.12, 0, 7); c.restore(); rgb(c, "#7F1D1D"); c.fill_preserve(); rgb(c, OL); c.stroke()
    else:
        c.move_to(hx - R * 0.18, my + R * 0.04); c.line_to(hx + R * 0.18, my + R * 0.04); c.stroke()

def character(c, x, y, s, look, pose="down", expr="happy", t=0, walk=False, talk=False, blink_off=0.0, flip=False):
    """(x,y) = point between the feet on the floor; overall height ~ 600*s"""
    if isinstance(look, str): look = LOOKS.get(look, LOOKS["you"])
    c.save()
    if flip: c.translate(x, 0); c.scale(-1, 1); c.translate(-x, 0)
    breathe = math.sin(t * 2.6 + blink_off) * 3 * s
    rgb(c, "#0F172A", 0.13); c.new_path(); c.save(); c.translate(x, y + 4 * s); c.scale(1, 0.22); c.arc(0, 0, 120 * s, 0, 7); c.restore(); c.fill()
    hip_y = y - 230 * s; sh_y = y - 400 * s + breathe; neck_y = sh_y - 18 * s
    head_tilt = -0.08 if expr == "sad" else 0.0
    hx, hy, R = x, sh_y - 108 * s, 92 * s
    ang = POSES.get(pose, POSES["down"])
    hair(c, look, hx, hy, R, s, True)
    arm(c, x - 66 * s, sh_y + 18 * s, -1, ang[0], s, look, t, pose)
    # legs
    sw = math.sin(t * 9) * 22 * s if walk else 0
    for side, k in ((-1, sw), (1, -sw)):
        lx = x + side * 30 * s
        limb(c, (lx, hip_y), (lx + k, y - 28 * s), 46 * s, look["pants"])
        c.new_path(); rr(c, lx + k - 30 * s + side * 6 * s, y - 40 * s, 64 * s, 36 * s, 16 * s); fill_ol(c, look["shoes"], 5)
    # torso
    c.new_path(); tl, tr = x - 78 * s, x + 78 * s
    c.move_to(tl + 8 * s, sh_y - 4 * s); c.line_to(tr - 8 * s, sh_y - 4 * s)
    c.curve_to(tr + 8 * s, sh_y, tr + 6 * s, sh_y + 30 * s, tr, sh_y + 40 * s)
    c.line_to(x + 70 * s, hip_y + 18 * s); c.line_to(x - 70 * s, hip_y + 18 * s); c.line_to(tl, sh_y + 40 * s)
    c.curve_to(tl - 6 * s, sh_y + 30 * s, tl - 8 * s, sh_y, tl + 8 * s, sh_y - 4 * s); c.close_path()
    fill_ol(c, look["shirt"], 5)
    rgb(c, shade(look["shirt"], 0.85)); c.new_path(); c.rectangle(x - 70 * s, hip_y - 2 * s, 140 * s, 20 * s); c.fill()  # hem shade
    # neck + collar
    c.new_path(); rr(c, x - 20 * s, neck_y - 20 * s, 40 * s, 40 * s, 10 * s); fill_ol(c, look["skin"], 4)
    rgb(c, shade(look["shirt"], 0.8)); c.new_path(); c.move_to(x - 32 * s, sh_y - 4 * s); c.line_to(x, sh_y + 34 * s); c.line_to(x + 32 * s, sh_y - 4 * s); c.close_path(); c.fill()
    rgb(c, look["skin"]); c.new_path(); c.move_to(x - 20 * s, sh_y - 4 * s); c.line_to(x, sh_y + 22 * s); c.line_to(x + 20 * s, sh_y - 4 * s); c.close_path(); c.fill()
    # head
    c.save(); c.translate(hx, hy + R); c.rotate(head_tilt); c.translate(-hx, -(hy + R))
    for side in (-1, 1):
        c.new_path(); c.arc(hx + side * R * 0.98, hy + R * 0.05, R * 0.2, 0, 7); fill_ol(c, look["skin"], 5)
    c.new_path(); c.save(); c.translate(hx, hy); c.scale(1, 1.06); c.arc(0, 0, R, 0, 7); c.restore(); fill_ol(c, look["skin"], 5)
    if look.get("beard"):
        rgb(c, look["hair"], 0.55); c.new_path(); c.arc(hx, hy + R * 0.15, R * 0.92, 0.12 * math.pi, 0.88 * math.pi); c.arc_negative(hx, hy + R * 0.35, R * 0.55, 0.85 * math.pi, 0.15 * math.pi); c.close_path(); c.fill()
    face(c, hx, hy, R, s, expr, t, blink_off, talk)
    hair(c, look, hx, hy, R, s, False)
    c.restore()
    hand = arm(c, x + 66 * s, sh_y + 18 * s, 1, ang[1], s, look, t, pose)
    c.restore()
    if flip: hand = (2 * x - hand[0], hand[1])
    return hand

# ---------------- props ----------------
def prop(c, kind, x, y, s=1.0, t=0, label=None):
    c.save(); c.translate(x, y); c.scale(s, s); c.new_path()
    if kind == "note":
        rr(c, -60, -32, 120, 64, 8); fill_ol(c, "#4ADE80"); rgb(c, "#166534"); c.new_path(); c.arc(0, 0, 18, 0, 7); c.fill(); text(c, "₹", 0, 11, 28, "#DCFCE7")
    elif kind == "coin":
        c.arc(0, 6, 36, 0, 7); fill_ol(c, "#B45309"); c.new_path(); c.arc(0, 0, 36, 0, 7); fill_ol(c, "#FBBF24"); text(c, "₹", 0, 14, 40, "#92400E")
    elif kind == "bag":
        rr(c, -48, -45, 96, 100, 12); fill_ol(c, "#F472B6"); c.set_line_width(8); rgb(c, OL); c.new_path(); c.arc(0, -45, 24, math.pi, 2 * math.pi); c.stroke()
        rgb(c, "#FFFFFF", 0.5); c.new_path(); c.rectangle(-48, -10, 96, 12); c.fill()
    elif kind == "phone":
        rr(c, -42, -78, 84, 156, 16); fill_ol(c, "#1F2937"); rgb(c, "#38BDF8"); c.new_path(); rr(c, -32, -64, 64, 124, 8); c.fill()
        rgb(c, "#FFFFFF", 0.35); c.new_path(); c.move_to(-32, 10); c.line_to(10, -64); c.line_to(30, -64); c.line_to(-32, 40); c.close_path(); c.fill()
    elif kind == "car":
        c.move_to(-130, 20); c.line_to(-130, -20); c.curve_to(-120, -45, -90, -45, -70, -48); c.line_to(-40, -90); c.line_to(55, -90); c.line_to(90, -48)
        c.curve_to(120, -45, 130, -30, 130, -10); c.line_to(130, 20); c.close_path(); fill_ol(c, "#EF4444")
        rgb(c, "#BAE6FD"); c.new_path(); c.move_to(-32, -78); c.line_to(5, -78); c.line_to(5, -50); c.line_to(-55, -50); c.close_path(); c.fill()
        c.new_path(); c.move_to(15, -78); c.line_to(48, -78); c.line_to(72, -50); c.line_to(15, -50); c.close_path(); c.fill()
        for wx in (-75, 75):
            c.new_path(); c.arc(wx, 24, 30, 0, 7); fill_ol(c, "#1F2937"); c.new_path(); c.arc(wx, 24, 12, 0, 7); rgb(c, "#CBD5E1"); c.fill()
    elif kind == "house":
        c.move_to(-125, -15); c.line_to(0, -125); c.line_to(125, -15); c.close_path(); fill_ol(c, "#F97316")
        c.new_path(); c.rectangle(-95, -20, 190, 130); fill_ol(c, "#FEF3C7"); c.new_path(); rr(c, -25, 30, 50, 80, 6); fill_ol(c, "#92400E", 4)
        c.new_path(); c.rectangle(45, 5, 36, 36); fill_ol(c, "#BAE6FD", 4); c.new_path(); c.rectangle(-81, 5, 36, 36); fill_ol(c, "#BAE6FD", 4)
    elif kind == "coffee":
        rr(c, -34, -42, 68, 86, 12); fill_ol(c, "#FFFFFF"); rgb(c, "#92400E"); c.new_path(); c.rectangle(-30, -10, 60, 22); c.fill()
        c.set_line_width(6); rgb(c, OL); c.new_path(); c.arc(42, 0, 16, -math.pi / 2, math.pi / 2); c.stroke()
        rgb(c, MUTED, 0.6); c.set_line_width(5)
        for dx in (-10, 10):
            ph = math.sin(t * 3 + dx) * 6; c.new_path(); c.move_to(dx, -55); c.curve_to(dx - 12 + ph, -70, dx + 10, -80, dx + ph, -98); c.stroke()
    elif kind == "calendar":
        rr(c, -64, -60, 128, 124, 14); fill_ol(c, "#FFFFFF"); c.new_path(); rr(c, -64, -60, 128, 38, 14); fill_ol(c, "#EF4444"); text(c, label or "1", 0, 46, 60, INK)
    elif kind == "piggy":
        c.save(); c.scale(1.25, 1); c.arc(0, 0, 62, 0, 7); c.restore(); fill_ol(c, "#F9A8D4")
        c.new_path(); c.save(); c.translate(76, 0); c.scale(0.8, 1); c.arc(0, 0, 24, 0, 7); c.restore(); fill_ol(c, "#F472B6")
        rgb(c, OL); c.new_path(); c.arc(40, -22, 6, 0, 7); c.fill(); c.new_path(); rr(c, -22, -64, 44, 10, 4); c.fill()
        for lx in (-50, 30): c.new_path(); rr(c, lx, 42, 22, 30, 6); fill_ol(c, "#F9A8D4", 4)
        cy = -90 - ((t * 120) % 60); a = clamp(1 - ((t * 120) % 60) / 60)
        c.save(); c.translate(0, cy + 30); prop(c, "coin", 0, 0, 0.6, t); c.restore()
    elif kind == "document":
        rr(c, -70, -92, 140, 184, 12); fill_ol(c, "#FFFFFF"); rgb(c, MUTED)
        for i in range(5): c.new_path(); rr(c, -45, -60 + i * 28, 90 if i % 2 == 0 else 60, 10, 5); c.fill()
        if label: c.save(); c.translate(30, 60); c.rotate(-0.25); c.new_path(); rr(c, -52, -26, 104, 52, 10); fill_ol(c, "#EF4444", 4); text(c, label, 0, 13, 32, "#FFFFFF"); c.restore()
    elif kind == "laptop":
        rr(c, -120, -95, 240, 150, 14); fill_ol(c, "#334155"); rgb(c, "#BAE6FD"); c.new_path(); rr(c, -104, -80, 208, 120, 8); c.fill()
        text(c, label or "", 0, -10, 30, INK, maxw=190)
        c.new_path(); c.move_to(-150, 55); c.line_to(150, 55); c.line_to(130, 80); c.line_to(-130, 80); c.close_path(); fill_ol(c, "#94A3B8")
    elif kind == "chat":
        c.set_font_size(38); w_ = max(180, tw(c, label or "", 38) + 60)
        rr(c, -w_ / 2, -50, w_, 92, 34); fill_ol(c, "#FFFFFF"); rgb(c, "#FFFFFF"); c.new_path(); c.move_to(-50, 40); c.line_to(-75, 78); c.line_to(-15, 40); c.close_path(); c.fill_preserve(); rgb(c, OL); c.set_line_width(5); c.stroke()
        text(c, label or "", 0, 10, 38, INK, maxw=w_ - 30)
    c.restore()

# ---------------- background ----------------
PALETTES = [("#FFE8D6", "#FFF7F0", "#FFD3B6"), ("#DFF5E8", "#F4FBF7", "#BEEBD1"), ("#DCEBFF", "#F3F8FF", "#BFD9FF"),
            ("#EDE4FF", "#F8F5FF", "#D6C7FF"), ("#FFF4CC", "#FFFBEB", "#FFE48A")]
def background(c, t, pal, floor=True):
    top, bot, accent = pal
    g = cairo.LinearGradient(0, 0, 0, H); g.add_color_stop_rgb(0, *hexc(top)); g.add_color_stop_rgb(1, *hexc(bot)); c.set_source(g); c.paint()
    for i, (bx, by, br) in enumerate([(220, 260, 160), (1700, 200, 210), (1500, 760, 120), (340, 820, 90)]):
        rgb(c, accent, 0.45); c.new_path(); c.arc(bx + math.sin(t * 0.5 + i) * 15, by + math.cos(t * 0.4 + i) * 12, br, 0, 7); c.fill()
    for i in range(14):
        px = (i * 137 + t * 12 * (1 + i % 3)) % (W + 40) - 20; py = 120 + (i * 211) % 760
        rgb(c, "#FFFFFF", 0.7); c.new_path(); c.arc(px, py, 4 + i % 4, 0, 7); c.fill()
    if floor:
        rgb(c, accent, 0.9); c.new_path(); c.save(); c.translate(W / 2, 880); c.scale(1, 0.12); c.arc(0, 0, 900, 0, 7); c.restore(); c.fill()

# ---------------- captions ----------------
def captions(c, say, lt, dur):
    wt = words_timed(say, dur); chunks = []; cur = []
    for w in wt:
        cur.append(w)
        if len(cur) >= 6 or w[0][-1] in ".?!,": chunks.append(cur); cur = []
    if cur: chunks.append(cur)
    ch = next((k for k in chunks if lt < k[-1][2]), chunks[-1])
    size = 44; c.select_font_face("Poppins", 0, 1); c.set_font_size(size)
    widths = [c.text_extents(w[0] + " ")[4] for w in ch]; total = sum(widths); x = W / 2 - total / 2; y = 1035
    card(c, x - 26, y - 52, total + 40, 72, 24)
    for (w, a, b), wd in zip(ch, widths):
        if a <= lt < b:
            rgb(c, YEL); c.new_path(); rr(c, x - 8, y - 43, wd - 4, 56, 12); c.fill(); text(c, w, x, y, size, "#FFFFFF", align="l")
        else:
            text(c, w, x, y, size, INK if a <= lt else MUTED, align="l")
        x += wd

# ---------------- scenes ----------------
def look_for(f, i):
    if f.get("char"): return f["char"]
    nm = (f.get("name") or "").lower()
    for k in LOOKS:
        if k in nm: return k
    if f.get("color") in COLOR2LOOK: return COLOR2LOOK[f["color"]]
    return ["ravi", "priya", "kabir"][i % 3] if f.get("color") else "ravi"
EXPR = {"h": "happy", "s": "sad", "o": "shock", "n": "neutral"}
POSEMAP = {"down": "down", "up": "cheer", "wave": "wave", "hold": "hold", "head": "head", "shrug": "shrug", "point": "point"}

def entrance(lt, t0, walk_from):
    k = ease((lt - t0) / (1.0 if walk_from else 0.45))
    return k

def sc_story(c, sc, lt, dur, idx):
    background(c, lt, PALETTES[idx % len(PALETTES)])
    figs = sc.get("figures", [{}]); n = len(figs)
    xs = sc.get("xs") or {1: [960], 2: [650, 1270], 3: [430, 960, 1490]}[n]
    if sc.get("caption"):
        k = back((lt - 0.05) / 0.4)
        if k > 0:
            c.save(); c.translate(W / 2, 140); c.scale(k, k)
            wdt = tw(c, sc["caption"], 70, "Poppins")
            card(c, -min(wdt, 1600) / 2 - 40, -72, min(wdt, 1600) + 80, 100, 50)
            text(c, sc["caption"], 0, 0, 70, sc.get("caption_color", INK), maxw=1600); c.restore()
    hands = []
    for i, f in enumerate(figs):
        t0 = 0.1 + i * 0.25; x = xs[i]; s = f.get("scale", 0.86 if n == 1 else 0.8)
        walk = f.get("walk", 0); k = ease((lt - t0) / (1.1 if walk else 0.45))
        if k <= 0: hands.append(None); continue
        ox = walk * (1 - k) if walk else 0
        jump = -abs(math.sin((lt - t0) * 6)) * 45 if f.get("anim") == "jump" and k >= 1 else 0
        sc_y = 1 if walk else back((lt - t0) / 0.45)
        c.save(); c.translate(x + ox, 870); c.scale(sc_y, sc_y); c.translate(-(x + ox), -870)
        hand = character(c, x + ox, 870 + jump, s, look_for(f, i), POSEMAP.get(f.get("arms", "down"), "down"), EXPR.get(f.get("face", "h"), "happy"),
                         lt, walk=bool(walk) and k < 1, talk=bool(f.get("say")) and lt - t0 < 2.0, blink_off=i * 1.3, flip=f.get("flip", False))
        c.restore(); hands.append(hand)
        if f.get("name"):
            a = ease((lt - t0 - 0.5) / 0.4)
            if a > 0:
                wdt = tw(c, f["name"], 40); card(c, x + ox - wdt / 2 - 22, 905, wdt + 44, 62, 31, a=a); text(c, f["name"], x + ox, 950, 40, f.get("color", INK) if f.get("color") not in (None, "#F1F5F9") else INK, a=a)
        if f.get("say"):
            kk = back((lt - t0 - 0.8) / 0.35)
            if kk > 0: c.save(); c.translate(x + 200 * s, 870 - 640 * s); c.scale(kk, kk); prop(c, "chat", 0, 0, 1.0, lt, f["say"]); c.restore()
    props = sc.get("props", []); ts = reveal_times(len(props), dur, 0.3, 0.75)
    for j, p in enumerate(props):
        kk = back((lt - ts[j]) / 0.35)
        if kk <= 0: continue
        px, py = p["x"], p["y"]
        if n == 1 and p["kind"] == "phone" and hands and hands[0] and abs(px - xs[0]) < 260: px, py = hands[0][0] + 10, hands[0][1] - 40  # in hand
        fl = math.sin(lt * 3 + j) * 8 if p.get("float") else 0
        if p.get("fall"):
            ft = ease((lt - ts[j]) / 0.55); prop(c, p["kind"], px, -100 + (py + 100) * ft, p.get("s", 1.0), lt, p.get("label")); continue
        prop(c, p["kind"], px, py + fl, p.get("s", 1.0) * kk, lt, p.get("label"))
    if sc.get("tagline"):
        k = back((lt - dur * 0.55) / 0.4)
        if k > 0:
            c.save(); c.translate(W / 2, 255 if sc.get("caption") else 150); c.scale(k, k); c.rotate(-0.025)
            wdt = tw(c, sc["tagline"], 54); rgb(c, "#0F172A", 0.15); c.new_path(); rr(c, -wdt / 2 - 30, -50, wdt + 68, 82, 41); c.fill()
            rgb(c, sc.get("tag_color", RED)); c.new_path(); rr(c, -wdt / 2 - 34, -58, wdt + 68, 82, 41); c.fill()
            text(c, sc["tagline"], 0, 0, 54, "#FFFFFF"); c.restore()

def sc_title(c, sc, lt, dur, idx):
    background(c, lt, PALETTES[(idx + 2) % len(PALETTES)], floor=False)
    lines = sc.get("lines", []); hi = sc.get("highlight", len(lines) - 1); color = col(sc.get("color", YEL))
    ts = reveal_times(len(lines), dur, 0.05, 0.4)
    sizes = [150 if i == hi else 86 for i in range(len(lines))]
    gaps = [sizes[i] * 0.55 + sizes[i + 1] * 0.78 for i in range(len(sizes) - 1)] + [0]; y = 520 - sum(gaps) / 2 + sizes[0] * 0.3
    for i, line in enumerate(lines):
        k = back((lt - ts[i]) / 0.35)
        if k > 0:
            c.save(); c.translate(W / 2, y); c.scale(k, k)
            if i == hi:
                c.select_font_face("Poppins", 0, 1); fs = sizes[i]
                while tw(c, line, fs) > 1600 and fs > 30: fs -= 4
                wdt = tw(c, line, fs); c.rotate(-0.015)
                rgb(c, "#0F172A", 0.15); c.new_path(); rr(c, -wdt / 2 - 36, -fs * 0.82 + 10, wdt + 72, fs * 1.08, 30); c.fill()
                rgb(c, color); c.new_path(); rr(c, -wdt / 2 - 40, -fs * 0.82, wdt + 80, fs * 1.08, 30); c.fill()
                text(c, line, 0, 0, fs, "#FFFFFF", maxw=1600)
            else:
                text(c, line, 0, 0, sizes[i], INK, maxw=1650)
            c.restore()
        y += gaps[i]

def sc_stat(c, sc, lt, dur, idx):
    background(c, lt, PALETTES[(idx + 1) % len(PALETTES)], floor=False)
    card(c, 360, 230, 1200, 560, 40)
    a = ease((lt - 0.05) / 0.4); text(c, sc.get("label", "").upper(), W / 2, 340, 50, MUTED, a=a, maxw=1100)
    v = sc.get("value", 0); dd = max(0.6, dur * 0.4); k = ease((lt - 0.25) / dd)
    shown = sc.get("prefix", "₹") + fmt_inr(v * k) + sc.get("unit", "")
    punch = 1 + 0.12 * clamp(1 - abs(lt - (0.25 + dd)) / 0.25)
    c.save(); c.translate(W / 2 + (90 if sc.get("icon") else 0), 560); c.scale(punch, punch); text(c, shown, 0, 0, 190, col(sc.get("color", GRN)), maxw=900 if sc.get("icon") else 1100); c.restore()
    if sc.get("sub"):
        b = ease((lt - 0.25 - dd) / 0.4); text(c, sc["sub"], W / 2, 690, 52, INK, a=b, maxw=1100)
    if sc.get("icon"):
        kk = back((lt - 0.4) / 0.4)
        if kk > 0: prop(c, sc["icon"], 560, 520 + math.sin(lt * 3) * 8, 1.3 * kk, lt)

def sc_versus(c, sc, lt, dur, idx):
    background(c, lt, PALETTES[2], floor=False)
    L, R = sc["left"], sc["right"]; mx = max(L["value"], R["value"], 1)
    if sc.get("title"): text(c, sc["title"], W / 2, 110, 64, INK, a=ease(lt / 0.4), maxw=1700)
    for i, (side, cx) in enumerate([(L, 560), (R, 1360)]):
        t0 = 0.1 + i * dur * 0.3; k0 = back((lt - t0) / 0.45)
        if k0 <= 0: continue
        nm = side["name"].lower(); lk = "arjun" if "arjun" in nm else ("ravi" if "ravi" in nm else "you")
        c.save(); c.translate(cx - 260, 560); c.scale(k0, k0); c.translate(-(cx - 260), -560)
        character(c, cx - 260, 560 + 300, 0.62, lk, POSEMAP.get(side.get("arms", "down"), "down"), EXPR.get(side.get("face", "h"), "happy"), lt, blink_off=i)
        c.restore()
        hmax = 470; k = ease((lt - t0 - 0.4) / 1.0); bh = hmax * side["value"] / mx * k
        card(c, cx - 80, 330, 220, hmax + 40, 24)
        rgb(c, col(side.get("color", INK))); c.new_path(); rr(c, cx - 60, 350 + hmax - bh, 180, max(bh, 4), 18); c.fill()
        text(c, side["name"], cx + 30, 300, 54, col(side.get("color", INK)))
        if k > 0: text(c, sc.get("prefix", "₹") + fmt_inr(side["value"] * k), cx + 30, 940, 64, INK)
    a = ease((lt - dur * 0.2) / 0.4); text(c, "vs", W / 2 + 30, 600, 90, MUTED, a=a)

def sc_list(c, sc, lt, dur, idx):
    background(c, lt, PALETTES[(idx + 3) % len(PALETTES)], floor=False)
    items = sc.get("items", []); text(c, sc.get("title", ""), W / 2, 170, 76, INK, a=ease(lt / 0.4), maxw=1700)
    ts = reveal_times(len(items), dur, 0.12, 0.7); y0 = 250; gap = min(150, 640 / max(1, len(items)))
    cc = col(sc.get("color", GRN))
    for i, it in enumerate(items):
        k = ease((lt - ts[i]) / 0.4)
        if k <= 0: continue
        y = y0 + i * gap; x = 400 + 200 * (1 - k); hgt = gap - 22
        card(c, x - 30, y, 1180, hgt, 24, a=k)
        rgb(c, cc, k); c.new_path(); c.arc(x + 40, y + hgt / 2, hgt * 0.32, 0, 7); c.fill()
        c.set_line_width(8); c.set_line_cap(1); rgb(c, "#FFFFFF", k)
        r_ = hgt * 0.32; draw_partial(c, [[(x + 40 - r_ * 0.45, y + hgt / 2), (x + 40 - r_ * 0.1, y + hgt / 2 + r_ * 0.35), (x + 40 + r_ * 0.5, y + hgt / 2 - r_ * 0.35)]], (lt - ts[i] - 0.2) / 0.3)
        text(c, it, x + 110, y + hgt / 2 + min(60, gap * 0.42) * 0.35, min(58, gap * 0.42), INK, align="l", a=k, maxw=1000)

def sc_chart(c, sc, lt, dur, idx):
    background(c, lt, PALETTES[2], floor=False)
    text(c, sc.get("title", ""), W / 2, 140, 68, INK, a=ease(lt / 0.4), maxw=1700)
    card(c, 220, 190, 1480, 720, 36)
    x0, y0, x1, y1 = 330, 820, 1600, 280
    c.set_line_width(4); rgb(c, MUTED); c.new_path(); c.move_to(x0, y1); c.line_to(x0, y0); c.line_to(x1, y0); c.stroke()
    for xl, lab in sc.get("xlabels", []): text(c, "Age " + lab, x0 + (x1 - x0) * xl, y0 + 55, 34, MUTED)
    series = sc["series"]; mx = max(max(s["points"]) for s in series)
    k = ease((lt - 0.4) / max(1.0, dur * 0.55))
    for s in series:
        pts = [(x0 + (x1 - x0) * i / (len(s["points"]) - 1), y0 - (y0 - y1) * v / mx) for i, v in enumerate(s["points"])]
        c.set_line_width(12); rgb(c, col(s["color"])); c.set_line_cap(1); c.set_line_join(1); draw_partial(c, [pts], k)
        if k >= 0.999:
            ex, ey = pts[-1]; text(c, s["label"], ex - 20, ey - 30, 46, col(s["color"]), align="r")

def sc_cta(c, sc, lt, dur, idx):
    background(c, lt, PALETTES[0])
    lines = sc.get("lines", ["Subscribe"])
    for i, ln in enumerate(lines):
        k = back((lt - 0.1 - i * 0.35) / 0.35)
        if k > 0: c.save(); c.translate(1180, 300 + i * 120); c.scale(k, k); text(c, ln, 0, 0, 92, INK if i else RED, maxw=1100); c.restore()
    k0 = back((lt - 0.1) / 0.45)
    if k0 > 0:
        c.save(); c.translate(470, 870); c.scale(k0, k0); c.translate(-470, -870)
        character(c, 470, 870, 0.95, "arjun", "wave", "big", lt); c.restore()
    k = back((lt - 1.0) / 0.4)
    if k > 0:
        g = 0.5 + 0.5 * math.sin(lt * 6); c.save(); c.translate(1180, 640); c.scale(k, k)
        rgb(c, RED, 0.25 * g); c.new_path(); rr(c, -300, -75, 600, 150, 75); c.fill(); rgb(c, RED); c.new_path(); rr(c, -270, -60, 540, 120, 60); c.fill()
        text(c, sc.get("button", "SUBSCRIBE"), 0, 22, 60, "#FFFFFF"); c.restore()

SCENES = {"title": sc_title, "headline": sc_title, "stat": sc_stat, "counter": sc_stat, "versus": sc_versus,
          "list": sc_list, "story": sc_story, "chart": sc_chart, "cta": sc_cta}

def draw(c, spec, idx, lt, dur):
    sc = spec["scenes"][idx]
    c.save()
    if idx > 0:
        k = ease(lt / 0.3); c.translate((1 - k) * 220, 0)
    SCENES[sc.get("type", "title")](c, sc, lt, dur, idx)
    c.restore()
    if idx > 0 and lt < 0.3:
        rgb(c, "#FFFFFF", 0.5 * (1 - lt / 0.3)); c.paint()
    if spec.get("tag"):
        wdt = tw(c, spec["tag"], 30); rgb(c, INK); c.new_path(); rr(c, 40, 32, wdt + 40, 54, 27); c.fill(); text(c, spec["tag"], 60, 70, 30, "#FFFFFF", align="l")
    starts = spec.get("_starts"); total = spec.get("_total")
    if starts and total:
        p = clamp((starts[idx] + lt) / total); rgb(c, "#FFFFFF", 0.6); c.rectangle(0, 0, W, 10); c.fill(); rgb(c, RED); c.rectangle(0, 0, W * p, 10); c.fill()
    if spec.get("captions", True) and sc.get("say"): captions(c, sc["say"], lt, dur)

def frames(spec, idx, dur, n):
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    for i in range(n):
        c = cairo.Context(s); draw(c, spec, idx, i / FPS, dur); s.flush()
        a = np.frombuffer(s.get_data(), np.uint8).reshape(H, W, 4)
        yield RGBFrame(a[:, :, [2, 1, 0]].tobytes())

# =================== PORTRAIT (9:16 Shorts) ===================
PW, PH = 1080, 1920
def p_background(c, t, pal, floor_y=None):
    top, bot, accent = pal
    g = cairo.LinearGradient(0, 0, 0, PH); g.add_color_stop_rgb(0, *hexc(top)); g.add_color_stop_rgb(1, *hexc(bot)); c.set_source(g); c.paint()
    for i, (bx, by, br) in enumerate([(120, 300, 150), (980, 260, 190), (900, 1250, 120), (160, 1400, 100), (540, 1750, 160)]):
        rgb(c, accent, 0.45); c.new_path(); c.arc(bx + math.sin(t * 0.5 + i) * 15, by + math.cos(t * 0.4 + i) * 12, br, 0, 7); c.fill()
    for i in range(12):
        px = (i * 137 + t * 12 * (1 + i % 3)) % (PW + 40) - 20; py = 160 + (i * 211) % 1400
        rgb(c, "#FFFFFF", 0.7); c.new_path(); c.arc(px, py, 4 + i % 4, 0, 7); c.fill()
    if floor_y:
        rgb(c, accent, 0.9); c.new_path(); c.save(); c.translate(PW / 2, floor_y); c.scale(1, 0.13); c.arc(0, 0, 520, 0, 7); c.restore(); c.fill()

def wrap(c, s, size, maxw, font="Poppins"):
    words = s.split(); lines = []; cur = ""
    for w in words:
        t2 = (cur + " " + w).strip()
        if tw(c, t2, size, font) <= maxw or not cur: cur = t2
        else: lines.append(cur); cur = w
    if cur: lines.append(cur)
    return lines

def p_captions(c, say, lt, dur):
    wt = words_timed(say, dur); chunks = []; cur = []
    for w in wt:
        cur.append(w)
        if len(cur) >= 4 or w[0][-1] in ".?!,": chunks.append(cur); cur = []
    if cur: chunks.append(cur)
    ch = next((k for k in chunks if lt < k[-1][2]), chunks[-1])
    size = 54; c.select_font_face("Poppins", 0, 1); c.set_font_size(size)
    widths = [c.text_extents(w[0] + " ")[4] for w in ch]; total = sum(widths)
    while total > 900 and size > 30:
        size -= 2; c.set_font_size(size); widths = [c.text_extents(w[0] + " ")[4] for w in ch]; total = sum(widths)
    x = PW / 2 - total / 2; y = 1480
    card(c, x - 26, y - size - 12, total + 40, size + 40, 26)
    for (w, a, b), wd in zip(ch, widths):
        if a <= lt < b:
            rgb(c, YEL); c.new_path(); rr(c, x - 8, y - size + 2, wd - 4, size + 16, 12); c.fill(); text(c, w, x, y, size, "#FFFFFF", align="l")
        else:
            text(c, w, x, y, size, INK if a <= lt else MUTED, align="l")
        x += wd

def p_story(c, sc, lt, dur, idx):
    floor = 1330; p_background(c, lt, PALETTES[idx % len(PALETTES)], floor)
    figs = sc.get("figures", [{}]); n = len(figs)
    xs = sc.get("xs") or {1: [540], 2: [330, 760], 3: [200, 540, 880]}[n]
    if sc.get("caption"):
        k = back((lt - 0.05) / 0.4)
        if k > 0:
            c.save(); c.translate(PW / 2, 300); c.scale(k, k)
            ls = wrap(c, sc["caption"], 70, 900); hh = 88 * len(ls)
            card(c, -480, -88, 960, hh + 50, 44)
            for j, ln in enumerate(ls): text(c, ln, 0, j * 88, 70, sc.get("caption_color", INK), maxw=900)
            c.restore()
    hands = []
    for i, f in enumerate(figs):
        t0 = 0.1 + i * 0.25; x = xs[i]; s = f.get("scale", 1.2 if n == 1 else (0.95 if n == 2 else 0.72))
        walk = f.get("walk", 0); k = ease((lt - t0) / (1.1 if walk else 0.45))
        if k <= 0: hands.append(None); continue
        ox = walk * (1 - k) if walk else 0
        jump = -abs(math.sin((lt - t0) * 6)) * 45 if f.get("anim") == "jump" and k >= 1 else 0
        sc_y = 1 if walk else back((lt - t0) / 0.45)
        c.save(); c.translate(x + ox, floor); c.scale(sc_y, sc_y); c.translate(-(x + ox), -floor)
        hand = character(c, x + ox, floor + jump, s, look_for(f, i), POSEMAP.get(f.get("arms", "down"), "down"), EXPR.get(f.get("face", "h"), "happy"),
                         lt, walk=bool(walk) and k < 1, talk=bool(f.get("say")) and lt - t0 < 2.0, blink_off=i * 1.3, flip=f.get("flip", False))
        c.restore(); hands.append(hand)
        if f.get("name"):
            a = ease((lt - t0 - 0.5) / 0.4)
            if a > 0:
                wdt = tw(c, f["name"], 42); card(c, x + ox - wdt / 2 - 22, floor + 40, wdt + 44, 64, 32, a=a); text(c, f["name"], x + ox, floor + 86, 42, col(f.get("color", INK)), a=a)
    props = sc.get("props", []); ts = reveal_times(len(props), dur, 0.3, 0.75)
    for j, p in enumerate(props):
        kk = back((lt - ts[j]) / 0.35)
        if kk <= 0: continue
        px, py = p["x"], p["y"]
        if p.get("in_hand") and hands and hands[0]: px, py = hands[0][0] + p.get("dx", 10), hands[0][1] + p.get("dy", -40)
        fl = math.sin(lt * 3 + j) * 8 if p.get("float") else 0
        if p.get("fall"):
            ft = ease((lt - ts[j]) / 0.55); prop(c, p["kind"], px, -100 + (py + 100) * ft, p.get("s", 1.0), lt, p.get("label")); continue
        prop(c, p["kind"], px, py + fl, p.get("s", 1.0) * kk, lt, p.get("label"))
    if sc.get("tagline"):
        k = back((lt - dur * 0.5) / 0.4)
        if k > 0:
            ty = 300 + 88 * max(1, len(wrap(c, sc.get("caption", "x"), 70, 900))) + 40 if sc.get("caption") else 330
            c.save(); c.translate(PW / 2, ty); c.scale(k, k); c.rotate(-0.025)
            fs = 54
            while tw(c, sc["tagline"], fs) > 860 and fs > 30: fs -= 2
            wdt = tw(c, sc["tagline"], fs)
            rgb(c, sc.get("tag_color", RED)); c.new_path(); rr(c, -wdt / 2 - 34, -fs - 4, wdt + 68, fs + 30, (fs + 30) / 2); c.fill()
            text(c, sc["tagline"], 0, 0, fs, "#FFFFFF"); c.restore()

def p_title(c, sc, lt, dur, idx):
    p_background(c, lt, PALETTES[(idx + 2) % len(PALETTES)])
    lines = sc.get("lines", []); hi = sc.get("highlight", len(lines) - 1); color = col(sc.get("color", YEL))
    ts = reveal_times(len(lines), dur, 0.05, 0.4)
    sizes = [118 if i == hi else 78 for i in range(len(lines))]
    gaps = [sizes[i] * 0.6 + sizes[i + 1] * 0.85 for i in range(len(sizes) - 1)] + [0]; y = 800 - sum(gaps) / 2 + sizes[0] * 0.3
    for i, line in enumerate(lines):
        k = back((lt - ts[i]) / 0.35)
        if k > 0:
            c.save(); c.translate(PW / 2, y); c.scale(k, k)
            if i == hi:
                fs = sizes[i]
                while tw(c, line, fs) > 880 and fs > 30: fs -= 4
                wdt = tw(c, line, fs); c.rotate(-0.02)
                rgb(c, "#0F172A", 0.15); c.new_path(); rr(c, -wdt / 2 - 30, -fs * 0.82 + 10, wdt + 60, fs * 1.1, 26); c.fill()
                rgb(c, color); c.new_path(); rr(c, -wdt / 2 - 34, -fs * 0.82, wdt + 68, fs * 1.1, 26); c.fill()
                text(c, line, 0, 0, fs, "#FFFFFF", maxw=880)
            else:
                text(c, line, 0, 0, sizes[i], INK, maxw=940)
            c.restore()
        y += gaps[i]
    if sc.get("char"):
        k0 = back((lt - 0.3) / 0.45)
        if k0 > 0:
            c.save(); c.translate(540, 1420); c.scale(k0, k0); c.translate(-540, -1420)
            character(c, 540, 1420, 0.62, sc["char"], sc.get("pose", "point"), sc.get("expr", "happy"), lt); c.restore()

def p_stat(c, sc, lt, dur, idx):
    p_background(c, lt, PALETTES[(idx + 1) % len(PALETTES)])
    card(c, 60, 560, 960, 640, 44)
    a = ease((lt - 0.05) / 0.4)
    for j, ln in enumerate(wrap(c, sc.get("label", "").upper(), 46, 860)): text(c, ln, PW / 2, 680 + j * 60, 46, MUTED, a=a)
    v = sc.get("value", 0); dd = max(0.6, dur * 0.4); k = ease((lt - 0.25) / dd)
    shown = sc.get("prefix", "₹") + fmt_inr(v * k) + sc.get("unit", "")
    punch = 1 + 0.12 * clamp(1 - abs(lt - (0.25 + dd)) / 0.25)
    c.save(); c.translate(PW / 2, 960); c.scale(punch, punch); text(c, shown, 0, 0, 180, col(sc.get("color", GRN)), maxw=880); c.restore()
    if sc.get("sub"):
        b = ease((lt - 0.25 - dd) / 0.4)
        for j, ln in enumerate(wrap(c, sc["sub"], 50, 860)): text(c, ln, PW / 2, 1080 + j * 62, 50, INK, a=b)
    if sc.get("char"):
        k0 = back((lt - 0.3) / 0.45)
        if k0 > 0:
            c.save(); c.translate(540, 560); c.scale(k0, k0); c.translate(-540, -560)
            character(c, 540, 560, 0.55, sc["char"], sc.get("pose", "shrug"), sc.get("expr", "shock"), lt); c.restore()
    elif sc.get("icon"):
        kk = back((lt - 0.4) / 0.4)
        if kk > 0: prop(c, sc["icon"], 540, 410 + math.sin(lt * 3) * 8, 1.4 * kk, lt)

def p_list(c, sc, lt, dur, idx):
    p_background(c, lt, PALETTES[(idx + 3) % len(PALETTES)])
    items = sc.get("items", []); a = ease(lt / 0.4)
    for j, ln in enumerate(wrap(c, sc.get("title", ""), 74, 940)): text(c, ln, PW / 2, 360 + j * 90, 74, INK, a=a)
    ts = reveal_times(len(items), dur, 0.12, 0.7); y0 = 520; gap = 190
    cc = col(sc.get("color", GRN))
    for i, it in enumerate(items):
        k = ease((lt - ts[i]) / 0.4)
        if k <= 0: continue
        y = y0 + i * gap; x = 90 + 160 * (1 - k); hgt = 160
        card(c, x - 30, y, 960, hgt, 28, a=k)
        rgb(c, cc, k); c.new_path(); c.arc(x + 45, y + hgt / 2, 42, 0, 7); c.fill()
        c.set_line_width(9); c.set_line_cap(1); rgb(c, "#FFFFFF", k)
        draw_partial(c, [[(x + 26, y + hgt / 2), (x + 40, y + hgt / 2 + 15), (x + 66, y + hgt / 2 - 15)]], (lt - ts[i] - 0.2) / 0.3)
        ls = wrap(c, it, 50, 760)
        for j, ln in enumerate(ls): text(c, ln, x + 115, y + hgt / 2 + 18 - (len(ls) - 1) * 29 + j * 58, 50, INK, align="l", a=k, maxw=780)

def p_cta(c, sc, lt, dur, idx):
    p_background(c, lt, PALETTES[0], 1170)
    lines = sc.get("lines", ["Subscribe"])
    for i, ln in enumerate(lines):
        k = back((lt - 0.1 - i * 0.35) / 0.35)
        if k > 0: c.save(); c.translate(PW / 2, 330 + i * 105); c.scale(k, k); text(c, ln, 0, 0, 84, INK if i else RED, maxw=960); c.restore()
    k0 = back((lt - 0.1) / 0.45)
    if k0 > 0:
        c.save(); c.translate(540, 1170); c.scale(k0, k0); c.translate(-540, -1170)
        character(c, 540, 1170, 0.98, sc.get("char", "arjun"), "wave", "big", lt); c.restore()
    k = back((lt - 1.0) / 0.4)
    if k > 0:
        g = 0.5 + 0.5 * math.sin(lt * 6); c.save(); c.translate(PW / 2, 1300); c.scale(k, k)
        rgb(c, RED, 0.25 * g); c.new_path(); rr(c, -280, -72, 560, 144, 72); c.fill(); rgb(c, RED); c.new_path(); rr(c, -250, -58, 500, 116, 58); c.fill()
        text(c, sc.get("button", "FOLLOW"), 0, 22, 58, "#FFFFFF"); c.restore()

P_SCENES = {"title": p_title, "headline": p_title, "stat": p_stat, "counter": p_stat, "list": p_list, "story": p_story, "cta": p_cta}

def p_draw(c, spec, idx, lt, dur):
    sc = spec["scenes"][idx]
    c.save()
    if idx > 0:
        k = ease(lt / 0.3); c.translate((1 - k) * 160, 0)
    P_SCENES[sc.get("type", "title")](c, sc, lt, dur, idx)
    c.restore()
    if idx > 0 and lt < 0.3:
        rgb(c, "#FFFFFF", 0.5 * (1 - lt / 0.3)); c.paint()
    if spec.get("tag"):
        wdt = tw(c, spec["tag"], 34); rgb(c, INK); c.new_path(); rr(c, PW / 2 - wdt / 2 - 24, 100, wdt + 48, 60, 30); c.fill(); text(c, spec["tag"], PW / 2, 142, 34, "#FFFFFF")
    starts = spec.get("_starts"); total = spec.get("_total")
    if starts and total:
        p = clamp((starts[idx] + lt) / total); rgb(c, "#FFFFFF", 0.6); c.rectangle(0, 0, PW, 12); c.fill(); rgb(c, RED); c.rectangle(0, 0, PW * p, 12); c.fill()
    if spec.get("captions", True) and sc.get("say"): p_captions(c, sc["say"], lt, dur)

_orig_frames = frames
def frames(spec, idx, dur, n):
    if spec.get("format") == "landscape":
        yield from _orig_frames(spec, idx, dur, n); return
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, PW, PH)
    for i in range(n):
        c = cairo.Context(s); p_draw(c, spec, idx, i / FPS, dur); s.flush()
        a = np.frombuffer(s.get_data(), np.uint8).reshape(PH, PW, 4)
        yield RGBFrame(a[:, :, [2, 1, 0]].tobytes())

# ---------- HOOK scene (first 1-3 s): bold slam, shake, rays, stamp ----------
def p_hook(c, sc, lt, dur, idx):
    # sunburst
    g = cairo.RadialGradient(PW / 2, 760, 50, PW / 2, 760, 1300); g.add_color_stop_rgb(0, *hexc(sc.get("bg1", "#FDE047"))); g.add_color_stop_rgb(1, *hexc(sc.get("bg2", "#FB923C")))
    c.set_source(g); c.paint()
    c.save(); c.translate(PW / 2, 760); c.rotate(lt * 0.35)
    for i in range(16):
        a0 = i * 2 * math.pi / 16; rgb(c, "#FFFFFF", 0.16); c.new_path(); c.move_to(0, 0)
        c.line_to(math.cos(a0) * 1800, math.sin(a0) * 1800); c.line_to(math.cos(a0 + 0.19) * 1800, math.sin(a0 + 0.19) * 1800); c.close_path(); c.fill()
    c.restore()
    # shake in the first 0.5 s and at the stamp moment
    sh = 0
    if lt < 0.45: sh = (0.45 - lt) * 40
    st = sc.get("stamp_at", 0.7)
    if st < lt < st + 0.3: sh = (st + 0.3 - lt) * 50
    c.save(); c.translate(math.sin(lt * 90) * sh, math.cos(lt * 77) * sh)
    # big word: visible from frame 0 (starts at 1.6x and settles)
    word = sc.get("word", "STOP!")
    k = 1.6 - 0.6 * ease(lt / 0.25)
    c.save(); c.translate(PW / 2, 470); c.scale(k, k); c.rotate(-0.06)
    fs = 230
    while tw(c, word, fs) > 900 and fs > 60: fs -= 6
    text(c, word, 8, 12, fs, "#7C2D12", a=0.35); text(c, word, 0, 0, fs, sc.get("word_color", RED)); c.restore()
    # line under it
    if sc.get("line"):
        a = ease((lt - 0.25) / 0.3)
        for j, ln in enumerate(wrap(c, sc["line"], 64, 940)):
            c.save(); c.translate(PW / 2, 620 + j * 80); text(c, ln, 0, 0, 64, INK, a=a, maxw=960); c.restore()
    # stamp
    if sc.get("stamp"):
        ks = back((lt - st) / 0.28)
        if ks > 0:
            c.save(); c.translate(PW / 2 + 200, 900); c.rotate(-0.18); s2 = 1 + 1.5 * (1 - clamp((lt - st) / 0.18)); c.scale(s2 * ks, s2 * ks)
            fs = 120; wdt = tw(c, sc["stamp"], fs)
            while wdt > 540 and fs > 72: fs -= 4; wdt = tw(c, sc["stamp"], fs)  # long stamps: shrink to stay clear of the character and edges
            rgb(c, "#FFFFFF"); c.new_path(); rr(c, -wdt / 2 - 40, -fs - 10, wdt + 80, fs + 60, 30); c.fill()
            c.set_line_width(12); rgb(c, RED); c.new_path(); rr(c, -wdt / 2 - 40, -fs - 10, wdt + 80, fs + 60, 30); c.stroke()
            text(c, sc["stamp"], 0, 12, fs, RED); c.restore()
    # panicking character, bouncing
    bob = -abs(math.sin(lt * 7)) * 25
    character(c, 300, 1400 + bob, 1.0, sc.get("char", "ravi"), sc.get("pose", "head"), "shock", lt + 0.5)
    for i in range(3):  # sweat drops
        ph = (lt * 1.6 + i * 0.33) % 1
        rgb(c, "#38BDF8", 1 - ph); c.new_path(); c.arc(300 + 140 + i * 25, 1400 - 640 + ph * 120 + i * 20, 12, 0, 7); c.fill()
    c.restore()

P_SCENES["hook"] = p_hook
