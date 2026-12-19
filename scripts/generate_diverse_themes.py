#!/usr/bin/env python3
"""Muse 桌面宠物主题 · 多元形象版 generator.

作者 Mutu / githubdulong，由 Muse 生成 / Generated with Muse.
20 种不同风格形象（每种只做原色一种）：毛茸茸 Jolly 与 MuTu 机器人
各全套 6 种动作，其余 18 种各 2 种动作（瞌睡呼吸 + 迪斯科转转），
共 48 个透明动态 APNG 主题 (480x480, 24 frames, looping)
+ posters + catalog + contact sheet.
"""
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from generate_themes import MOTIONS, OUT, RAW, render_frame, shared_quantize  # noqa: E402

H = os.path.expanduser("~")
FIT = 368  # body fit box; leaves room for motion, full body never clips

# slug, 中文, English, accent hue, source, key mode, motions (None = all 6)
# source for sheet characters: (sheet filename, cell index 0-8)
SHEET1 = "media-generation-a-strict-3x3-grid-of-9-complet-0-cbb7b4a2-fd92-4f1b-85e3-8565c09ed7f9.webp"
SHEET2 = "media-generation-a-strict-3x3-grid-of-9-complet-0-245a1472-c88f-4061-be22-9886f3ebb064.webp"
SRC = f"{H}/workspace/your_files/mutu-pet-themes/sources"
TWO = ["sleepy-breathe", "disco-twirl"]
CHARACTERS = [
    ("jolly", "毛茸茸", "Jolly", 330,
     f"{H}/assets/avatar/reference/hatch.jpg", "white", None),
    ("mutu", "MuTu机器人", "MuTu Robot", 102,
     f"{H}/workspace/avatars/avatar-1797133446522566393-1-alpha.webp", "alpha", None),
    ("astro-cat", "太空猫", "Astronaut Cat", 28, (SHEET1, 0), "sheet", TWO),
    ("panda-chef", "熊猫大厨", "Panda Chef", 150, (SHEET1, 1), "sheet", TWO),
    ("penguin-dj", "企鹅DJ", "Penguin DJ", 45, (SHEET1, 2), "sheet", TWO),
    ("frog-wizard", "青蛙法师", "Frog Wizard", 265, (SHEET1, 3), "sheet", TWO),
    ("skate-bunny", "滑板兔", "Skateboard Bunny", 350, (SHEET1, 4), "sheet", TWO),
    ("baby-dragon", "小奶龙", "Baby Dragon", 160, (SHEET1, 5), "sheet", TWO),
    ("unicorn", "独角兽", "Unicorn", 310, (SHEET1, 6), "sheet", TWO),
    ("coffee-sloth", "咖啡树懒", "Coffee Sloth", 30, (SHEET1, 7), "sheet", TWO),
    ("octopus-painter", "章鱼画家", "Octopus Painter", 275, (SHEET1, 8), "sheet", TWO),
    ("koala", "雨衣考拉", "Raincoat Koala", 95, (SHEET2, 0), "sheet", TWO),
    ("gamer-hamster", "电竞仓鼠", "Gamer Hamster", 35, (SHEET2, 1), "sheet", TWO),
    ("surf-turtle", "冲浪龟", "Surf Turtle", 175, (SHEET2, 2), "sheet", TWO),
    ("bee", "小蜜蜂", "Bumblebee", 50, (SHEET2, 3), "sheet", TWO),
    ("mushroom", "蘑菇精灵", "Mushroom Sprite", 0, (SHEET2, 4), "sheet", TWO),
    ("cactus-cowboy", "仙人掌牛仔", "Cactus Cowboy", 110, (SHEET2, 5), "sheet", TWO),
    ("ghost", "南瓜幽灵", "Pumpkin Ghost", 25, (SHEET2, 6), "sheet", TWO),
    ("owl", "猫头鹰学者", "Owl Scholar", 35, (SHEET2, 7), "sheet", TWO),
    ("axolotl", "六角恐龙", "Axolotl", 335, (SHEET2, 8), "sheet", TWO),
]


def key_white(im):
    """Remove near-white background connected to the border (Jolly on white).
    Interior cream face/fur is preserved because it is warmer / not neutral."""
    a = np.asarray(im.convert("RGB")).astype(np.int16)
    near = (a.min(-1) > 238) & ((a.max(-1) - a.min(-1)) < 22)
    lab, _ = ndimage.label(near)
    border = set(np.unique(np.concatenate(
        [lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
    bg = np.isin(lab, list(border))
    dist = ndimage.distance_transform_edt(~bg)
    alpha = np.clip(dist / 3.0, 0, 1) * 255
    alpha[bg] = 0
    return Image.fromarray(np.dstack([a, alpha]).astype(np.uint8), "RGBA")


def key_green(im):
    a = np.asarray(im.convert("RGB")).astype(np.float32)
    dom = a[..., 1] - np.maximum(a[..., 0], a[..., 2])
    alpha = np.clip((70 - dom) / 55, 0, 1)
    alpha = ndimage.grey_erosion(alpha, size=(5, 5))
    alpha = ndimage.gaussian_filter(alpha, 1.2)
    spill = np.clip((dom - 8) / 100, 0, 1)
    a[..., 1] -= spill * 90  # despill green fringe
    return Image.fromarray(
        np.dstack([np.clip(a, 0, 255), alpha * 255]).astype(np.uint8), "RGBA")


def key_magenta(im):
    a = np.asarray(im.convert("RGB")).astype(np.float32)
    dom = np.minimum(a[..., 0], a[..., 2]) - a[..., 1]
    alpha = np.clip((145 - dom) / 75, 0, 1)
    alpha = ndimage.grey_erosion(alpha, size=(3, 3))
    alpha = ndimage.gaussian_filter(alpha, 0.8)
    spill = np.clip((dom - 25) / 110, 0, 1)
    a[..., 0] -= spill * 65
    a[..., 2] -= spill * 65
    return Image.fromarray(
        np.dstack([np.clip(a, 0, 255), alpha * 255]).astype(np.uint8), "RGBA")

def load_character(path, mode):
    if mode == "sheet":
        sheet_name, cell = path
        sheet = Image.open(os.path.join(SRC, sheet_name))
        w, h = sheet.size
        r, c = divmod(cell, 3)
        im = sheet.crop((c * w // 3, r * h // 3, (c + 1) * w // 3, (r + 1) * h // 3))
        im = key_magenta(im)
    else:
        im = Image.open(path)
    if mode == "alpha":
        im = im.convert("RGBA")
    elif mode == "white":
        im = key_white(im)
    elif mode == "green":
        im = key_green(im)
    elif mode == "magenta":
        im = key_magenta(im)
    elif mode == "sheet":
        pass
    else:
        raise ValueError(mode)
    bbox = im.getchannel("A").point(lambda v: 255 if v > 10 else 0).getbbox()
    im = im.crop(bbox)
    im.thumbnail((FIT, FIT), Image.LANCZOS)
    a = np.asarray(im).astype(np.float32)
    a[..., 3] = np.clip((a[..., 3] - 10) * 255.0 / 245.0, 0, 255)
    return Image.fromarray(a.astype(np.uint8), "RGBA")


def contact_sheet(catalog):
    """20-style preview: one disco poster per character, 5 cols x 4 rows."""
    by_id = {item["id"]: item for item in catalog}
    cell, label = 300, 46
    cols, rows = 5, 4
    sheet = Image.new("RGB", (cols * cell, rows * (cell + label)), (245, 245, 245))
    d = ImageDraw.Draw(sheet)
    font_zh = ImageFont.truetype(
        "/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc", 20)
    font_id = ImageFont.truetype(
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 15)
    for i, (cslug, czh, cen, *_rest) in enumerate(CHARACTERS):
        item = by_id[f"{cslug}-disco-twirl"]
        x, y = (i % cols) * cell, (i // cols) * (cell + label)
        for yy in range(y, y + cell, 20):
            for xx in range(x, x + cell, 20):
                if ((xx - x) // 20 + (yy - y) // 20) % 2:
                    d.rectangle([xx, yy, xx + 19, yy + 19], fill=(203, 203, 203))
        poster = Image.open(os.path.join(
            OUT, "posters", f"{item['id']}.png")).convert("RGBA")
        poster.thumbnail((cell - 8, cell - 8), Image.LANCZOS)
        sheet.paste(poster, (x + (cell - poster.width) // 2,
                             y + (cell - poster.height) // 2), poster)
        d.text((x + 8, y + cell + 3), czh, font=font_zh, fill=(30, 30, 30))
        d.text((x + 8, y + cell + 27), cen, font=font_id, fill=(120, 120, 120))
    sheet.save(os.path.join(OUT, "contact-sheet.png"), optimize=True)
    print("contact-sheet", sheet.size)

    # Jolly + MuTu full 6-motion strip
    cell2, label2 = 250, 42
    strip = Image.new("RGB", (6 * cell2, 2 * (cell2 + label2)), (245, 245, 245))
    d = ImageDraw.Draw(strip)
    for row, cslug in enumerate(["jolly", "mutu"]):
        for col, (mslug, mzh, *_r) in enumerate(MOTIONS):
            item = by_id[f"{cslug}-{mslug}"]
            x, y = col * cell2, row * (cell2 + label2)
            for yy in range(y, y + cell2, 20):
                for xx in range(x, x + cell2, 20):
                    if ((xx - x) // 20 + (yy - y) // 20) % 2:
                        d.rectangle([xx, yy, xx + 19, yy + 19], fill=(203, 203, 203))
            poster = Image.open(os.path.join(
                OUT, "posters", f"{item['id']}.png")).convert("RGBA")
            poster.thumbnail((cell2 - 8, cell2 - 8), Image.LANCZOS)
            strip.paste(poster, (x + (cell2 - poster.width) // 2,
                                 y + (cell2 - poster.height) // 2), poster)
            d.text((x + 8, y + cell2 + 4), item["title"],
                   font=font_zh, fill=(30, 30, 30))
    strip.save(os.path.join(OUT, "preview-jolly-mutu.png"), optimize=True)
    print("preview-jolly-mutu", strip.size)

def main():
    os.makedirs(os.path.join(OUT, "themes"), exist_ok=True)
    os.makedirs(os.path.join(OUT, "posters"), exist_ok=True)
    catalog = []
    for cslug, czh, cen, hue, path, mode, motions in CHARACTERS:
        body = load_character(path, mode)
        print(cslug, body.size)
        for mslug, mzh, men, dur, mdesc in MOTIONS:
            if motions and mslug not in motions:
                continue
            tid = f"{cslug}-{mslug}"
            frames = [render_frame(body, mslug, hue, i) for i in range(24)]
            qframes = shared_quantize(frames)
            apng_path = os.path.join(OUT, "themes", f"{tid}.apng")
            qframes[0].save(apng_path, format="PNG", save_all=True,
                            append_images=qframes[1:], duration=dur,
                            loop=0, optimize=True)
            qframes[6].save(os.path.join(OUT, "posters", f"{tid}.png"),
                            format="PNG", optimize=True)
            catalog.append({
                "id": tid,
                "title": f"{czh}·{mzh}",
                "titleEn": f"{cen} {men}",
                "meta": (f"Muse 桌面宠物主题 · {czh} · {mdesc} · "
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
    contact_sheet(catalog)
    print("catalog", len(catalog))


if __name__ == "__main__":
    main()
