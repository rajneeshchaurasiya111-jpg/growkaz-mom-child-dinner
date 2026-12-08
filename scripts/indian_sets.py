import math, cairo
from engine import (
    W, H, LINE, hexc, lerp, darker, rrect, poly, stroke, fs, shade,
    MOODS, sky, glow, sun, cloud, stars, god_rays, fog
)

def draw_arch(c, x, y, w, h, col, lw=3.2):
    """Cusped Mughal/Rajasthani archway cutout."""
    def path():
        c.move_to(x, y + h)
        c.line_to(x, y + h*0.42)
        c.curve_to(x, y + h*0.20, x + w*0.25, y + h*0.18, x + w*0.32, y + h*0.08)
        c.curve_to(x + w*0.42, y, x + w*0.58, y, x + w*0.68, y + h*0.08)
        c.curve_to(x + w*0.75, y + h*0.18, x + w, y + h*0.20, x + w, y + h*0.42)
        c.line_to(x + w, y + h)
        c.close_path()
    shade(c, path, lambda: c.rectangle(x + w*0.65, y, w*0.4, h), col, darker(col, 0.8), lw)

def draw_marigold_garland(c, x1, y1, x2, y2, sag=42, n=13):
    """Hanging marigold (genda phool) toran garland."""
    for i in range(n + 1):
        t = i / n
        px = lerp(x1, x2, t)
        py = lerp(y1, y2, t) + math.sin(t * math.pi) * sag
        if i % 2 == 0:
            c.save(); c.translate(px, py + 10); c.rotate(0.2 if i % 4 == 0 else -0.2)
            c.scale(0.45, 1.0); c.arc(0, 11, 14, 0, 6.3); c.restore()
            fs(c, hexc('4d7c3f'), 2.2)
    for i in range(n + 1):
        t = i / n
        px = lerp(x1, x2, t)
        py = lerp(y1, y2, t) + math.sin(t * math.pi) * sag
        col = hexc('f5821f') if i % 2 == 0 else hexc('f7b529')
        c.new_sub_path(); c.arc(px, py, 14.5, 0, 6.3); fs(c, col, 2.4)
        c.new_sub_path(); c.arc(px - 3, py - 3, 4.5, 0, 6.3); c.set_source_rgba(1, 0.92, 0.65, 0.65); c.fill()

def draw_diya(c, x, y, t, sc=1.0):
    """Lit earthen oil lamp with warm radial glow."""
    c.save(); c.translate(x, y); c.scale(sc, sc)
    fl = 0.88 + 0.12 * math.sin(t * 11 + x)
    glow(c, 0, -26, 36 * fl, (1.0, 0.72, 0.28), 0.55, 4.5)
    c.move_to(-10, -14); c.curve_to(-12, -32, -2, -48 * fl, 0, -54 * fl)
    c.curve_to(4, -46 * fl, 12, -32, 10, -14); c.close_path(); c.set_source_rgba(*hexc('ff9f24')); c.fill()
    c.move_to(-5, -14); c.curve_to(-6, -26, 0, -38 * fl, 0, -40 * fl)
    c.curve_to(2, -36 * fl, 6, -26, 5, -14); c.close_path(); c.set_source_rgba(*hexc('fff0a6')); c.fill()
    shade(
        c,
        lambda: (c.move_to(-28, -14), c.line_to(28, -14),
                 c.curve_to(24, 6, 12, 10, 0, 10),
                 c.curve_to(-12, 10, -24, 6, -28, -14), c.close_path()),
        lambda: c.rectangle(4, -20, 30, 36),
        hexc('b85c38'), hexc('8a3e22'), 2.6
    )
    c.restore()

def draw_rangoli(c, cx, cy):
    """Flat geometric rangoli floor motif."""
    c.save(); c.translate(cx, cy); c.scale(0.86, 0.28)
    for r, col in ((185, '8a2448'), (145, 'e86a24'), (104, 'f4b830'), (62, 'fff2d6'), (26, 'c83232')):
        c.new_sub_path(); c.arc(0, 0, r, 0, 6.3); fs(c, hexc(col), 2.5)
    for i in range(12):
        a = i * math.pi / 6; c.save(); c.rotate(a)
        poly(c, [(0, -150), (15, -108), (-15, -108)]); fs(c, hexc('ffd24c'), 2.2)
        c.restore()
    c.restore()

def set_haveli(c, t, mood='haveli_dusk', festive=True, diyas=True):
    """Indian haveli courtyard (supports warm dusk or dark horror night)."""
    m = MOODS[mood]; sky(c, m)
    is_dark = mood in ('horror', 'night', 'crimson', 'noir', 'mystic')
    if is_dark:
        stars(c, 0.65)
        sun(c, 960, 400, 90, m, moon=True)
    else:
        sun(c, 960, 455, 105, m)
    cloud(c, 580 + t*4, 240, 0.95, (*hexc(m['near'])[:3], 0.42))
    cloud(c, 1250 + t*3, 210, 1.05, (*hexc(m['near'])[:3], 0.36))

    sil = hexc(m['far'])
    c.rectangle(420, 690, 1080, 140); c.set_source_rgba(*sil); c.fill()
    for dx, r, h in ((560, 56, 78), (670, 38, 56), (1250, 40, 58), (1360, 60, 82)):
        c.rectangle(dx - r*0.8, 690 - h*0.5, r*1.6, h*0.6); c.set_source_rgba(*sil); c.fill()
        c.arc(dx, 690 - h*0.5, r*0.8, math.pi, 0); c.fill()
        poly(c, [(dx - 5, 690 - h*0.5 - r*0.8), (dx, 690 - h*0.5 - r*0.8 - 24), (dx + 5, 690 - h*0.5 - r*0.8)]); c.fill()

    wall_col = hexc('252436') if is_dark else hexc('c98c68')
    pillar_col = hexc('1d1c2b') if is_dark else hexc('b67452')
    win_col = hexc('343850') if is_dark else hexc('ffcf70')
    for wx, jx in ((0, 140), (1480, 1600)):
        shade(c, lambda: c.rectangle(wx, 100, 440, 740),
              lambda: c.rectangle(wx + 320, 100, 120, 740), wall_col, darker(wall_col, 0.78))
        rrect(c, jx - 14, 330, 188, 240, 10); fs(c, darker(wall_col, 0.7))
        draw_arch(c, jx, 344, 160, 208, win_col, 3.0)
        if not is_dark: glow(c, jx + 80, 448, 68, (1.0, 0.82, 0.45), 0.35, 3.0)
        for lx in (jx + 53, jx + 107):
            c.move_to(lx, 372); c.line_to(lx, 552); stroke(c, 2.4, darker(wall_col, 0.55))
        for ly in (430, 492):
            c.move_to(jx + 8, ly); c.line_to(jx + 152, ly); stroke(c, 2.4, darker(wall_col, 0.55))

    rrect(c, -20, 0, W + 40, 104, 0); fs(c, darker(wall_col, 0.82))
    rrect(c, -20, 92, W + 40, 22, 4); fs(c, darker(wall_col, 0.65))
    for px in (415, 1445):
        shade(c, lambda: rrect(c, px, 104, 62, 736, 4),
              lambda: c.rectangle(px + 38, 104, 28, 736), pillar_col, darker(pillar_col, 0.74))
        rrect(c, px - 14, 108, 90, 32, 6); fs(c, darker(pillar_col, 0.8))
        rrect(c, px - 14, 792, 90, 44, 6); fs(c, darker(pillar_col, 0.8))

    shade(c, lambda: rrect(c, 470, 730, 980, 106, 6),
          lambda: c.rectangle(470, 785, 980, 55), darker(wall_col, 0.94), darker(wall_col, 0.72))
    rrect(c, 455, 718, 1010, 22, 6); fs(c, darker(wall_col, 0.68))

    if diyas:
        for dx in (535, 635, 1285, 1385): draw_diya(c, dx, 710, t, 0.9)
    if festive and not is_dark:
        draw_marigold_garland(c, 465, 114, 960, 118, sag=46, n=14)
        draw_marigold_garland(c, 960, 118, 1455, 114, sag=46, n=14)

    fl1 = hexc('1a1926') if is_dark else hexc('b9704c')
    fl2 = hexc('0e0e16') if is_dark else hexc('7a3e28')
    g = cairo.LinearGradient(0, 825, 0, H); g.add_color_stop_rgba(0, *fl1); g.add_color_stop_rgba(1, *fl2)
    c.rectangle(-100, 825, W + 200, H - 825); c.set_source(g); c.fill()
    c.move_to(-100, 825); c.line_to(W + 100, 825); stroke(c, 3.2)
    for i in range(-2, 16):
        c.move_to(i * 150, 825); c.line_to(i * 150 + (i * 150 - W/2) * 0.45, H); stroke(c, 2.2, (*fl2[:3], 0.5))
    if festive and not is_dark:
        draw_rangoli(c, 960, 1005)
    if diyas:
        draw_diya(c, 300, 1018, t + 0.5, 1.32); draw_diya(c, 1620, 1018, t + 1.2, 1.32)

def set_dark_corridor(c, t, mood='horror'):
    """Moody haunted haveli/hospital corridor with moonlit window & diagonal god rays."""
    m = MOODS[mood]
    # Dark interior wall gradient
    g = cairo.LinearGradient(0, 0, 0, 810)
    g.add_color_stop_rgba(0, *hexc('0a0c16')); g.add_color_stop_rgba(1, *hexc('1d2033'))
    c.rectangle(-100, 0, W + 200, 810); c.set_source(g); c.fill()
    # Wainscoting & eerie perspective corridor walls
    poly(c, [(0, 0), (480, 210), (480, 740), (0, 840)]); fs(c, hexc('131624'), 2.8)
    poly(c, [(W, 0), (W - 480, 210), (W - 480, 740), (W, 840)]); fs(c, hexc('131624'), 2.8)
    # Moonlit cusped window or door at corridor end
    draw_arch(c, 840, 220, 240, 480, hexc('253454'), 3.2)
    glow(c, 960, 390, 140, m['light'], 0.35, 3.8)
    # Closed wooden door frame / bars
    for lx in (910, 1010):
        c.move_to(lx, 260); c.line_to(lx, 700); stroke(c, 4.0, hexc('0b0d14'))
    # Floor
    gf = cairo.LinearGradient(0, 740, 0, H)
    gf.add_color_stop_rgba(0, *hexc('181924')); gf.add_color_stop_rgba(1, *hexc('090a10'))
    c.rectangle(-100, 740, W + 200, H - 740); c.set_source(gf); c.fill()
    c.move_to(480, 740); c.line_to(W - 480, 740); stroke(c, 3.0, hexc('07080d'))
    god_rays(c, 960, 190, 0.42, m['light'], a=0.14, n=3)
    fog(c, t, 870, m['dust'], a=0.18)

def set_village_night(c, t, mood='mystic'):
    """Eerie Indian village night with banyan/peepal silhouette, lantern & mist."""
    m = MOODS[mood]; sky(c, m); stars(c, 0.75); sun(c, 1480, 210, 62, m, moon=True)
    # Distant huts & banyan tree silhouette
    c.rectangle(-100, 740, W + 200, H - 740); c.set_source_rgba(*hexc('10181b')); c.fill()
    # Peepal / Banyan silhouette on left
    c.set_source_rgba(*hexc('0a1014'))
    c.rectangle(160, 290, 74, 470); c.fill()
    for cx, cy, r in ((180, 270, 150), (310, 310, 120), (80, 320, 115), (240, 200, 130)):
        c.new_sub_path(); c.arc(cx, cy, r, 0, 6.3); c.fill()
    # Mud hut on right
    poly(c, [(1340, 750), (1340, 560), (1760, 560), (1760, 750)]); fs(c, hexc('182328'))
    poly(c, [(1290, 565), (1550, 445), (1810, 565)]); fs(c, hexc('10171b'))
    rrect(c, 1490, 620, 70, 130, 6); fs(c, hexc('0c1014'))
    # Hanging lantern
    glow(c, 1340, 610, 55, (1.0, 0.72, 0.30), 0.55, 4.5)
    rrect(c, 1326, 590, 28, 38, 6); fs(c, hexc('ffb84d'), 2.4)
    fog(c, t, 790, m['dust'], a=0.22)
