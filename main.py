#!/usr/bin/env python3
"""The World Today - 27 November 2026.

A program that draws one newspaper-style image summing up the world's
news of Friday 27 November 2026 and writes it to /output/entry.png.

Everything is drawn from fixed data baked into this file with Pillow:
no network, no clock, no randomness, so two runs write the same bytes.
"""

import os

from PIL import Image, ImageDraw, ImageFont

W, H = 1024, 1024

PAPER = (248, 244, 236)
PANEL = (255, 253, 247)
INK = (23, 32, 43)
MUTED = (96, 102, 110)
RULE = (216, 210, 196)
RED = (179, 53, 44)
NAVY = (20, 35, 46)
NAVY_LINE = (64, 92, 110)
GOLD = (201, 162, 39)
WHITE = (245, 247, 250)
PALE = (196, 210, 220)

HERE = os.path.dirname(os.path.abspath(__file__))


def font(size, bold=False):
    """Load a DejaVu font: the repo copy first, then system paths."""
    name = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    candidates = [
        os.path.join(HERE, "fonts", name),
        "/usr/share/fonts/truetype/dejavu/" + name,
        "/usr/share/fonts/truetype/liberation/" +
        ("LiberationSans-Bold.ttf" if bold else "LiberationSans-Regular.ttf"),
    ]
    for path in candidates:
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


F_KICKER = font(15, bold=True)
F_TITLE = font(63, bold=True)
F_DATE = font(25, bold=True)
F_DATE_R = font(15, bold=True)
F_EYE = font(14, bold=True)
F_LEAD_H = font(31, bold=True)
F_LEAD_H2 = font(27, bold=True)
F_LEAD_B = font(15)
F_TILE_H = font(16, bold=True)
F_TILE_B = font(12)
F_STRIP = font(16, bold=True)
F_FOOT = font(14, bold=True)
F_FOOT_S = font(12)

# ---------------------------------------------------------------- stories

LEAD_LEFT = {
    "eyebrow": "LEAD STORY - SAUDI ARABIA",
    "headline": "Houthi missile hits Aramco oil refinery at Jazan",
    "body": ("One Nepali worker was killed and part of the plant was "
             "halted. The Saudi-led coalition struck 50 Houthi targets "
             "in reply, and two ballistic missiles were intercepted "
             "over Riyadh."),
}

LEAD_RIGHT = {
    "eyebrow": "UKRAINE - OVERNIGHT",
    "headline": "Russia sends 155 drones over Ukraine in one night",
    "body": ("Air defences shot down 110, but strikes hit 27 locations "
             "and killed a man in Zaporizhzhia. NATO jets scrambled "
             "over Estonia."),
}

TILES = [
    ("KUWAIT - IRAN", "drone",
     "Two Italians killed in drone attack in Kuwait",
     "Italy confirms two citizens dead. Iran denies targeting "
     "Kuwait; Kuwait summons Iran's ambassador."),
    ("EUROPEAN UNION", "euro",
     "EU budget summit ends with no deal",
     "Leaders fail to agree the 2028-34 budget in Brussels. Macron "
     "calls the planned cuts a strategic mistake."),
    ("GAZA", "crescent",
     "Israeli strikes kill 10 across Gaza",
     "Hospital officials say the dead include senior Hamas figure "
     "Khaled Abu Nada, hit in Deir al-Balah."),
    ("DEFENCE PACT", "shield",
     "Turkiye joins the Mecca defence pact",
     "President Erdogan completes ratification of the defence "
     "agreement with Saudi Arabia and Pakistan."),
    ("DR CONGO", "virus",
     "Ebola cases pass 12,000 in Congo",
     "The health ministry counts 12,021 infections and 5,904 deaths. "
     "Fighting in Ituri is forcing response teams out."),
    ("INDONESIA", "mine",
     "Mine flood toll rises to 13 dead",
     "Thirteen miners are still missing after flooding at an illegal "
     "gold mine, as rescue efforts are stepped up."),
    ("PAKISTAN", "building",
     "Karachi collapse toll reaches seven",
     "Rescuers pull more bodies from the Baloch Colony rubble on "
     "Friday; 14 people are still missing."),
    ("NEW ZEALAND", "ballot",
     "Final count leaves parliament deadlocked",
     "The ruling coalition holds exactly half the seats - 65 of 130 - "
     "in the completed election count."),
    ("NORTH KOREA", "rocket",
     "Kim vows more nuclear weapons",
     "Pyongyang rejects Trump's latest overture. Seoul sends home six "
     "North Koreans found drifting in a fishing boat."),
]

BOTTOM = [
    ("UNITED KINGDOM",
     "Net migration falls to 77,000",
     "The lowest figure in three decades, new statistics show. A "
     "24-hour Tube strike disrupts London."),
    ("UNITED STATES",
     "Hackers breach Air Force cloud",
     "Intruders broke into the US Air Force's Cloud One service, "
     "people familiar with the matter tell Reuters."),
    ("MYANMAR",
     "Myanmar defies UN court order",
     "The government says it will not comply with the UN court's "
     "genocide order over the Rohingya."),
]

MARKETS_1 = ("MARKETS - Brent crude climbs to $97.71 a barrel, its "
             "first weekly gain in four weeks")
MARKETS_2 = ("Tanker attacks in the Strait of Hormuz lift oil - Gold "
             "steady near $3,565")

SCIENCE = ("SCIENCE - New NASA photos show the huge dent in the "
           "asteroid its spacecraft rammed")

NOTE = "All stories reported on Friday 27 November 2026 - wire reports"

# ---------------------------------------------------------------- helpers


def wrap(draw, text, fnt, width):
    """Greedy word wrap; returns a list of lines that fit `width`."""
    lines, cur = [], ""
    for word in text.split():
        trial = (cur + " " + word).strip()
        if draw.textlength(trial, font=fnt) <= width:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def text_block(draw, xy, text, fnt, fill, width, leading, max_lines=None):
    """Draw wrapped text at xy; returns the y just below the block."""
    x, y = xy
    lines = wrap(draw, text, fnt, width)
    if max_lines is not None:
        lines = lines[:max_lines]
    step = int(fnt.size * leading)
    for line in lines:
        draw.text((x, y), line, font=fnt, fill=fill)
        y += step
    return y


def centered(draw, cx, y, text, fnt, fill):
    w = draw.textlength(text, font=fnt)
    draw.text((cx - w / 2, y), text, font=fnt, fill=fill)


# ---------------------------------------------------------------- icons
# Each icon draws inside the box (x, y, x+44, y+44) in the given colour.


def icon_drone(d, x, y, c):
    cx, cy = x + 22, y + 24
    for dx, dy in ((-13, -11), (13, -11), (-13, 11), (13, 11)):
        d.line([cx, cy, cx + dx, cy + dy], fill=c, width=3)
        d.ellipse([cx + dx - 6, cy + dy - 3, cx + dx + 6, cy + dy + 3],
                  outline=c, width=2)
    d.rounded_rectangle([cx - 8, cy - 6, cx + 8, cy + 6], 3, outline=c,
                        width=3)
    d.ellipse([cx - 2, cy - 2, cx + 2, cy + 2], fill=c)


def icon_euro(d, x, y, c):
    d.ellipse([x + 3, y + 3, x + 41, y + 41], outline=c, width=3)
    fnt = font(26, bold=True)
    w = d.textlength("\u20ac", font=fnt)
    d.text((x + 22 - w / 2, y + 7), "\u20ac", font=fnt, fill=c)


def icon_crescent(d, x, y, c):
    d.ellipse([x + 8, y + 6, x + 38, y + 36], fill=c)
    d.ellipse([x + 17, y + 3, x + 44, y + 33], fill=PANEL)
    sx, sy = x + 33, y + 33
    d.polygon([(sx, sy - 6), (sx + 2, sy - 2), (sx + 6, sy - 2),
               (sx + 3, sy + 1), (sx + 4, sy + 5), (sx, sy + 3),
               (sx - 4, sy + 5), (sx - 3, sy + 1), (sx - 6, sy - 2),
               (sx - 2, sy - 2)], fill=c)


def icon_shield(d, x, y, c):
    d.polygon([(x + 22, y + 4), (x + 38, y + 9), (x + 38, y + 22),
               (x + 30, y + 36), (x + 22, y + 41), (x + 14, y + 36),
               (x + 6, y + 22), (x + 6, y + 9)], outline=c, width=3)
    d.polygon([(x + 22, y + 13), (x + 24.5, y + 19), (x + 31, y + 19),
               (x + 26, y + 23), (x + 27.5, y + 29), (x + 22, y + 26),
               (x + 16.5, y + 29), (x + 18, y + 23), (x + 13, y + 19),
               (x + 19.5, y + 19)], fill=c)


def icon_virus(d, x, y, c):
    cx, cy = x + 22, y + 22
    for ang in range(0, 360, 45):
        import math
        rad = math.radians(ang)
        x2 = cx + 15 * math.cos(rad)
        y2 = cy + 15 * math.sin(rad)
        x3 = cx + 20 * math.cos(rad)
        y3 = cy + 20 * math.sin(rad)
        d.line([x2, y2, x3, y3], fill=c, width=3)
        d.ellipse([x3 - 3, y3 - 3, x3 + 3, y3 + 3], fill=c)
    d.ellipse([cx - 12, cy - 12, cx + 12, cy + 12], outline=c, width=3)
    d.ellipse([cx - 3, cy - 4, cx + 1, cy], fill=c)
    d.ellipse([cx + 3, cy + 2, cx + 7, cy + 6], fill=c)


def icon_mine(d, x, y, c):
    d.polygon([(x + 4, y + 34), (x + 17, y + 12), (x + 25, y + 22),
               (x + 31, y + 14), (x + 40, y + 34)], outline=c, width=3)
    for i, wy in enumerate((37, 41)):
        pts = []
        for px in range(x + 4, x + 41, 4):
            import math
            pts.append((px, y + wy + 2 * math.sin((px + i * 5) / 4.0)))
        d.line(pts, fill=c, width=2)


def icon_building(d, x, y, c):
    d.rectangle([x + 10, y + 5, x + 34, y + 40], outline=c, width=3)
    for wy in (12, 20, 28):
        d.rectangle([x + 16, y + wy, x + 21, y + wy + 4], fill=c)
        d.rectangle([x + 25, y + wy, x + 30, y + wy + 4], fill=c)
    crack = [(x + 24, y + 5), (x + 20, y + 14), (x + 26, y + 22),
             (x + 21, y + 31), (x + 25, y + 40)]
    d.line(crack, fill=RED, width=2)


def icon_ballot(d, x, y, c):
    d.rectangle([x + 7, y + 20, x + 37, y + 40], outline=c, width=3)
    d.line([x + 15, y + 27, x + 29, y + 27], fill=c, width=3)
    d.polygon([(x + 16, y + 4), (x + 30, y + 4), (x + 28, y + 20),
               (x + 18, y + 20)], outline=c, width=3)
    d.line([x + 20, y + 12, x + 23, y + 15], fill=c, width=2)
    d.line([x + 23, y + 15, x + 27, y + 9], fill=c, width=2)


def icon_rocket(d, x, y, c):
    d.polygon([(x + 22, y + 3), (x + 29, y + 13), (x + 29, y + 28),
               (x + 15, y + 28), (x + 15, y + 13)], outline=c, width=3)
    d.ellipse([x + 19, y + 11, x + 25, y + 17], outline=c, width=2)
    d.polygon([(x + 15, y + 24), (x + 8, y + 33), (x + 15, y + 33)],
              fill=c)
    d.polygon([(x + 29, y + 24), (x + 36, y + 33), (x + 29, y + 33)],
              fill=c)
    d.polygon([(x + 19, y + 33), (x + 25, y + 33), (x + 22, y + 41)],
              fill=GOLD)


ICONS = {
    "drone": icon_drone,
    "euro": icon_euro,
    "crescent": icon_crescent,
    "shield": icon_shield,
    "virus": icon_virus,
    "mine": icon_mine,
    "building": icon_building,
    "ballot": icon_ballot,
    "rocket": icon_rocket,
}

# ---------------------------------------------------------------- scenes


def scene_refinery(d, x, y, w, h):
    """A flat refinery silhouette: tanks, a flare stack and a flame."""
    base = y + h
    d.rectangle([x, base - 4, x + w, base], fill=INK)
    # storage tanks
    for tx, tw in ((6, 62), (78, 46), (250, 70)):
        d.rectangle([x + tx, base - 30, x + tx + tw, base - 4], fill=INK)
        d.rectangle([x + tx, base - 34, x + tx + tw, base - 30], fill=INK)
    # distillation tower
    d.rectangle([x + 150, base - 54, x + 168, base - 4], fill=INK)
    for ty in range(base - 48, base - 10, 10):
        d.line([x + 144, ty, x + 174, ty], fill=INK, width=3)
    # pipework
    d.line([x + 124, base - 18, x + 150, base - 18], fill=INK, width=5)
    d.line([x + 168, base - 18, x + 250, base - 18], fill=INK, width=5)
    # flare stack with flame
    d.line([x + 330, base - 4, x + 330, base - 56], fill=INK, width=5)
    fx, fy = x + 330, base - 56
    d.polygon([(fx - 7, fy), (fx, fy - 16), (fx + 7, fy)], fill=RED)
    d.polygon([(fx - 3, fy), (fx, fy - 9), (fx + 3, fy)], fill=GOLD)


def scene_drones(d, x, y, w, h):
    """Drone silhouettes and a moon over a dark sky panel."""
    # moon
    d.ellipse([x + w - 62, y + 10, x + w - 22, y + 50], fill=GOLD)
    d.ellipse([x + w - 52, y + 4, x + w - 16, y + 44], fill=NAVY)
    # stars
    for sx, sy in ((18, 14), (60, 30), (110, 10), (150, 36), (205, 16),
                   (250, 30)):
        d.ellipse([x + sx, y + sy, x + sx + 3, y + sy + 3], fill=PALE)
    # drones at three spots
    for dx, dy, s in ((30, 46, 1.0), (140, 66, 0.75), (238, 40, 0.55)):
        cx, cy = x + dx, y + dy
        r = 13 * s
        for ox, oy in ((-r, -r * 0.7), (r, -r * 0.7), (-r, r * 0.7),
                       (r, r * 0.7)):
            d.line([cx, cy, cx + ox, cy + oy], fill=PALE, width=2)
            d.ellipse([cx + ox - 4 * s, cy + oy - 2 * s, cx + ox + 4 * s,
                       cy + oy + 2 * s], outline=PALE, width=2)
        d.rounded_rectangle([cx - 6 * s, cy - 4 * s, cx + 6 * s,
                             cy + 4 * s], 2, fill=PALE)
    # ground line with rooftops
    base = y + h
    d.line([x, base - 2, x + w, base - 2], fill=NAVY_LINE, width=2)
    for bx, bw, bh in ((8, 44, 16), (66, 30, 10), (180, 52, 14),
                       (300, 40, 11)):
        d.rectangle([x + bx, base - 2 - bh, x + bx + bw, base - 2],
                    fill=NAVY_LINE)


# ---------------------------------------------------------------- layout

MX = 28  # side margin


def masthead(d):
    centered(d, W / 2, 14, "ONE DAY - ONE IMAGE - THE WHOLE WORLD",
             F_KICKER, RED)
    centered(d, W / 2, 36, "THE WORLD TODAY", F_TITLE, INK)
    d.line([MX, 108, W - MX, 108], fill=INK, width=3)
    d.line([MX, 113, W - MX, 113], fill=RED, width=2)
    # date band
    d.rectangle([MX, 122, W - MX, 158], fill=NAVY)
    d.text((MX + 16, 128), "FRIDAY - 27 NOVEMBER 2026", font=F_DATE,
           fill=WHITE)
    right = "THE DAY IN ONE IMAGE"
    rw = d.textlength(right, font=F_DATE_R)
    d.text((W - MX - 16 - rw, 133), right, font=F_DATE_R, fill=GOLD)


def lead_panels(d):
    top, bottom = 170, 420
    # left panel: the lead story, light
    lx, lw = MX, 566
    d.rectangle([lx, top, lx + lw, bottom], fill=PANEL, outline=RULE)
    d.rectangle([lx, top, lx + lw, top + 6], fill=RED)
    d.text((lx + 16, top + 14), LEAD_LEFT["eyebrow"], font=F_EYE, fill=RED)
    y = text_block(d, (lx + 16, top + 38), LEAD_LEFT["headline"],
                   F_LEAD_H, INK, lw - 32, 1.12, max_lines=3)
    text_block(d, (lx + 16, y + 6), LEAD_LEFT["body"], F_LEAD_B,
               INK, lw - 32, 1.3)
    scene_refinery(d, lx + 90, bottom - 84, lw - 140, 78)
    # right panel: Ukraine, dark
    rx = lx + lw + 14
    rw = W - MX - rx
    d.rectangle([rx, top, rx + rw, bottom], fill=NAVY)
    d.rectangle([rx, top, rx + rw, top + 6], fill=GOLD)
    d.text((rx + 16, top + 14), LEAD_RIGHT["eyebrow"], font=F_EYE,
           fill=GOLD)
    y = text_block(d, (rx + 16, top + 38), LEAD_RIGHT["headline"],
                   F_LEAD_H2, WHITE, rw - 32, 1.12, max_lines=3)
    text_block(d, (rx + 16, y + 6), LEAD_RIGHT["body"], F_LEAD_B,
               PALE, rw - 32, 1.3)
    scene_drones(d, rx + 14, bottom - 84, rw - 28, 78)


def tile(d, x, y, w, h, story):
    region, icon, headline, body = story
    d.rectangle([x, y, x + w, y + h], fill=PANEL, outline=RULE)
    ICONS[icon](d, x + 10, y + 16, INK)
    tx = x + 64
    d.text((tx, y + 8), region, font=F_EYE, fill=RED)
    y2 = text_block(d, (tx, y + 27), headline, F_TILE_H, INK, w - 74,
                    1.12, max_lines=2)
    text_block(d, (tx, y2 + 3), body, F_TILE_B, (52, 58, 66), w - 74,
               1.25, max_lines=3)


def tile_grid(d):
    top = 432
    cols = 3
    gap = 10
    tw = (W - 2 * MX - (cols - 1) * gap) // cols
    th = 114
    for i, story in enumerate(TILES):
        cx = MX + (i % cols) * (tw + gap)
        cy = top + (i // cols) * (th + gap)
        tile(d, cx, cy, tw, th, story)


def bottom_row(d):
    top = 432 + 3 * 114 + 2 * 10 + 10  # 804
    gap = 10
    tw = (W - 2 * MX - 2 * gap) // 3
    for i, (region, headline, body) in enumerate(BOTTOM):
        x = MX + i * (tw + gap)
        d.rectangle([x, top, x + tw, top + 96], fill=PANEL, outline=RULE)
        d.rectangle([x, top, x + tw, top + 4], fill=NAVY)
        d.text((x + 12, top + 10), region, font=F_EYE, fill=RED)
        y = text_block(d, (x + 12, top + 29), headline, F_TILE_H, INK,
                       tw - 24, 1.12, max_lines=1)
        text_block(d, (x + 12, y + 2), body, F_TILE_B, (52, 58, 66),
                   tw - 24, 1.25, max_lines=3)
    return top + 96


def footer(d, top):
    band_y = top + 10
    d.rectangle([MX, band_y, W - MX, band_y + 52], fill=INK)
    for i, line in enumerate((MARKETS_1, MARKETS_2)):
        fnt = F_STRIP if i == 0 else F_FOOT
        fill = WHITE if i == 0 else PALE
        lw = d.textlength(line, font=fnt)
        d.text((W / 2 - lw / 2, band_y + 7 + i * 24), line, font=fnt,
               fill=fill)
    fy = band_y + 66
    d.text((MX, fy), SCIENCE, font=F_FOOT, fill=INK)
    nw = d.textlength(NOTE, font=F_FOOT_S)
    d.text((W - MX - nw, fy + 22), NOTE, font=F_FOOT_S, fill=MUTED)


def build():
    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img)
    masthead(d)
    lead_panels(d)
    tile_grid(d)
    end = bottom_row(d)
    footer(d, end)
    return img


def main():
    img = build()
    out_dir = "/output"
    try:
        os.makedirs(out_dir, exist_ok=True)
        path = os.path.join(out_dir, "entry.png")
        img.save(path, format="PNG")
    except OSError:
        path = os.path.join(HERE, "entry.png")
        img.save(path, format="PNG")
    print("wrote", path)


if __name__ == "__main__":
    main()
