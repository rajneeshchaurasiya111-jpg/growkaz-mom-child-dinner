"""
5-second 16:9 cutout animation: Mother & Child sharing a warm Indian home dinner.
Uses growkaz-cutout-tales/scripts/engine.py + indian_sets.py (1920x1080, 30fps).
"""
import math
import os
import subprocess
import sys
import wave
import cairo
import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "scripts"))

import engine as E
from engine import (
    CAST, EXPR, FPS, H, LINE, MOODS, POSES, W,
    blur_layer, cam_transform, character, clamp, darker, dust, ease,
    fg_silhouette, fs, glow, hexc, lerp, poly, rrect, shade, stroke, vignette,
)
from indian_sets import draw_diya

DUR = 5.0
TOTAL_FRAMES = int(DUR * FPS)  # 150 frames

# Register warm home characters using the kit's illustrated face style
CAST["maa"] = dict(
    skin="a",
    hair="bun",
    face_style="illustrated",
    hair_col=hexc("1c1412"),
    shirt=hexc("e09634"),       # warm mustard/gold blouse
    saree=hexc("b8323e"),       # rich vermilion-rose home saree
    gold=hexc("eab93d"),
    pants=hexc("b8323e"),
    shoes=hexc("6e3a28"),
    female=True,
    bindi=True,
    sindoor=True,
    jhumka=True,
    necklace=True,
    bangles=True,
    mole=True,
)
CAST["bacha"] = dict(
    skin="b",
    hair="layered",
    face_style="illustrated",
    hair_col=hexc("1c1513"),
    shirt=hexc("df8832"),       # warm saffron-amber kurta/top
    pants=hexc("384c66"),
    shoes=hexc("543222"),
    stubble=False,
)

# Register custom expressions & poses on the kit dictionaries
EXPR["mom_love"] = dict(brow=-3, smile=7, look=2.4, lid=0.05)
EXPR["mom_beam"] = dict(brow=-4, smile=8, look=2.4, lid=0.14)
EXPR["kid_eager"] = dict(brow=-3, smile=5, look=0.8, lid=0.04)
EXPR["kid_bite"] = dict(brow=-5, smile=4, look=0.4, lid=0.06, mouth_o=True)
EXPR["kid_yum"] = dict(brow=-4, smile=8, look=1.8, lid=0.22)

# Child arm angles: scoop at thali -> lift -> reach mouth
POSES["eat_scoop"] = dict(ba1=0.16, ba2=-0.95, fa1=-0.20, fa2=-0.82)
POSES["eat_mid"] = dict(ba1=0.14, ba2=-0.92, fa1=-0.05, fa2=1.45)
POSES["eat_bite"] = dict(ba1=0.14, ba2=-0.92, fa1=0.26, fa2=2.66)
# Mom warm seated poses (flip=True mirrors front arm toward child & table)
POSES["mom_watch"] = dict(ba1=0.20, ba2=-1.10, fa1=-0.38, fa2=-1.28)
POSES["mom_serve"] = dict(ba1=0.18, ba2=-1.05, fa1=-0.62, fa2=-0.88)

CHILD_CX, CHILD_CY, CHILD_SC = 695.0, 1055.0, 1.24
MOM_CX, MOM_CY, MOM_SC = 1235.0, 1140.0, 1.62
RIM_WARM = hexc("ffb44c", 0.80)


def _blink_at(t, blink_times):
    return any(bt <= t < bt + 0.14 for bt in blink_times)


def _steam_wisp(c, x, y, t, phase=0.0, height=78.0):
    """Gentle curling steam wisps rising off hot dal/rotis."""
    c.save()
    for i in range(3):
        ox = x + (i - 1) * 16
        sway1 = math.sin(t * 2.3 + phase + i) * 10
        sway2 = math.cos(t * 1.8 + phase + i * 1.4) * 12
        alpha = 0.20 + 0.08 * math.sin(t * 2.5 + i + phase)
        c.move_to(ox, y)
        c.curve_to(
            ox + sway1, y - height * 0.35,
            ox - sway2, y - height * 0.70,
            ox + sway1 * 0.6, y - height,
        )
        stroke(c, 3.2, (1.0, 0.96, 0.88, alpha))
    c.restore()


def _draw_bg_room(c, t):
    """Warm evening Indian dining room background (rendered through DoF blur)."""
    # Wall gradient: warm cream-apricot to cozy terracotta shadow
    wg = cairo.LinearGradient(0, 0, 0, 740)
    wg.add_color_stop_rgba(0, *hexc("54302a"))
    wg.add_color_stop_rgba(0.55, *hexc("7d4a3a"))
    wg.add_color_stop_rgba(1, *hexc("63382c"))
    c.rectangle(-80, -80, W + 160, 820)
    c.set_source(wg)
    c.fill()

    # Wooden dado / wainscoting panels
    c.rectangle(-80, 560, W + 160, 260)
    c.set_source_rgba(*hexc("44241c"))
    c.fill()
    c.move_to(-80, 560)
    c.line_to(W + 80, 560)
    stroke(c, 5.0, hexc("8c563c"))
    for px in range(40, W, 240):
        rrect(c, px, 588, 196, 145, 8)
        fs(c, hexc("381d16"), 2.5)

    # Arched window on the left showing warm golden dusk sky
    wx, wy, ww, wh = 135, 110, 290, 390

    def _win_arch():
        c.move_to(wx, wy + wh)
        c.line_to(wx, wy + 130)
        c.arc(wx + ww / 2, wy + 130, ww / 2, math.pi, 0)
        c.line_to(wx + ww, wy + wh)
        c.close_path()

    rrect(c, wx - 18, wy - 18, ww + 36, wh + 36, 22)
    fs(c, hexc("3e2118"), 3.5)
    c.save()
    _win_arch()
    c.clip()
    m = MOODS["haveli_dusk"]
    sg = cairo.LinearGradient(0, wy, 0, wy + wh)
    sg.add_color_stop_rgba(0, *hexc(m["sky"][0]))
    sg.add_color_stop_rgba(0.6, *hexc(m["sky"][1]))
    sg.add_color_stop_rgba(1, *hexc(m["sky"][2]))
    c.rectangle(wx, wy, ww, wh)
    c.set_source(sg)
    c.fill()
    glow(c, wx + ww * 0.6, wy + 250, 52, (1.0, 0.80, 0.45), 0.7, 3.2)
    for gx in (wx + ww * 0.34, wx + ww * 0.66):
        c.move_to(gx, wy)
        c.line_to(gx, wy + wh)
        stroke(c, 4.0, hexc("3e2118"))
    for gy in (wy + 190, wy + 295):
        c.move_to(wx, gy)
        c.line_to(wx + ww, gy)
        stroke(c, 4.0, hexc("3e2118"))
    c.restore()
    _win_arch()
    stroke(c, 4.0, hexc("2a140e"))

    # Framed wall painting above the dining table
    fx, fy, fw, fh = 815, 130, 290, 210
    rrect(c, fx - 14, fy - 14, fw + 28, fh + 28, 10)
    fs(c, hexc("4a281c"), 3.5)
    rrect(c, fx, fy, fw, fh, 4)
    fs(c, hexc("d6a468"), 2.5)
    # Miniature serene hills & golden sun inside frame
    c.save()
    rrect(c, fx, fy, fw, fh, 4)
    c.clip()
    c.arc(fx + 205, fy + 66, 26, 0, 6.3)
    c.set_source_rgba(*hexc("ffe29a"))
    c.fill()
    poly(c, [(fx, fy + fh), (fx + 85, fy + 115), (fx + 185, fy + 150), (fx + 290, fy + 100), (fx + 290, fy + fh)])
    c.set_source_rgba(*hexc("8c4d3e"))
    c.fill()
    c.restore()

    # Kitchen wooden shelf with brass & spice jars on right
    sx, sy = 1445, 290
    rrect(c, sx, sy, 360, 22, 6)
    fs(c, hexc("4a261b"), 3.0)
    for bx, bw, bh, bcol in (
        (sx + 32, 48, 78, "d9a03c"),
        (sx + 98, 42, 64, "b8723a"),
        (sx + 162, 54, 86, "c98d44"),
        (sx + 236, 46, 70, "9e4838"),
        (sx + 300, 38, 56, "d9a03c"),
    ):
        rrect(c, bx, sy - bh, bw, bh, 8)
        fs(c, hexc(bcol), 2.4)
        rrect(c, bx + 4, sy - bh - 10, bw - 8, 12, 4)
        fs(c, darker(hexc(bcol), 0.72), 2.0)

    # Warm diagonal window sunbeams
    E.god_rays(c, x=240, y=130, spread=0.45, col=(1.0, 0.80, 0.48), a=0.11, n=3)

    # Floor strip (lower edges)
    c.rectangle(-80, 740, W + 160, H - 740)
    c.set_source_rgba(*hexc("2c1712"))
    c.fill()


def _draw_pendant_lamp(c, t):
    """Hanging brass dining lamp casting cozy golden warmth."""
    lx, ly = 960, 125
    c.move_to(lx, -60)
    c.line_to(lx, ly - 24)
    stroke(c, 5.0, hexc("2a1a14"))
    glow(c, lx, ly + 45, 130, (1.0, 0.78, 0.42), 0.28 + 0.03 * math.sin(t * 4.0), 4.2)
    poly(c, [(lx - 26, ly - 24), (lx + 26, ly - 24), (lx + 115, ly + 36), (lx - 115, ly + 36)])
    fs(c, hexc("d6983c"), 3.2)
    c.arc(lx, ly + 36, 26, 0, math.pi)
    c.set_source_rgba(*hexc("fff0c2"))
    c.fill()


def _draw_dining_chairs(c):
    """Carved wooden dining chair backs behind Child and Mom."""
    # Child's chair back (centered behind x=695)
    cx, top_y = CHILD_CX, 545
    shade(
        c,
        lambda: rrect(c, cx - 108, top_y, 216, 240, 22),
        lambda: c.rectangle(cx + 28, top_y, 90, 240),
        hexc("7a4428"),
        hexc("542c1a"),
        3.2,
    )
    for sx in (-62, 0, 62):
        rrect(c, cx + sx - 12, top_y + 32, 24, 155, 8)
        fs(c, hexc("5c321d"), 2.2)

    # Mom's chair back (centered behind x=1235)
    mx, mtop = MOM_CX, 470
    shade(
        c,
        lambda: rrect(c, mx - 122, mtop, 244, 310, 24),
        lambda: c.rectangle(mx + 35, mtop, 100, 310),
        hexc("743e24"),
        hexc("4e2817"),
        3.4,
    )
    for sx in (-72, 0, 72):
        rrect(c, mx + sx - 13, mtop + 38, 26, 195, 8)
        fs(c, hexc("562e1b"), 2.2)


def _draw_child_spoon_hand(c, cx, cy, sc, t, a1, a2, food_on_spoon=True):
    """
    Draws a steel spoon locked precisely to the child's front hand coordinates.
    Mirrors engine.character() + arm() transforms identically so zero drift occurs.
    """
    ph = 1.0 * 1.7
    breathe = math.sin(t * 2.1 + ph) * 0.012
    bob = math.sin(t * 2.1 + 0.6 + ph) * 1.6
    skin = E.SKINS[CAST["bacha"]["skin"]]

    c.save()
    c.translate(cx, cy)
    c.scale(sc, sc)
    c.translate(0, -230 + 2)
    c.scale(1 + breathe, 1 + breathe)
    c.translate(0, bob * 0.3)
    # Match arm(c, 52, -150, a1, a2, ..., ua=88, fa=80)
    c.translate(52, -150)
    c.rotate(a1)
    c.translate(0, 84)
    c.rotate(a2)

    # Steel spoon gripped in hand (hand center at (0, 84))
    c.save()
    c.translate(0, 84)
    # Angle spoon slightly outward toward mouth / bowl
    c.rotate(0.45)
    # Handle
    rrect(c, -3.5, -6, 7, 50, 3.5)
    fs(c, hexc("d6dde6"), 2.0)
    # Spoon bowl
    c.save()
    c.translate(0, 48)
    c.scale(1.0, 1.35)
    c.arc(0, 0, 10.5, 0, 6.3)
    c.restore()
    fs(c, hexc("e8eef5"), 2.2)
    if food_on_spoon:
        # Warm yellow dal-chawal bite mound on the spoon
        c.save()
        c.translate(0, 47)
        c.scale(1.0, 0.85)
        c.arc(0, 0, 8.2, 0, 6.3)
        c.restore()
        fs(c, hexc("f4bf42"), 1.6)
    c.restore()

    # Re-draw thumb / fingers clasp over handle so spoon is held inside hand
    c.arc(0, 84, 13.5, 0, 6.3)
    fs(c, skin, 2.8)
    c.move_to(-6, 80)
    c.curve_to(0, 85, 6, 85, 9, 81)
    stroke(c, 2.0, darker(skin, 0.7))
    c.restore()


def _draw_steel_thali(c, tx, ty, rx, ry, t, has_rotis=True, steam_phase=0.0):
    """Detailed stainless steel thali with katoris (dal, sabzi), chawal, and hot rotis."""
    # Contact shadow on table
    c.save()
    c.translate(tx + 6, ty + 10)
    c.scale(1.0, ry / rx)
    c.arc(0, 0, rx + 8, 0, 6.3)
    c.set_source_rgba(0, 0, 0, 0.28)
    c.fill()
    c.restore()

    # Outer rim & inner recessed shining steel tray
    c.save()
    c.translate(tx, ty)
    c.scale(1.0, ry / rx)
    c.arc(0, 0, rx, 0, 6.3)
    fs(c, hexc("cfd7e0"), 3.2)
    c.arc(0, 0, rx * 0.88, 0, 6.3)
    fs(c, hexc("bcc6d2"), 2.0)
    # Metallic highlight sheen
    c.arc(-rx * 0.25, -rx * 0.22, rx * 0.55, -2.5, -0.6)
    stroke(c, 3.0, (1, 1, 1, 0.45))
    c.restore()

    # Dal katori (golden yellow lentil bowl with tadka)
    dx, dy = tx - rx * 0.34, ty - ry * 0.24
    c.save()
    c.translate(dx, dy)
    c.scale(1.0, 0.58)
    c.arc(0, 4, 34, 0, 6.3)
    fs(c, hexc("b2bcc8"), 2.4)
    c.arc(0, 0, 30, 0, 6.3)
    fs(c, hexc("eeb232"), 2.0)
    # Tadka / jeera specks
    for px, py, col in ((-8, -3, "b82a1e"), (6, 4, "542a12"), (12, -5, "4a7a2c")):
        c.new_sub_path()
        c.arc(px, py, 2.8, 0, 6.3)
        c.set_source_rgba(*hexc(col))
        c.fill()
    c.restore()

    # Sabzi katori (spiced potato-paneer curry)
    sx, sy = tx + rx * 0.34, ty - ry * 0.22
    c.save()
    c.translate(sx, sy)
    c.scale(1.0, 0.58)
    c.arc(0, 4, 32, 0, 6.3)
    fs(c, hexc("b2bcc8"), 2.4)
    c.arc(0, 0, 28, 0, 6.3)
    fs(c, hexc("c85428"), 2.0)
    for px, py in ((-6, -2), (7, 3), (-1, 6)):
        c.new_sub_path()
        c.arc(px, py, 4.5, 0, 6.3)
        fs(c, hexc("e8c474"), 1.2)
    c.restore()

    # Steaming jeera rice mound
    rx_p, ry_p = tx + rx * 0.24, ty + ry * 0.26
    c.save()
    c.translate(rx_p, ry_p)
    c.scale(1.0, 0.54)
    c.arc(0, 0, 36, 0, 6.3)
    fs(c, hexc("faf5e6"), 2.0)
    c.restore()

    # Soft stacked rotis on left-bottom of thali
    if has_rotis:
        for layer in range(2):
            ox, oy = tx - rx * 0.22 + layer * 4, ty + ry * 0.22 - layer * 5
            c.save()
            c.translate(ox, oy)
            c.scale(1.0, 0.54)
            c.arc(0, 0, 42, 0, 6.3)
            fs(c, hexc("e4bc7a"), 2.2)
            for cx_, cy_ in ((-14, -4), (8, 5), (-4, 9), (14, -7)):
                c.new_sub_path()
                c.arc(cx_, cy_, 3.5, 0, 6.3)
                c.set_source_rgba(*hexc("8c5424", 0.72))
                c.fill()
            c.restore()

    _steam_wisp(c, dx, dy - 18, t, phase=steam_phase, height=62.0)


def _draw_dining_table(c, t):
    """Rich teakwood Indian dining table with embroidered runner, two thalis, lota & diya."""
    # Table top trapezoid
    poly(c, [(210, 700), (1710, 700), (1860, 875), (60, 875)])
    g = cairo.LinearGradient(0, 700, 0, 875)
    g.add_color_stop_rgba(0, *hexc("965834"))
    g.add_color_stop_rgba(1, *hexc("723d20"))
    c.set_source(g)
    c.fill_preserve()
    stroke(c, 3.6)

    # Subtle wood grain planks
    for gy in (742, 790, 835):
        c.move_to(140, gy)
        c.line_to(1780, gy)
        stroke(c, 1.8, hexc("562b14", 0.38))

    # Front table apron & legs
    rrect(c, 60, 875, 1800, 42, 6)
    fs(c, hexc("592d17"), 3.4)
    for lx in (130, 1740):
        rrect(c, lx, 917, 50, 220, 6)
        fs(c, hexc("4a2412"), 3.2)

    # Embroidered cream cloth runner down the middle of the table
    poly(c, [(830, 700), (1090, 700), (1145, 875), (775, 875)])
    fs(c, hexc("f4ead6"), 2.4)
    for bx in (848, 1072):
        c.move_to(bx, 704)
        c.line_to(bx + (-44 if bx < 960 else 44), 872)
        stroke(c, 3.5, hexc("c43b38"))

    # Serving brass casserole / rice bowl & steel water glass in center
    c.save()
    c.translate(960, 760)
    c.scale(1.0, 0.55)
    c.arc(0, 6, 46, 0, 6.3)
    fs(c, hexc("d69d3c"), 2.8)
    c.arc(0, 0, 42, 0, 6.3)
    fs(c, hexc("e8b954"), 2.2)
    c.restore()
    _steam_wisp(c, 960, 735, t, phase=1.4, height=68.0)

    # Brass diya / warm candle centerpiece glowing gently on runner
    draw_diya(c, 960, 825, t, sc=0.95)

    # Steel water glasses
    for gx, gy in ((640, 736), (1305, 736)):
        poly(c, [(gx - 15, gy - 44), (gx + 15, gy - 44), (gx + 12, gy), (gx - 12, gy)])
        fs(c, hexc("d2dae4"), 2.4)
        c.save()
        c.translate(gx, gy - 44)
        c.scale(1.0, 0.4)
        c.arc(0, 0, 15, 0, 6.3)
        fs(c, hexc("82c0e0"), 1.8)
        c.restore()

    # Two full thalis: Child's thali (left) and Mother's thali (right)
    _draw_steel_thali(c, 775, 776, 128, 66, t, has_rotis=True, steam_phase=0.2)
    _draw_steel_thali(c, 1145, 778, 134, 68, t, has_rotis=True, steam_phase=2.1)


def _child_eating_state(t):
    """Compute child arm kinematics, expression, and whether food is still on spoon."""
    if t < 0.70:
        # Scoop bite in thali
        u = ease(t / 0.70)
        pose, pose2, k = "eat_scoop", "eat_scoop", 0.0
        a1 = POSES["eat_scoop"]["fa1"] + 0.04 * math.sin(u * math.pi)
        a2 = POSES["eat_scoop"]["fa2"] - 0.06 * math.sin(u * math.pi)
        expr, food = "kid_eager", True
    elif t < 1.95:
        # Lift spoon steadily toward mouth
        u = ease((t - 0.70) / 1.25)
        pose, pose2, k = "eat_scoop", "eat_bite", u
        a1 = lerp(POSES["eat_scoop"]["fa1"], POSES["eat_bite"]["fa1"], u)
        a2 = lerp(POSES["eat_scoop"]["fa2"], POSES["eat_bite"]["fa2"], u)
        expr = "kid_bite" if u > 0.78 else "kid_eager"
        food = True
    elif t < 2.85:
        # Hold bite at open mouth -> swallow
        pose, pose2, k = "eat_bite", "eat_bite", 0.0
        a1, a2 = POSES["eat_bite"]["fa1"], POSES["eat_bite"]["fa2"]
        expr = "kid_bite" if t < 2.60 else "kid_yum"
        food = t < 2.55
    elif t < 3.90:
        # Lower empty spoon cleanly back down to thali
        u = ease((t - 2.85) / 1.05)
        pose, pose2, k = "eat_bite", "eat_scoop", u
        a1 = lerp(POSES["eat_bite"]["fa1"], POSES["eat_scoop"]["fa1"], u)
        a2 = lerp(POSES["eat_bite"]["fa2"], POSES["eat_scoop"]["fa2"], u)
        expr, food = "kid_yum", False
    else:
        # Rest happily & enjoy meal
        pose, pose2, k = "eat_scoop", "eat_scoop", 0.0
        a1, a2 = POSES["eat_scoop"]["fa1"], POSES["eat_scoop"]["fa2"]
        expr, food = "kid_yum", False
    return pose, pose2, k, a1, a2, expr, food


def render_frame(t):
    """Render one 1920x1080 frame at time t (0 <= t < 5.0)."""
    surf = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H)
    c = cairo.Context(surf)

    # 2-shot cut grammar (Rule 5: cut every 2.5s, never hold static shot)
    in_shot2 = t >= 2.50
    if not in_shot2:
        lt, dur = t, 2.50
        zoom = (1.02, 1.11)
        focus = (955.0, 565.0)
        drift = 4.0
        bg_blur = 3.8
    else:
        lt, dur = t - 2.50, 2.50
        zoom = (1.26, 1.38)
        focus = (935.0, 520.0)
        drift = -5.0
        bg_blur = 5.0

    # Layer 1: Parallax DoF-blurred Indian dining room background
    c.save()
    cam_transform(c, lt, dur, depth=0.60, zoom=zoom, focus=focus, drift=drift)
    blur_layer(c, lambda ctx: _draw_bg_room(ctx, t), radius=bg_blur, scale_down=2)
    _draw_pendant_lamp(c, t)
    c.restore()

    # Layer 2: Midground characters + dining chairs + detailed Indian meal table
    c.save()
    cam_transform(c, lt, dur, depth=1.0, zoom=zoom, focus=focus, drift=drift)
    _draw_dining_chairs(c)

    # Child (left, facing slightly right toward food & Mom)
    pose, pose2, k, a1, a2, kid_expr, has_food = _child_eating_state(t)
    kid_blink = _blink_at(t, (1.15, 3.65))
    c.save()
    c.translate(CHILD_CX, CHILD_CY)
    c.scale(CHILD_SC, CHILD_SC)
    character(
        c, "bacha", t,
        pose=pose, pose2=pose2, k=k,
        expr=kid_expr, blink=kid_blink, flip=False, seed=1,
        rim=RIM_WARM, rim_side=1, ground_shadow=False,
    )
    c.restore()

    # Mother (right, facing left affectionately toward her child)
    mom_blink = _blink_at(t, (1.55, 3.90))
    mom_k = ease(clamp((t - 1.4) / 1.4)) if t < 2.8 else 1.0 - ease(clamp((t - 3.4) / 1.2))
    mom_expr = "mom_beam" if t >= 2.55 else "mom_love"
    c.save()
    c.translate(MOM_CX, MOM_CY)
    c.scale(MOM_SC, MOM_SC)
    character(
        c, "maa", t,
        pose="mom_watch", pose2="mom_serve", k=mom_k,
        expr=mom_expr, blink=mom_blink, flip=True, seed=2,
        rim=RIM_WARM, rim_side=-1, ground_shadow=False,
    )
    c.restore()

    # Table surface & meal occludes lower bodies cleanly, then spoon hand stays visible above thali
    _draw_dining_table(c, t)
    _draw_child_spoon_hand(c, CHILD_CX, CHILD_CY, CHILD_SC, t, a1, a2, food_on_spoon=has_food)
    c.restore()

    # Layer 3: Warm atmospheric lighting, dust motes, subtle foreground table depth & vignette
    if not in_shot2:
        fg_silhouette(c, kind="table", blur_r=9.0, col=hexc("120906", 0.38))
    dust(c, t, MOODS["haveli_dusk"]["dust"])
    vignette(c, 0.34 if not in_shot2 else 0.42)

    # Gentle start / end fades
    fade = max(1.0 - ease(t / 0.22), ease((t - (DUR - 0.25)) / 0.25))
    if fade > 0.001:
        c.set_source_rgba(0.04, 0.02, 0.02, fade)
        c.paint()

    surf.flush()
    return surf


def build_audio(out_wav):
    """Build warm 5.0s dining ambience + soft spoon/cut sound design."""
    sr = 44100
    n_samples = int(DUR * sr)
    mix = np.zeros(n_samples, dtype=np.float64)

    # 1. Real room ambience bed from bundled Meta-open-sound asset
    ogg_path = os.path.join(HERE, "assets", "audio", "AMBHome_RoomTone_LOOP_01.ogg")
    if os.path.isfile(ogg_path):
        tmp_amb = out_wav + ".amb.wav"
        subprocess.run(
            ["ffmpeg", "-y", "-v", "error", "-i", ogg_path, "-t", str(DUR), "-ar", str(sr), "-ac", "1", tmp_amb],
            check=True,
        )
        with wave.open(tmp_amb, "rb") as w:
            raw = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float64) / 32768.0
        os.remove(tmp_amb)
        m = min(len(raw), n_samples)
        mix[:m] += raw[:m] * 0.45

    # 2. Gentle warm home chord pad (soft plucked warmth, zero harsh buzz)
    t_arr = np.arange(n_samples) / sr
    env_pad = np.minimum(1.0, t_arr / 0.6) * np.minimum(1.0, (DUR - t_arr) / 0.7)
    chord = (
        0.040 * np.sin(2 * math.pi * 220.0 * t_arr)
        + 0.028 * np.sin(2 * math.pi * 277.18 * t_arr)
        + 0.024 * np.sin(2 * math.pi * 329.63 * t_arr)
    ) * env_pad
    mix += chord

    # 3. Subtle steel spoon clinks against thali when scooping (0.42s) & resting (3.92s)
    def add_clink(t0, amp=0.14):
        idx = int(t0 * sr)
        dn = int(0.18 * sr)
        tt = np.arange(dn) / sr
        clink = (
            np.sin(2 * math.pi * 2450 * tt) * 0.55
            + np.sin(2 * math.pi * 4120 * tt) * 0.35
            + np.sin(2 * math.pi * 6180 * tt) * 0.15
        ) * np.minimum(1.0, tt / 0.002) * np.exp(-tt * 28.0) * amp
        end = min(n_samples, idx + dn)
        mix[idx:end] += clink[: end - idx]

    add_clink(0.42, 0.15)
    add_clink(3.92, 0.13)

    # 4. Very soft transition whoosh at 2.5s cut
    rng = np.random.default_rng(11)
    wn = int(0.28 * sr)
    tt_w = np.arange(wn) / sr
    whoosh = np.convolve(rng.standard_normal(wn), np.ones(45) / 45.0, "same")
    whoosh = (whoosh / (np.max(np.abs(whoosh)) + 1e-6)) * 0.045 * (np.sin(math.pi * tt_w / 0.28) ** 2)
    w_idx = int(2.38 * sr)
    mix[w_idx : w_idx + wn] += whoosh

    mix = np.clip(mix, -0.95, 0.95)
    with wave.open(out_wav, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes((mix * 32767.0).astype(np.int16).tobytes())


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "qc"
    if mode == "qc":
        out_dir = sys.argv[2] if len(sys.argv) > 2 else "."
        os.makedirs(out_dir, exist_ok=True)
        ts = [0.45, 1.75, 2.55, 4.20]
        sheet = Image.new("RGB", (W, H), (14, 14, 18))
        draw = ImageDraw.Draw(sheet)
        for i, t in enumerate(ts):
            surf = render_frame(t)
            tmp_png = os.path.join(out_dir, f"_qc_{i}.png")
            surf.write_to_png(tmp_png)
            im = Image.open(tmp_png).convert("RGB").resize((W // 2, H // 2), Image.LANCZOS)
            os.remove(tmp_png)
            x, y = (i % 2) * (W // 2), (i // 2) * (H // 2)
            sheet.paste(im, (x, y))
            draw.rectangle([x + 12, y + 12, x + 210, y + 48], fill=(0, 0, 0))
            draw.text((x + 22, y + 22), f"t = {t:.2f}s (f{int(t * FPS)})", fill=(255, 225, 90))
        out_path = os.path.join(out_dir, "qc_contact_sheet.jpg")
        sheet.save(out_path, quality=92)
        print("Saved QC sheet:", out_path)
    elif mode == "frames":
        s_fr = int(sys.argv[2])
        e_fr = int(sys.argv[3])
        out_dir = sys.argv[4]
        os.makedirs(out_dir, exist_ok=True)
        for fr in range(s_fr, e_fr + 1):
            t = fr / FPS
            surf = render_frame(t)
            out_png = os.path.join(out_dir, f"f_{fr:04d}.png")
            surf.write_to_png(out_png)
        print(f"Rendered frames {s_fr}..{e_fr} to {out_dir}")
    elif mode == "audio":
        out_wav = sys.argv[2]
        build_audio(out_wav)
        print("Built audio:", out_wav)
    else:
        raise SystemExit(f"Unknown mode: {mode}")


if __name__ == "__main__":
    main()
