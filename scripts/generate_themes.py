#!/usr/bin/env python3
"""MuTu desktop-pet themes generator.

Muse 桌面宠物主题 · 作者 Mutu / githubdulong，由 Muse 生成 / Generated with Muse.
Programmatically recolors the mint robot base (body only; dark sunglasses /
headphones are preserved), applies real per-frame motion transforms
(translation / scale / rotation) plus animated overlay elements, and writes
36 transparent looping APNG themes (480x480, 24 frames) + posters + catalog.
"""
import colorsys
import json
import math
import os
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFont

BASE = os.path.expanduser(
    "~/workspace/avatars/avatar-1797133446522566393-1-alpha.webp")
OUT = os.path.expanduser("~/workspace/your_files/mutu-pet-themes")
RAW = "https://raw.githubusercontent.com/githubdulong/mutu-pet-themes/main"
SIZE = 480
FRAMES = 24
ROBOT = 368  # robot fit box; leaves room for motion so the full body never clips
SS = 2       # supersample factor for overlay elements

# ---------------------------------------------------------------- palettes
# slug, 中文, English, target hue (deg), saturation boost
# slug, 中文, English, target hue, saturation boost, value boost
COLORS = [
    ("mint",     "薄荷绿", "Mint",     102, 1.30, 1.00),
    ("sakura",   "樱粉",   "Sakura",   335, 1.70, 1.06),
    ("sky",      "天空蓝", "Sky",      205, 1.65, 1.03),
    ("lavender", "紫藤",   "Lavender", 265, 1.60, 1.03),
    ("peach",    "蜜桃橙", "Peach",     18, 2.05, 1.14),
    ("lemon",    "柠檬黄", "Lemon",     52, 2.15, 1.16),
]

# slug, 中文, English, frame duration ms, meta 描述
MOTIONS = [
    ("sleepy-breathe",  "瞌睡呼吸", "Sleepy Breathe",  110, "待机呼吸 + Zzz"),
    ("lightning-bounce", "闪电蹦跳", "Lightning Bounce", 70, "蹦跳 + 闪电"),
    ("groove-notes",    "摇摆音符", "Groove Notes",     80, "摇摆律动 + 音符"),
    ("peek-hearts",     "探头爱心", "Peek-a-Heart",     90, "旋转探头 + 爱心"),
    ("snowy-starlight", "雪花星光", "Snowy Starlight", 100, "漂浮 + 雪花星光"),
    ("disco-twirl",     "迪斯科转转", "Disco Twirl",    70, "旋转摇摆 + 彩纸星光"),
]


def accent(hue_deg, sat=0.75, val=0.98, alpha=255):
    r, g, b = colorsys.hsv_to_rgb((hue_deg % 360) / 360.0, sat, val)
    return (int(r * 255), int(g * 255), int(b * 255), alpha)


# ---------------------------------------------------------------- recolor
def load_base():
    im = Image.open(BASE).convert("RGBA")
    bbox = im.getchannel("A").point(lambda v: 255 if v > 10 else 0).getbbox()
    im = im.crop(bbox)
    im.thumbnail((ROBOT, ROBOT), Image.LANCZOS)
    # trim faint halo fringe
    a = np.asarray(im).astype(np.float32)
    a[..., 3] = np.clip((a[..., 3] - 14) * 255.0 / 241.0, 0, 255)
    return Image.fromarray(a.astype(np.uint8), "RGBA")


def recolor(base, target_hue, sat_boost, val_boost=1.0):
    """Shift hue of greenish body pixels only. Dark pixels (sunglasses,
    headphones) and near-grey metal keep their original color."""
    arr = np.asarray(base).astype(np.float32)
    rgb, alpha = arr[..., :3], arr[..., 3]
    hsv = np.asarray(base.convert("RGB").convert("HSV")).astype(np.float32)
    h = hsv[..., 0] * 360.0 / 255.0
    s, v = hsv[..., 1], hsv[..., 2]
    # weight: green-family hue, some saturation, not dark
    hue_w = np.clip(1.0 - np.abs(h - 100.0) / 75.0, 0, 1)
    sat_w = np.clip((s - 6) / 34.0, 0, 1)
    val_w = np.clip((v - 42) / 55.0, 0, 1)
    w = (hue_w * sat_w * val_w)[..., None]
    new_h = ((target_hue + (h - 100.0) * 0.35) % 360) * 255.0 / 360.0
    new_s = np.clip(s * sat_boost + 16, 0, 255)
    new_v = np.clip(v * val_boost, 0, 255)
    tinted = np.asarray(
        Image.fromarray(
            np.dstack([new_h, new_s, new_v]).astype(np.uint8), "HSV"
        ).convert("RGB")).astype(np.float32)
    out = rgb * (1 - w) + tinted * w
    return Image.fromarray(
        np.dstack([out, alpha]).astype(np.uint8), "RGBA")


# ---------------------------------------------------------------- elements
def star4(d, cx, cy, r, fill):
    pts = []
    for i in range(8):
        ang = math.pi / 2 + i * math.pi / 4
        rad = r if i % 2 == 0 else r * 0.28
        pts.append((cx + rad * math.cos(ang), cy - rad * math.sin(ang)))
    d.polygon(pts, fill=fill)


def star5(d, cx, cy, r, fill, rot=0.0):
    pts = []
    for i in range(10):
        ang = math.pi / 2 + rot + i * math.pi / 5
        rad = r if i % 2 == 0 else r * 0.45
        pts.append((cx + rad * math.cos(ang), cy - rad * math.sin(ang)))
    d.polygon(pts, fill=fill)


def heart(d, cx, cy, r, fill):
    pts = []
    for i in range(40):
        t = i / 40 * 2 * math.pi
        x = 16 * math.sin(t) ** 3
        y = (13 * math.cos(t) - 5 * math.cos(2 * t)
             - 2 * math.cos(3 * t) - math.cos(4 * t))
        pts.append((cx + x * r / 16, cy - y * r / 16))
    d.polygon(pts, fill=fill)


def note(d, cx, cy, r, fill, flip=1):
    # head
    d.ellipse([cx - r, cy - r * 0.72, cx + r, cy + r * 0.72], fill=fill)
    # stem
    sx = cx + flip * r * 0.82
    d.rectangle([min(sx, sx + flip * r * 0.34), cy - r * 3.1,
                 max(sx, sx + flip * r * 0.34), cy], fill=fill)
    # flag
    d.polygon([(sx, cy - r * 3.1),
               (sx + flip * r * 1.25, cy - r * 2.45),
               (sx + flip * r * 1.25, cy - r * 1.55),
               (sx, cy - r * 2.1)], fill=fill)


def snowflake(d, cx, cy, r, fill, rot=0.0):
    wdt = max(2, int(r * 0.16))
    for k in range(6):
        ang = rot + k * math.pi / 3
        x2, y2 = cx + r * math.cos(ang), cy + r * math.sin(ang)
        d.line([cx, cy, x2, y2], fill=fill, width=wdt)
        for frac in (0.55, 0.8):
            bx, by = cx + r * frac * math.cos(ang), cy + r * frac * math.sin(ang)
            for sgn in (-1, 1):
                a2 = ang + sgn * math.pi / 4
                d.line([bx, by, bx + r * 0.34 * math.cos(a2),
                        by + r * 0.34 * math.sin(a2)], fill=fill, width=wdt)


def bolt(d, cx, cy, r, fill):
    pts = [(0.18, -1.0), (-0.42, 0.12), (-0.02, 0.12),
           (-0.20, 1.0), (0.45, -0.18), (0.02, -0.18)]
    d.polygon([(cx + x * r, cy + y * r) for x, y in pts], fill=fill)


def bubble(d, cx, cy, r, fill):
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=fill,
              width=max(2, int(r * 0.22)))


FONT_Z = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def draw_elements(motion, t, hue):
    """Animated overlay at supersampled resolution; t in [0,1)."""
    ov = Image.new("RGBA", (SIZE * SS, SIZE * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    p = 2 * math.pi * t
    main = accent(hue, 0.72, 0.99)
    comp = accent(hue + 160, 0.70, 0.99)
    gold = (255, 201, 60, 255)
    white = (255, 255, 255, 255)

    def A(col, a):
        return col[:3] + (int(max(0, min(255, a))),)

    def S(x, y):
        return x * SS, y * SS

    if motion == "sleepy-breathe":
        # rising Zzz, three sizes cycling
        for i in range(3):
            ph = (t + i / 3) % 1.0
            x = 318 + 34 * ph + 6 * math.sin(p + i)
            y = 168 - 104 * ph
            size = int((34 + 38 * ph) * SS)
            alpha = int(255 * math.sin(math.pi * min(1, ph * 1.15)))
            font = ImageFont.truetype(FONT_Z, size)
            d.text(S(x, y), "Z", font=font, fill=A(accent(hue + 150, 0.72, 0.92), alpha),
                   anchor="mm", stroke_width=3 * SS,
                   stroke_fill=A(white, alpha * 0.85))
        for i in range(6):  # soft drifting dots
            ph = (t * 0.5 + i / 6) % 1.0
            x = 52 + (i * 67) % 380 + 8 * math.sin(p + i * 2)
            y = 430 - 360 * ph
            r = (3 + (i % 3) * 2) * SS
            d.ellipse([x * SS - r, y * SS - r, x * SS + r, y * SS + r],
                      fill=A(main, 90 * math.sin(math.pi * ph)))

    elif motion == "lightning-bounce":
        hop = abs(math.sin(p))
        # ground shadow
        sw = (120 - 42 * hop) * SS
        d.ellipse([240 * SS - sw, 438 * SS - 13 * SS,
                   240 * SS + sw, 438 * SS + 13 * SS],
                  fill=(40, 40, 60, int(70 - 34 * hop)))
        for i, (x, y) in enumerate([(58, 150), (424, 128), (66, 320), (418, 316)]):
            flash = 0.5 + 0.5 * math.sin(p * 2 + i * math.pi / 2)
            bolt(d, x * SS, (y + 8 * math.sin(p * 2 + i)) * SS,
                 (24 + 8 * flash) * SS, A(gold, 120 + 135 * flash))
        for i in range(5):
            ph = (t + i / 5) % 1.0
            star4(d, (70 + i * 86) * SS, (64 + 26 * math.sin(p + i * 2.1)) * SS,
                  (9 + 6 * math.sin(math.pi * ph)) * SS,
                  A(comp, 255 * math.sin(math.pi * ph)))

    elif motion == "groove-notes":
        cols = [main, comp, gold, accent(hue + 80, 0.7, 0.99)]
        spots = [(58, 0.0), (92, 0.45), (392, 0.22), (428, 0.68), (70, 0.8), (414, 0.9)]
        for i, (x, off) in enumerate(spots):
            ph = (t + off) % 1.0
            y = 400 - 300 * ph
            xx = x + 12 * math.sin(p * 2 + i * 1.7)
            alpha = 255 * math.sin(math.pi * ph)
            note(d, xx * SS, y * SS, 13 * SS, A(cols[i % 4], alpha),
                 flip=1 if i % 2 == 0 else -1)
        for i in range(4):
            star4(d, (120 + i * 80) * SS, (52 + 10 * math.sin(p * 2 + i)) * SS,
                  10 * SS, A(gold, 160 + 95 * math.sin(p * 2 + i * 1.6)))

    elif motion == "peek-hearts":
        cols = [(255, 105, 150, 255), (255, 140, 170, 255), main, comp]
        spots = [(56, 0.0), (96, 0.35), (388, 0.18), (430, 0.55), (66, 0.72), (420, 0.88)]
        for i, (x, off) in enumerate(spots):
            ph = (t + off) % 1.0
            y = 410 - 320 * ph
            xx = x + 14 * math.sin(p + i * 2.3)
            r = (13 + 5 * math.sin(p * 2 + i)) * SS
            heart(d, xx * SS, y * SS, r,
                  A(cols[i % 4], 255 * math.sin(math.pi * ph)))
        for i in range(4):
            star4(d, (110 + i * 88) * SS, (48 + 8 * math.cos(p + i)) * SS,
                  9 * SS, A(white, 150 + 105 * math.sin(p * 2 + i)))

    elif motion == "snowy-starlight":
        rng = random.Random(42)
        flakes = [(rng.uniform(30, 450), rng.uniform(0, 1), rng.uniform(7, 15),
                   rng.uniform(0.6, 1.3)) for _ in range(16)]
        for i, (x, off, r, spd) in enumerate(flakes):
            ph = (t * spd + off) % 1.0
            y = -20 + 520 * ph
            xx = x + 16 * math.sin(p + i * 1.9)
            snowflake(d, xx * SS, y * SS, r * SS,
                      A((165, 212, 255, 255), 245), rot=p * 0.4 + i)
        for i in range(7):
            ph = (t + i / 7) % 1.0
            star4(d, (52 + i * 62) * SS, (58 + (i % 3) * 34) * SS,
                  (8 + 7 * math.sin(math.pi * ph)) * SS,
                  A(gold, 255 * math.sin(math.pi * ph)))

    elif motion == "disco-twirl":
        cols = [main, comp, gold, (255, 105, 200, 255), (90, 220, 255, 255)]
        for i in range(14):  # orbiting confetti + sparkles
            ang = p + i * 2 * math.pi / 14
            rad = 196 + 18 * math.sin(p * 2 + i)
            x = 240 + rad * math.cos(ang)
            y = 240 + rad * 0.92 * math.sin(ang)
            if i % 2 == 0:
                star4(d, x * SS, y * SS, 13 * SS, A(cols[i % 5], 245))
            else:
                r = 6 * SS
                d.ellipse([x * SS - r, y * SS - r, x * SS + r, y * SS + r],
                          fill=A(cols[i % 5], 235))
        for i in range(6):  # falling confetti bits
            ph = (t * 1.0 + i / 6) % 1.0
            x = 60 + i * 72 + 18 * math.sin(p * 3 + i * 2)
            y = -10 + 500 * ph
            w, h = 7 * SS, 12 * SS
            ang = p * 2 + i
            pts = []
            for dx, dy in [(-w, -h), (w, -h), (w, h), (-w, h)]:
                pts.append((x * SS + dx * math.cos(ang) - dy * math.sin(ang),
                            y * SS + dx * math.sin(ang) + dy * math.cos(ang)))
            d.polygon(pts, fill=A(cols[i % 5], 220))

    return ov.resize((SIZE, SIZE), Image.LANCZOS)


# ---------------------------------------------------------------- motion
def transform(motion, t):
    """Return (dx, dy, scale_x, scale_y, rotation_deg). Real body motion."""
    p = 2 * math.pi * t
    if motion == "sleepy-breathe":
        s = 1 + 0.022 * math.sin(p)
        return 0, 5 * math.sin(p), s, 1 + 0.028 * math.sin(p), 1.4 * math.sin(p)
    if motion == "lightning-bounce":
        hop = abs(math.sin(p))
        return (0, -38 * hop, 1 + 0.045 * (1 - hop) - 0.018 * hop,
                1 - 0.05 * (1 - hop) + 0.032 * hop, 2.0 * math.sin(p * 2))
    if motion == "groove-notes":
        return (11 * math.sin(p), -7 * abs(math.sin(p)),
                1 + 0.015 * math.sin(p * 2), 1 + 0.02 * math.sin(p * 2),
                5.5 * math.sin(p))
    if motion == "peek-hearts":
        return (24 * math.sin(p), 7 * math.cos(p),
                1 + 0.03 * math.sin(p + 0.6), 1 + 0.03 * math.sin(p + 0.6),
                7.5 * math.sin(p))
    if motion == "snowy-starlight":
        s = 1 + 0.016 * math.cos(p)
        return (6 * math.sin(p), 9 * math.sin(p), s, s, 2.2 * math.sin(p))
    if motion == "disco-twirl":
        s = 1 + 0.035 * math.sin(p * 2)
        return (8 * math.sin(p * 2), -9 * abs(math.sin(p)), s, s,
                13 * math.sin(p))
    raise ValueError(motion)


def render_frame(robot, motion, hue, i):
    t = i / FRAMES
    dx, dy, sx, sy, rot = transform(motion, t)
    w = max(1, round(robot.width * sx))
    h = max(1, round(robot.height * sy))
    body = robot.resize((w, h), Image.LANCZOS)
    if abs(rot) > 0.01:
        body = body.rotate(rot, resample=Image.BICUBIC, expand=True)
    frame = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    # elements behind for snow/disco, in front otherwise: draw shadow first
    elements = draw_elements(motion, t, hue)
    if motion in ("snowy-starlight", "disco-twirl"):
        frame.alpha_composite(elements)
        frame.alpha_composite(body, (round(240 + dx - body.width / 2),
                                     round(248 + dy - body.height / 2)))
    else:
        frame.alpha_composite(body, (round(240 + dx - body.width / 2),
                                     round(248 + dy - body.height / 2)))
        frame.alpha_composite(elements)
    return frame


def quantize(img):
    return img.quantize(colors=256, method=Image.FASTOCTREE)


def shared_quantize(frames):
    """Quantize all frames to ONE shared 256-color RGBA palette.

    APNG carries a single global PLTE/tRNS, so per-frame palettes would
    decode as garbage from frame 2 on. Palette is derived from a montage
    of every frame; each pixel maps to its nearest palette color in
    premultiplied RGBA space.
    """
    montage = Image.new("RGBA", (720, 480), (0, 0, 0, 0))
    for i, f in enumerate(frames):
        montage.alpha_composite(f.resize((120, 120), Image.LANCZOS),
                                ((i % 6) * 120, (i // 6) * 120))
    ref = montage.quantize(colors=256, method=Image.FASTOCTREE)
    pal = (np.frombuffer(ref.palette.palette, dtype=np.uint8)
           .reshape(-1, 4)[:256].astype(np.float32))

    def feat(a):
        a = a.astype(np.float32)
        return np.hstack([a[..., :3] * (a[..., 3:4] / 255.0),
                          a[..., 3:4] * 0.9])

    pal[:, 3] = np.where(pal[:, 3] >= 250, 255,
                         np.where(pal[:, 3] <= 5, 0, pal[:, 3]))
    pf = feat(pal)
    try:
        from scipy.spatial import cKDTree
        tree = cKDTree(pf)
        nearest = lambda px: tree.query(feat(px), workers=-1)[1]
    except ImportError:  # numpy fallback, chunked
        def nearest(px):
            uf = feat(px)
            idx = np.empty(len(px), dtype=np.int64)
            for s0 in range(0, len(px), 4096):
                d = ((uf[s0:s0 + 4096, None, :] - pf[None, :, :]) ** 2).sum(-1)
                idx[s0:s0 + 4096] = d.argmin(1)
            return idx
    out = []
    for f in frames:
        px = np.asarray(f).reshape(-1, 4)
        idx = nearest(px).astype(np.uint8).reshape(SIZE, SIZE)
        img = Image.fromarray(idx, "P")
        img.putpalette(pal[:, :3].astype(np.uint8).flatten().tolist())
        img.info["transparency"] = bytes(pal[:, 3].astype(np.uint8).tolist())
        out.append(img)
    return out


def main():
    os.makedirs(os.path.join(OUT, "themes"), exist_ok=True)
    os.makedirs(os.path.join(OUT, "posters"), exist_ok=True)
    base = load_base()
    catalog = []
    for cslug, czh, cen, hue, boost, vboost in COLORS:
        robot = recolor(base, hue, boost, vboost)
        for mslug, mzh, men, dur, mdesc in MOTIONS:
            tid = f"mutu-{cslug}-{mslug}"
            frames = [render_frame(robot, mslug, hue, i) for i in range(FRAMES)]
            qframes = shared_quantize(frames)
            apng_path = os.path.join(OUT, "themes", f"{tid}.apng")
            qframes[0].save(apng_path, format="PNG", save_all=True,
                            append_images=qframes[1:], duration=dur,
                            loop=0, optimize=True)
            poster = qframes[6]
            poster.save(os.path.join(OUT, "posters", f"{tid}.png"),
                        format="PNG", optimize=True)
            catalog.append({
                "id": tid,
                "title": f"{czh}·{mzh}",
                "titleEn": f"{cen} {men}",
                "meta": (f"Muse 桌面宠物主题 · {czh}配色 · {mdesc} · "
                         f"480×480 透明 APNG · 24 帧循环 · "
                         f"作者 Mutu / githubdulong，由 Muse 生成"),
                "file": f"themes/{tid}.apng",
                "url": f"{RAW}/themes/{tid}.apng",
                "poster": f"{RAW}/posters/{tid}.png",
            })
            print(tid, os.path.getsize(apng_path))
    with open(os.path.join(OUT, "catalog.json"), "w", encoding="utf-8") as f:
        json.dump(catalog, f, ensure_ascii=False, indent=2)
        f.write("\n")
    print("catalog", len(catalog))


if __name__ == "__main__":
    main()
