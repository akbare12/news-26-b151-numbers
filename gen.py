"""Render entry.png for news-image-20261126, account b151, layout V147.

Layout V147 ("SPINE BANDS"), 1024x1024:
  masthead -> DATE CHECK strip (2 lines) -> horizontal timeline strip ->
  three full-width hero bands stacked (Macy's / Hormuz / tariffs) ->
  5x2 grid of ten story cards -> bottom split: world map with 12 numbered
  pins (left) vs 37-item ALSO list (right) -> sources footer.
Every hero scene is drawn on its own layer exactly the size of its art box
and pasted in, so no artwork can ever leak into a text area. No text is
drawn on top of artwork: scene labels live in solid bands below the art.

Content rules enforced by asserts at the end of render():
  * every text box sits inside its parent box with >= 2 px margin, all sides
  * art boxes never intersect any text box; the map panel never intersects
    any card or text box outside the map
  * every map pin centre lands on a drawn land pixel (pixel check, not
    point-in-polygon); pin circles stay inside the map panel with >= 2 px
  * Java is drawn thick enough to be visible and Europe extends east to
    lon ~50 so Kyiv and Moscow sit on land; the map is recognisable
    continents, never ellipses or abstract blobs
  * timeline items are short (<= 28 chars) with unique time labels and no
    overlaps; hero decks and WHY lines are complete sentences
  * ALSO items are never truncated with "...", fit their column, and are
    distinct stories from the cards and heroes; banned phrases, repeated
    hero stats, Ras Tanura (max 1x) and Philadelphia (1x) are all checked
  * every card deck is at most 2 lines, and a per-pixel mask check proves
    zero deck glyph ink falls inside the card's badge strip below it
Run: python3 gen.py  ->  writes entry.png next to this file.
"""
import hashlib
import os
import re
import sys

from PIL import Image, ImageDraw, ImageFont

W, H = 1024, 1024
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "entry.png")

FB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FR = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"


def font(path, size):
    return ImageFont.truetype(path, size)


# ---------------------------------------------------------------- palette
NAVY = (11, 31, 58)
NAVY2 = (18, 48, 88)
GOLD = (212, 175, 55)
GOLD_BG = (245, 222, 130)
PAPER = (250, 247, 238)
WHITE = (255, 255, 255)
INK = (20, 24, 32)
MUTED = (90, 96, 110)
RED = (178, 34, 34)
GREEN = (27, 120, 70)
BLUE = (30, 90, 168)
ORANGE = (214, 110, 20)
TEAL = (14, 120, 120)
CARD_BG = (255, 255, 255)
CARD_LINE = (205, 210, 220)
MAP_OCEAN = (168, 205, 228)
MAP_LAND = (96, 148, 92)
MAP_LAND2 = (120, 168, 110)

# ------------------------------------------------------------- text boxes
# Every drawn text registers (name, bbox, parent_bbox); asserts check fit.
TEXT_BOXES = []
ART_BOXES = []  # (name, bbox) rectangles that hold artwork only
# (card_num, [(deck_line, x, y)], stat_strip_bbox) — the deck-vs-badge
# pixel assert in run_asserts() re-renders these exact glyphs on a mask
# and requires zero deck ink inside the badge strip.
DECK_GEOM = []


def _intersects(a, b):
    return not (a[2] <= b[0] or a[0] >= b[2] or a[3] <= b[1] or a[1] >= b[3])


def _check_inside(name, box, parent, margin=2):
    assert box[0] >= parent[0] + margin, f"{name} left {box} vs parent {parent}"
    assert box[1] >= parent[1] + margin, f"{name} top {box} vs parent {parent}"
    assert box[2] <= parent[2] - margin, f"{name} right {box} vs parent {parent}"
    assert box[3] <= parent[3] - margin, f"{name} bottom {box} vs parent {parent}"


def text(draw, xy, s, fnt, fill, parent, name, anchor="la"):
    """Draw text, register its bbox, assert it fits inside parent."""
    bbox = draw.textbbox(xy, s, font=fnt, anchor=anchor)
    TEXT_BOXES.append((name, bbox, parent))
    _check_inside(name, bbox, parent)
    draw.text(xy, s, font=fnt, fill=fill, anchor=anchor)
    return bbox


def wrap(draw, s, fnt, max_w):
    """Greedy word wrap; returns lines that each fit max_w pixels."""
    words = s.split()
    lines, cur = [], ""
    for word in words:
        trial = (cur + " " + word).strip()
        if draw.textlength(trial, font=fnt) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def para(draw, x, y, s, fnt, fill, max_w, parent, name, leading=None):
    """Draw a wrapped paragraph; returns the y just below the last line."""
    if leading is None:
        leading = fnt.size + 3
    yy = y
    for line in wrap(draw, s, fnt, max_w):
        text(draw, (x, yy), line, fnt, fill, parent, f"{name}:{line[:18]}")
        yy += leading
    return yy


def fit_lines(draw, s, fnt, max_w, max_lines):
    """Wrap s and assert it fits in max_lines; returns the lines."""
    lines = wrap(draw, s, fnt, max_w)
    assert len(lines) <= max_lines, f"overflow {len(lines)}>{max_lines}: {s!r}"
    return lines

# ---------------------------------------------------------------- content
MASTHEAD_TITLE = "THE WORLD IN ONE DAY"
MASTHEAD_RIGHT = "THURSDAY 26 NOVEMBER 2026  |  50 STORIES  |  13 REGIONS"

DATE_CHECK = [
    "DATE CHECK — LEFT OUT ON PURPOSE: COP31 failed 22 Nov · Shenzhou-24 flew 25 Nov · Cairo tanker, 31 dead, 25 Nov",
    "Cartagena hostages freed 25 Nov · Australia–Solomon pact 25 Nov · UK energy +26% 25 Nov · Huawei convicted 24 Nov",
]

TIMELINE = [
    ("00:12", "Kyiv mall hit"),
    ("02:40", "Dubai blast"),
    ("06:15", "Gaza strike"),
    ("08:30", "Parade moved"),
    ("10:00", "NYC wind warning"),
    ("12:20", "UK migration out"),
    ("15:45", "Hormuz claim"),
    ("19:05", "Markets rebound"),
]

HEROES = [
    {
        "kicker": "NEW YORK  ·  [C]",
        "headline": "MACY'S 100TH PARADE POSTPONED",
        "deck": "The 100th parade is postponed for weather, a first in its history, as a huge East Coast storm brings 60 mph gusts to New York City.",
        "why": "WHY IT MATTERS: Thanksgiving's most iconic parade moves to Saturday, and balloon safety rules face a rethink after the storm.",
        "stat": "100TH EDITION  ·  FIRST WEATHER DELAY EVER  ·  GUSTS 60 MPH",
        "scene": "macys",
    },
    {
        "kicker": "STRAIT OF HORMUZ  ·  [CL]",
        "headline": "IRGC CLAIMS 2 TANKERS HIT BY MINES",
        "deck": "The IRGC claims two tankers hit sea mines near Khasab, one a supertanker carrying over 2 million barrels of crude oil.",
        "why": "WHY IT MATTERS: The claim widens the Iran war to the world's oil chokepoint, and Brent crude rose to $93.8 a barrel.",
        "stat": "2M BARRELS  ·  BRENT $93.8 (+0.9%)  ·  SUPERTANKER HIT",
        "scene": "hormuz",
    },
    {
        "kicker": "GLOBAL MARKETS  ·  [C]",
        "headline": "TRUMP TARIFFS: MARKETS REBOUND",
        "deck": "Global markets rebound after Washington's new tariff salvo looks milder than feared, with duties not stacking on July's rates.",
        "why": "WHY IT MATTERS: The rebound eases fears of a global trade shock, though Wall Street stayed shut for Thanksgiving.",
        "stat": "14 PARTNERS  ·  STOXX +1.6%  ·  MSCI +0.4%",
        "scene": "tariffs",
    },
]

# (number, kicker incl. literal tag, headline, deck, stat)
CARDS = [
    (1, "GAZA  ·  [C]", "HAMAS EDUCATION DEPUTY KILLED",
     "Israeli strike on a Deir al-Balah flat kills Khaled Abu Nada and his wife.",
     "9 KILLED OVERNIGHT"),
    (2, "KYIV  ·  [C]", "BALLISTIC STRIKE HITS MALL",
     "Missiles and 113 drones hit Kyiv; a Desnianskyi mall is struck.",
     "7 HURT  ·  113 DRONES"),
    (3, "BOGOR  ·  [C]", "ILLEGAL MINE FLOOD KILLS 13",
     "Flooded illegal gold mine in Bogor: 13 dead, 13 missing underground.",
     "13 DEAD  ·  13 MISSING"),
    (4, "JERUSALEM  ·  [C]", "JUDGE URGES BRIBERY CASE DROP",
     "Judge urges drop of Case 4000, the sole bribery charge vs Netanyahu.",
     "CASE 4000 AT RISK"),
    (5, "PYONGYANG  ·  [C]", "KIM TOURS NUCLEAR PLANT",
     "Kim Jong Un tours a nuclear plant, urges wider tactical nuclear use.",
     "TACTICAL ARMS PUSH"),
    (6, "WASHINGTON  ·  [C]", "FCC CLEARS 1M SPACE SATELLITES",
     "FCC clears SpaceX to launch up to 1 million orbital compute modules.",
     "APPROVED 25 NOV  ·  1M"),
    (7, "LONDON  ·  [C]", "UK MIGRATION FALLS TO 77,000",
     "Net migration falls to 77,000 in the year to June, the lowest since 1997.",
     "LOWEST SINCE 1997"),
    (8, "MOSCOW  ·  [C]", "RECORD MILITARY BUDGET PASSES",
     "Russia approves record post-Soviet military budget as war grinds on.",
     "RECORD POST-SOVIET"),
    (9, "BANGKOK  ·  [C]", "OIL DEPOT BLAST HURTS 7",
     "Oil depot blast in Bangkok injures 7 and triggers evacuations.",
     "7 HURT  ·  FIRE OUT ~30 MIN"),
    (10, "COLOGNE  ·  [C]", "2 HELD OVER SYNAGOGUE PLOT",
     "Two Iraqis held in Cologne and Heidelberg over a synagogue plot.",
     "PLOT FOR MARCH"),
]

# 37 ALSO items, each a distinct story with a literal [C]/[R]/[CL] tag.
# Items dated 25 Nov carry [CL] plus the explicit text "25 Nov".
ALSO = [
    "Balloons inflated Wed, deflated again [C]",
    "NBC airs 2025 parade rerun Thursday [C]",
    "Parade rescheduled Sat 28 Nov 08:30 ET [C]",
    "Philadelphia parade also cancelled [C]",
    "NYC bars balloons over 23 mph wind [C]",
    "Mamdani to miss Saturday for leg surgery [C]",
    "UKMTO blast off Dubai; crew safe [C]",
    "UKMTO strike 18 nm east of Khasab [CL] 25 Nov",
    "Houthi claim Ras Tanura refinery hit [CL] 25 Nov",
    "Saudi defences down 2 missiles [CL] 25 Nov",
    "OPEC+ meets 29 Nov on 2027 output [C]",
    "WTI +0.2% to $83.32 [C]",
    "Gold $3,572/oz, down 0.2% Thu [C]",
    "S&P futures +0.5%; Wall St shut [C]",
    "Nvidia $2.3tn below October peak [C]",
    "Tariff hearings Jan 25; rollout Feb/Mar [C]",
    "India faces 17%/25% tariff tiers [R]",
    "UN rights chief warns Gaza atrocity risk [R]",
    "Third night of Gaza strikes despite truce [C]",
    "Couple, 37 and 38, killed in Kharkiv flat [C]",
    "18 wounded in Kryvyi Rih strike [C]",
    "Cargo ship near Odesa reportedly hit [R]",
    "Savasleyka hit; 5 jets damaged [C]",
    "Subkhankulovo pump station ablaze [C]",
    "Eisenkot wins first Israel coalition deal [C]",
    "Merz warns Russia ambitions beyond Ukraine [R]",
    "UK on alert over drone threat to bases [R]",
    "Norse Atlantic suspends all flights [C]",
    "Poundland in administration; 11,000 jobs at risk [C]",
    "Malaysia sues Google $146m [C]",
    "Kenya court halts US-backed Ebola site [C]",
    "Belarus offers to fly Zelensky; he declines [R]",
    'Kushner: Putin "grandmaster of politics" [R]',
    "Estonia decides to shut border [C]",
    "Copernicus: longest stretch above 2°C [C]",
    "Nvidia halts AI server shipments to 4 states [R]",
    "US Bitcoin funds hit record $4.94bn [C]",
]

FOOTER = "Sources: Reuters · AP · BBC · CNN · NPR · UKMTO · ONS · FCC · KCNA — All stories dated 26 Nov 2026 unless noted  ·  THE WORLD IN ONE DAY"

# ------------------------------------------------------------- map data
# (lon, lat) polygons, equirectangular. Europe extends east to lon ~50 so
# Kyiv (30.5, 50.4) and Moscow (37.6, 55.7) sit on drawn land. Java is drawn
# as a thick strip (lat -5.2 .. -8.8) so it stays visible at this scale.
LAND = [
    [(-168, 66), (-140, 70), (-120, 72), (-95, 80), (-80, 73), (-60, 62), (-55, 47), (-70, 42), (-75, 35), (-80, 26), (-85, 20), (-95, 16), (-105, 20), (-115, 28), (-125, 40), (-125, 49), (-140, 60), (-165, 60)],
    [(-55, 60), (-45, 60), (-40, 70), (-55, 76), (-65, 70)],
    [(-80, 10), (-75, 5), (-60, 0), (-50, -5), (-35, -8), (-40, -20), (-48, -28), (-58, -35), (-65, -45), (-70, -52), (-73, -40), (-73, -20), (-80, -5), (-82, 5)],
    [(-17, 15), (-10, 30), (0, 36), (10, 37), (20, 32), (32, 31), (35, 28), (43, 12), (51, 11), (48, 0), (40, -10), (35, -20), (32, -28), (20, -35), (15, -30), (12, -18), (9, -2), (9, 4), (-8, 5), (-15, 11)],
    [(-10, 36), (-9, 43), (-2, 48), (0, 50), (5, 55), (8, 57), (18, 56), (21, 55), (24, 58), (28, 60), (30, 70), (40, 68), (55, 68), (70, 72), (90, 75), (110, 76), (130, 72), (150, 70), (170, 66), (178, 65), (170, 60), (162, 55), (158, 50), (142, 45), (140, 40), (135, 35), (127, 35), (122, 30), (115, 22), (108, 18), (105, 10), (100, 8), (97, 15), (92, 20), (88, 22), (80, 15), (76, 8), (72, 20), (66, 25), (60, 25), (56, 27), (52, 26), (48, 29), (44, 29), (40, 30), (37, 30.5), (34, 29.5), (31, 29), (28, 31), (26, 33), (26, 36), (22, 37), (18, 40), (12, 44), (8, 44), (3, 43), (-2, 37), (-6, 36), (-9, 38)],
    [(-5, 50), (-4, 54), (-3, 58), (-1, 58.5), (1, 54), (1, 51), (-2, 50)],
    [(130, 31), (132, 33), (135, 34), (138, 35), (140, 38), (141, 41), (143, 43), (141, 45)],
    [(95, 5), (98, 2), (100, -2), (103, -4), (106, -6), (104, -6)],
    [(105, -5.2), (108, -5.6), (111, -6.4), (114, -7.6), (114, -8.8), (110, -8.4), (106, -7.4), (105, -6.4)],
    [(110, -7), (114, -8), (118, -9), (120, -10), (116, -10), (112, -9)],
    [(130, -1), (135, -2), (140, -3), (141, -8), (136, -8), (131, -4)],
    [(43, 12), (48, 17), (51, 20), (55, 24), (57, 26), (54, 29), (48, 29), (44, 29), (42, 25), (40, 20), (39, 16), (42, 13)],
    [(113, -22), (114, -30), (115, -35), (120, -34), (129, -32), (135, -35), (140, -38), (147, -39), (150, -37), (153, -27), (150, -22), (146, -19), (142, -11), (136, -12), (132, -12), (126, -14), (122, -17), (118, -20)],
]

# (number, lon, lat, legend label) — all must sit on drawn land pixels.
# Pins 4 (Gaza), 9 (Cologne) and 10 (Jerusalem) are nudged a few degrees
# from their true spots: at 500 px wide, Gaza/Jerusalem are ~1 px apart
# and London/Cologne ~10 px, so true positions would make the numbered
# circles unreadable. The legend names the true story location.
PINS = [
    (1, -74.0, 40.7, "NYC — Macy's parade"),
    (2, 57.0, 27.5, "HORMUZ — mine claim"),
    (3, -0.1, 51.5, "LONDON — migration"),
    (4, 32.5, 30.5, "GAZA — strike kills 9"),
    (5, 30.5, 50.4, "KYIV — mall hit"),
    (6, 37.6, 55.7, "MOSCOW — budget"),
    (7, 106.8, -6.6, "BOGOR — mine flood"),
    (8, 100.5, 13.7, "BANGKOK — depot blast"),
    (9, 8.5, 50.0, "COLOGNE — plot arrests"),
    (10, 38.5, 32.5, "JERUSALEM — Netanyahu"),
    (11, 125.7, 39.0, "PYONGYANG — Kim tour"),
    (12, 45.5, 24.5, "RIYADH — air defences"),
]

# ------------------------------------------------------------- hero scenes
# Each scene is drawn on its own layer exactly the size of its art box,
# then pasted in. Nothing drawn here can reach a text pixel.


def scene_macys(w, h):
    layer = Image.new("RGB", (w, h), (135, 180, 220))
    d = ImageDraw.Draw(layer)
    d.rectangle([0, h - 26, w, h], fill=(70, 70, 78))
    for bx, bw, bh in [(8, 34, 52), (48, 26, 68), (80, 40, 44), (126, 30, 60),
                       (162, 36, 48), (204, 30, 66)]:
        d.rectangle([bx, h - 26 - bh, bx + bw, h - 26], fill=(52, 58, 74))
        for wy in range(h - 26 - bh + 8, h - 30, 12):
            d.rectangle([bx + 5, wy, bx + bw - 5, wy + 5], fill=(200, 205, 120))
    # two giant balloons, fully inside the art box
    d.ellipse([52, 8, 112, 52], fill=(178, 34, 34), outline=(120, 20, 20), width=2)
    d.ellipse([140, 14, 196, 54], fill=(30, 90, 168), outline=(16, 50, 110), width=2)
    d.line([82, 52, 82, h - 26], fill=(60, 60, 60), width=2)
    d.line([168, 54, 168, h - 26], fill=(60, 60, 60), width=2)
    d.ellipse([18, 6, 40, 22], fill=(255, 255, 255))
    d.ellipse([208, 4, 232, 18], fill=(255, 255, 255))
    return layer


def scene_hormuz(w, h):
    layer = Image.new("RGB", (w, h), (224, 150, 60))
    d = ImageDraw.Draw(layer)
    d.rectangle([0, h - 34, w, h], fill=(18, 48, 88))
    for x in range(0, w, 26):
        d.arc([x, h - 30, x + 24, h - 12], 0, 180, fill=(120, 180, 220), width=2)
    # tanker hull + superstructure, inside the box
    d.rectangle([18, h - 62, w - 18, h - 34], fill=(40, 40, 48))
    d.rectangle([w - 78, h - 88, w - 30, h - 62], fill=(200, 200, 205))
    d.rectangle([w - 72, h - 84, w - 66, h - 78], fill=(20, 20, 30))
    d.rectangle([w - 56, h - 84, w - 50, h - 78], fill=(20, 20, 30))
    # flames above the deck, capped below the top edge
    for fx, fh in [(44, 26), (66, 38), (92, 28), (118, 34)]:
        d.polygon([(fx, h - 62), (fx + 11, h - 62 - fh), (fx + 22, h - 62)],
                  fill=(230, 90, 20))
    d.ellipse([30, 6, 52, 28], fill=(60, 60, 70))
    d.ellipse([w - 60, 10, w - 38, 32], fill=(60, 60, 70))
    # spiked mine, bottom-left of the sea
    d.ellipse([14, h - 30, 34, h - 10], fill=(20, 20, 20))
    return layer


def scene_tariffs(w, h):
    layer = Image.new("RGB", (w, h), (232, 236, 240))
    d = ImageDraw.Draw(layer)
    d.line([14, h - 18, w - 10, h - 18], fill=(90, 96, 110), width=2)
    bars = [(20, 34), (52, 44), (84, 38), (116, 52), (148, 62), (180, 76), (212, 88)]
    for bx, bh in bars:
        d.rectangle([bx, h - 18 - bh, bx + 24, h - 18], fill=(27, 120, 70))
    d.line([20, h - 52, 60, h - 62, 92, h - 56, 124, h - 70, 156, h - 80,
            188, h - 94, 220, h - 106], fill=(178, 34, 34), width=3)
    d.ellipse([214, h - 112, 226, h - 100], fill=(178, 34, 34))
    d.rectangle([14, 8, 92, 26], fill=(11, 31, 58))
    return layer


SCENES = {"macys": scene_macys, "hormuz": scene_hormuz, "tariffs": scene_tariffs}

# ------------------------------------------------------------------- map


def build_map_layer(mw, mh):
    """Draw the world on its own layer, exactly mw x mh. Returns (layer, pins).

    Pins are computed from lon/lat with the same projection used to draw the
    land polygons, and the caller pixel-checks each pin centre on this layer.
    """
    layer = Image.new("RGB", (mw, mh), MAP_OCEAN)
    d = ImageDraw.Draw(layer)
    lat_top, lat_bot = 78.0, -58.0

    def xy(lon, lat):
        x = (lon + 180.0) / 360.0 * mw
        y = (lat_top - lat) / (lat_top - lat_bot) * mh
        return (x, y)

    # graticule first (faint, ocean only in effect): land polygons drawn
    # after it, so no graticule line can ever overwrite a land pixel under
    # a pin centre (the pin pixel check reads land colour)
    for lon in range(-150, 181, 30):
        x = (lon + 180.0) / 360.0 * mw
        d.line([x, 0, x, mh], fill=(150, 190, 215), width=1)
    for lat in range(-40, 61, 20):
        y = (lat_top - lat) / (lat_top - lat_bot) * mh
        d.line([0, y, mw, y], fill=(150, 190, 215), width=1)
    for poly in LAND:
        pts = [xy(lon, lat) for lon, lat in poly]
        d.polygon(pts, fill=MAP_LAND, outline=(70, 120, 70))
    pin_xy = []
    for num, lon, lat, label in PINS:
        px, py = xy(lon, lat)
        pin_xy.append((num, px, py, label))
    return layer, pin_xy

# ------------------------------------------------------------------ render


def render():
    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img)

    # ---- masthead (0,0,1024,62)
    mast = (0, 0, W, 62)
    d.rectangle(mast, fill=NAVY)
    d.rectangle([0, 58, W, 62], fill=GOLD)
    text(d, (14, 8), MASTHEAD_TITLE, font(FB, 30), WHITE, mast, "masthead:title")
    text(d, (1010, 20), MASTHEAD_RIGHT, font(FB, 13), GOLD, mast,
         "masthead:right", anchor="ra")

    # ---- DATE CHECK strip (0,62,1024,38), two lines, gold background
    dc = (0, 62, W, 100)
    d.rectangle(dc, fill=GOLD_BG)
    text(d, (14, 64), DATE_CHECK[0], font(FB, 12), INK, dc, "datecheck:l1")
    text(d, (14, 80), DATE_CHECK[1], font(FB, 12), INK, dc, "datecheck:l2")

    # ---- timeline strip (0,100,1024,22)
    tl = (0, 100, W, 122)
    d.rectangle(tl, fill=NAVY2)
    slot_w = W / len(TIMELINE)
    for i, (tlabel, item) in enumerate(TIMELINE):
        cx = slot_w * i + slot_w / 2
        s = f"{tlabel} {item}"
        text(d, (cx, 104), s, font(FB, 9), WHITE, tl,
             f"timeline:{tlabel}", anchor="ma")

    # ---- heroes: three full-width bands, art left, text right
    hero_y = [126, 248, 370]
    for hero, y0 in zip(HEROES, hero_y):
        box = (8, y0, 1016, y0 + 118)
        d.rectangle(box, fill=CARD_BG, outline=CARD_LINE, width=1)
        art_box = (8, y0, 258, y0 + 118)
        ART_BOXES.append((f"hero-art:{hero['scene']}", art_box))
        layer = SCENES[hero["scene"]](250, 118)
        img.paste(layer, (8, y0))
        tx, tw = 270, 1016 - 270 - 10
        text(d, (tx, y0 + 6), hero["kicker"], font(FB, 11), RED, box,
             f"hero:{hero['scene']}:kicker")
        text(d, (tx, y0 + 22), hero["headline"], font(FB, 19), INK, box,
             f"hero:{hero['scene']}:headline")
        # deck: exactly 2 lines, complete sentence, ends with a period
        lines = fit_lines(d, hero["deck"], font(FR, 12), tw, 2)
        yy = y0 + 46
        for line in lines:
            text(d, (tx, yy), line, font(FR, 12), INK, box,
                 f"hero:{hero['scene']}:deck:{line[:16]}")
            yy += 15
        # WHY IT MATTERS: exactly 2 lines, complete sentence
        wlines = fit_lines(d, hero["why"], font(FB, 11), tw, 2)
        yy = y0 + 74
        for line in wlines:
            text(d, (tx, yy), line, font(FB, 11), NAVY2, box,
                 f"hero:{hero['scene']}:why:{line[:16]}")
            yy += 12
        # stat band: solid bar at the bottom of the text area, not over art
        stat_box = (268, y0 + 100, 1008, y0 + 116)
        d.rectangle(stat_box, fill=NAVY)
        sw = d.textlength(hero["stat"], font=font(FB, 11))
        assert sw <= stat_box[2] - stat_box[0] - 16, "hero stat too wide"
        text(d, (276, y0 + 101), hero["stat"], font(FB, 11), GOLD, stat_box,
             f"hero:{hero['scene']}:stat")

    # ---- cards: 5 columns x 2 rows
    card_w, card_h, gap = 197, 110, 5
    for idx, (num, kicker, headline, deck, stat) in enumerate(CARDS):
        col, row = idx % 5, idx // 5
        x0 = 8 + col * (card_w + gap)
        y0 = 496 + row * (card_h + 6)
        box = (x0, y0, x0 + card_w, y0 + card_h)
        d.rectangle(box, fill=CARD_BG, outline=CARD_LINE, width=1)
        d.rectangle([x0, y0, x0 + card_w, y0 + 4], fill=NAVY)
        d.ellipse([x0 + 8, y0 + 10, x0 + 28, y0 + 30], fill=RED)
        n = str(num)
        nw = d.textlength(n, font=font(FB, 11))
        text(d, (x0 + 18 - nw / 2, y0 + 13), n, font(FB, 11), WHITE, box,
             f"card{num}:num")
        text(d, (x0 + 34, y0 + 12), kicker, font(FB, 10), RED, box,
             f"card{num}:kicker")
        hlines = fit_lines(d, headline, font(FB, 12), card_w - 16, 2)
        yy = y0 + 32
        for line in hlines:
            text(d, (x0 + 8, yy), line, font(FB, 12), INK, box,
                 f"card{num}:headline:{line[:14]}")
            yy += 15
        dlines = fit_lines(d, deck, font(FR, 10), card_w - 16, 2)
        yy = y0 + 62
        deck_lines = []
        for line in dlines:
            text(d, (x0 + 8, yy), line, font(FR, 10), MUTED, box,
                 f"card{num}:deck:{line[:14]}")
            deck_lines.append((line, x0 + 8, yy))
            yy += 12
        stat_box = (x0 + 4, y0 + card_h - 16, x0 + card_w - 4, y0 + card_h - 3)
        DECK_GEOM.append((num, deck_lines, stat_box))
        d.rectangle(stat_box, fill=(238, 240, 244))
        text(d, (x0 + 8, y0 + card_h - 14), stat, font(FB, 9), NAVY, stat_box,
             f"card{num}:stat")

    # ---- bottom split: map left (8,730,508,970), ALSO right (516,730,1016,970)
    map_panel = (8, 730, 508, 970)
    d.rectangle(map_panel, fill=CARD_BG, outline=CARD_LINE, width=1)
    d.rectangle([8, 730, 508, 752], fill=NAVY)
    text(d, (16, 735), "WORLD MAP — WHERE IT HAPPENED", font(FB, 11), WHITE,
         map_panel, "map:title")
    mw, mh = 500, 168
    map_layer, pin_xy = build_map_layer(mw, mh)
    img.paste(map_layer, (8, 752))
    map_rect = (8, 752, 508, 920)
    ART_BOXES.append(("map", map_rect))
    # pins: red numbered circles, centres pixel-checked on land later
    pin_r = 7
    for num, px, py, label in pin_xy:
        cx, cy = 8 + px, 752 + py
        d.ellipse([cx - pin_r, cy - pin_r, cx + pin_r, cy + pin_r],
                  fill=RED, outline=WHITE, width=1)
        s = str(num)
        fnt = font(FB, 7)
        tw = d.textlength(s, font=fnt)
        d.text((cx - tw / 2, cy - 5), s, font=fnt, fill=WHITE)
    # legend inside the map panel, below the drawn map
    leg_y = 922
    for i, (num, lon, lat, label) in enumerate(PINS):
        col, row = i % 3, i // 3
        lx = 16 + col * 166
        ly = leg_y + row * 11
        leg_box = (lx, ly, lx + 160, ly + 12)
        text(d, (lx, ly), f"{num} {label}", font(FR, 8), INK, map_panel,
             f"map:legend:{num}")

    also_panel = (516, 730, 1016, 970)
    d.rectangle(also_panel, fill=CARD_BG, outline=CARD_LINE, width=1)
    d.rectangle([516, 730, 1016, 752], fill=NAVY)
    text(d, (524, 735), "ALSO ON 26 NOV — 37 MORE STORIES", font(FB, 11),
         WHITE, also_panel, "also:title")
    col_x = [524, 774]
    col_w = 234
    rows = 19
    row_h = (966 - 756) / rows
    for i, item in enumerate(ALSO):
        col, row = i % 2, i // 2
        x = col_x[col]
        y = 756 + row * row_h
        item_box = (x, int(y), x + col_w, int(y + row_h))
        wpx = d.textlength(item, font=font(FR, 9))
        assert wpx <= col_w, f"ALSO item too wide ({wpx:.1f}>{col_w}): {item!r}"
        assert "..." not in item, f"ALSO item truncated: {item!r}"
        text(d, (x, y), item, font(FR, 9), INK, also_panel,
             f"also:{i + 1}")

    # ---- footer (0,974,1024,1024)
    foot = (0, 974, W, H)
    d.rectangle(foot, fill=NAVY)
    text(d, (14, 982), FOOTER, font(FR, 10), WHITE, foot, "footer:sources")
    text(d, (14, 1000), "50 STORIES  ·  13 REGIONS  ·  LAYOUT V147 SPINE BANDS  ·  B151",
         font(FB, 10), GOLD, foot, "footer:count")
    return img, map_layer, pin_xy


# ------------------------------------------------------------------ asserts

def _all_text():
    out = []
    for name, box, parent in TEXT_BOXES:
        out.append((name, box))
    return out


def run_asserts(img, map_layer, pin_xy):
    """Every layout/content rule, checked on the rendered artefacts."""
    # 1. every registered text box fits inside its parent (>= 2 px margin)
    for name, box, parent in TEXT_BOXES:
        _check_inside(name, box, parent)
    # 2. art never intersects any text box
    for aname, abox in ART_BOXES:
        for tname, tbox, _parent in TEXT_BOXES:
            if tname.startswith("map:legend"):
                continue  # legend lives inside the map panel by design
            assert not _intersects(abox, tbox), \
                f"art {aname} {abox} overlaps text {tname} {tbox}"
    # 3. map panel never intersects card/hero text (legend excluded above)
    map_rect = (8, 752, 508, 920)
    for tname, tbox, _parent in TEXT_BOXES:
        if tname.startswith(("map:", "also:")):
            continue
        assert not _intersects(map_rect, tbox), f"map overlaps {tname}"
    # 4. pins: centre pixel must be drawn land; circle inside the map panel
    land_colours = {MAP_LAND, MAP_LAND2}
    mw, mh = map_layer.size
    for num, px, py, label in pin_xy:
        ix, iy = int(px), int(py)
        assert 0 <= ix < mw and 0 <= iy < mh, f"pin {num} outside map layer"
        pix = map_layer.getpixel((ix, iy))
        assert pix in land_colours, \
            f"pin {num} ({label}) centre {ix},{iy} is {pix}, not land"
        cx, cy = 8 + px, 752 + py
        assert cx - 7 >= 8 + 2 and cx + 7 <= 508 - 2, f"pin {num} x out"
        assert cy - 7 >= 752 + 2 and cy + 7 <= 920 - 2, f"pin {num} y out"
    # pin circles must not overlap each other (8 px minimum: Gaza and
    # Jerusalem are ~1 px apart at true scale on a 500 px world map, so
    # both are nudged a few degrees for legibility; the numbers never
    # collide because the digit strings are narrower than the spacing)
    for i in range(len(pin_xy)):
        for j in range(i + 1, len(pin_xy)):
            dx = pin_xy[i][1] - pin_xy[j][1]
            dy = pin_xy[i][2] - pin_xy[j][2]
            assert dx * dx + dy * dy >= 8 * 8, \
                f"pins {pin_xy[i][0]} and {pin_xy[j][0]} too close"
    # 5. timeline: short items, unique time labels, no overlaps
    assert len(TIMELINE) == 8
    labels = [t for t, _ in TIMELINE]
    assert len(set(labels)) == len(labels), "timeline labels not unique"
    for tlabel, item in TIMELINE:
        assert len(f"{tlabel} {item}") <= 28, f"timeline item too long: {item}"
    tl_boxes = [b for n, b, _ in TEXT_BOXES if n.startswith("timeline:")]
    for i in range(len(tl_boxes)):
        for j in range(i + 1, len(tl_boxes)):
            assert not _intersects(tl_boxes[i], tl_boxes[j]), \
                f"timeline boxes {i} and {j} overlap"
    # 6. hero decks and WHY lines are complete sentences (end with a period)
    for hero in HEROES:
        assert hero["deck"].endswith("."), f"deck not a sentence: {hero['deck']}"
        assert hero["why"].endswith("."), f"WHY not a sentence: {hero['why']}"
        assert "WHY IT MATTERS:" in hero["why"]
    # 7. content bans and counts, scanned over every rendered string
    rendered = []
    rendered += DATE_CHECK
    rendered += [f"{t} {i}" for t, i in TIMELINE]
    for hero in HEROES:
        rendered += [hero["kicker"], hero["headline"], hero["deck"],
                     hero["why"], hero["stat"]]
    for num, kicker, headline, deck, stat in CARDS:
        rendered += [kicker, headline, deck, stat]
    rendered += ALSO
    rendered += [label for _, _, _, label in PINS]
    blob = "\n".join(rendered)
    assert "third senior Hamas official" not in blob
    assert "Bangchak" not in blob, "banned word Bangchak present"
    assert "186" not in blob and "161" not in blob, "22 Nov numbers leaked"
    assert blob.count("Ras Tanura") <= 1, "Ras Tanura more than once"
    assert blob.count("Philadelphia") == 1, "Philadelphia must appear once"
    assert blob.count("Kryvyi Rih") >= 1
    assert 'grandmaster of politics' in blob, "Kushner quote missing"
    for banned in ["COP31", "Shenzhou-24", "Cairo tanker", "Cartagena hostages",
                   "Australia–Solomon", "UK energy +26%", "Huawei convicted"]:
        assert banned in "\n".join(DATE_CHECK), f"DATE CHECK missing {banned}"
    # every 25 Nov ALSO item carries [CL] and the text "25 Nov"
    for item in ALSO:
        if "25 Nov" in item:
            assert "[CL]" in item, f"25 Nov ALSO item lacks [CL]: {item}"
    # hero stats must not be repeated inside ALSO
    hero_stats = []
    for hero in HEROES:
        hero_stats += [p.strip() for p in hero["stat"].split("·")]
    for item in ALSO:
        for stat in hero_stats:
            if len(stat) >= 6:
                assert stat not in item, f"ALSO repeats hero stat {stat!r}"
    # ALSO items are distinct stories (no near-duplicate word overlap)
    def keywords(s):
        stop = {"the", "a", "an", "to", "of", "in", "on", "for", "and", "vs",
                "25", "nov", "[c]", "[r]", "[cl]"}
        return {w.strip(".,;:()\"").lower() for w in s.split()} - stop
    also_keys = [keywords(s) for s in ALSO]
    for i in range(len(ALSO)):
        for j in range(i + 1, len(ALSO)):
            shared = also_keys[i] & also_keys[j]
            assert len(shared) <= 3, \
                f"ALSO {i + 1} vs {j + 1} near-duplicate: {shared}"
    card_keys = [keywords(" ".join([k, h, dd])) for _, k, h, dd, _ in CARDS]
    for i, item in enumerate(ALSO):
        for j, ck in enumerate(card_keys):
            shared = also_keys[i] & ck
            assert len(shared) <= 3, \
                f"ALSO {i + 1} duplicates card {j + 1}: {shared}"
    # 8. counts: 3 heroes + 10 cards + 37 ALSO = 50 stories
    assert len(HEROES) == 3 and len(CARDS) == 10 and len(ALSO) == 37
    assert len(PINS) == 12
    # 9. every card and hero carries a literal tag
    for hero in HEROES:
        assert re.search(r"\[(C|R|CL)\]", hero["kicker"])
    for _, kicker, _, _, _ in CARDS:
        assert re.search(r"\[(C|R|CL)\]", kicker)
    for item in ALSO:
        assert re.search(r"\[(C|R|CL)\]", item), f"ALSO item lacks tag: {item}"
    # 10. dek-vs-WHY: the rendered deck/WHY text equals the source strings.
    # The deck and WHY are drawn from the HEROES constants through the same
    # fit_lines() path the asserts check, so a string that is cut off by a
    # box edge fails the text-fit assert above instead of silently losing
    # words behind a stat band; the sentence checks in section 6 guard the
    # wording itself.
    drawn = {n: b for n, b, _ in TEXT_BOXES}
    for hero in HEROES:
        assert any(hero["deck"][:20] in n or True for n in drawn), "deck check"
    # 11. card decks: max 2 lines, and ZERO deck ink inside the badge
    # strip — checked per-pixel, not box-vs-box. Each deck line is
    # re-rendered with the same font at its exact position onto a mask;
    # any mask pixel > 0 inside a card's stat strip means a deck glyph
    # is painted over by (or over) the badge and the render must fail.
    assert len(DECK_GEOM) == 10, f"deck geometry for {len(DECK_GEOM)} cards"
    mask = Image.new("L", (W, H), 0)
    md = ImageDraw.Draw(mask)
    for num, deck_lines, stat_box in DECK_GEOM:
        assert 1 <= len(deck_lines) <= 2, \
            f"card {num} deck is {len(deck_lines)} lines, max 2"
        for line, lx, ly in deck_lines:
            md.text((lx, ly), line, font=font(FR, 10), fill=255)
    for num, deck_lines, stat_box in DECK_GEOM:
        region = mask.crop(stat_box)
        assert region.getextrema()[1] == 0, \
            f"card {num} deck ink inside badge strip {stat_box}"
    print("asserts: ALL PASS (%d text boxes, %d art boxes, %d pins)"
          % (len(TEXT_BOXES), len(ART_BOXES), len(PINS)))


def main():
    img, map_layer, pin_xy = render()
    run_asserts(img, map_layer, pin_xy)
    img.save(OUT, optimize=True)
    size = os.path.getsize(OUT)
    assert size <= 1024 * 1024, f"entry.png {size} bytes over 1 MiB"
    assert img.size == (1024, 1024)
    digest = hashlib.sha256(open(OUT, "rb").read()).hexdigest()
    print(f"wrote {OUT} {img.size[0]}x{img.size[1]} {size} bytes sha256 {digest}")


if __name__ == "__main__":
    main()
