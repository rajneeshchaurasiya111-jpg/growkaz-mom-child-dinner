import cairo, math, random
from PIL import Image, ImageFilter, ImageDraw, ImageFont

W, H, FPS = 1920, 1080, 30
LINE = (0.17, 0.11, 0.09)
FONT = "Poppins"
DEVA_FONT = "/system/fonts/NotoSansDevanagari-VF.ttf"
DEVA_SERIF = "/system/fonts/NotoSerifDevanagari-VF.ttf"
LATIN_FONT = "/system/fonts/Roboto-Regular.ttf"

def hexc(h, a=1):
    h = h.lstrip('#'); return (int(h[0:2],16)/255, int(h[2:4],16)/255, int(h[4:6],16)/255, a)
def clamp(x, a=0, b=1): return max(a, min(b, x))
def ease(t): t = clamp(t); return t*t*(3-2*t)
def ease_out(t): t = clamp(t); return 1 - (1 - t)**3
def back_out(t):
    t = clamp(t); c = 2.2; return 1 + (c+1)*(t-1)**3 + c*(t-1)**2
def lerp(a, b, t): return a + (b-a)*t
def S(s): return max(s, 0.001)

def rrect(c, x, y, w, h, r):
    r = min(r, w/2, h/2); c.new_sub_path()
    c.arc(x+w-r, y+r, r, -math.pi/2, 0); c.arc(x+w-r, y+h-r, r, 0, math.pi/2)
    c.arc(x+r, y+h-r, r, math.pi/2, math.pi); c.arc(x+r, y+r, r, math.pi, 3*math.pi/2); c.close_path()
def poly(c, pts):
    c.move_to(*pts[0]); [c.line_to(*p) for p in pts[1:]]; c.close_path()
def stroke(c, w=3.2, col=LINE):
    c.set_source_rgba(*(col if len(col) == 4 else (*col, 1)))
    c.set_line_width(w); c.set_line_join(1); c.set_line_cap(1); c.stroke()
def fs(c, col, lw=3.2):
    c.set_source_rgba(*(col if len(col) == 4 else (*col, 1))); c.fill_preserve(); stroke(c, lw)
def shade(c, path_fn, shadow_fn, base, dark, lw=3.2):
    path_fn(); c.set_source_rgba(*(base if len(base) == 4 else (*base, 1))); c.fill_preserve()
    c.save(); c.clip(); shadow_fn(); c.set_source_rgba(*(dark if len(dark) == 4 else (*dark, 1))); c.fill(); c.restore()
    path_fn(); stroke(c, lw)
def darker(col, k=0.78): return (col[0]*k, col[1]*k, col[2]*k, col[3] if len(col) > 3 else 1)

def font(c, size, bold=True):
    c.select_font_face(FONT, 0, 1 if bold else 0); c.set_font_size(size)
def text_c(c, txt, x, y, size, col=LINE, bold=True):
    font(c, size, bold); e = c.text_extents(txt)
    c.move_to(x - e.width/2 - e.x_bearing, y); c.set_source_rgba(*(col if len(col) == 4 else (*col, 1))); c.show_text(txt)
def wrap(c, txt, size, maxw, bold=True):
    font(c, size, bold); words = txt.split(); lines = []; cur = ""
    for w_ in words:
        t = (cur + " " + w_).strip()
        if c.text_extents(t).x_advance > maxw and cur: lines.append(cur); cur = w_
        else: cur = t
    if cur: lines.append(cur)
    return lines

def _has_devanagari(txt):
    return any('\u0900' <= ch <= '\u097f' for ch in txt)

_FONT_CACHE = {}
_HINDI_CACHE = {}

def _pil_font(size, bold=True, devanagari=False, serif=False):
    path = (DEVA_SERIF if serif else DEVA_FONT) if devanagari else LATIN_FONT
    key = (path, int(size), bool(bold), bool(devanagari))
    if key in _FONT_CACHE:
        return _FONT_CACHE[key]
    try:
        f = ImageFont.truetype(path, int(size))
        if bold and devanagari:
            try: f.set_variation_by_axes([700, 100])
            except Exception: pass
    except Exception:
        f = ImageFont.load_default()
    _FONT_CACHE[key] = f
    return f

def hindi_text(c, txt, x, y, size=40, col=(1, 1, 1, 1), bold=True, align='center', maxw=None, serif=False, shadow=True):
    """Render properly shaped Devanagari/Hindi or mixed Unicode text via Pillow+raqm onto Cairo (cached)."""
    rgba = tuple(int(clamp(v)*255) for v in (col if len(col) == 4 else (*col, 1)))
    key = (txt, int(size), rgba, bool(bold), align, maxw, bool(serif), bool(shadow))
    if key in _HINDI_CACHE:
        surf, tw, th = _HINDI_CACHE[key]
    else:
        f = _pil_font(size, bold=bold, devanagari=_has_devanagari(txt), serif=serif)
        dummy = Image.new("RGBA", (8, 8))
        d0 = ImageDraw.Draw(dummy)
        lines = []
        if maxw:
            cur = ""
            for w_ in txt.split():
                cand = (cur + " " + w_).strip()
                bb = d0.textbbox((0, 0), cand, font=f)
                if (bb[2] - bb[0]) > maxw and cur:
                    lines.append(cur); cur = w_
                else:
                    cur = cand
            if cur: lines.append(cur)
        else:
            lines = txt.split("\n")

        line_h = int(size * 1.32)
        widths = [max(4, d0.textbbox((0, 0), l, font=f)[2] - d0.textbbox((0, 0), l, font=f)[0]) for l in lines]
        tw = max(widths) + 24
        th = max(int(size * 1.6), len(lines) * line_h + 18)
        img = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)
        for i, l in enumerate(lines):
            w_l = widths[i]
            lx = 12 if align == 'left' else (tw - 12 - w_l if align == 'right' else (tw - w_l) // 2)
            ly = 6 + i * line_h
            if shadow:
                draw.text((lx + 3, ly + 4), l, font=f, fill=(10, 6, 12, int(rgba[3]*0.65)))
            draw.text((lx, ly), l, font=f, fill=rgba)

        bgra = img.tobytes("raw", "BGRA")
        surf = cairo.ImageSurface.create_for_data(bytearray(bgra), cairo.FORMAT_ARGB32, tw, th)
        if len(_HINDI_CACHE) > 256:
            _HINDI_CACHE.clear()
        _HINDI_CACHE[key] = (surf, tw, th)
    ox = x - (12 if align == 'left' else (tw - 12 if align == 'right' else tw / 2))
    oy = y - size * 0.95
    c.save(); c.set_source_surface(surf, ox, oy); c.paint(); c.restore()
    return tw, th

# ======================= DEPTH OF FIELD & CAMERA =======================
def blur_layer(c, draw_fn, radius=4.0, scale_down=2):
    """Render draw_fn(offscreen_ctx) and composite with real Gaussian blur (DoF)."""
    sw, sh = max(1, W // scale_down), max(1, H // scale_down)
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, sw, sh)
    ctx = cairo.Context(surf)
    ctx.scale(1 / scale_down, 1 / scale_down)
    draw_fn(ctx)
    surf.flush()
    im = Image.frombuffer("RGBA", (sw, sh), bytes(surf.get_data()), "raw", "BGRA", 0, 1)
    if radius > 0:
        im = im.filter(ImageFilter.GaussianBlur(radius / scale_down))
    if scale_down != 1:
        im = im.resize((W, H), Image.BILINEAR)
    out_surf = cairo.ImageSurface.create_for_data(bytearray(im.tobytes("raw", "BGRA")), cairo.FORMAT_ARGB32, W, H)
    c.save(); c.set_source_surface(out_surf, 0, 0); c.paint(); c.restore()

def shake_offset(t, amp=12.0, freq=28.0, decay=0.0, t0=0.0):
    """Deterministic handheld micro-shake (dx, dy, drot) for fear/impact beats."""
    dt = max(0.0, t - t0)
    k = math.exp(-decay * dt) if decay > 0 else 1.0
    dx = amp * k * (0.6*math.sin(t*freq) + 0.4*math.cos(t*freq*1.73 + 1.1))
    dy = amp * k * (0.6*math.cos(t*freq*1.31 + 0.7) + 0.4*math.sin(t*freq*2.11))
    drot = (amp / 1400.0) * k * math.sin(t*freq*0.9 + 0.4)
    return dx, dy, drot

SHOT_PRESETS = {
    'wide':         dict(z0=1.12, z1=1.22, fy=0.52),
    'medium':       dict(z0=1.45, z1=1.58, fy=0.44),
    'medium_close': dict(z0=1.75, z1=1.90, fy=0.38),
    'closeup':      dict(z0=2.15, z1=2.35, fy=0.33),
    'ecu':          dict(z0=3.05, z1=3.35, fy=0.29),
    'reveal':       dict(z0=1.75, z1=1.18, fy=0.45),  # quick zoom-out reveal
}

def cam_transform(c, lt, dur, depth=1.0, zoom=(1.0, 1.12), focus=(W/2, H*0.55),
                  drift=6.0, shake=(0.0, 0.0, 0.0), zoom_ease=ease):
    """Apply parallax zoom + drift + optional handheld shake to context c."""
    u = clamp(lt / max(0.001, dur))
    z = lerp(zoom[0], zoom[1], zoom_ease(u))
    zz = 1 + (z - 1) * depth
    fx, fy = focus
    sx, sy, srot = shake
    c.translate(fx + sx * depth, fy + sy * depth)
    c.rotate(srot * depth)
    c.scale(zz, zz)
    c.translate(-fx - lt * drift * depth, -fy)

def flash(c, t, t0, dur=0.28, col=(0.85, 0.92, 1.0)):
    """Lightning / shock flash overlay."""
    if t < t0 or t > t0 + dur: return
    u = (t - t0) / dur
    a = (1 - ease(u)) * 0.78
    c.set_source_rgba(col[0], col[1], col[2], a); c.paint()

def fg_silhouette(c, kind='doorframe', blur_r=8.0, col=None):
    """Blurred foreground framing element for cinematic depth."""
    scol = col or hexc('07060b', 0.92)
    def draw_fg(ctx):
        ctx.set_source_rgba(*scol)
        if kind == 'doorframe':
            ctx.rectangle(-40, -40, 165, H + 80); ctx.fill()
            ctx.rectangle(W - 125, -40, 165, H + 80); ctx.fill()
            ctx.rectangle(-40, -40, W + 80, 90); ctx.fill()
        elif kind == 'pillar':
            ctx.rectangle(-30, -40, 190, H + 80); ctx.fill()
        elif kind == 'branch':
            ctx.move_to(-40, 0); ctx.curve_to(180, 80, 320, 190, 440, 260)
            ctx.line_to(380, 290); ctx.curve_to(250, 220, 120, 140, -40, 90); ctx.close_path(); ctx.fill()
            for bx, by, r in ((160, 120, 90), (290, 200, 110), (410, 250, 80)):
                ctx.new_sub_path(); ctx.arc(bx, by, r, 0, 6.3); ctx.fill()
        elif kind == 'bars':
            for bx in (70, 210, W - 210, W - 70):
                ctx.rectangle(bx - 16, -40, 32, H + 80); ctx.fill()
        elif kind == 'table':
            ctx.rectangle(-40, H - 150, W + 80, 200); ctx.fill()
    blur_layer(c, draw_fg, radius=blur_r, scale_down=2)

# ======================= CHARACTERS =======================
SKINS = dict(a=hexc('e8b894'), b=hexc('c98d68'), c=hexc('8d5a3b'), d=hexc('f1cdb0'), e=hexc('6b4430'))
CAST = {
    'you':   dict(skin='b', hair='short', hair_col=hexc('2b1f1a'), shirt=hexc('e9e2d2'), jacket=hexc('3f6f8f'), pants=hexc('3a3f4c'), shoes=hexc('2d2a2a'), stubble=True),
    'mom':   dict(skin='b', hair='bun', hair_col=hexc('3a2a22'), shirt=hexc('b65a4a'), dress=True, pants=hexc('6a3a34'), shoes=hexc('3b2a26'), female=True),
    'dad':   dict(skin='b', hair='short', hair_col=hexc('4a4a4a'), shirt=hexc('7a8f6a'), pants=hexc('4a4038'), shoes=hexc('3b2a26'), mustache=True, stubble=True),
    'boss':  dict(skin='d', hair='slick', hair_col=hexc('1e1a1a'), shirt=hexc('f2efe8'), jacket=hexc('2a2a36'), tie=hexc('a8322c'), pants=hexc('2a2a36'), shoes=hexc('1a1616'), mustache=True),
    'rich':  dict(skin='d', hair='bald', hair_col=hexc('9a9a9a'), shirt=hexc('f2efe8'), jacket=hexc('3a2050'), tie=hexc('d8b45a'), pants=hexc('3a2050'), shoes=hexc('1a1616'), mustache=True, tophat=True, chubby=True),
    'hero':  dict(skin='c', hair='short', hair_col=hexc('1e1715'), shirt=hexc('c9a46a'), pants=hexc('5a4a3a'), shoes=hexc('4a3426'), patched=True),
    'friend1': dict(skin='a', hair='curly', hair_col=hexc('7a3e22'), shirt=hexc('d9a23e'), pants=hexc('3a4a5c'), shoes=hexc('f0f0f0')),
    'friend2': dict(skin='c', hair='long', hair_col=hexc('1e1715'), shirt=hexc('6a8fb8'), dress=False, pants=hexc('2e2e3a'), shoes=hexc('2d2a2a'), female=True),
    'boone': dict(skin='b', hair='short', hair_col=hexc('2b1f1a'), shirt=hexc('8f6a4a'), jacket=hexc('3a2a2a'), pants=hexc('4a3a30'), shoes=hexc('3b2a1e'), mustache=True, stubble=True, stetson=hexc('2a1f1b'), bandana=hexc('a8322c'), holster=True),
    'ruth':  dict(skin='a', hair='long', hair_col=hexc('8a3a22'), shirt=hexc('e2d6bc'), jacket=hexc('6a4a2c'), pants=hexc('5a4a3a'), shoes=hexc('3b2a1e'), female=True, stetson=hexc('8a6a4a'), band=hexc('3a2a22'), holster=True),
    'pip':   dict(skin='d', hair='curly', hair_col=hexc('c89a4a'), shirt=hexc('6a8fb8'), pants=hexc('8a7a5a'), shoes=hexc('6a4a2a'), bandana=hexc('d8b45a')),
    'sheriff': dict(skin='c', hair='short', hair_col=hexc('d0d0d0'), shirt=hexc('e8e0cc'), jacket=hexc('5a5a3a'), pants=hexc('3a3a40'), shoes=hexc('2a2220'), mustache=True, stetson=hexc('d8c8a0'), band=hexc('6a4a2a'), holster=True, star=True),
    'kid':   dict(skin='b', hair='short', hair_col=hexc('2b1f1a'), shirt=hexc('e8c34a'), pants=hexc('3a5a8a'), shoes=hexc('d84a3a'), chibi=True),
    'worker': dict(skin='b', hair='short', hair_col=hexc('3a2a22'), shirt=hexc('4a6a9a'), pants=hexc('3a3a44'), shoes=hexc('2d2a2a'), mustache=True, stubble=True, cap=hexc('c9a23a')),
    # ---- Upgraded Indian & Mystery/Horror Archetypes (Illustrated Comic-Horror Style) ----
    'vikram': dict(skin='b', hair='layered', face_style='illustrated', hair_col=hexc('1c1513'), shirt=hexc('efe5d1'), nehru=hexc('1c545b'), pants=hexc('e2d5bc'), shoes=hexc('66341e'), mojari=True, mustache=True, stubble=True),
    'meera':  dict(skin='a', hair='bun_gajra', face_style='illustrated', hair_col=hexc('1a1311'), shirt=hexc('cf8826'), saree=hexc('ad2132'), gold=hexc('eab93d'), pants=hexc('ad2132'), shoes=hexc('eab93d'), female=True, bindi=True, sindoor=True, tikka=True, jhumka=True, necklace=True, bangles=True, mole=True),
    'girl':   dict(skin='a', hair='bun_gajra', face_style='illustrated', hair_col=hexc('1a1311'), shirt=hexc('c94b4b'), saree=hexc('2d4a5c'), gold=hexc('eab93d'), pants=hexc('2d4a5c'), shoes=hexc('eab93d'), female=True, bindi=True, jhumka=True, necklace=True, bangles=True, mole=True),
    'boy':    dict(skin='b', hair='layered', face_style='illustrated', hair_col=hexc('1b1514'), shirt=hexc('dcd4c2'), jacket=hexc('2b3648'), pants=hexc('262a34'), shoes=hexc('1e1a1a'), stubble=False),
    'investigator': dict(skin='b', hair='layered', face_style='illustrated', hair_col=hexc('1b1615'), shirt=hexc('dcd4c6'), jacket=hexc('272b36'), tie=hexc('782024'), pants=hexc('21242d'), shoes=hexc('181515'), stubble=True, laal_diary=True),
    'pandit': dict(skin='b', hair='bald', face_style='illustrated', elder=True, hair_col=hexc('c4c0b8'), shirt=hexc('e89c3c'), shawl=hexc('9c2b23'), pants=hexc('efe6d4'), shoes=hexc('5e3a24'), tilak=True, mustache=True, glasses=True),
    'tantrik': dict(skin='c', hair='long', face_style='illustrated', hair_col=hexc('1c1818'), shirt=hexc('241820'), shawl=hexc('6a181e'), pants=hexc('1d151b'), shoes=hexc('161214'), tilak=hexc('d62828'), mustache=True, stubble=True),
    'dadi':   dict(skin='b', hair='bun', face_style='illustrated', elder=True, hair_col=hexc('c8c4bc'), shirt=hexc('dcd4c2'), saree=hexc('6c5068'), shawl=hexc('4f3848'), gold=hexc('c8a448'), pants=hexc('6c5068'), shoes=hexc('4a3228'), female=True, bindi=True, glasses=True),
}

POSES = {
    'idle':    dict(ba1=0.12, ba2=-0.12, fa1=-0.12, fa2=0.12),
    'hips':    dict(ba1=0.38, ba2=-1.25, fa1=-0.38, fa2=1.25),
    'cross':   dict(ba1=-0.25, ba2=-1.75, fa1=0.25, fa2=1.75, both_front=True),
    'point':   dict(ba1=0.12, ba2=-0.12, fa1=-1.75, fa2=0.15),
    'shrug':   dict(ba1=0.9, ba2=-1.7, fa1=-0.9, fa2=1.7),
    'think':   dict(ba1=-0.25, ba2=-1.75, fa1=-0.35, fa2=2.75, both_front=True),
    'wave':    dict(ba1=0.12, ba2=-0.12, fa1=-2.6, fa2=0.35),
    'up':      dict(ba1=2.6, ba2=-0.35, fa1=-2.6, fa2=0.35),
    'sad':     dict(ba1=0.05, ba2=-0.05, fa1=-0.05, fa2=0.05),
    'hold':    dict(ba1=0.12, ba2=-0.12, fa1=-0.55, fa2=1.6),
    'present': dict(ba1=0.12, ba2=-0.12, fa1=-1.2, fa2=-0.3),
    'namaste': dict(ba1=-0.38, ba2=-2.15, fa1=0.38, fa2=2.15, both_front=True),
    'guard':   dict(ba1=0.22, ba2=-1.95, fa1=-0.22, fa2=1.95, both_front=True),
}
EXPR = {
    'neutral':   dict(brow=0, smile=0, look=0, lid=0.15),
    'happy':     dict(brow=-3, smile=6, look=0, lid=0.05),
    'worried':   dict(brow=-6, smile=-4, look=0, tilt=1, lid=0.05, tension=True),
    'angry':     dict(brow=6, smile=-3, look=0, lid=0.45, dark_eyes=True, clench=True),
    'sly':       dict(brow=4, brow_asym=-3, smile=5, look=2, lid=0.35, crooked=True),
    'think':     dict(brow=-4, brow_asym=3, smile=-1, look=3, lid=0.32),
    'sad':       dict(brow=-7, smile=-6, look=-1, lid=0.40, dark_eyes=True),
    'shock':     dict(brow=-9, smile=0, look=0, lid=-0.25, pupil_s=0.65, tension=True, mouth_o=True),
    'fear':      dict(brow=-9, smile=-5, look=0, lid=-0.28, pupil_s=0.58, tension=True, dark_eyes=True, mouth_o=True),
    'suspicion': dict(brow=4, brow_asym=-8, smile=1, look=2.6, lid=0.52, crooked=True),
    'intense':   dict(brow=7, smile=-2, look=0, lid=0.42, dark_eyes=True, tension=True, clench=True),
    'dread':     dict(brow=-6, smile=-6, look=-1, lid=-0.12, pupil_s=0.68, dark_eyes=True, tension=True),
    'smirk':     dict(brow=3, brow_asym=-4, smile=5, look=1.5, lid=0.35, crooked=True),
}

def arm(c, sx, sy, a1, a2, col, dcol, skin, ua=88, fa=80, w=26, rim=None, rim_side=1):
    c.save(); c.translate(sx, sy); c.rotate(a1)
    shade(c, lambda: rrect(c, -w/2, -6, w, ua+8, w/2), lambda: c.rectangle(w*0.15, -10, w, ua+30), col, dcol)
    if rim:
        c.move_to(rim_side * (w/2 - 2), 0); c.line_to(rim_side * (w/2 - 2), ua - 4); stroke(c, 3.0, rim)
    c.translate(0, ua-4); c.rotate(a2)
    shade(c, lambda: rrect(c, -w/2+1, -6, w-2, fa, w/2-1), lambda: c.rectangle(w*0.12, -10, w, fa+20), col, dcol)
    if rim:
        c.move_to(rim_side * (w/2 - 3), 0); c.line_to(rim_side * (w/2 - 3), fa - 6); stroke(c, 2.8, rim)
    c.arc(0, fa+4, 13.5, 0, 6.3); fs(c, skin)
    c.restore()

def _saree_arm(c, sx, sy, a1, a2, blouse, skin, gold, saree, rim=None, rim_side=1):
    c.save(); c.translate(sx, sy); c.rotate(a1)
    shade(c, lambda: rrect(c, -11, -6, 22, 52, 11), lambda: c.rectangle(3, -10, 20, 60), blouse, darker(blouse, 0.8))
    shade(c, lambda: rrect(c, -10, 40, 20, 46, 10), lambda: c.rectangle(3, 38, 20, 54), skin, darker(skin, 0.84))
    if rim:
        c.move_to(rim_side * 9, 0); c.line_to(rim_side * 9, 80); stroke(c, 2.6, rim)
    c.translate(0, 80); c.rotate(a2)
    shade(c, lambda: rrect(c, -9.5, -6, 19, 76, 9), lambda: c.rectangle(2, -10, 20, 84), skin, darker(skin, 0.84))
    for by in (55, 60, 65):
        rrect(c, -11, by, 22, 4, 2); fs(c, gold if by != 60 else saree, 1.4)
    c.new_sub_path(); c.arc(0, 78, 12.5, 0, 6.3); fs(c, skin)
    c.restore()

def hatch_clip(c, clip_fn, region_fn, tint, line_col=LINE, step=3.8, angle=-0.22):
    """Fill a clipped shadow region + draw parallel comic-ink hatch lines."""
    c.save()
    clip_fn(); c.clip()
    region_fn(); c.set_source_rgba(*tint); c.fill_preserve()
    c.clip()
    c.rotate(angle)
    for y in range(-120, 120, int(max(2, step))):
        c.move_to(-120, y); c.line_to(120, y)
    c.set_source_rgba(line_col[0], line_col[1], line_col[2], 0.42)
    c.set_line_width(1.1); c.stroke()
    c.restore()

def _head_illustrated(c, d, t, ex, blink, rim=None, rim_side=1):
    """Tapered oval/chiseled illustrated head with hatched shadows, detailed iris, sculpted brows & lips."""
    skin = SKINS[d['skin']]
    sd = darker(skin, 0.80)
    hc = d['hair_col']
    fem = bool(d.get('female'))
    elder = bool(d.get('elder'))
    hs = d['hair']

    # Back hair / high bun + gajra
    if hs == 'long':
        rrect(c, -48, -48, 96, 124, 38); fs(c, hc, 2.8)
    elif hs in ('bun', 'bun_gajra'):
        by_bun = -58 if elder else -66
        c.new_sub_path(); c.arc(0, by_bun, 21 if elder else 23, 0, 6.3); fs(c, hc, 2.8)
        if hs == 'bun_gajra':
            for gx in (-20, -12, -4, 4, 12, 20):
                c.new_sub_path(); c.arc(gx, by_bun - 9 + abs(gx)*0.08, 4.8, 0, 6.3); fs(c, hexc('ebe8df'), 1.6)

    # Ears + jhumka / bell earrings
    ear_x = (44 if not elder else 37) if fem else 38
    for s in (-1, 1):
        c.save(); c.translate(s * ear_x, 3); c.scale(0.50, 0.95); c.arc(0, 0, 13, 0, 6.3); c.restore()
        fs(c, darker(skin, 0.92), 2.5)
        c.move_to(s*(ear_x - 2), -3); c.curve_to(s*(ear_x + 3), 2, s*(ear_x + 1), 8, s*(ear_x - 2), 9)
        stroke(c, 1.5, darker(skin, 0.65))
        if d.get('jhumka'):
            ex_j = s * (ear_x + 2); gold = d.get('gold', hexc('e2b846'))
            c.new_sub_path(); c.arc(ex_j, 17, 4.8, 0, 6.3); fs(c, gold, 1.8)
            poly(c, [(ex_j - 4, 22), (ex_j + 4, 22), (ex_j + 7.5, 34), (ex_j - 7.5, 34)])
            fs(c, gold, 1.8)
            c.new_sub_path(); c.arc(ex_j, 29, 2.4, 0, 6.3); c.set_source_rgba(*hexc('b82424')); c.fill()

    # Tapered oval-heart (women: fuller cheekbones + softer chin) vs elder vs chiseled male
    if fem and not elder:
        face = lambda: (
            c.move_to(-44, -22),
            c.curve_to(-46, 4, -39, 25, -24, 40),
            c.curve_to(-12, 49, -5, 51, 0, 51),
            c.curve_to(5, 51, 12, 49, 24, 40),
            c.curve_to(39, 25, 46, 4, 44, -22),
            c.curve_to(39, -54, -39, -54, -44, -22),
            c.close_path()
        )
    elif fem:
        face = lambda: (
            c.move_to(-35, -24),
            c.curve_to(-37, 2, -33, 22, -21, 39),
            c.curve_to(-12, 51, -5, 55, 0, 56),
            c.curve_to(5, 55, 12, 51, 21, 39),
            c.curve_to(33, 22, 37, 2, 35, -24),
            c.curve_to(32, -56, -32, -56, -35, -24),
            c.close_path()
        )
    else:
        face = lambda: (
            c.move_to(-37, -26),
            c.curve_to(-39, 0, -36, 20, -24, 39),
            c.line_to(-11, 55),
            c.curve_to(-4, 58, 4, 58, 11, 55),
            c.line_to(24, 39),
            c.curve_to(36, 20, 39, 0, 37, -26),
            c.curve_to(33, -58, -33, -58, -37, -26),
            c.close_path()
        )

    face(); c.set_source_rgba(*skin); c.fill()

    # Hatched comic-ink shadow hugging left jaw/temple (keeps left eye clear) + forehead hairline
    hx_bound = -32 if (fem and not elder) else -24
    hx_cheek = -37 if (fem and not elder) else -32
    hatch_clip(
        c, face,
        lambda: (c.move_to(-54, -62), c.line_to(hx_bound, -62),
                 c.curve_to(hx_cheek, -18, hx_cheek, 12, -26, 34),
                 c.line_to(-4, 62), c.line_to(-54, 62), c.close_path()),
        tint=(0.18, 0.09, 0.06, 0.16), step=3.1, angle=-0.18
    )
    hatch_clip(
        c, face,
        lambda: c.rectangle(-54, -64, 108, 22 if not (fem and not elder) else 25),
        tint=(0.18, 0.09, 0.06, 0.14), step=3.0, angle=0.0
    )

    # Soft cheekbone warmth (for young girl / wife)
    if fem and not elder:
        for s in (-1, 1):
            g = cairo.RadialGradient(s * 26, 12, 2, s * 26, 12, 18)
            g.add_color_stop_rgba(0, 0.86, 0.42, 0.30, 0.30)
            g.add_color_stop_rgba(1, 0.86, 0.42, 0.30, 0)
            c.set_source(g); c.arc(s * 26, 12, 18, 0, 6.3); c.fill()

    if rim:
        c.save(); face(); c.clip()
        rx = 43 if (fem and not elder) else 34
        c.move_to(rim_side * rx, -36); c.curve_to(rim_side * (rx + 3), 8, rim_side * (rx - 10), 34, rim_side * 8, 54)
        stroke(c, 5.0, rim)
        c.restore()

    face(); stroke(c, 2.8, LINE)

    # Stubble & mustache (male)
    if d.get('stubble') and not fem:
        c.save(); face(); c.clip()
        c.move_to(-38, 12); c.curve_to(-26, 28, -16, 36, 0, 38); c.curve_to(16, 36, 26, 28, 38, 12)
        c.line_to(38, 65); c.line_to(-38, 65); c.close_path()
        c.set_source_rgba(0.16, 0.11, 0.09, 0.26); c.fill(); c.restore()
    if d.get('mustache') and not fem:
        mcol = hexc('a8a49c') if elder else hc
        poly(c, [(-18, 25), (-7, 19), (0, 21), (7, 19), (18, 25), (10, 27), (0, 24), (-10, 27)])
        fs(c, mcol, 1.8)

    # Sculpted nose bridge + subtle shadow + tip/nostril curves
    poly(c, [(-1.5, -9), (-5.5, 11), (-1.5, 13)]); c.set_source_rgba(*darker(skin, 0.84)); c.fill()
    c.move_to(-1.5, -9); c.line_to(-3.5, 11); c.curve_to(-4, 15, 4, 15, 4, 12)
    stroke(c, 1.8, darker(skin, 0.56))
    for s in (-1, 1):
        c.move_to(s * 5.2, 11.5); c.curve_to(s * 7.2, 13.5, s * 5.5, 15.5, s * 3.0, 14.5)
        stroke(c, 1.6, LINE)

    # Detailed almond eyes (wider-set & larger for young female reference look)
    lid = ex.get('lid', 0.12)
    pupil_s = ex.get('pupil_s', 1.0)
    wide_fem = (fem and not elder)
    for s in (-1, 1):
        ex_ = s * (20.5 if wide_fem else 16.5)
        ey_ = -6.5 if wide_fem else -7.0
        ew = 12.8 if wide_fem else 11.2
        eh = 8.4 if wide_fem else 7.5
        if blink:
            c.move_to(ex_ - ew*0.9, ey_); c.curve_to(ex_, ey_ + 3.2, ex_ + 4, ey_ + 3.2, ex_ + ew*0.9, ey_)
            stroke(c, 2.8, LINE)
        else:
            if ex.get('dark_eyes') or elder:
                c.move_to(ex_ - 9, ey_ + 7); c.curve_to(ex_, ey_ + 10.5, ex_ + 4, ey_ + 10.5, ex_ + 9, ey_ + 7)
                stroke(c, 1.8, (0.20, 0.11, 0.11, 0.42))
            def eye_path():
                c.move_to(ex_ - ew*s, ey_ + 1.0)
                c.curve_to(ex_ - 4*s, ey_ - eh, ex_ + 5*s, ey_ - eh, ex_ + ew*s, ey_ - 1.2)
                c.curve_to(ex_ + 5*s, ey_ + eh*0.8, ex_ - 4*s, ey_ + eh*0.8, ex_ - ew*s, ey_ + 1.0)
                c.close_path()
            eye_path(); c.set_source_rgb(0.97, 0.94, 0.90); c.fill()
            c.save(); eye_path(); c.clip()
            px = ex_ + ex.get('look', 0) * 1.1
            py = ey_ - 0.5
            ir = 5.9 if wide_fem else 5.2
            c.arc(px, py, ir, 0, 6.3); c.set_source_rgba(*hexc('4f291c')); c.fill()
            for k in range(10):
                ang = k * math.pi / 5
                c.move_to(px + 2.1*math.cos(ang), py + 2.1*math.sin(ang))
                c.line_to(px + (ir - 0.3)*math.cos(ang), py + (ir - 0.3)*math.sin(ang))
                stroke(c, 0.8, hexc('8c563a', 0.8))
            c.arc(px, py, (2.9 if wide_fem else 2.6) * pupil_s, 0, 6.3); c.set_source_rgb(0.06, 0.04, 0.04); c.fill()
            c.arc(px - 1.8, py - 1.9, 1.55 if wide_fem else 1.45, 0, 6.3); c.set_source_rgba(1, 1, 1, 0.95); c.fill()
            eff_lid = lid + (0.14 if elder and lid >= 0 else 0.0)
            if eff_lid > 0.05:
                ly = ey_ - eh + eff_lid * 11.5
                c.rectangle(ex_ - 16, ey_ - 14, 32, ly - (ey_ - 14))
                c.set_source_rgba(*sd); c.fill()
            c.restore()
            eye_path(); stroke(c, 1.8, LINE)
            c.move_to(ex_ - ew*s, ey_ + 1.0)
            c.curve_to(ex_ - 4*s, ey_ - eh, ex_ + 5*s, ey_ - eh, ex_ + ew*s, ey_ - 1.2)
            stroke(c, 3.0 if fem else 2.5, LINE)
            if fem and not elder:
                for lx_o, ly_o in ((0, -2.5), (-1.5, -5.0), (-3.8, -6.8)):
                    c.move_to(ex_ + (ew - 1 + lx_o)*s, ey_ - 1.0 + ly_o*0.35)
                    c.line_to(ex_ + (ew + 3.4 + lx_o)*s, ey_ - 1.0 + ly_o - 1.4)
                    stroke(c, 1.5, LINE)

        # Sculpted tapered eyebrow
        b = ex.get('brow', 0) + (ex.get('brow_asym', 0) if s > 0 else 0)
        inner = b if b > 0 else b * 0.4
        outer = 0 if b > 0 else b
        by = -19.5 if wide_fem else -20.0
        x_in = ex_ - s * (12.0 if wide_fem else 10.5)
        x_out = ex_ + s * (13.8 if wide_fem else 12.0)
        y_in = by + inner * 0.55 + (2.0 if b > 0 else -1.8 if b < 0 else 0)
        y_mid = by - 3.6 + (inner + outer) * 0.25
        y_out = by + outer * 0.55 + 1.2
        bcol = hexc('7a7670') if elder else hc
        bt = 3.2 if fem else 4.2
        poly(c, [
            (x_in, y_in - bt), (ex_ + s*1.5, y_mid - bt*0.75), (x_out, y_out),
            (ex_ + s*1.5, y_mid + bt*0.45), (x_in, y_in + bt*0.65)
        ])
        c.set_source_rgba(*bcol); c.fill()

    # Age lines (elder) or fear/anger tension lines
    if elder:
        for ty in (-31, -26):
            c.move_to(-14, ty); c.curve_to(-5, ty + 1.5, 5, ty + 1.5, 14, ty)
            stroke(c, 1.3, darker(skin, 0.58))
        for s in (-1, 1):
            c.move_to(s * 28, -5); c.line_to(s * 33, -7)
            c.move_to(s * 28, -2); c.line_to(s * 33, -2); stroke(c, 1.2, darker(skin, 0.58))
            c.move_to(s * 11, 15); c.curve_to(s * 19, 23, s * 20, 32, s * 16, 40)
            stroke(c, 1.4, darker(skin, 0.58))
    elif ex.get('tension'):
        for ty in (-33, -28):
            c.move_to(-12, ty); c.curve_to(-4, ty + 2, 4, ty + 2, 12, ty)
            stroke(c, 1.6, (sd[0]*0.7, sd[1]*0.7, sd[2]*0.7, 0.65))

    # Bindi / Tilak / Glasses
    if d.get('bindi'):
        bcol = d['bindi'] if isinstance(d['bindi'], tuple) else hexc('c91e2a')
        by_b = -27 if wide_fem else -23
        c.new_sub_path(); c.arc(0, by_b, 4.1, 0, 6.3); c.set_source_rgba(*bcol); c.fill()
        c.new_sub_path(); c.arc(0, by_b, 4.1, 0, 6.3); stroke(c, 1.2, LINE)
    if d.get('tilak'):
        tcol = d['tilak'] if isinstance(d['tilak'], tuple) else hexc('e89c24')
        poly(c, [(-3.5, -36), (3.5, -36), (2.2, -18), (-2.2, -18)]); c.set_source_rgba(*tcol); c.fill()
    if d.get('glasses'):
        for s in (-1, 1): c.new_sub_path(); c.arc(s*16.5, -7, 11.5, 0, 6.3)
        stroke(c, 2.4, LINE)

    # Sculpted mouth / lips + optional mole
    sm = ex.get('smile', 0)
    my = 27.5 if wide_fem else 31.0
    mw = 15.5 if wide_fem else 13.0
    if ex.get('mouth_o'):
        c.save(); c.translate(0, my + 2); c.scale(0.85, 1.12); c.arc(0, 0, 6.5, 0, 6.3); c.restore()
        c.set_source_rgb(0.28, 0.08, 0.08); c.fill()
        if fem:
            c.save(); c.translate(0, my + 2); c.scale(1.0, 1.25); c.arc(0, 0, 7.2, 0, 6.3); c.restore()
            stroke(c, 2.2, hexc('8f3d38'))
    elif ex.get('clench'):
        rrect(c, -12, my - 3, 24, 7, 3); c.set_source_rgb(0.94, 0.91, 0.85); c.fill_preserve(); stroke(c, 2.2)
        c.move_to(-11, my + 0.5); c.line_to(11, my + 0.5); stroke(c, 1.6)
    elif ex.get('crooked'):
        c.move_to(-11, my + 1); c.curve_to(-2, my + 1, 5, my - 1 - sm*0.35, 12, my - 2 - sm*0.4); stroke(c, 2.6, LINE)
    elif fem:
        lip_col = hexc('8e5450') if elder else hexc('a2443e')
        lift = -sm * 0.45
        poly(c, [(-mw, my), (-5, my - 3.6), (0, my - 2.0), (5, my - 3.6), (mw, my), (0, my + 1.5 - lift*0.2)])
        c.set_source_rgba(*darker(lip_col, 0.88)); c.fill()
        c.move_to(-mw + 0.5, my); c.curve_to(-7, my + 7.5 - lift, 7, my + 7.5 - lift, mw - 0.5, my)
        c.curve_to(4, my + 1.5 - lift*0.2, -4, my + 1.5 - lift*0.2, -mw + 0.5, my); c.close_path()
        c.set_source_rgba(*lip_col); c.fill()
        c.move_to(-mw, my); c.curve_to(-5, my + 2 - lift*0.3, 5, my + 2 - lift*0.3, mw, my); stroke(c, 1.7, LINE)
        c.move_to(-mw + 1, my + 0.5); c.curve_to(-6, my + 7.2 - lift, 6, my + 7.2 - lift, mw - 1, my + 0.5); stroke(c, 1.4, LINE)
        if wide_fem:
            c.move_to(-4, my + 10.5 - lift*0.5); c.curve_to(0, my + 11.5 - lift*0.5, 2, my + 11 - lift*0.5, 4, my + 10.5 - lift*0.5)
            stroke(c, 1.3, darker(skin, 0.62))
    else:
        lift = -sm * 0.45
        c.move_to(-11, my); c.curve_to(-4, my + 2.5 - lift, 4, my + 2.5 - lift, 11, my); stroke(c, 2.6, LINE)
        c.move_to(-5, my + 5.5 - lift*0.4); c.curve_to(0, my + 6.5 - lift*0.4, 3, my + 6 - lift*0.4, 5, my + 5.5 - lift*0.4)
        stroke(c, 1.4, darker(skin, 0.62))

    if d.get('mole') and not elder:
        c.new_sub_path(); c.arc(16.5 if wide_fem else 13.5, 20.0 if wide_fem else 21.5, 1.7, 0, 6.3); c.set_source_rgb(*LINE); c.fill()

    # Smooth swept hair crown with fine strand lines (wraps wide oval head cleanly)
    if hs in ('bun', 'bun_gajra', 'long'):
        hw = 45 if wide_fem else 36
        def crown():
            c.move_to(-hw, -16)
            c.curve_to(-(hw + 3), -59, (hw + 3), -59, hw, -16)
            c.curve_to(hw * 0.72, -36, 12, -41, 0, -41)
            c.curve_to(-12, -41, -hw * 0.72, -36, -hw, -16)
            c.close_path()
        crown(); c.set_source_rgba(*hc); c.fill_preserve(); stroke(c, 2.4, LINE)
        c.save(); crown(); c.clip()
        for off in (-43, -47, -51):
            c.move_to(-hw - 2, off + 24); c.curve_to(-14, off, 14, off, hw + 2, off + 24)
            stroke(c, 1.1, hexc('807874', 0.45) if elder else hexc('4d3a34', 0.55))
        c.restore()
        if d.get('sindoor') and not elder:
            rrect(c, -2.6, -60, 5.2, 19, 2.2); fs(c, hexc('c91e1e'), 1.6)
    elif hs == 'layered':
        def top_m():
            c.move_to(-39, -16); c.curve_to(-44, -64, 44, -68, 39, -16)
            c.line_to(30, -34); c.line_to(18, -26); c.line_to(6, -38)
            c.line_to(-8, -24); c.line_to(-22, -36); c.line_to(-32, -24); c.close_path()
        shade(c, top_m, lambda: c.rectangle(14, -75, 36, 70), hc, darker(hc, 0.72), 2.6)
        c.save(); top_m(); c.clip()
        for ox in (-20, -4, 12):
            c.move_to(ox, -58); c.curve_to(ox + 6, -42, ox + 4, -30, ox - 2, -22)
            stroke(c, 1.1, hexc('5a4a44', 0.45))
        c.restore()
    elif hs == 'bald':
        c.move_to(-37, -18); c.curve_to(-39, -6, -39, 4, -37, 10); c.set_source_rgba(*hc); c.set_line_width(7); c.stroke()
        c.move_to(37, -18); c.curve_to(39, -6, 39, 4, 37, 10); c.stroke()

    if rim and hs != 'bald':
        rw = 45 if wide_fem else 38
        c.move_to(rim_side * 10, -54); c.curve_to(rim_side * (rw - 2), -50, rim_side * (rw + 2), -32, rim_side * (rw - 1), -16)
        stroke(c, 3.2, rim)
    elif rim and hs == 'bald':
        c.save(); face(); c.clip()
        c.move_to(rim_side * 6, -54); c.curve_to(rim_side * 30, -52, rim_side * 37, -34, rim_side * 36, -16)
        stroke(c, 4.0, rim)
        c.restore()

def head(c, d, t, ex, blink, chibi=False, rim=None, rim_side=1):
    if d.get('face_style') == 'illustrated' and not chibi:
        return _head_illustrated(c, d, t, ex, blink, rim=rim, rim_side=rim_side)
    skin = SKINS[d['skin']]; sd = darker(skin, 0.82); hc = d['hair_col']
    # back hair (long / bun / bun_gajra)
    if d['hair'] == 'long':
        rrect(c, -46, -48, 92, 120, 40); fs(c, hc)
    if d['hair'] in ('bun', 'bun_gajra'):
        c.new_sub_path(); c.arc(0, -64, 24, 0, 6.3); fs(c, hc)
        if d['hair'] == 'bun_gajra':
            for i in range(7):
                a = -math.pi * 0.95 + i * (math.pi * 0.9 / 6)
                c.new_sub_path(); c.arc(25 * math.cos(a), -64 + 23 * math.sin(a), 6.0, 0, 6.3); fs(c, hexc('fffaf0'), 1.8)

    for s in (-1, 1):
        c.save(); c.translate(s*38, 4); c.scale(0.6, 1); c.arc(0, 0, 13, 0, 6.3); c.restore(); fs(c, skin)
        if d.get('jhumka'):
            ex_j = s * 40; gold = d.get('gold', hexc('eab93d'))
            c.new_sub_path(); c.arc(ex_j, 16, 4.2, 0, 6.3); fs(c, gold, 1.8)
            poly(c, [(ex_j - 8, 30), (ex_j + 8, 30), (ex_j + 3, 19), (ex_j - 3, 19)]); fs(c, gold, 1.8)
            for bx in (-5, 0, 5):
                c.new_sub_path(); c.arc(ex_j + bx, 32, 2.1, 0, 6.3); fs(c, hexc('fff7e0'), 1.1)

    chiseled = d.get('jaw') == 'chiseled'
    if chibi:
        face = lambda: (c.new_sub_path(), c.arc(0, 0, 50, 0, 6.3))
    elif d.get('female'):
        if chiseled:
            face = lambda: (c.move_to(-36, -32), c.line_to(-37, 8), c.line_to(-22, 39), c.line_to(-7, 52),
                            c.line_to(7, 52), c.line_to(22, 39), c.line_to(37, 8), c.line_to(36, -32),
                            c.curve_to(28, -62, -28, -62, -36, -32), c.close_path())
        else:
            face = lambda: (c.move_to(-37, -30), c.curve_to(-40, 10, -32, 36, -12, 50), c.curve_to(-4, 55, 4, 55, 12, 50),
                            c.curve_to(32, 36, 40, 10, 37, -30), c.curve_to(30, -62, -30, -62, -37, -30), c.close_path())
    else:
        if chiseled:
            face = lambda: (c.move_to(-38, -32), c.line_to(-40, 8), c.line_to(-26, 41), c.line_to(-10, 56),
                            c.line_to(10, 56), c.line_to(26, 41), c.line_to(40, 8), c.line_to(38, -32),
                            c.curve_to(28, -62, -28, -62, -38, -32), c.close_path())
        else:
            face = lambda: (c.move_to(-38, -30), c.curve_to(-42, 10, -36, 34, -16, 52), c.curve_to(-6, 60, 6, 60, 16, 52),
                            c.curve_to(36, 34, 42, 10, 38, -30), c.curve_to(30, -62, -30, -62, -38, -30), c.close_path())

    shade(c, face, lambda: (c.move_to(14, -70), c.curve_to(30, 0, 30, 30, 8, 70), c.line_to(60, 70), c.line_to(60, -70), c.close_path()), skin, sd)

    if rim and not chibi:
        c.save(); face(); c.clip()
        c.move_to(rim_side * 36, -42); c.line_to(rim_side * 38, 10); c.line_to(rim_side * 12, 54)
        stroke(c, 5.5, rim)
        c.restore()

    if d.get('stubble'):
        c.save(); face(); c.clip()
        c.move_to(-40, 12); c.curve_to(-30, 30, -20, 40, 0, 42); c.curve_to(20, 40, 30, 30, 40, 12)
        c.line_to(40, 70); c.line_to(-40, 70); c.close_path(); c.set_source_rgba(0.2, 0.14, 0.11, 0.35); c.fill(); c.restore()
    if d.get('mustache'):
        c.move_to(-20, 26); c.curve_to(-10, 18, 10, 18, 20, 26)
        c.set_source_rgba(*hc); c.set_line_width(7); c.set_line_cap(1); c.stroke()
    if not chibi:
        poly(c, [(2, -6), (10, 14), (-2, 16)]); c.set_source_rgba(*sd); c.fill()

    # eyes (eyelids, pupils, white catchlights, under-eye dark shadow, tension lines)
    lid = ex.get('lid', 0.12)
    pupil_s = ex.get('pupil_s', 1.0)
    for s in (-1, 1):
        ex_ = s*16
        if blink:
            c.move_to(ex_-8, -6); c.line_to(ex_+8, -6); stroke(c, 3)
        elif chibi:
            c.arc(ex_+ex.get('look', 0), -4, 5, 0, 6.3); c.set_source_rgb(*LINE); c.fill()
        else:
            if ex.get('dark_eyes'):
                c.move_to(ex_ - 8, 3); c.curve_to(ex_, 7, ex_ + 4, 7, ex_ + 8, 3)
                stroke(c, 2.2, (0.18, 0.10, 0.12, 0.45))
            def eye_shape():
                c.save(); c.translate(ex_, -6); c.scale(1.42, 1.05); c.arc(0, 0, 5.6, 0, 6.3); c.restore()
            eye_shape(); c.set_source_rgb(0.98, 0.96, 0.92); c.fill()
            px = ex_ + 1.2 + ex.get('look', 0)
            c.arc(px, -6, 3.6 * pupil_s, 0, 6.3); c.set_source_rgb(*LINE); c.fill()
            # white catchlight so eyes look alive
            c.arc(px - 1.3, -7.4, 1.35, 0, 6.3); c.set_source_rgba(1, 1, 1, 0.92); c.fill()
            # upper eyelid
            if lid > 0:
                c.save(); eye_shape(); c.clip()
                ly = -12 + lid * 8.5
                c.rectangle(ex_ - 12, -16, 24, ly - (-16))
                c.set_source_rgba(*sd); c.fill(); c.restore()
                c.move_to(ex_ - 8.5, ly); c.line_to(ex_ + 8.5, ly); stroke(c, 2.4)
            elif d.get('female'):
                c.move_to(ex_-9, -10); c.line_to(ex_+9 if s > 0 else ex_+8, -11); stroke(c, 2.6)

        b = ex.get('brow', 0) + (ex.get('brow_asym', 0) if s > 0 else 0)
        inner = b if b > 0 else b*0.4
        outer = 0 if b > 0 else b
        by = -21
        x_in, x_out = ex_ - s*11, ex_ + s*12
        c.move_to(x_out, by + outer*0.6); c.line_to(x_in, by + inner*0.6 + (2 if b > 0 else -2 if b < 0 else 0))
        c.set_source_rgba(*hc); c.set_line_width(5 if d.get('female') or chibi else 7); c.set_line_cap(1); c.stroke()

    if ex.get('tension') and not chibi:
        for ty in (-34, -29):
            c.move_to(-12, ty); c.curve_to(-4, ty + 2, 4, ty + 2, 12, ty)
            stroke(c, 1.8, (sd[0]*0.7, sd[1]*0.7, sd[2]*0.7, 0.65))

    if d.get('bindi'):
        bcol = d['bindi'] if isinstance(d['bindi'], tuple) else hexc('c91e2a')
        c.new_sub_path(); c.arc(0, -18, 4.2, 0, 6.3); c.set_source_rgba(*bcol); c.fill()
        c.new_sub_path(); c.arc(0, -18, 4.2, 0, 6.3); stroke(c, 1.2, d.get('gold', hexc('f5d15b')))
    if d.get('tilak'):
        tcol = d['tilak'] if isinstance(d['tilak'], tuple) else hexc('e89c24')
        poly(c, [(-4, -36), (4, -36), (2.5, -16), (-2.5, -16)]); c.set_source_rgba(*tcol); c.fill()
    if d.get('glasses'):
        for s in (-1, 1): c.new_sub_path(); c.arc(s*16, -6, 11, 0, 6.3)
        stroke(c, 2.6)

    # mouth
    sm = ex.get('smile', 0)
    if ex.get('mouth_o'):
        c.save(); c.translate(0, 36); c.scale(0.85, 1.1); c.arc(0, 0, 7, 0, 6.3); c.restore(); c.set_source_rgb(0.32, 0.10, 0.09); c.fill()
    elif ex.get('clench'):
        rrect(c, -12, 31, 24, 7, 3); c.set_source_rgb(0.95, 0.92, 0.86); c.fill_preserve(); stroke(c, 2.4)
        c.move_to(-11, 34.5); c.line_to(11, 34.5); stroke(c, 1.8)
    elif ex.get('crooked'):
        c.move_to(-10, 36); c.curve_to(-2, 36, 4, 34 - sm*0.4, 11, 32 - sm*0.5); stroke(c, 3)
    else:
        c.move_to(-10, 35); c.curve_to(-4, 35+sm, 4, 35+sm, 10, 35); stroke(c, 3)

    # hair top
    hs = d['hair']
    if hs in ('short', 'curly', 'slick', 'long', 'bun', 'bun_gajra', 'layered'):
        c.new_path()
        if hs == 'curly':
            for i in range(9):
                a = math.pi + i*math.pi/8; c.new_sub_path(); c.arc(42*math.cos(a), -22 + 38*math.sin(a), 15, 0, 6.3)
            c.set_source_rgba(*hc); c.fill_preserve(); stroke(c, 2.5)
        elif hs == 'layered':
            top = lambda: (c.move_to(-42, -12), c.curve_to(-48, -68, 46, -74, 42, -12),
                           c.line_to(32, -32), c.line_to(20, -24), c.line_to(8, -36),
                           c.line_to(-6, -22), c.line_to(-22, -36), c.line_to(-34, -22), c.close_path())
            shade(c, top, lambda: c.rectangle(14, -80, 42, 80), hc, darker(hc, 0.72), 2.8)
        elif hs == 'bun_gajra':
            for s in (-1, 1):
                def ph():
                    c.move_to(0, -56); c.curve_to(s*24, -60, s*44, -40, s*41, -12)
                    c.curve_to(s*28, -28, s*14, -34, 0, -40); c.close_path()
                shade(c, ph, lambda: c.rectangle(10, -70, 40, 70), hc, darker(hc, 0.72), 2.8)
            if d.get('sindoor'):
                c.move_to(0, -55); c.line_to(0, -41); stroke(c, 3.4, hexc('d92626'))
            if d.get('tikka'):
                gold = d.get('gold', hexc('eab93d'))
                c.move_to(0, -54); c.line_to(0, -34); stroke(c, 2.2, gold)
                c.new_sub_path(); c.arc(0, -31, 5.2, 0, 6.3); fs(c, gold, 1.8)
                c.new_sub_path(); c.arc(0, -31, 2.4, 0, 6.3); c.set_source_rgba(*hexc('c91e2a')); c.fill()
        else:
            top = lambda: (c.move_to(-41, -14), c.curve_to(-46, -64, 46, -72, 41, -14),
                           c.curve_to(30, -36 if hs != 'slick' else -40, -10, -44, -36, -26) if hs not in ('long', 'bun') else c.curve_to(20, -46, -20, -46, -41, -14),
                           c.close_path())
            shade(c, top, lambda: c.rectangle(14, -80, 40, 80), hc, darker(hc, 0.75), 2.8)
        if rim and hs != 'curly':
            c.move_to(rim_side * 12, -62); c.curve_to(rim_side * 38, -58, rim_side * 44, -36, rim_side * 40, -14)
            stroke(c, 3.5, rim)
    elif hs == 'bald':
        c.move_to(-38, -18); c.curve_to(-40, -6, -40, 4, -38, 10); c.set_source_rgba(*hc); c.set_line_width(8); c.stroke()
        c.move_to(38, -18); c.curve_to(40, -6, 40, 4, 38, 10); c.stroke()
    if d.get('cap'):
        shade(c, lambda: (c.move_to(-42, -24), c.curve_to(-44, -72, 44, -72, 42, -24), c.close_path()), lambda: c.rectangle(14, -80, 40, 60), d['cap'], darker(d['cap']))
        poly(c, [(-44, -24), (66, -24), (60, -14), (-44, -16)]); fs(c, darker(d['cap'], 0.8))
    if d.get('stetson'):
        hc2 = d['stetson']
        c.save(); c.translate(0, -38)
        shade(c, lambda: (c.move_to(-34, 0), c.curve_to(-36, -40, -26, -62, 0, -54), c.curve_to(26, -62, 36, -40, 34, 0), c.close_path()),
                 lambda: c.rectangle(10, -80, 40, 90), hc2, darker(hc2, 0.75))
        c.move_to(-34, -12); c.line_to(34, -12); c.set_source_rgba(*d.get('band', hexc('8a6a4a'))); c.set_line_width(8); c.stroke()
        shade(c, lambda: (c.move_to(-86, -2), c.curve_to(-60, 12, 60, 12, 86, -2), c.curve_to(92, 8, 70, 16, 0, 18),
                          c.curve_to(-70, 16, -92, 8, -86, -2), c.close_path()), lambda: c.rectangle(-100, 10, 200, 20), hc2, darker(hc2, 0.75))
        c.restore()
    if d.get('tophat'):
        c.save(); c.translate(0, -40); c.rotate(-0.08)
        rrect(c, -64, -6, 128, 14, 6); fs(c, hexc('1c1a22'))
        rrect(c, -38, -82, 76, 80, 6); fs(c, hexc('1c1a22'))
        c.rectangle(-38, -22, 76, 12); c.set_source_rgba(*hexc('a8322c')); c.fill(); c.restore()

def draw_ground_shadow(c, x=0, y=0, r=110, a=0.28):
    c.save(); c.translate(x, y); c.scale(1, 0.16); c.arc(0, 0, r, 0, 6.3)
    c.set_source_rgba(0, 0, 0, a); c.fill(); c.restore()

def character(c, name, t, pose='idle', expr='neutral', blink=False, flip=False,
              pose2=None, k=0.0, seed=0, rim=None, rim_side=1, ground_shadow=False):
    d = CAST[name]
    p = dict(POSES[pose])
    if pose2:
        q = POSES[pose2]
        for key in ('ba1', 'ba2', 'fa1', 'fa2'): p[key] = lerp(p[key], q[key], k)
        if k > 0.5: p['both_front'] = q.get('both_front', False)
    ex = EXPR[expr]
    c.save()
    if ground_shadow:
        draw_ground_shadow(c, 0, 0, 110, 0.30)
    if flip: c.scale(-1, 1)
    chibi = d.get('chibi')
    if chibi: c.scale(0.62, 0.62)
    ph = seed*1.7
    breathe = math.sin(t*2.1+ph)*0.012; bob = math.sin(t*2.1+0.6+ph)*1.6
    skin = SKINS[d['skin']]
    wid = 1.25 if d.get('chubby') else 1.0
    legh = 150 if chibi else 230
    is_saree = bool(d.get('saree'))
    gold = d.get('gold', hexc('eab93d'))

    # legs
    if is_saree:
        for lx in (-20, 20):
            rrect(c, lx - 18, -22, 38, 22, 10); fs(c, d['shoes'])
    else:
        for lx in (-24, 24):
            shade(c, lambda: (c.move_to(lx-22*wid, -legh), c.line_to(lx+22*wid, -legh), c.line_to(lx+19, -26), c.line_to(lx-19, -26), c.close_path()),
                     lambda: c.rectangle(lx+6, -legh-10, 34, legh), d['pants'], darker(d['pants']))
            rrect(c, lx-22 + (0 if lx > 0 else -8), -30, 46, 30, 12); fs(c, d['shoes'])
            if d.get('mojari'):
                s_dir = 1 if lx > 0 else -1
                c.move_to(lx + (24 if lx > 0 else -28), -12)
                c.curve_to(lx + s_dir*34, -18, lx + s_dir*30, -28, lx + s_dir*24, -24)
                stroke(c, 3.0, d['shoes'])

    c.save(); c.translate(0, -legh+2); c.scale(1+breathe, 1+breathe); c.translate(0, bob*0.3)
    shirt = d['shirt']; jacket = d.get('jacket') or d.get('nehru')
    sleeve = d.get('jacket') or shirt
    if not p.get('both_front'):
        if is_saree:
            _saree_arm(c, -48*wid, -148, p['ba1'], p['ba2'], shirt, skin, gold, d['saree'], rim=rim, rim_side=rim_side)
        else:
            arm(c, -52*wid, -150, p['ba1'], p['ba2'], sleeve, darker(sleeve), skin, rim=rim, rim_side=rim_side)

    # torso
    tw = 56*wid
    if is_saree:
        saree_col = d['saree']; saree_dark = darker(saree_col, 0.74)
        def skirt():
            c.move_to(-46, -14); c.curve_to(-54, 70, -58, 150, -64, 214); c.line_to(64, 214)
            c.curve_to(58, 150, 54, 70, 46, -14); c.close_path()
        shade(c, skirt, lambda: c.rectangle(16, -20, 60, 245), saree_col, saree_dark)
        poly(c, [(-63, 192), (63, 192), (64, 214), (-64, 214)]); fs(c, gold, 2.4)
        for px in (-12, 0, 12):
            c.move_to(px, -4); c.line_to(px*1.4, 210); stroke(c, 2.2, darker(saree_col, 0.65))
        shade(c, lambda: (c.move_to(-48, -166), c.curve_to(-50, -108, -44, -54, -44, -14), c.line_to(44, -14),
                          c.curve_to(44, -54, 50, -108, 48, -166), c.curve_to(24, -180, -24, -180, -48, -166), c.close_path()),
              lambda: c.rectangle(16, -185, 40, 180), shirt, darker(shirt, 0.8))
        rrect(c, -40, -52, 80, 36, 4); fs(c, skin, 2.2)
        def pallu():
            c.move_to(-48, -172); c.line_to(-16, -176); c.curve_to(10, -110, 36, -50, 50, 20)
            c.line_to(-44, 10); c.curve_to(-44, -56, -50, -115, -48, -172); c.close_path()
        shade(c, pallu, lambda: c.rectangle(12, -180, 50, 210), saree_col, saree_dark)
        c.move_to(-18, -174); c.curve_to(8, -108, 34, -48, 48, 18); stroke(c, 8.0, gold)
        c.move_to(-18, -174); c.curve_to(8, -108, 34, -48, 48, 18); stroke(c, 2.2, LINE)
    else:
        hem_y = 72 if (d.get('mojari') or d.get('nehru')) else 6
        body = lambda: (c.move_to(-tw, -168), c.curve_to(-tw-4, -100, -tw+6, -40, -tw+10, hem_y), c.line_to(tw-10, hem_y),
                        c.curve_to(tw-6, -40, tw+4, -100, tw, -168), c.curve_to(30, -182, -30, -182, -tw, -168), c.close_path())
        if d.get('dress'):
            shade(c, lambda: (c.move_to(-tw, -168), c.curve_to(-tw-4, -100, -tw+6, -40, -tw-24, 120), c.line_to(tw+24, 120),
                              c.curve_to(tw-6, -40, tw+4, -100, tw, -168), c.curve_to(30, -182, -30, -182, -tw, -168), c.close_path()),
                     lambda: c.rectangle(18, -200, 90, 340), shirt, darker(shirt))
        else:
            shade(c, body, lambda: c.rectangle(18, -200, 90, 290), shirt, darker(shirt))
        if d.get('patched'):
            rrect(c, -34, -70, 24, 22, 3); fs(c, hexc('8a6a44'), 2.4)
        if d.get('tie'):
            poly(c, [(-8, -168), (8, -168), (12, -60), (0, -44), (-12, -60)]); fs(c, d['tie'], 2.6)
        if d.get('nehru'):
            nj = d['nehru']
            shade(c, lambda: (c.move_to(-54, -168), c.curve_to(-56, -100, -50, -35, -48, 8), c.line_to(48, 8),
                              c.curve_to(50, -35, 56, -100, 54, -168), c.line_to(20, -178), c.line_to(0, -158), c.line_to(-20, -178), c.close_path()),
                  lambda: c.rectangle(16, -190, 60, 210), nj, darker(nj, 0.76))
            rrect(c, -22, -184, 44, 22, 6); fs(c, nj, 2.8)
            c.move_to(0, -162); c.line_to(0, 8); stroke(c, 2.4, darker(nj, 0.6))
            for by in (-140, -105, -70, -35):
                c.new_sub_path(); c.arc(0, by, 4.2, 0, 6.3); fs(c, hexc('e8bf4d'), 1.8)
            poly(c, [(16, -120), (38, -120), (34, -138), (22, -134)]); fs(c, hexc('c93636'), 2.2)
            c.move_to(14, -120); c.line_to(40, -120); stroke(c, 2.6)
        elif d.get('jacket'):
            jk = d['jacket']
            for s in (-1, 1):
                if s < 0:
                    shade(c, lambda: (c.move_to(-tw-2, -166), c.curve_to(-tw-6, -100, -tw+4, -40, -tw+8, 10), c.line_to(-14, 10), c.line_to(-16, -70), c.line_to(-26, -170), c.close_path()),
                             lambda: c.rectangle(0, 0, 0, 0), jk, darker(jk))
                else:
                    shade(c, lambda: (c.move_to(tw+2, -166), c.curve_to(tw+6, -100, tw-4, -40, tw-8, 10), c.line_to(14, 10), c.line_to(16, -70), c.line_to(26, -170), c.close_path()),
                             lambda: c.rectangle(0, -200, 90, 230), jk, darker(jk))
        if d.get('shawl'):
            sh = d['shawl']
            poly(c, [(-54, -176), (-18, -176), (34, 18), (-42, 18)]); fs(c, sh, 2.8)
        if not d.get('dress') and not d.get('nehru') and not d.get('mojari'):
            rrect(c, -tw+8, -4, 2*tw-16, 14, 3); fs(c, hexc('3a2a22'), 2.6)

    if rim:
        c.move_to(rim_side * (tw - 2), -166); c.curve_to(rim_side * (tw + 2), -100, rim_side * (tw - 4), -40, rim_side * (tw - 8), 8)
        stroke(c, 3.8, rim)

    # neck + chin cast shadow (slender tapered + hatched for illustrated style)
    if d.get('face_style') == 'illustrated':
        nw = 13 if d.get('female') else 15.5
        def neck_p():
            c.move_to(-nw, -196); c.curve_to(-nw + 1.5, -182, -nw - 5, -172, -nw - 16, -162)
            c.curve_to(-6, -150, 6, -150, nw + 16, -162)
            c.curve_to(nw + 5, -172, nw - 1.5, -182, nw, -196); c.close_path()
        neck_p(); c.set_source_rgba(*darker(skin, 0.94)); c.fill()
        hatch_clip(c, neck_p, lambda: c.rectangle(-40, -200, 40, 60),
                   tint=(0.18, 0.09, 0.06, 0.16), step=3.2, angle=-0.12)
        c.save(); neck_p(); c.clip()
        c.new_sub_path(); c.arc(0, -192, nw + 4, 0, math.pi); c.set_source_rgba(0.08, 0.04, 0.05, 0.38); c.fill()
        c.restore()
        neck_p(); stroke(c, 2.4, LINE)
        for s in (-1, 1):
            c.move_to(s * 6, -162); c.curve_to(s * 14, -159, s * 20, -161, s * 25, -164)
            stroke(c, 1.5, darker(skin, 0.65))
    else:
        rrect(c, -15, -194, 30, 30, 8); fs(c, darker(skin, 0.86))
        c.new_sub_path(); c.arc(0, -186, 15, 0, math.pi); c.set_source_rgba(0.08, 0.04, 0.05, 0.45); c.fill()

    if d.get('necklace'):
        c.move_to(-22, -166); c.curve_to(-12, -144, 12, -144, 22, -166); stroke(c, 5.2, gold)
        c.new_sub_path(); c.arc(0, -148, 4.8, 0, 6.3); fs(c, d.get('saree', hexc('ad2132')), 1.8)
    if d.get('tie') or d.get('jacket'):
        if d.get('face_style') == 'illustrated':
            poly(c, [(-26, -168), (0, -142), (26, -168), (0, -154)]); fs(c, shirt, 2.4)
        else:
            poly(c, [(-24, -176), (0, -150), (24, -176), (0, -168)]); fs(c, shirt, 2.6)
    if d.get('bandana'):
        poly(c, [(-32, -176), (32, -176), (0, -142)]); fs(c, d['bandana'], 2.6)
        rrect(c, -34, -184, 68, 15, 7); fs(c, d['bandana'], 2.6)
    if d.get('holster'):
        shade(c, lambda: (c.move_to(-tw-4, 12), c.line_to(-tw+20, 12), c.line_to(-tw+22, 76), c.line_to(-tw+2, 82), c.close_path()),
                 lambda: c.rectangle(-tw+10, 0, 20, 90), hexc('7a4a2c'), hexc('5e3820'))
        rrect(c, -tw-2, -6, 14, 26, 4); fs(c, hexc('2b2b2e'))
    if d.get('star'):
        star_ = [(0 + (14 if i % 2 == 0 else 6)*math.cos(-math.pi/2 + i*math.pi/5) + 30, -120 + (14 if i % 2 == 0 else 6)*math.sin(-math.pi/2 + i*math.pi/5)) for i in range(10)]
        poly(c, star_); fs(c, hexc('e8c04a'), 2.2)

    # signature Laal Diary prop if held
    if d.get('laal_diary') and pose == 'hold':
        rrect(c, 10, -86, 48, 62, 4); fs(c, hexc('8f1d24'), 2.6)
        c.move_to(20, -82); c.line_to(20, -28); stroke(c, 2.5, hexc('e8c254'))

    # head
    c.save(); hy = -238 + bob*0.5
    if chibi: c.translate(0, -175); c.scale(1.9, 1.9); c.translate(0, -40)
    else: c.translate(0, hy)
    tilt = ex.get('tilt', 0)*0.06
    c.rotate(math.sin(t*0.9+ph)*0.025 + tilt)
    head(c, d, t, ex, blink, chibi, rim=rim, rim_side=rim_side)
    c.restore()

    if p.get('both_front'):
        if is_saree:
            _saree_arm(c, -48*wid, -148, p['ba1'], p['ba2'], shirt, skin, gold, d['saree'], rim=rim, rim_side=rim_side)
        else:
            arm(c, -52*wid, -150, p['ba1'], p['ba2'], sleeve, darker(sleeve), skin, rim=rim, rim_side=rim_side)
    if is_saree:
        _saree_arm(c, 48*wid, -148, p['fa1'], p['fa2'], shirt, skin, gold, d['saree'], rim=rim, rim_side=rim_side)
    else:
        arm(c, 52*wid, -150, p['fa1'], p['fa2'], sleeve, darker(sleeve), skin, rim=rim, rim_side=rim_side)
    c.restore()
    c.restore()

# ======================= ENVIRONMENT =======================
random.seed(7)
STARS = [(random.random()*W*1.4 - 100, random.random()*420, random.random()) for _ in range(80)]
DUST = [(random.random()*W, random.random()*H, random.uniform(1.2, 3.2), random.random()*6.3, random.uniform(8, 22)) for _ in range(90)]

MOODS = {
    'dusk':        dict(sky=('3d2a5c', 'c4566a', 'f6a65a'), far='7d4a72', near='a65a6a', city='4a2e52', win='f6c46d', light=(1, 0.72, 0.4), dust=(1, 0.88, 0.65)),
    'night':       dict(sky=('0f1430', '1d2550', '34407a'), far='1c2448', near='252f5c', city='161c3a', win='f2c46d', light=(0.8, 0.85, 1), dust=(0.8, 0.85, 1)),
    'day':         dict(sky=('6fa8de', 'a9d0ef', 'dcecf6'), far='8aa6c2', near='a9bfd4', city='7f97b3', win='e6f0f8', light=(1, 0.97, 0.85), dust=(1, 1, 0.9)),
    'gold':        dict(sky=('5a3a6a', 'e07a5a', 'ffc870'), far='9a5a6a', near='c47a6a', city='5e3a50', win='ffd88a', light=(1, 0.8, 0.5), dust=(1, 0.9, 0.7)),
    'horror':      dict(sky=('080a16', '151a2e', '28223a'), far='101424', near='1b2036', city='0b0e1a', win='d9483b', light=(0.45, 0.72, 1.0), dust=(0.72, 0.82, 0.96)),
    'crimson':     dict(sky=('16060b', '361018', '5e1b24'), far='240b12', near='38121c', city='14070c', win='ff8844', light=(1.0, 0.34, 0.30), dust=(1.0, 0.55, 0.45)),
    'noir':        dict(sky=('0a0d12', '181d26', '2c3442'), far='141820', near='212834', city='0e1118', win='e8d090', light=(0.75, 0.85, 1.0), dust=(0.8, 0.85, 0.92)),
    'mystic':      dict(sky=('0b161a', '172d33', '2a484e'), far='13262b', near='1f3b42', city='0d1a1e', win='f5b858', light=(0.45, 0.9, 0.85), dust=(0.65, 0.92, 0.88)),
    'haveli_dusk': dict(sky=('261532', '7d3246', 'd47548'), far='4a243d', near='6b3348', city='33192c', win='ffd074', light=(1.0, 0.76, 0.42), dust=(1.0, 0.86, 0.62)),
}

def sky(c, m):
    a, b, d = m['sky']; g = cairo.LinearGradient(0, 0, 0, H*0.8)
    g.add_color_stop_rgba(0, *hexc(a)); g.add_color_stop_rgba(0.55, *hexc(b)); g.add_color_stop_rgba(1, *hexc(d))
    c.set_source(g); c.paint()
def glow(c, x, y, r, col, a=0.55, k=5):
    g = cairo.RadialGradient(x, y, r*0.4, x, y, r*k)
    g.add_color_stop_rgba(0, col[0], col[1], col[2], a); g.add_color_stop_rgba(1, col[0], col[1], col[2], 0)
    c.set_source(g); c.paint()
def sun(c, x, y, r, m, moon=False):
    glow(c, x, y, r, m['light'])
    c.arc(x, y, r, 0, 6.3); c.set_source_rgba(1, 0.95, 0.8 if not moon else 0.92, 1); c.fill()
def cloud(c, x, y, s, col):
    c.save(); c.translate(x, y); c.scale(s, s)
    for dx, dy, r in ((0, 0, 40), (45, -18, 48), (95, -6, 38), (135, 6, 28), (-35, 8, 26)): c.new_sub_path(); c.arc(dx, dy, r, 0, 6.3)
    c.rectangle(-60, 6, 220, 30); c.set_source_rgba(*col); c.fill(); c.restore()
def stars(c, a=0.4):
    for x, y, s in STARS: c.arc(x, y, 1+s, 0, 6.3); c.set_source_rgba(1, 1, 1, a*s); c.fill()

def god_rays(c, x=320, y=-80, spread=0.55, col=(0.65, 0.82, 1.0), a=0.14, n=4):
    """Volumetric diagonal light shafts for dark rooms/temples/forests."""
    for i in range(n):
        ang = 0.35 + i * (spread / max(1, n - 1))
        w1, w2 = 35 + i * 12, 190 + i * 35
        dx, dy = math.sin(ang) * 1400, math.cos(ang) * 1400
        g = cairo.LinearGradient(x, y, x + dx, y + dy)
        g.add_color_stop_rgba(0, col[0], col[1], col[2], a)
        g.add_color_stop_rgba(1, col[0], col[1], col[2], 0)
        poly(c, [(x - w1, y), (x + w1, y), (x + dx + w2, y + dy), (x + dx - w2, y + dy)])
        c.set_source(g); c.fill()

def fog(c, t, y=820, col=(0.75, 0.82, 0.92), a=0.25):
    """Drifting multi-puff atmospheric mist near the floor/horizon."""
    for i in range(7):
        fx = ((i * 340 + t * (18 + (i % 3) * 7)) % (W + 500)) - 250
        fy = y + (i % 2) * 42 + math.sin(t * 0.8 + i) * 10
        g = cairo.RadialGradient(fx, fy, 30, fx, fy, 270)
        g.add_color_stop_rgba(0, col[0], col[1], col[2], a)
        g.add_color_stop_rgba(1, col[0], col[1], col[2], 0)
        c.save(); c.translate(fx, fy); c.scale(1.8, 0.42); c.translate(-fx, -fy)
        c.set_source(g); c.rectangle(fx - 300, fy - 300, 600, 600); c.fill()
        c.restore()

random.seed(11)
SKYLINE = []
x = -300
while x < W + 400:
    w_ = random.randint(90, 200); h_ = random.randint(180, 480); SKYLINE.append((x, w_, h_, random.random())); x += w_ + random.randint(-10, 20)
SKYLINE2 = [(x + 60, w_ * 0.8, h_ * 0.7, r) for x, w_, h_, r in SKYLINE]

def skyline(c, base, m, t, far=False):
    col = hexc(m['far' if far else 'city'])
    for x, w_, h_, r in (SKYLINE2 if far else SKYLINE):
        hh = h_ * (0.75 if far else 1)
        c.rectangle(x, base - hh, w_, hh); c.set_source_rgba(*col); c.fill()
        if not far:
            random.seed(int(x))
            for wy in range(int(base - hh + 24), int(base - 20), 34):
                for wx in range(int(x + 14), int(x + w_ - 20), 30):
                    if random.random() < 0.38:
                        c.rectangle(wx, wy, 14, 18); c.set_source_rgba(*hexc(m['win'], 0.85)); c.fill()

def vignette(c, s=0.55):
    g = cairo.RadialGradient(W/2, H/2, H*0.35, W/2, H/2, H*1.05)
    g.add_color_stop_rgba(0, 0, 0, 0, 0); g.add_color_stop_rgba(1, 0.05, 0.02, 0.05, s); c.set_source(g); c.paint()
def dust(c, t, col):
    for x, y, r, ph, sp in DUST:
        xx = (x + t*sp) % W; yy = (y - t*sp*0.6 + math.sin(t+ph)*12) % H
        a = 0.2 + 0.3*(0.5+0.5*math.sin(t*1.7+ph)); c.arc(xx, yy, r, 0, 6.3); c.set_source_rgba(col[0], col[1], col[2], a); c.fill()

# ---- interior pieces
def wall(c, col, floor_col, fy=800):
    g = cairo.LinearGradient(0, 0, 0, fy); g.add_color_stop_rgba(0, *darker(col, 0.8)); g.add_color_stop_rgba(1, *col)
    c.rectangle(0, 0, W, fy); c.set_source(g); c.fill()
    c.rectangle(0, fy-150, W, 150); c.set_source_rgba(*darker(col, 0.86)); c.fill()
    c.move_to(0, fy-150); c.line_to(W, fy-150); stroke(c, 3, darker(col, 0.6))
    g = cairo.LinearGradient(0, fy, 0, H); g.add_color_stop_rgba(0, *floor_col); g.add_color_stop_rgba(1, *darker(floor_col, 0.7))
    c.rectangle(-300, fy, W+600, H); c.set_source(g); c.fill()
    for i in range(-4, 30):
        c.move_to(i*90, fy); c.line_to(i*90 - 260 + (i*90-W/2)*0.4, H); stroke(c, 2, darker(floor_col, 0.82))
    c.move_to(-300, fy); c.line_to(W+300, fy); stroke(c, 3)

def window(c, x, y, w, h, m, t, city=True):
    rrect(c, x-14, y-14, w+28, h+28, 6); fs(c, hexc('f0e6d6'))
    c.save(); rrect(c, x, y, w, h, 3); c.clip()
    c.translate(x, y); c.scale(w/W, h/(H*0.8))
    sky(c, m)
    if m in (MOODS['night'], MOODS['horror'], MOODS['noir']): stars(c, 0.7); sun(c, W*0.75, 160, 60, m, True)
    else: sun(c, W*0.7, 420, 80, m)
    if city: skyline(c, H*0.8, m, t, True); skyline(c, H*0.8 + 40, m, t)
    c.restore()
    rrect(c, x, y, w, h, 3); stroke(c, 4)
    c.move_to(x + w/2, y); c.line_to(x + w/2, y + h); c.move_to(x, y + h/2); c.line_to(x + w, y + h/2); stroke(c, 7, hexc('f0e6d6'))
    rrect(c, x-24, y+h+10, w+48, 18, 4); fs(c, hexc('e2d6c4'))

def lamp(c, x, y, on=True):
    if on: glow(c, x, y-120, 60, (1, 0.85, 0.5), 0.45, 5)
    rrect(c, x-8, y-110, 16, 110, 4); fs(c, hexc('5a4a3a'))
    rrect(c, x-40, y-10, 80, 14, 6); fs(c, hexc('5a4a3a'))
    poly(c, [(x-55, y-110), (x+55, y-110), (x+34, y-180), (x-34, y-180)]); fs(c, hexc('f2d79a'))

def couch(c, x, y, col):
    rrect(c, x, y-170, 520, 120, 30); fs(c, darker(col, 0.85))
    rrect(c, x-20, y-90, 560, 70, 24); fs(c, col)
    for dx in (-40, 500): rrect(c, x+dx, y-140, 60, 120, 26); fs(c, darker(col, 0.9))
    for dx in (10, 490): rrect(c, x+dx, y-24, 20, 24, 4); fs(c, hexc('3a2a22'))

def desk(c, x, y):
    rrect(c, x, y-180, 560, 26, 6); fs(c, hexc('8a5a3a'))
    for dx in (20, 520): rrect(c, x+dx, y-156, 20, 156, 4); fs(c, hexc('6a4228'))
    rrect(c, x+180, y-360, 220, 150, 8); fs(c, hexc('2e3240'))
    rrect(c, x+192, y-348, 196, 126, 4); c.set_source_rgba(*hexc('7ab8e0')); c.fill()
    for i in range(4): c.rectangle(x+206, y-334+i*26, 120 - i*18, 10); c.set_source_rgba(1, 1, 1, 0.7); c.fill()
    rrect(c, x+276, y-210, 28, 30, 4); fs(c, hexc('2e3240'))
    rrect(c, x+440, y-232, 40, 52, 8); fs(c, hexc('e8e0d4'))

def table(c, x, y, w=700):
    rrect(c, x, y-200, w, 30, 8); fs(c, hexc('9a6a44'))
    for dx in (30, w-50): rrect(c, x+dx, y-170, 20, 170, 4); fs(c, hexc('6a4228'))

def plant(c, x, y):
    rrect(c, x-34, y-80, 68, 80, 8); fs(c, hexc('c4704a'))
    for a in (-0.9, -0.45, 0, 0.45, 0.9):
        c.save(); c.translate(x, y-78); c.rotate(a); c.scale(0.45, 1); c.arc(0, -60, 50, 0, 6.3); c.restore(); fs(c, hexc('5a8a4a'), 2.6)

def frame_pic(c, x, y, w, h, col):
    rrect(c, x, y, w, h, 4); fs(c, hexc('6a4a34')); rrect(c, x+10, y+10, w-20, h-20, 2); fs(c, col, 2)

def street(c, m, t):
    sky(c, m)
    if m in (MOODS['night'], MOODS['horror'], MOODS['noir']): stars(c); sun(c, 1500, 180, 55, m, True)
    else: sun(c, 1250, 560, 75, m)
    cloud(c, 250 + t*6, 160, 1.1, (*hexc(m['near'])[:3], 0.45)); cloud(c, 1350 + t*4, 110, 1.3, (*hexc(m['near'])[:3], 0.4))
    skyline(c, 760, m, t, True); skyline(c, 790, m, t)

def ground_street(c):
    c.rectangle(-300, 790, W+600, 60); c.set_source_rgba(*hexc('8a8a90')); c.fill()
    c.move_to(-300, 790); c.line_to(W+300, 790); stroke(c, 3)
    g = cairo.LinearGradient(0, 850, 0, H); g.add_color_stop_rgba(0, *hexc('4a4a54')); g.add_color_stop_rgba(1, *hexc('2e2e36'))
    c.rectangle(-300, 850, W+600, H); c.set_source(g); c.fill()
    c.move_to(-300, 850); c.line_to(W+300, 850); stroke(c, 3)
    for i in range(-2, 14): rrect(c, i*190, 960, 100, 12, 4); c.set_source_rgba(0.95, 0.85, 0.5, 0.8); c.fill()

def streetlamp(c, x, on=True):
    if on: glow(c, x+40, 420, 50, (1, 0.85, 0.5), 0.5, 5)
    rrect(c, x-7, 420, 14, 380, 4); fs(c, hexc('2e2e36'))
    c.move_to(x, 430); c.curve_to(x, 400, x+30, 395, x+46, 405); stroke(c, 8, hexc('2e2e36'))
    rrect(c, x+28, 402, 36, 18, 6); fs(c, hexc('ffe0a0'))

def stage(c, t):
    c.set_source_rgba(*hexc('241a2a')); c.paint()
    glow(c, W/2, 500, 200, (1, 0.85, 0.6), 0.45, 4)
    g = cairo.LinearGradient(0, 820, 0, H); g.add_color_stop_rgba(0, *hexc('8a5a3a')); g.add_color_stop_rgba(1, *hexc('4a2e20'))
    c.rectangle(0, 820, W, H); c.set_source(g); c.fill(); c.move_to(0, 820); c.line_to(W, 820); stroke(c, 3)
    for s in (-1, 1):
        x0 = 0 if s < 0 else W
        for i in range(6):
            xx = x0 - s*(i*46) if s > 0 else i*46
            c.move_to(xx, 0); c.curve_to(xx + 30, 300, xx - 20, 600, xx + 10, 840); c.line_to(xx + 50, 840)
            c.curve_to(xx + 20, 600, xx + 70, 300, xx + 46, 0); c.close_path(); fs(c, hexc('9a2a2a') if i % 2 else hexc('7a1e22'), 2.5)
    for i in range(14):
        xx = i*150 - 20; c.move_to(xx, 0); c.curve_to(xx+40, 90, xx+110, 90, xx+150, 0); c.close_path(); fs(c, hexc('8a2226'), 2.5)

def plain(c, col1, col2):
    g = cairo.RadialGradient(W/2, H*0.45, 100, W/2, H/2, H*1.0)
    g.add_color_stop_rgba(0, *hexc(col1)); g.add_color_stop_rgba(1, *hexc(col2)); c.set_source(g); c.paint()

# ======================= OVERLAYS =======================
def pop(t, t0, d=0.28): return back_out((t - t0)/d)
def shadow_rect(c, x, y, w, h, r, a=0.3):
    c.save(); c.translate(6, 8); rrect(c, x, y, w, h, r); c.set_source_rgba(0, 0, 0, a); c.fill(); c.restore()

def tag(c, t, t0, x, y, title, sub=None, rot=-0.05):
    if t < t0: return
    s = pop(t, t0); c.save(); c.translate(x, y); c.rotate(rot); c.scale(S(s), S(s))
    font(c, 38); e = c.text_extents(title); w = max(e.width, 140) + 52; h = 92 if sub else 64
    shadow_rect(c, -w/2, -h/2, w, h, 14); rrect(c, -w/2, -h/2, w, h, 14); c.set_source_rgb(0.98, 0.97, 0.94); c.fill_preserve(); stroke(c, 4)
    if _has_devanagari(title):
        hindi_text(c, title, 0, -4 if sub else 16, 36, (*LINE, 1), True, shadow=False)
    else:
        text_c(c, title, 0, -6 if sub else 14, 38)
    if sub:
        if _has_devanagari(sub): hindi_text(c, sub, 0, 32, 20, (0.35, 0.3, 0.28, 1), False, shadow=False)
        else: text_c(c, sub, 0, 30, 20, (0.35, 0.3, 0.28), False)
    c.restore()

def stamp(c, t, t0, x, y, txt, rot=0.07, col=(0.78, 0.15, 0.13, 1), size=34):
    if t < t0: return
    sc = lerp(2.2, 1, ease((t-t0)/0.18)) if t - t0 < 0.18 else 1
    a = clamp((t-t0)/0.12)
    c.save(); c.translate(x, y); c.rotate(rot); c.scale(sc, sc)
    font(c, size); e = c.text_extents(txt); w, h = e.width + 56, size*2
    rrect(c, -w/2, -h/2, w, h, 6); c.set_source_rgba(0.98, 0.95, 0.88, 0.95*a); c.fill()
    for o in (0, 7):
        rrect(c, -w/2 + o/2, -h/2 + o/2, w - o, h - o, 6); c.set_source_rgba(col[0], col[1], col[2], a); c.set_line_width(5 if o == 0 else 2.5); c.stroke()
    text_c(c, txt, 0, size*0.36, size, (col[0], col[1], col[2], a))
    c.restore()

def bubble(c, t, t0, t1, x, y, txt, tip=None, size=34, maxw=620, think=False, rot=-0.02):
    if t < t0 or t > t1 + 0.01: return
    s = pop(t, t0, 0.3) * (1 - ease((t - (t1 - 0.2))/0.2))
    is_hi = _has_devanagari(txt)
    if is_hi:
        lines = [txt]
        lw = min(maxw, max(220, len(txt) * size * 0.56))
        w = lw + 90; h = size * 2.2 + 44
    else:
        lines = wrap(c, txt, size, maxw)
        font(c, size); lw = max(c.text_extents(l).x_advance for l in lines)
        w = lw + 80; h = len(lines)*size*1.3 + 46
    nch = int(len(txt) * clamp((t - t0)/min(1.2, (t1-t0)*0.4)))
    c.save(); c.translate(x, y); c.scale(S(s), S(s)); c.rotate(rot)
    if think:
        if tip:
            for i, r in enumerate((16, 11, 7)):
                fx = lerp(0, tip[0], 0.45 + i*0.2); fy = lerp(h/2, tip[1], 0.45 + i*0.2)
                c.new_sub_path(); c.arc(fx, fy, r, 0, 6.3); c.set_source_rgb(0.99, 0.99, 0.97); c.fill_preserve(); stroke(c, 3.5)
        shadow_rect(c, -w/2, -h/2, w, h, h/2, 0.2)
        rrect(c, -w/2, -h/2, w, h, min(h/2, 50)); c.set_source_rgb(0.99, 0.99, 0.97); c.fill_preserve(); stroke(c, 4)
    else:
        shadow_rect(c, -w/2, -h/2, w, h, min(h/2, 45), 0.2)
        if tip:
            bx = clamp(tip[0]*0.3, -w/2 + 50, w/2 - 80)
            c.move_to(bx - 26, h/2 - 6); c.line_to(tip[0], tip[1]); c.line_to(bx + 26, h/2 - 6); c.close_path()
            c.set_source_rgb(0.99, 0.99, 0.97); c.fill_preserve(); stroke(c, 4)
        rrect(c, -w/2, -h/2, w, h, min(h/2, 45)); c.set_source_rgb(0.99, 0.99, 0.97); c.fill_preserve(); stroke(c, 4)
        if tip:
            c.move_to(bx - 22, h/2 - 2); c.line_to(bx + 22, h/2 - 2); c.set_source_rgb(0.99, 0.99, 0.97); c.set_line_width(8); c.stroke()
    if is_hi:
        hindi_text(c, txt[:max(1, nch)], 0, 10, size, (*LINE, 1), True, maxw=maxw, shadow=False)
    else:
        shown = 0; font(c, size)
        for i, l in enumerate(lines):
            part = l[:max(0, nch - shown)]; shown += len(l) + 1
            y0 = -h/2 + 23 + size*1.05 + i*size*1.3
            c.move_to(-lw/2, y0); c.set_source_rgb(*LINE); c.show_text(part)
    c.restore()

def caption(c, t, t0, t1, txt, y=960, size=46, col=(1, 1, 1)):
    """big bold explainer text on a dark ribbon (supports Latin & Hindi Devanagari)"""
    if t < t0 or t > t1: return
    s = pop(t, t0, 0.3) * (1 - ease((t - (t1 - 0.2))/0.2))
    c.save(); c.translate(W/2, y); c.scale(S(s), S(s)); c.rotate(-0.012)
    if _has_devanagari(txt):
        lw = min(1320, max(360, len(txt) * size * 0.56)); h = size * 1.65 + 34
        rrect(c, -lw/2 - 36, -h/2, lw + 72, h, 12); c.set_source_rgba(0.08, 0.05, 0.08, 0.86); c.fill()
        hindi_text(c, txt, 0, size*0.32, size, (*col[:3], 1), True, maxw=1320, shadow=False)
    else:
        lines = wrap(c, txt, size, 1400); font(c, size)
        lw = max(c.text_extents(l).x_advance for l in lines); h = len(lines)*size*1.25 + 34
        rrect(c, -lw/2 - 36, -h/2, lw + 72, h, 12); c.set_source_rgba(0.1, 0.07, 0.1, 0.82); c.fill()
        for i, l in enumerate(lines): text_c(c, l, 0, -h/2 + 17 + size*0.95 + i*size*1.25, size, col)
    c.restore()

def parchi(c, t, t0, x, y, title, rules, w=620, rot=-0.025, t1=None, aged=True):
    """Peeli parchi / Rules Horror note card with sequential rule reveal."""
    if t < t0 or (t1 and t > t1): return
    s = pop(t, t0, 0.32)
    if t1: s *= 1 - ease((t - (t1 - 0.2))/0.2)
    h = 120 + len(rules) * 58
    c.save(); c.translate(x, y); c.rotate(rot); c.scale(S(s), S(s))
    shadow_rect(c, -w/2, -h/2, w, h, 8, 0.42)
    bg = hexc('e8d39a') if aged else hexc('f5ecd4')
    rrect(c, -w/2, -h/2, w, h, 8); fs(c, bg, 3.8)
    # aged corner smudge & red accent line
    c.set_source_rgba(0.55, 0.12, 0.10, 0.85)
    c.rectangle(-w/2, -h/2, w, 12); c.fill()
    if _has_devanagari(title):
        hindi_text(c, title, 0, -h/2 + 64, 36, hexc('821717'), True, shadow=False)
    else:
        text_c(c, title, 0, -h/2 + 64, 36, hexc('821717'))
    c.move_to(-w/2 + 36, -h/2 + 86); c.line_to(w/2 - 36, -h/2 + 86); stroke(c, 2.5, hexc('821717', 0.7))
    for i, rtxt in enumerate(rules):
        k = clamp((t - t0 - 0.3 - i*0.4)/0.25)
        if k <= 0: continue
        yy = -h/2 + 136 + i*58
        if _has_devanagari(rtxt):
            hindi_text(c, rtxt, -w/2 + 44, yy, 27, (0.16, 0.10, 0.08, k), True, align='left', maxw=w-88, shadow=False)
        else:
            font(c, 28, True); c.move_to(-w/2 + 44, yy); c.set_source_rgba(0.16, 0.10, 0.08, k); c.show_text(rtxt)
    c.restore()

def rule_banner(c, t, t0, t1, label, txt, y=135):
    """Dark horror/mystery chapter or rule banner at top of screen."""
    if t < t0 or t > t1: return
    s = pop(t, t0, 0.28) * (1 - ease((t - (t1 - 0.22))/0.22))
    c.save(); c.translate(W/2, y); c.scale(S(s), S(s))
    w, h = 920, 96
    shadow_rect(c, -w/2, -h/2, w, h, 10, 0.5)
    rrect(c, -w/2, -h/2, w, h, 10); c.set_source_rgba(0.08, 0.06, 0.09, 0.90); c.fill_preserve()
    stroke(c, 3.0, hexc('c93636'))
    rrect(c, -w/2 + 14, -26, 170, 52, 6); c.set_source_rgba(*hexc('a82024')); c.fill()
    text_c(c, label, -w/2 + 99, 10, 28, (1, 0.95, 0.88))
    if _has_devanagari(txt):
        hindi_text(c, txt, -w/2 + 208, 12, 32, (0.98, 0.95, 0.90, 1), True, align='left', shadow=False)
    else:
        font(c, 32, True); c.move_to(-w/2 + 208, 11); c.set_source_rgb(0.98, 0.95, 0.90); c.show_text(txt)
    c.restore()

def card(c, t, t0, x, y, title, lines_, w=560, rot=-0.03, paper=True, t1=None):
    if t < t0 or (t1 and t > t1): return
    s = pop(t, t0, 0.32)
    if t1: s *= 1 - ease((t - (t1 - 0.2))/0.2)
    h = 110 + len(lines_)*56
    c.save(); c.translate(x, y); c.rotate(rot); c.scale(S(s), S(s))
    shadow_rect(c, -w/2, -h/2, w, h, 10)
    rrect(c, -w/2, -h/2, w, h, 10); fs(c, hexc('f6ecd6') if paper else hexc('2f4a3a'), 4)
    if not paper: rrect(c, -w/2+14, -h/2+14, w-28, h-28, 6); stroke(c, 6, hexc('8a5a3a'))
    tc = LINE if paper else (0.97, 0.97, 0.92)
    text_c(c, title, 0, -h/2 + 62, 40, tc)
    c.move_to(-w/2 + 40, -h/2 + 82); c.line_to(w/2 - 40, -h/2 + 82); stroke(c, 2.5, tc)
    for i, l in enumerate(lines_):
        k = clamp((t - t0 - 0.35 - i*0.45)/0.25)
        if k <= 0: continue
        font(c, 30, False); c.move_to(-w/2 + 46, -h/2 + 136 + i*56); c.set_source_rgba(tc[0], tc[1], tc[2], k); c.show_text(l)
    c.restore()

def counter(c, t, t0, t1, x, y, a, b, prefix='$', size=96, col=(1, 0.86, 0.35)):
    if t < t0: return
    v = lerp(a, b, ease((t - t0)/max(0.5, (t1 - t0)*0.6)))
    s = pop(t, t0)
    txt = f"{prefix}{int(v):,}"
    c.save(); c.translate(x, y); c.scale(S(s), S(s))
    font(c, size); e = c.text_extents(txt)
    c.move_to(-e.width/2 - e.x_bearing + 5, 6); c.set_source_rgba(0, 0, 0, 0.45); c.show_text(txt)
    c.move_to(-e.width/2 - e.x_bearing, 0); c.set_source_rgb(*col); c.show_text(txt)
    c.restore()

def bigword(c, t, t0, x, y, txt, size=84, col=(1, 1, 1), rot=-0.03, t1=None):
    if t < t0 or (t1 and t > t1): return
    s = pop(t, t0)
    if t1: s *= 1 - ease((t - (t1 - 0.2))/0.2)
    c.save(); c.translate(x, y); c.rotate(rot); c.scale(S(s), S(s))
    if _has_devanagari(txt):
        hindi_text(c, txt, 0, size*0.35, size, (*col[:3], 1), True, shadow=True)
    else:
        font(c, size); e = c.text_extents(txt)
        c.move_to(-e.width/2 - e.x_bearing + 5, 7); c.set_source_rgba(0, 0, 0, 0.45); c.show_text(txt)
        c.move_to(-e.width/2 - e.x_bearing, 0); c.set_source_rgba(*(col if len(col) == 4 else (*col, 1))); c.show_text(txt)
    c.restore()

def arrow_label(c, t, t0, x, y, tx, ty, txt):
    if t < t0: return
    k = ease((t - t0)/0.4)
    c.move_to(x, y + 14); ex, ey = lerp(x, tx, k), lerp(y + 14, ty, k)
    mx, my = (x + tx)/2 + 40, (y + ty)/2
    c.curve_to(mx, my, mx, my, ex, ey); stroke(c, 5, (1, 1, 1))
    if k > 0.95:
        a = math.atan2(ty - my, tx - mx)
        for da in (2.6, -2.6):
            c.move_to(tx, ty); c.line_to(tx + 22*math.cos(a + da), ty + 22*math.sin(a + da)); stroke(c, 5, (1, 1, 1))
    bigword(c, t, t0, x, y - 4, txt, 40)

# ---- icons (simple flat props)
def icon(c, t, t0, x, y, kind, s=1.0, t1=None):
    if t < t0 or (t1 and t > t1): return
    k = pop(t, t0) * s
    if t1: k *= 1 - ease((t - (t1 - 0.2))/0.2)
    c.save(); c.translate(x, y + math.sin(t*2 + x)*4); c.scale(S(k), S(k))
    if kind == 'money':
        for i in range(3):
            c.save(); c.translate(i*14 - 14, -i*10); c.rotate(-0.15 + i*0.12)
            rrect(c, -70, -38, 140, 76, 6); fs(c, hexc('7ab06a')); c.arc(0, 0, 20, 0, 6.3); fs(c, hexc('a8d098'), 2.5)
            text_c(c, '$', 0, 11, 30, hexc('3a6a2e')); c.restore()
    elif kind == 'bag':
        c.move_to(-60, 60); c.curve_to(-80, -10, -40, -40, -20, -50); c.line_to(20, -50); c.curve_to(40, -40, 80, -10, 60, 60); c.close_path(); fs(c, hexc('d9b56a'))
        rrect(c, -26, -70, 52, 24, 8); fs(c, hexc('b8944a')); text_c(c, '$', 0, 30, 60, hexc('6a4a1e'))
    elif kind == 'house':
        rrect(c, -70, -30, 140, 100, 4); fs(c, hexc('f0e2c4')); poly(c, [(-90, -26), (0, -100), (90, -26)]); fs(c, hexc('c4504a'))
        rrect(c, -18, 14, 36, 56, 3); fs(c, hexc('8a5a3a')); rrect(c, 28, -10, 30, 28, 3); fs(c, hexc('f6d26a'))
    elif kind == 'heart':
        c.move_to(0, 50); c.curve_to(-90, -10, -50, -80, 0, -36); c.curve_to(50, -80, 90, -10, 0, 50); fs(c, hexc('e05a5a'))
    elif kind == 'shield':
        c.move_to(0, -70); c.curve_to(40, -50, 60, -50, 64, -46); c.curve_to(64, 20, 30, 60, 0, 76); c.curve_to(-30, 60, -64, 20, -64, -46)
        c.curve_to(-60, -50, -40, -50, 0, -70); fs(c, hexc('5a8ac4')); c.move_to(-24, 0); c.line_to(-6, 20); c.line_to(28, -20); stroke(c, 8, (1, 1, 1))
    elif kind == 'clock':
        c.new_path(); c.arc(0, 0, 66, 0, 6.3); fs(c, hexc('f6ecd6')); c.new_path(); c.arc(0, 0, 66, 0, 6.3); stroke(c, 6)
        a = t*2; c.new_path(); c.move_to(0, 0); c.line_to(40*math.sin(a), -40*math.cos(a)); c.move_to(0, 0); c.line_to(0, -28); stroke(c, 6)
    elif kind == 'trophy':
        c.move_to(-50, -60); c.line_to(50, -60); c.curve_to(50, 10, 20, 30, 0, 30); c.curve_to(-20, 30, -50, 10, -50, -60); fs(c, hexc('e8c04a'))
        rrect(c, -10, 30, 20, 30, 3); fs(c, hexc('c89a2a')); rrect(c, -40, 58, 80, 18, 4); fs(c, hexc('6a4a2a'))
        text_c(c, '★', 0, -6, 40, (1, 1, 1))
    elif kind == 'scale':
        rrect(c, -6, -80, 12, 150, 3); fs(c, hexc('c8a24a')); rrect(c, -50, 66, 100, 14, 4); fs(c, hexc('8a6a2a'))
        tl = math.sin(t*1.5)*0.12; c.save(); c.translate(0, -76); c.rotate(tl)
        c.move_to(-110, 0); c.line_to(110, 0); stroke(c, 7, hexc('8a6a2a'))
        for s_ in (-1, 1):
            c.move_to(s_*110, 0); c.line_to(s_*110 - 34, 70); c.move_to(s_*110, 0); c.line_to(s_*110 + 34, 70); stroke(c, 2.5)
            c.move_to(s_*110 - 44, 70); c.curve_to(s_*110 - 30, 96, s_*110 + 30, 96, s_*110 + 44, 70); c.close_path(); fs(c, hexc('e0c060'))
        c.restore()
    elif kind == 'question':
        text_c(c, '?', 0, 30, 130, (1, 1, 1))
    elif kind == 'bill':
        rrect(c, -60, -80, 120, 160, 6); fs(c, (1, 1, 1, 1))
        for i in range(5): c.rectangle(-40, -50 + i*22, 80 - (i % 2)*30, 8); c.set_source_rgba(0.6, 0.6, 0.6, 1); c.fill()
        text_c(c, 'DUE', 0, 70, 26, (0.8, 0.2, 0.2))
    elif kind == 'warning':
        poly(c, [(0, -70), (74, 60), (-74, 60)]); fs(c, hexc('f2c43a')); text_c(c, '!', 0, 46, 80, LINE)
    elif kind == 'phone':
        rrect(c, -40, -74, 80, 148, 14); fs(c, hexc('2e3240')); rrect(c, -32, -62, 64, 118, 6); c.set_source_rgba(*hexc('7ab8e0')); c.fill()
    elif kind == 'briefcase':
        rrect(c, -80, -40, 160, 110, 10); fs(c, hexc('7a4a2c')); rrect(c, -26, -64, 52, 30, 8); stroke(c, 7); c.move_to(-80, 0); c.line_to(80, 0); stroke(c, 3)
    elif kind == 'gear':
        for i in range(8):
            c.save(); c.rotate(i*math.pi/4 + t); rrect(c, -14, -74, 28, 30, 4); fs(c, hexc('9aa4b0')); c.restore()
        c.arc(0, 0, 54, 0, 6.3); fs(c, hexc('9aa4b0')); c.arc(0, 0, 20, 0, 6.3); fs(c, hexc('5a6470'))
    elif kind == 'book':
        rrect(c, -80, -56, 160, 112, 6); fs(c, hexc('8a3a3a')); rrect(c, -70, -46, 140, 92, 4); fs(c, hexc('f6ecd6'), 2); c.move_to(0, -46); c.line_to(0, 46); stroke(c, 3)
    elif kind == 'diary':
        rrect(c, -56, -74, 112, 148, 8); fs(c, hexc('82171d'))
        c.move_to(-34, -70); c.line_to(-34, 70); stroke(c, 4, hexc('e8bf4d'))
        rrect(c, -16, -26, 48, 28, 4); fs(c, hexc('f0e2c0'), 2.2)
    elif kind == 'lock':
        c.arc(0, -30, 34, math.pi, 0); stroke(c, 12, hexc('9aa4b0')); rrect(c, -52, -30, 104, 90, 10); fs(c, hexc('e8c04a'))
    elif kind == 'handshake':
        c.save(); c.rotate(-0.3); rrect(c, -100, -20, 110, 40, 18); fs(c, hexc('c98d68')); c.restore()
        c.save(); c.rotate(0.3); rrect(c, -10, -20, 110, 40, 18); fs(c, hexc('8d5a3b')); c.restore()
    c.restore()
