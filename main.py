#!/usr/bin/env python3
"""The World Today - 27 November 2026.

Draws one newspaper-style image summing up the world's news of Friday
27 November 2026 and writes it to /output/entry.png.

Pure Python standard library: the picture is rasterised by the small
engine in this file (a TrueType reader for the bundled DejaVu fonts, a
scanline filler, and a PNG writer on top of zlib). No network, no
clock, no randomness: two runs write the same bytes.
"""

import os
import struct
import zlib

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
BODY_GREY = (52, 58, 66)

HERE = os.path.dirname(os.path.abspath(__file__))

# ---------------------------------------------------------------- canvas


class Canvas:
    """An RGB framebuffer with the drawing primitives the page needs."""

    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.buf = bytearray(bytes(bg) * (w * h))

    def set_px(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.buf[i:i + 3] = bytes(color)

    def blend_px(self, x, y, color, alpha):
        """alpha 0..255: lay color over whatever is already there."""
        if 0 <= x < self.w and 0 <= y < self.h and alpha:
            i = (y * self.w + x) * 3
            if alpha == 255:
                self.buf[i:i + 3] = bytes(color)
            else:
                inv = 255 - alpha
                self.buf[i] = (color[0] * alpha + self.buf[i] * inv) // 255
                self.buf[i + 1] = (color[1] * alpha +
                                   self.buf[i + 1] * inv) // 255
                self.buf[i + 2] = (color[2] * alpha +
                                   self.buf[i + 2] * inv) // 255

    def rect(self, x0, y0, x1, y1, color):
        x0, x1 = max(0, x0), min(self.w - 1, x1)
        y0, y1 = max(0, y0), min(self.h - 1, y1)
        if x0 > x1 or y0 > y1:
            return
        row = bytes(color) * (x1 - x0 + 1)
        for y in range(y0, y1 + 1):
            i = (y * self.w + x0) * 3
            self.buf[i:i + len(row)] = row

    def outline_rect(self, x0, y0, x1, y1, color, width=1):
        self.rect(x0, y0, x1, y0 + width - 1, color)
        self.rect(x0, y1 - width + 1, x1, y1, color)
        self.rect(x0, y0, x0 + width - 1, y1, color)
        self.rect(x1 - width + 1, y0, x1, y1, color)

    def line(self, x0, y0, x1, y1, color, width=1):
        """Bresenham line with a square brush of the given width."""
        r = width // 2
        dx, dy = abs(x1 - x0), -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        while True:
            self.rect(x0 - r, y0 - r, x0 + r, y0 + r, color)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def polyline(self, pts, color, width=1):
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
            self.line(int(ax), int(ay), int(bx), int(by), color, width)

    def fill_polygon(self, pts, color):
        """Scanline fill, even-odd rule (fine for our simple shapes)."""
        ys = [p[1] for p in pts]
        y_lo, y_hi = max(0, int(min(ys))), min(self.h - 1, int(max(ys)))
        n = len(pts)
        for y in range(y_lo, y_hi + 1):
            yc = y + 0.5
            xs = []
            for i in range(n):
                ax, ay = pts[i]
                bx, by = pts[(i + 1) % n]
                if (ay <= yc < by) or (by <= yc < ay):
                    xs.append(ax + (yc - ay) * (bx - ax) / (by - ay))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self.rect(int(xs[i]), y, int(xs[i + 1]), y, color)

    def fill_ellipse(self, x0, y0, x1, y1, color):
        cx, cy = (x0 + x1) / 2.0, (y0 + y1) / 2.0
        rx, ry = (x1 - x0) / 2.0, (y1 - y0) / 2.0
        if rx <= 0 or ry <= 0:
            return
        for y in range(max(0, int(y0)), min(self.h - 1, int(y1)) + 1):
            t = (y + 0.5 - cy) / ry
            if abs(t) > 1:
                continue
            span = rx * (1 - t * t) ** 0.5
            self.rect(int(cx - span), y, int(cx + span), y, color)

    def outline_ellipse(self, x0, y0, x1, y1, color, width=2):
        cx, cy = (x0 + x1) / 2.0, (y0 + y1) / 2.0
        rx, ry = (x1 - x0) / 2.0, (y1 - y0) / 2.0
        steps = max(24, int(2 * 3.14159 * max(rx, ry)))
        prev = None
        for i in range(steps + 1):
            a = 2 * 3.14159 * i / steps
            px = int(cx + rx * _cos(a))
            py = int(cy + ry * _sin(a))
            if prev is not None:
                self.line(prev[0], prev[1], px, py, color, width)
            prev = (px, py)


def _sin(a):
    import math
    return math.sin(a)


def _cos(a):
    import math
    return math.cos(a)


def write_png(path, cv):
    def chunk(tag, data):
        out = struct.pack(">I", len(data)) + tag + data
        out += struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        return out

    raw = bytearray()
    stride = cv.w * 3
    for y in range(cv.h):
        raw.append(0)
        raw += cv.buf[y * stride:(y + 1) * stride]
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0,
                                      0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as fh:
        fh.write(png)


# ---------------------------------------------------------------- fonts
# A small TrueType reader: cmap (format 4), glyf outlines (simple and
# composite), hmtx advances. Glyphs are rasterised at 4x and averaged
# down, which gives four levels of grey on the edges.


def _u16(b, o):
    return (b[o] << 8) | b[o + 1]


def _i16(b, o):
    v = _u16(b, o)
    return v - 65536 if v >= 32768 else v


def _u32(b, o):
    return (b[o] << 24) | (b[o + 1] << 16) | (b[o + 2] << 8) | b[o + 3]


class TTF:
    def __init__(self, path):
        with open(path, "rb") as fh:
            self.data = fh.read()
        b = self.data
        tables = {}
        for i in range(_u16(b, 4)):
            o = 12 + i * 16
            tables[b[o:o + 4].decode("latin1")] = _u32(b, o + 8)
        self.tables = tables
        head = tables["head"]
        self.upem = _u16(b, head + 18)
        self.loc_format = _i16(b, head + 50)
        hhea = tables["hhea"]
        self.ascender = _i16(b, hhea + 4)
        self.num_h = _u16(b, hhea + 34)
        self.num_glyphs = _u16(b, tables["maxp"] + 4)
        self._adv = {}
        self._cmap = self._read_cmap()
        self._glyph_cache = {}
        self._mask_cache = {}

    def _read_cmap(self):
        b, base = self.data, self.tables["cmap"]
        chosen = None
        for i in range(_u16(b, base + 2)):
            platform = _u16(b, base + 4 + i * 8)
            offset = _u32(b, base + 4 + i * 8 + 4)
            if _u16(b, base + offset) == 4 and platform in (3, 0):
                chosen = base + offset
                if platform == 3:
                    break
        if chosen is None:
            raise ValueError("no format 4 cmap")
        seg_x2 = _u16(b, chosen + 6)
        n = seg_x2 // 2
        end_o = chosen + 14
        start_o = end_o + seg_x2 + 2
        delta_o = start_o + seg_x2
        range_o = delta_o + seg_x2
        segs = []
        for i in range(n):
            segs.append((_u16(b, start_o + i * 2),
                         _u16(b, end_o + i * 2),
                         _i16(b, delta_o + i * 2),
                         _u16(b, range_o + i * 2),
                         range_o + i * 2))
        return segs

    def glyph_id(self, code):
        b = self.data
        for start, end, delta, roff, roff_addr in self._cmap:
            if start <= code <= end:
                if roff == 0:
                    return (code + delta) % 65536
                addr = roff_addr + roff + 2 * (code - start)
                gid = _u16(b, addr)
                return (gid + delta) % 65536 if gid else 0
        return 0

    def advance(self, gid):
        if gid not in self._adv:
            hmtx = self.tables["hmtx"]
            idx = min(gid, self.num_h - 1)
            self._adv[gid] = _u16(self.data, hmtx + idx * 4)
        return self._adv[gid]

    def _loca(self, gid):
        b, base = self.data, self.tables["loca"]
        if self.loc_format == 0:
            return (_u16(b, base + gid * 2) * 2,
                    _u16(b, base + (gid + 1) * 2) * 2)
        return (_u32(b, base + gid * 4), _u32(b, base + (gid + 1) * 4))

    def outline(self, gid):
        """Return (contours, x_min, y_max); contours are point lists of
        (x, y, on_curve) in font units, y up."""
        if gid in self._glyph_cache:
            return self._glyph_cache[gid]
        b = self.data
        start, end = self._loca(gid)
        result = ([], 0, 0)
        if start != end:
            o = self.tables["glyf"] + start
            n_contours = _i16(b, o)
            x_min, y_max = _i16(b, o + 2), _i16(b, o + 8)
            if n_contours >= 0:
                result = (self._simple(o, n_contours), x_min, y_max)
            else:
                contours = []
                p = o + 10
                while True:
                    flags = _u16(b, p)
                    comp_gid = _u16(b, p + 2)
                    p += 4
                    if flags & 0x0001:
                        dx, dy = _i16(b, p), _i16(b, p + 2)
                        p += 4
                    else:
                        dx, dy = b[p] - 256 if b[p] > 127 else b[p], \
                            b[p + 1] - 256 if b[p + 1] > 127 else b[p + 1]
                        p += 2
                    scale = 1.0
                    if flags & 0x0008:
                        scale = _i16(b, p) / 16384.0
                        p += 2
                    elif flags & 0x0040:
                        p += 4
                    elif flags & 0x0080:
                        p += 8
                    sub, _, _ = self.outline(comp_gid)
                    for contour in sub:
                        contours.append([(x * scale + dx, y * scale + dy,
                                          on) for x, y, on in contour])
                    if not flags & 0x0020:
                        break
                result = (contours, x_min, y_max)
        self._glyph_cache[gid] = result
        return result

    def _simple(self, o, n_contours):
        b = self.data
        ends = [_u16(b, o + 10 + i * 2) for i in range(n_contours)]
        total = ends[-1] + 1 if ends else 0
        p = o + 10 + n_contours * 2
        instr = _u16(b, p)
        p += 2 + instr
        flags = []
        while len(flags) < total:
            f = b[p]
            p += 1
            flags.append(f)
            if f & 0x08:
                rep = b[p]
                p += 1
                flags.extend([f] * rep)
        xs, x = [], 0
        for f in flags:
            if f & 0x02:
                d = b[p]
                p += 1
                x += d if f & 0x10 else -d
            elif not f & 0x10:
                x += _i16(b, p)
                p += 2
            xs.append(x)
        ys, y = [], 0
        for f in flags:
            if f & 0x04:
                d = b[p]
                p += 1
                y += d if f & 0x20 else -d
            elif not f & 0x20:
                y += _i16(b, p)
                p += 2
            ys.append(y)
        contours, idx = [], 0
        for end in ends:
            pts = []
            for j in range(idx, end + 1):
                pts.append((xs[j], ys[j], bool(flags[j] & 0x01)))
            contours.append(pts)
            idx = end + 1
        return contours

    def glyph_mask(self, gid, size):
        """(alpha bytearray, w, h, x_off, y_off): the glyph rasterised
        at `size`; the mask's own frame starts at the glyph's x_min, so
        it is stamped at pen + x_off, baseline - y_off (floats, in
        final pixels)."""
        key = (gid, size)
        if key in self._mask_cache:
            return self._mask_cache[key]
        ss = 4
        scale = size * ss / self.upem
        contours, x_min, y_max = self.outline(gid)
        polys = []
        for contour in contours:
            pts = _flatten(contour)
            polys.append([((x - x_min) * scale, (y_max - y) * scale)
                          for x, y in pts])
        polys = [p for p in polys if p]
        if not polys:
            out = (bytearray(), 0, 0, 0.0, 0.0)
            self._mask_cache[key] = out
            return out
        xs = [p[0] for poly in polys for p in poly]
        ys = [p[1] for poly in polys for p in poly]
        w = int(max(xs)) + 2
        h = int(max(ys)) + 2
        mask = bytearray(w * h)
        for yy in range(h):
            yc = yy + 0.5
            nodes = []
            for poly in polys:
                for i in range(len(poly)):
                    ax, ay = poly[i]
                    bx, by = poly[(i + 1) % len(poly)]
                    if ay == by:
                        continue
                    if (ay <= yc < by) or (by <= yc < ay):
                        t = (yc - ay) / (by - ay)
                        nodes.append((ax + t * (bx - ax),
                                      1 if by > ay else -1))
            nodes.sort()
            winding = 0
            for i in range(len(nodes) - 1):
                winding += nodes[i][1]
                if winding != 0:
                    xa = int(nodes[i][0])
                    xb = int(nodes[i + 1][0])
                    for xx in range(max(0, xa), min(w, xb)):
                        mask[yy * w + xx] = 255
        # average the supersample down to final size
        ow, oh = (w + ss - 1) // ss, (h + ss - 1) // ss
        small = bytearray(ow * oh)
        for yy in range(oh):
            for xx in range(ow):
                tot = 0
                for dy in range(ss):
                    for dx in range(ss):
                        sx, sy = xx * ss + dx, yy * ss + dy
                        if sx < w and sy < h:
                            tot += mask[sy * w + sx]
                small[yy * ow + xx] = tot // (ss * ss)
        x_off = x_min * size / self.upem
        y_off = y_max * size / self.upem
        out = (small, ow, oh, x_off, y_off)
        self._mask_cache[key] = out
        return out


def _flatten(contour):
    """Turn a TrueType contour (with off-curve control points) into a
    plain polygon of (x, y) points."""
    pts = list(contour)
    if not pts:
        return []
    # start on an on-curve point
    if pts[0][2]:
        start = pts[0]
        rest = pts[1:]
    elif pts[-1][2]:
        start = pts[-1]
        rest = pts[:-1]
    else:
        start = ((pts[0][0] + pts[-1][0]) / 2,
                 (pts[0][1] + pts[-1][1]) / 2, True)
        rest = pts
    seq = [start] + rest
    out = [(start[0], start[1])]
    i = 1
    while i < len(seq):
        x, y, on = seq[i]
        if on:
            out.append((x, y))
            i += 1
        else:
            nx, ny, non = seq[(i + 1) % len(seq)]
            if not non:
                nx, ny = (x + nx) / 2, (y + ny) / 2
            cx0, cy0 = out[-1]
            for step in range(1, 7):
                t = step / 6.0
                mt = 1 - t
                out.append((mt * mt * cx0 + 2 * mt * t * x + t * t * nx,
                            mt * mt * cy0 + 2 * mt * t * y + t * t * ny))
            i += 1
    return out


_FONTS = {}


def get_font(bold=False):
    key = "bold" if bold else "regular"
    if key not in _FONTS:
        name = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
        paths = [os.path.join(HERE, "fonts", name),
                 "/usr/share/fonts/truetype/dejavu/" + name]
        for path in paths:
            if os.path.exists(path):
                _FONTS[key] = TTF(path)
                break
    return _FONTS[key]


class FS:
    """A font at a size: bold flag + pixel size."""

    def __init__(self, size, bold=False):
        self.size = size
        self.bold = bold

    @property
    def ttf(self):
        return get_font(self.bold)


F_KICKER = FS(15, bold=True)
F_TITLE = FS(63, bold=True)
F_DATE = FS(25, bold=True)
F_DATE_R = FS(15, bold=True)
F_EYE = FS(14, bold=True)
F_LEAD_H = FS(31, bold=True)
F_LEAD_H2 = FS(27, bold=True)
F_LEAD_B = FS(15)
F_TILE_H = FS(16, bold=True)
F_TILE_B = FS(12)
F_STRIP = FS(16, bold=True)
F_FOOT = FS(14, bold=True)
F_FOOT_S = FS(12)


def text_width(text, fs):
    ttf = fs.ttf
    scale = fs.size / ttf.upem
    return sum(ttf.advance(ttf.glyph_id(ord(ch))) for ch in text) * scale


def draw_text(cv, x, y, text, fs, color):
    """Draw text with (x, y) at the top of the font's ascender line,
    like PIL's default anchor."""
    ttf = fs.ttf
    scale = fs.size / ttf.upem
    baseline = y + ttf.ascender * scale
    pen = float(x)
    for ch in text:
        gid = ttf.glyph_id(ord(ch))
        mask, w, h, x_off, y_off = ttf.glyph_mask(gid, fs.size)
        base_x = int(pen + x_off + 0.5)
        base_y = int(baseline - y_off + 0.5)
        for yy in range(h):
            for xx in range(w):
                a = mask[yy * w + xx]
                if a:
                    cv.blend_px(base_x + xx, base_y + yy, color, a)
        pen += ttf.advance(gid) * scale
    return pen


def wrap(text, fs, width):
    lines, cur = [], ""
    for word in text.split():
        trial = (cur + " " + word).strip()
        if text_width(trial, fs) <= width:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def text_block(cv, xy, text, fs, fill, width, leading, max_lines=None):
    x, y = xy
    lines = wrap(text, fs, width)
    if max_lines is not None:
        lines = lines[:max_lines]
    step = int(fs.size * leading)
    for line in lines:
        draw_text(cv, x, y, line, fs, fill)
        y += step
    return y


def centered(cv, cx, y, text, fs, fill):
    w = text_width(text, fs)
    draw_text(cv, int(cx - w / 2), y, text, fs, fill)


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

# ---------------------------------------------------------------- icons
# Each icon draws inside the box (x, y, x+44, y+44) in the given colour.


def _closed(cv, pts, color, width):
    cv.polyline(list(pts) + [pts[0]], color, width)


def icon_drone(cv, x, y, c):
    cx, cy = x + 22, y + 24
    for dx, dy in ((-13, -11), (13, -11), (-13, 11), (13, 11)):
        cv.line(cx, cy, cx + dx, cy + dy, c, 3)
        cv.outline_ellipse(cx + dx - 6, cy + dy - 3, cx + dx + 6,
                           cy + dy + 3, c, 2)
    cv.outline_rect(cx - 8, cy - 6, cx + 8, cy + 6, c, 3)
    cv.fill_ellipse(cx - 2, cy - 2, cx + 2, cy + 2, c)


def icon_euro(cv, x, y, c):
    cv.outline_ellipse(x + 3, y + 3, x + 41, y + 41, c, 3)
    fnt = FS(26, bold=True)
    w = text_width("€", fnt)
    draw_text(cv, int(x + 22 - w / 2), y + 7, "€", fnt, c)


def icon_crescent(cv, x, y, c):
    cv.fill_ellipse(x + 8, y + 6, x + 38, y + 36, c)
    cv.fill_ellipse(x + 17, y + 3, x + 44, y + 33, PANEL)
    sx, sy = x + 33, y + 33
    cv.fill_polygon([(sx, sy - 6), (sx + 2, sy - 2), (sx + 6, sy - 2),
                     (sx + 3, sy + 1), (sx + 4, sy + 5), (sx, sy + 3),
                     (sx - 4, sy + 5), (sx - 3, sy + 1), (sx - 6, sy - 2),
                     (sx - 2, sy - 2)], c)


def icon_shield(cv, x, y, c):
    _closed(cv, [(x + 22, y + 4), (x + 38, y + 9), (x + 38, y + 22),
                 (x + 30, y + 36), (x + 22, y + 41), (x + 14, y + 36),
                 (x + 6, y + 22), (x + 6, y + 9)], c, 3)
    cv.fill_polygon([(x + 22, y + 13), (x + 24.5, y + 19),
                     (x + 31, y + 19), (x + 26, y + 23),
                     (x + 27.5, y + 29), (x + 22, y + 26),
                     (x + 16.5, y + 29), (x + 18, y + 23),
                     (x + 13, y + 19), (x + 19.5, y + 19)], c)


def icon_virus(cv, x, y, c):
    import math
    cx, cy = x + 22, y + 22
    for ang in range(0, 360, 45):
        rad = math.radians(ang)
        x2 = cx + 15 * math.cos(rad)
        y2 = cy + 15 * math.sin(rad)
        x3 = cx + 20 * math.cos(rad)
        y3 = cy + 20 * math.sin(rad)
        cv.line(int(x2), int(y2), int(x3), int(y3), c, 3)
        cv.fill_ellipse(int(x3 - 3), int(y3 - 3), int(x3 + 3),
                        int(y3 + 3), c)
    cv.outline_ellipse(cx - 12, cy - 12, cx + 12, cy + 12, c, 3)
    cv.fill_ellipse(cx - 3, cy - 4, cx + 1, cy, c)
    cv.fill_ellipse(cx + 3, cy + 2, cx + 7, cy + 6, c)


def icon_mine(cv, x, y, c):
    import math
    _closed(cv, [(x + 4, y + 34), (x + 17, y + 12), (x + 25, y + 22),
                 (x + 31, y + 14), (x + 40, y + 34)], c, 3)
    for i, wy in enumerate((37, 41)):
        pts = []
        for px in range(x + 4, x + 41, 4):
            pts.append((px, y + wy + 2 * math.sin((px + i * 5) / 4.0)))
        cv.polyline(pts, c, 2)


def icon_building(cv, x, y, c):
    cv.outline_rect(x + 10, y + 5, x + 34, y + 40, c, 3)
    for wy in (12, 20, 28):
        cv.rect(x + 16, y + wy, x + 21, y + wy + 4, c)
        cv.rect(x + 25, y + wy, x + 30, y + wy + 4, c)
    crack = [(x + 24, y + 5), (x + 20, y + 14), (x + 26, y + 22),
             (x + 21, y + 31), (x + 25, y + 40)]
    cv.polyline(crack, RED, 2)


def icon_ballot(cv, x, y, c):
    cv.outline_rect(x + 7, y + 20, x + 37, y + 40, c, 3)
    cv.line(x + 15, y + 27, x + 29, y + 27, c, 3)
    _closed(cv, [(x + 16, y + 4), (x + 30, y + 4), (x + 28, y + 20),
                 (x + 18, y + 20)], c, 3)
    cv.line(x + 20, y + 12, x + 23, y + 15, c, 2)
    cv.line(x + 23, y + 15, x + 27, y + 9, c, 2)


def icon_rocket(cv, x, y, c):
    _closed(cv, [(x + 22, y + 3), (x + 29, y + 13), (x + 29, y + 28),
                 (x + 15, y + 28), (x + 15, y + 13)], c, 3)
    cv.outline_ellipse(x + 19, y + 11, x + 25, y + 17, c, 2)
    cv.fill_polygon([(x + 15, y + 24), (x + 8, y + 33), (x + 15, y + 33)],
                    c)
    cv.fill_polygon([(x + 29, y + 24), (x + 36, y + 33),
                     (x + 29, y + 33)], c)
    cv.fill_polygon([(x + 19, y + 33), (x + 25, y + 33), (x + 22, y + 41)],
                    GOLD)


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


def scene_refinery(cv, x, y, w, h):
    """A flat refinery silhouette: tanks, a flare stack and a flame."""
    base = y + h
    cv.rect(x, base - 4, x + w, base, INK)
    for tx, tw in ((6, 62), (78, 46), (250, 70)):
        cv.rect(x + tx, base - 30, x + tx + tw, base - 4, INK)
        cv.rect(x + tx, base - 34, x + tx + tw, base - 30, INK)
    cv.rect(x + 150, base - 54, x + 168, base - 4, INK)
    for ty in range(base - 48, base - 10, 10):
        cv.line(x + 144, ty, x + 174, ty, INK, 3)
    cv.line(x + 124, base - 18, x + 150, base - 18, INK, 5)
    cv.line(x + 168, base - 18, x + 250, base - 18, INK, 5)
    cv.line(x + 330, base - 4, x + 330, base - 56, INK, 5)
    fx, fy = x + 330, base - 56
    cv.fill_polygon([(fx - 7, fy), (fx, fy - 16), (fx + 7, fy)], RED)
    cv.fill_polygon([(fx - 3, fy), (fx, fy - 9), (fx + 3, fy)], GOLD)


def scene_drones(cv, x, y, w, h):
    """Drone silhouettes and a moon over a dark sky panel."""
    cv.fill_ellipse(x + w - 62, y + 10, x + w - 22, y + 50, GOLD)
    cv.fill_ellipse(x + w - 52, y + 4, x + w - 16, y + 44, NAVY)
    for sx, sy in ((18, 14), (60, 30), (110, 10), (150, 36), (205, 16),
                   (250, 30)):
        cv.fill_ellipse(x + sx, y + sy, x + sx + 3, y + sy + 3, PALE)
    for dx, dy, s in ((30, 46, 1.0), (140, 66, 0.75), (238, 40, 0.55)):
        cx, cy = x + dx, y + dy
        r = 13 * s
        for ox, oy in ((-r, -r * 0.7), (r, -r * 0.7), (-r, r * 0.7),
                       (r, r * 0.7)):
            cv.line(int(cx), int(cy), int(cx + ox), int(cy + oy), PALE, 2)
            cv.outline_ellipse(int(cx + ox - 4 * s), int(cy + oy - 2 * s),
                               int(cx + ox + 4 * s), int(cy + oy + 2 * s),
                               PALE, 2)
        cv.rect(int(cx - 6 * s), int(cy - 4 * s), int(cx + 6 * s),
                int(cy + 4 * s), PALE)
    base = y + h
    cv.line(x, base - 2, x + w, base - 2, NAVY_LINE, 2)
    for bx, bw, bh in ((8, 44, 16), (66, 30, 10), (180, 52, 14),
                       (300, 40, 11)):
        cv.rect(x + bx, base - 2 - bh, x + bx + bw, base - 2, NAVY_LINE)


# ---------------------------------------------------------------- layout

MX = 28  # side margin


def masthead(cv):
    centered(cv, W / 2, 14, "ONE DAY - ONE IMAGE - THE WHOLE WORLD",
             F_KICKER, RED)
    centered(cv, W / 2, 36, "THE WORLD TODAY", F_TITLE, INK)
    cv.line(MX, 108, W - MX, 108, INK, 3)
    cv.line(MX, 113, W - MX, 113, RED, 2)
    cv.rect(MX, 122, W - MX, 158, NAVY)
    draw_text(cv, MX + 16, 128, "FRIDAY - 27 NOVEMBER 2026", F_DATE,
              WHITE)
    right = "THE DAY IN ONE IMAGE"
    rw = text_width(right, F_DATE_R)
    draw_text(cv, int(W - MX - 16 - rw), 133, right, F_DATE_R, GOLD)


def panel(cv, x, y, w, h, fill):
    cv.rect(x, y, x + w, y + h, fill)
    cv.outline_rect(x, y, x + w, y + h, RULE, 1)


def lead_panels(cv):
    top, bottom = 170, 420
    lx, lw = MX, 566
    panel(cv, lx, top, lw, bottom - top, PANEL)
    cv.rect(lx, top, lx + lw, top + 6, RED)
    draw_text(cv, lx + 16, top + 14, LEAD_LEFT["eyebrow"], F_EYE, RED)
    y = text_block(cv, (lx + 16, top + 38), LEAD_LEFT["headline"],
                   F_LEAD_H, INK, lw - 32, 1.12, max_lines=3)
    text_block(cv, (lx + 16, y + 6), LEAD_LEFT["body"], F_LEAD_B,
               INK, lw - 32, 1.3)
    scene_refinery(cv, lx + 90, bottom - 84, lw - 140, 78)
    rx = lx + lw + 14
    rw = W - MX - rx
    cv.rect(rx, top, rx + rw, bottom, NAVY)
    cv.rect(rx, top, rx + rw, top + 6, GOLD)
    draw_text(cv, rx + 16, top + 14, LEAD_RIGHT["eyebrow"], F_EYE, GOLD)
    y = text_block(cv, (rx + 16, top + 38), LEAD_RIGHT["headline"],
                   F_LEAD_H2, WHITE, rw - 32, 1.12, max_lines=3)
    text_block(cv, (rx + 16, y + 6), LEAD_RIGHT["body"], F_LEAD_B,
               PALE, rw - 32, 1.3)
    scene_drones(cv, rx + 14, bottom - 84, rw - 28, 78)


def tile(cv, x, y, w, h, story):
    region, icon, headline, body = story
    panel(cv, x, y, w, h, PANEL)
    ICONS[icon](cv, x + 10, y + 16, INK)
    tx = x + 64
    draw_text(cv, tx, y + 8, region, F_EYE, RED)
    y2 = text_block(cv, (tx, y + 27), headline, F_TILE_H, INK, w - 74,
                    1.12, max_lines=2)
    text_block(cv, (tx, y2 + 3), body, F_TILE_B, BODY_GREY, w - 74,
               1.25, max_lines=3)


def tile_grid(cv):
    top = 432
    cols = 3
    gap = 10
    tw = (W - 2 * MX - (cols - 1) * gap) // cols
    th = 114
    for i, story in enumerate(TILES):
        cx = MX + (i % cols) * (tw + gap)
        cy = top + (i // cols) * (th + gap)
        tile(cv, cx, cy, tw, th, story)


def bottom_row(cv):
    top = 432 + 3 * 114 + 2 * 10 + 10  # 804
    gap = 10
    tw = (W - 2 * MX - 2 * gap) // 3
    for i, (region, headline, body) in enumerate(BOTTOM):
        x = MX + i * (tw + gap)
        panel(cv, x, top, tw, 96, PANEL)
        cv.rect(x, top, x + tw, top + 4, NAVY)
        draw_text(cv, x + 12, top + 10, region, F_EYE, RED)
        y = text_block(cv, (x + 12, top + 29), headline, F_TILE_H, INK,
                       tw - 24, 1.12, max_lines=1)
        text_block(cv, (x + 12, y + 2), body, F_TILE_B, BODY_GREY,
                   tw - 24, 1.25, max_lines=3)
    return top + 96


def footer(cv, top):
    band_y = top + 10
    cv.rect(MX, band_y, W - MX, band_y + 52, INK)
    for i, line in enumerate((MARKETS_1, MARKETS_2)):
        fnt = F_STRIP if i == 0 else F_FOOT
        fill = WHITE if i == 0 else PALE
        lw = text_width(line, fnt)
        draw_text(cv, int(W / 2 - lw / 2), band_y + 7 + i * 24, line,
                  fnt, fill)
    fy = band_y + 66
    draw_text(cv, MX, fy, SCIENCE, F_FOOT, INK)
    nw = text_width(NOTE, F_FOOT_S)
    draw_text(cv, int(W - MX - nw), fy + 22, NOTE, F_FOOT_S, MUTED)


def build():
    cv = Canvas(W, H, PAPER)
    masthead(cv)
    lead_panels(cv)
    tile_grid(cv)
    end = bottom_row(cv)
    footer(cv, end)
    return cv


def main():
    cv = build()
    try:
        os.makedirs("/output", exist_ok=True)
        path = "/output/entry.png"
        write_png(path, cv)
    except OSError:
        path = os.path.join(HERE, "entry.png")
        write_png(path, cv)
    print("wrote", path)


if __name__ == "__main__":
    main()
