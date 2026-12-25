#!/usr/bin/env python3
"""Render an animated Christmas video with original synthesized music."""

from __future__ import annotations

import math
import random
import subprocess
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont


WIDTH = 1280
HEIGHT = 720
FPS = 30
DURATION = 14.6
BPM = 132.0
BEAT_SECONDS = 60.0 / BPM
FRAME_COUNT = int(round(FPS * DURATION))
SUPERSAMPLE = 2
RW = WIDTH * SUPERSAMPLE
RH = HEIGHT * SUPERSAMPLE

OUT_DIR = Path(__file__).resolve().parent
VIDEO_PATH = OUT_DIR / "merry_christmas.mp4"
AUDIO_PATH = OUT_DIR / "merry_christmas.wav"
POSTER_PATH = OUT_DIR / "merry_christmas_poster.png"
CONTACT_PATH = OUT_DIR / "merry_christmas_contact_sheet.png"

FONT_CN = "/System/Library/Fonts/STHeiti Medium.ttc"
FONT_CN_FALLBACK = "/System/Library/Fonts/Supplemental/Arial Unicode.ttf"
FONT_LATIN = "/System/Library/Fonts/Supplemental/Arial Rounded Bold.ttf"

INK = "#4A2630"
INK_SOFT = "#72404A"
SNOW = "#F8FBFF"
SNOW_SHADE = "#D5E6F1"
SNOW_DEEP = "#BED8E8"
RED = "#D7464E"
RED_DARK = "#9E2F42"
GOLD = "#FFD166"
GOLD_DARK = "#C98E2E"
GREEN = "#237D4F"
GREEN_DARK = "#14573A"
GREEN_LIGHT = "#2D9C62"
TEAL = "#58D8C8"
PURPLE = "#7568E8"
ORANGE = "#E99446"
CREAM = "#FFF1D3"


def px(value: float) -> int:
    return int(round(value * SUPERSAMPLE))


def pxy(x: float, y: float) -> tuple[int, int]:
    return px(x), px(y)


def clamp(value: float, low: float = 0.0, high: float = 1.0) -> float:
    return max(low, min(high, value))


def hex_rgb(value: str) -> tuple[int, int, int]:
    value = value.lstrip("#")
    return tuple(int(value[index : index + 2], 16) for index in (0, 2, 4))


def mix_rgb(
    first: tuple[int, int, int],
    second: tuple[int, int, int],
    amount: float,
) -> tuple[int, int, int]:
    amount = clamp(amount)
    return tuple(int(round(a + (b - a) * amount)) for a, b in zip(first, second))


def rotated_points(
    cx: float,
    cy: float,
    rx: float,
    ry: float,
    angle_deg: float = 0.0,
    count: int = 48,
) -> list[tuple[float, float]]:
    angle = math.radians(angle_deg)
    ca, sa = math.cos(angle), math.sin(angle)
    points = []
    for index in range(count):
        theta = math.tau * index / count
        x = rx * math.cos(theta)
        y = ry * math.sin(theta)
        points.append((cx + x * ca - y * sa, cy + x * sa + y * ca))
    return points


def draw_polygon(
    draw: ImageDraw.ImageDraw,
    points: list[tuple[float, float]],
    fill,
    outline=None,
    width: float = 0.0,
) -> None:
    scaled = [pxy(x, y) for x, y in points]
    if fill is not None:
        draw.polygon(scaled, fill=fill)
    if outline is not None and width > 0:
        draw.line(scaled + [scaled[0]], fill=outline, width=px(width), joint="curve")


def draw_ellipse(
    draw: ImageDraw.ImageDraw,
    cx: float,
    cy: float,
    rx: float,
    ry: float,
    fill,
    outline=None,
    width: float = 0.0,
    angle: float = 0.0,
) -> None:
    draw_polygon(
        draw,
        rotated_points(cx, cy, rx, ry, angle),
        fill,
        outline=outline,
        width=width,
    )


def draw_line(
    draw: ImageDraw.ImageDraw,
    points: list[tuple[float, float]],
    fill,
    width: float,
) -> None:
    scaled = [pxy(x, y) for x, y in points]
    draw.line(scaled, fill=fill, width=px(width), joint="curve")


def stroke(
    draw: ImageDraw.ImageDraw,
    points: list[tuple[float, float]],
    fill,
    width: float,
    outline=None,
    outline_width: float = 0.0,
) -> None:
    def solid(color, line_width: float) -> None:
        draw_line(draw, points, color, line_width)
        radius = line_width / 2.0
        draw_ellipse(draw, points[0][0], points[0][1], radius, radius, color)
        draw_ellipse(draw, points[-1][0], points[-1][1], radius, radius, color)

    if outline is not None and outline_width > 0:
        solid(outline, width + outline_width * 2.0)
    solid(fill, width)


def rounded_rect(
    draw: ImageDraw.ImageDraw,
    x0: float,
    y0: float,
    x1: float,
    y1: float,
    radius: float,
    fill,
    outline=None,
    width: float = 0.0,
) -> None:
    draw.rounded_rectangle(
        (px(x0), px(y0), px(x1), px(y1)),
        radius=px(radius),
        fill=fill,
        outline=outline,
        width=px(width),
    )


def load_font(path: str, size: float, fallback: str | None = None):
    try:
        return ImageFont.truetype(path, px(size))
    except OSError:
        return ImageFont.truetype(fallback or FONT_CN_FALLBACK, px(size))


def draw_house(
    draw: ImageDraw.ImageDraw,
    x: float,
    y: float,
    width: float,
    height: float,
    wall: str,
    roof: str,
    snow=True,
) -> None:
    body_top = y - height * 0.45
    rounded_rect(draw, x, body_top, x + width, y, 4, wall, outline=INK, width=4)
    roof_points = [
        (x - 9, body_top + 5),
        (x + width / 2, y - height),
        (x + width + 9, body_top + 5),
    ]
    draw_polygon(draw, roof_points, roof, outline=INK, width=5)
    if snow:
        snow_points = [
            (x - 2, body_top + 1),
            (x + width * 0.25, y - height * 0.78),
            (x + width / 2, y - height + 3),
            (x + width * 0.75, y - height * 0.78),
            (x + width + 2, body_top + 1),
            (x + width * 0.72, body_top - 4),
            (x + width * 0.48, body_top + 1),
            (x + width * 0.23, body_top - 5),
        ]
        draw_polygon(draw, snow_points, SNOW)
    chimney_x = x + width * 0.72
    rounded_rect(
        draw,
        chimney_x,
        y - height * 0.88,
        chimney_x + 13,
        y - height * 0.62,
        2,
        "#7F4B52",
        outline=INK,
        width=3,
    )
    window_y = body_top + height * 0.28
    for wx in (x + width * 0.22, x + width * 0.62):
        rounded_rect(draw, wx, window_y, wx + 18, window_y + 22, 3, "#FFE38A", outline=INK, width=3)
        draw_line(draw, [(wx + 9, window_y + 2), (wx + 9, window_y + 20)], "#E5A947", 2)
        draw_line(draw, [(wx + 2, window_y + 11), (wx + 16, window_y + 11)], "#E5A947", 2)


def build_base_background() -> Image.Image:
    y_positions = np.linspace(0.0, 1.0, RH, dtype=np.float32)
    stops = np.array([0.0, 0.42, 0.68, 0.84, 1.0], dtype=np.float32)
    colors = np.array(
        [
            (13, 27, 65),
            (42, 44, 104),
            (91, 66, 126),
            (174, 102, 132),
            (228, 147, 128),
        ],
        dtype=np.float32,
    )
    rows = np.stack(
        [np.interp(y_positions, stops, colors[:, channel]) for channel in range(3)],
        axis=1,
    )
    rows = np.repeat(rows[:, None, :], RW, axis=1)
    background = Image.fromarray(
        np.clip(rows, 0, 255).astype(np.uint8),
        "RGB",
    )
    draw = ImageDraw.Draw(background)

    # Warm moon in the upper-right sky.
    draw_ellipse(draw, 1118, 152, 72, 72, "#3D3C77")
    draw_ellipse(draw, 1118, 152, 61, 61, "#71658F")
    draw_ellipse(draw, 1118, 152, 50, 50, "#FFF0B2", outline="#D8BD77", width=4)
    for cx, cy, radius in ((1102, 137, 8), (1136, 163, 6), (1127, 130, 4)):
        draw_ellipse(draw, cx, cy, radius, radius, "#E8D492")

    # Layered snowy mountains.
    back_mountain = [
        (0, 515),
        (112, 414),
        (205, 496),
        (322, 372),
        (457, 505),
        (585, 401),
        (716, 510),
        (854, 385),
        (993, 510),
        (1108, 416),
        (1221, 500),
        (1280, 458),
        (1280, 610),
        (0, 610),
    ]
    draw_polygon(draw, back_mountain, "#687CA5", outline="#52678F", width=5)
    for peak, left, right in (
        ((322, 372), 286, 364),
        ((585, 401), 546, 626),
        ((854, 385), 814, 894),
        ((1108, 416), 1070, 1148),
    ):
        cap = [
            peak,
            (peak[0] - (peak[0] - left) * 0.62, peak[1] + 47),
            (peak[0] - 14, peak[1] + 31),
            (peak[0] + 3, peak[1] + 50),
            (peak[0] + 18, peak[1] + 34),
            (peak[0] + (right - peak[0]) * 0.62, peak[1] + 45),
        ]
        draw_polygon(draw, cap, "#E7F0F7")

    # Small pine silhouettes along the distant ridge.
    for index, x in enumerate(range(4, 650, 45)):
        y = 536 + (index % 3) * 8
        height = 48 + (index % 4) * 7
        draw_polygon(
            draw,
            [(x, y), (x - 17, y + height), (x + 17, y + height)],
            "#214A58",
        )
        draw_polygon(
            draw,
            [(x, y), (x - 8, y + 20), (x + 2, y + 15), (x + 9, y + 22)],
            "#DDEBF4",
        )

    # Snowy village.
    draw_house(draw, 556, 568, 78, 94, "#9F4650", "#6C3F62")
    draw_house(draw, 648, 580, 72, 88, "#75528E", "#4C3D72")
    draw_house(draw, 738, 566, 92, 108, "#AC5350", "#733B5C")
    draw_house(draw, 854, 579, 76, 92, "#3F7890", "#334C78")
    draw_house(draw, 954, 565, 90, 102, "#8E4A68", "#564170")
    draw_house(draw, 1064, 578, 72, 88, "#A15149", "#67405D")

    # Soft smoke puffs above a few chimneys.
    for cx, cy, radius in (
        (825, 500, 12),
        (840, 482, 15),
        (855, 459, 18),
        (1037, 500, 11),
        (1052, 483, 14),
        (1068, 462, 17),
    ):
        draw_ellipse(draw, cx, cy, radius, radius * 0.85, "#7D7598")

    # Rolling snow fields.
    far_field = [(0, 720), (0, 578)]
    for x in range(0, WIDTH + 1, 20):
        y = 571 + 12 * math.sin(x / 94.0) + 5 * math.sin(x / 37.0 + 1.2)
        far_field.append((x, y))
    far_field.append((WIDTH, 720))
    draw_polygon(draw, far_field, "#D8E8F1")

    near_field = [(0, 720), (0, 632)]
    for x in range(0, WIDTH + 1, 20):
        y = 628 + 11 * math.sin(x / 118.0 + 0.4) + 5 * math.sin(x / 56.0)
        near_field.append((x, y))
    near_field.append((WIDTH, 720))
    draw_polygon(draw, near_field, "#F5FAFD")

    # Broad blue shadows give the snow some depth.
    for cx, cy, rx, ry in (
        (280, 650, 250, 17),
        (555, 654, 77, 12),
        (724, 657, 88, 11),
        (887, 662, 58, 9),
        (1030, 684, 250, 20),
    ):
        draw_ellipse(draw, cx, cy, rx, ry, "#D9E9F2")

    return background


TREE_GARLANDS = [
    {
        "x0": 251.0,
        "x1": 319.0,
        "y": 194.0,
        "amp": 8.0,
        "bulbs": 6,
    },
    {
        "x0": 207.0,
        "x1": 363.0,
        "y": 304.0,
        "amp": 11.0,
        "bulbs": 9,
    },
    {
        "x0": 158.0,
        "x1": 412.0,
        "y": 425.0,
        "amp": 14.0,
        "bulbs": 12,
    },
    {
        "x0": 115.0,
        "x1": 455.0,
        "y": 545.0,
        "amp": 15.0,
        "bulbs": 15,
    },
]

BULB_COLORS = ["#FFD166", "#FF5D6C", "#67E3D3", "#F4A8FF", "#FFF8D8"]
TREE_BULBS: list[dict[str, object]] = []
for garland_index, garland in enumerate(TREE_GARLANDS):
    for bulb_index in range(int(garland["bulbs"])):
        u = (bulb_index + 0.5) / int(garland["bulbs"])
        x = float(garland["x0"]) + (float(garland["x1"]) - float(garland["x0"])) * u
        y = float(garland["y"]) + float(garland["amp"]) * math.sin(4.0 * math.pi * u)
        TREE_BULBS.append(
            {
                "x": x,
                "y": y,
                "color": BULB_COLORS[(bulb_index + garland_index * 2) % len(BULB_COLORS)],
                "phase": bulb_index * 0.83 + garland_index * 1.1,
            }
        )


def draw_gift(
    draw: ImageDraw.ImageDraw,
    center_x: float,
    top_y: float,
    width: float,
    height: float,
    box_color: str,
    ribbon_color: str,
    pattern: str = "dots",
) -> None:
    x0 = center_x - width / 2.0
    x1 = center_x + width / 2.0
    y0 = top_y
    y1 = top_y + height
    draw_ellipse(draw, center_x, y1 + 4, width * 0.54, 8, "#C5DCE9")
    rounded_rect(draw, x0, y0 + 8, x1, y1, 7, box_color, outline=INK, width=5)

    if pattern == "dots":
        dot_color = mix_rgb(hex_rgb(box_color), (255, 255, 255), 0.45)
        for row in range(2):
            for column in range(4):
                dot_x = x0 + 12 + column * (width - 24) / 3.0
                dot_y = y0 + 18 + row * 20
                if dot_y < y1 - 8:
                    draw_ellipse(draw, dot_x, dot_y, 3.2, 3.2, dot_color)
    elif pattern == "stripes":
        stripe_color = mix_rgb(hex_rgb(box_color), (255, 255, 255), 0.35)
        for stripe_x in range(int(x0 + 12), int(x1 - 5), 18):
            draw_line(
                draw,
                [(stripe_x, y0 + 11), (stripe_x - 11, y1 - 4)],
                stripe_color,
                4,
            )

    lid_height = max(14.0, height * 0.24)
    rounded_rect(
        draw,
        x0 - 5,
        y0,
        x1 + 5,
        y0 + lid_height,
        6,
        box_color,
        outline=INK,
        width=5,
    )
    ribbon_width = max(10.0, width * 0.15)
    rounded_rect(
        draw,
        center_x - ribbon_width / 2.0,
        y0 + 2,
        center_x + ribbon_width / 2.0,
        y1 - 1,
        3,
        ribbon_color,
        outline=INK_SOFT,
        width=2,
    )
    rounded_rect(
        draw,
        x0 - 3,
        y0 + lid_height + 8,
        x1 + 3,
        y0 + lid_height + 8 + ribbon_width,
        3,
        ribbon_color,
        outline=INK_SOFT,
        width=2,
    )
    draw_ellipse(
        draw,
        center_x - width * 0.13,
        y0 - 5,
        width * 0.17,
        height * 0.13,
        ribbon_color,
        outline=INK,
        width=4,
        angle=-24,
    )
    draw_ellipse(
        draw,
        center_x + width * 0.13,
        y0 - 5,
        width * 0.17,
        height * 0.13,
        ribbon_color,
        outline=INK,
        width=4,
        angle=24,
    )
    draw_ellipse(draw, center_x, y0 - 2, 7, 7, ribbon_color, outline=INK, width=3)


def build_foreground_layer() -> Image.Image:
    layer = Image.new("RGBA", (RW, RH), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)

    tree_x = 285.0

    # Trunk and festive pot.
    rounded_rect(draw, tree_x - 21, 555, tree_x + 21, 625, 7, "#70432F", outline=INK, width=6)
    draw_polygon(
        draw,
        [(tree_x - 39, 611), (tree_x + 39, 611), (tree_x + 30, 659), (tree_x - 30, 659)],
        RED,
        outline=INK,
        width=6,
    )
    rounded_rect(draw, tree_x - 44, 605, tree_x + 44, 622, 7, GOLD, outline=INK, width=5)

    # Tree tiers from bottom to top.
    tiers = [
        ([(tree_x, 394), (88, 610), (482, 610)], GREEN_DARK),
        ([(tree_x, 282), (138, 478), (432, 478)], GREEN),
        ([(tree_x, 175), (184, 341), (386, 341)], GREEN_LIGHT),
        ([(tree_x, 102), (230, 230), (340, 230)], GREEN),
    ]
    for points, color in tiers:
        draw_polygon(draw, points, color, outline="#0D4B33", width=8)

    # Snow resting on the outer boughs.
    snow_boughs = [
        (100, 598, 185, 600),
        (385, 600, 470, 598),
        (150, 469, 218, 470),
        (352, 470, 420, 469),
        (196, 333, 245, 334),
        (325, 334, 374, 333),
        (238, 224, 267, 224),
        (303, 224, 332, 224),
    ]
    for x0, y0, x1, y1 in snow_boughs:
        points = []
        for index in range(13):
            u = index / 12.0
            points.append((x0 + (x1 - x0) * u, y0 + (y1 - y0) * u + 3 * math.sin(u * 3 * math.pi)))
        stroke(draw, points, SNOW, 9)
        draw_ellipse(draw, x0, y0, 8, 6, SNOW)
        draw_ellipse(draw, x1, y1, 8, 6, SNOW)

    # Ornaments.
    ornaments = [
        (250, 250, 10, RED),
        (318, 266, 11, GOLD),
        (218, 354, 12, TEAL),
        (282, 370, 12, RED),
        (345, 350, 11, PURPLE),
        (177, 435, 13, GOLD),
        (244, 448, 12, RED),
        (314, 455, 12, TEAL),
        (385, 443, 13, GOLD),
        (134, 548, 13, TEAL),
        (204, 562, 13, RED),
        (278, 574, 12, GOLD),
        (353, 561, 13, PURPLE),
        (424, 552, 13, RED),
    ]
    for cx, cy, radius, color in ornaments:
        draw_ellipse(draw, cx, cy, radius, radius, color, outline=INK, width=4)
        draw_ellipse(draw, cx - radius * 0.3, cy - radius * 0.32, radius * 0.27, radius * 0.27, "#FFF8E5")

    # Presents clustered around the tree.
    gifts = [
        (148, 594, 76, 52, "#4D82C4", GOLD, "dots"),
        (212, 606, 84, 52, "#D74955", CREAM, "stripes"),
        (300, 601, 78, 58, "#7659BA", GOLD, "dots"),
        (388, 597, 92, 57, "#F0A53D", RED, "stripes"),
        (247, 550, 56, 42, "#3C9A73", "#FFE18A", "dots"),
        (443, 617, 62, 40, "#D85A7A", TEAL, "stripes"),
    ]
    for center_x, top_y, box_width, box_height, box_color, ribbon_color, pattern in gifts:
        draw_gift(
            draw,
            center_x,
            top_y,
            box_width,
            box_height,
            box_color,
            ribbon_color,
            pattern,
        )

    # Christmas title.
    cn_font = load_font(FONT_CN, 72, FONT_CN_FALLBACK)
    subtitle_font = load_font(FONT_LATIN, 23, FONT_CN_FALLBACK)
    title_x = 866
    title_y = 58
    draw.text(
        pxy(title_x + 4, title_y + 6),
        "圣诞快乐",
        font=cn_font,
        fill="#4B2942",
        anchor="mm",
        stroke_width=px(7),
        stroke_fill="#4B2942",
    )
    draw.text(
        pxy(title_x, title_y),
        "圣诞快乐",
        font=cn_font,
        fill="#FFE48C",
        anchor="mm",
        stroke_width=px(7),
        stroke_fill=RED_DARK,
    )
    draw.text(
        pxy(title_x, 112),
        "MERRY CHRISTMAS",
        font=subtitle_font,
        fill=CREAM,
        anchor="mm",
        stroke_width=px(3),
        stroke_fill="#502B57",
    )

    # Static decorative sparkles around the title.
    for cx, cy, size in (
        (668, 42, 7),
        (1045, 45, 8),
        (1010, 102, 5),
        (686, 100, 5),
        (1068, 123, 6),
    ):
        draw_line(draw, [(cx - size, cy), (cx + size, cy)], GOLD, 3)
        draw_line(draw, [(cx, cy - size), (cx, cy + size)], GOLD, 3)

    return layer


STARS: list[dict[str, float]] = []
_star_random = random.Random(77)
for _ in range(42):
    STARS.append(
        {
            "x": _star_random.uniform(20, WIDTH - 20),
            "y": _star_random.uniform(18, 385),
            "size": _star_random.uniform(2.0, 5.0),
            "phase": _star_random.uniform(0, math.tau),
            "speed": _star_random.uniform(1.8, 4.2),
        }
    )


def draw_twinkling_stars(draw: ImageDraw.ImageDraw, time_value: float) -> None:
    for star in STARS:
        brightness = 0.48 + 0.52 * (0.5 + 0.5 * math.sin(time_value * star["speed"] + star["phase"]))
        color = mix_rgb((91, 86, 133), (255, 247, 195), brightness)
        size = star["size"] * (0.75 + 0.35 * brightness)
        x, y = star["x"], star["y"]
        draw_line(draw, [(x - size, y), (x + size, y)], color, 2)
        draw_line(draw, [(x, y - size), (x, y + size)], color, 2)


SNOW_FAR: list[dict[str, float]] = []
SNOW_NEAR: list[dict[str, float]] = []
_snow_random = random.Random(2025)
for index in range(112):
    item = {
        "x": _snow_random.uniform(0, WIDTH),
        "phase": _snow_random.random(),
        "speed": _snow_random.uniform(25, 48) if index < 75 else _snow_random.uniform(58, 92),
        "size": _snow_random.uniform(1.8, 3.5) if index < 75 else _snow_random.uniform(4.0, 7.4),
        "drift": _snow_random.uniform(8, 25) if index < 75 else _snow_random.uniform(18, 42),
        "freq": _snow_random.uniform(0.5, 1.2),
        "phase2": _snow_random.uniform(0, math.tau),
        "spin": _snow_random.uniform(-1.4, 1.4),
    }
    if index < 75:
        SNOW_FAR.append(item)
    else:
        SNOW_NEAR.append(item)


def draw_snow(draw: ImageDraw.ImageDraw, time_value: float, near: bool) -> None:
    items = SNOW_NEAR if near else SNOW_FAR
    for index, item in enumerate(items):
        y = ((item["phase"] * (HEIGHT + 30) + item["speed"] * time_value) % (HEIGHT + 30)) - 15
        x = item["x"] + item["drift"] * math.sin(time_value * item["freq"] + item["phase2"])
        size = item["size"]
        color = "#FFFFFF" if near else "#DDEBFA"
        if near and size > 6.0 and index % 3 == 0:
            angle = time_value * item["spin"] + item["phase2"]
            for spoke in range(3):
                theta = angle + spoke * math.pi / 3.0
                dx, dy = size * 1.15 * math.cos(theta), size * 1.15 * math.sin(theta)
                draw_line(draw, [(x - dx, y - dy), (x + dx, y + dy)], color, 2)
            draw_ellipse(draw, x, y, size * 0.32, size * 0.32, color)
        else:
            draw_ellipse(draw, x, y, size, size, color)


def draw_antler(
    draw: ImageDraw.ImageDraw,
    base_x: float,
    base_y: float,
    direction: int,
    scale: float,
) -> None:
    main = [
        (base_x, base_y),
        (base_x + direction * 11 * scale, base_y - 24 * scale),
        (base_x + direction * 20 * scale, base_y - 45 * scale),
    ]
    stroke(draw, main, "#E5BF83", 4.5 * scale, outline=INK, outline_width=2.2 * scale)
    branch1 = [
        main[1],
        (base_x + direction * 24 * scale, base_y - 30 * scale),
        (base_x + direction * 31 * scale, base_y - 39 * scale),
    ]
    branch2 = [
        main[2],
        (base_x + direction * 5 * scale, base_y - 53 * scale),
    ]
    stroke(draw, branch1, "#E5BF83", 4.0 * scale, outline=INK, outline_width=2.0 * scale)
    stroke(draw, branch2, "#E5BF83", 4.0 * scale, outline=INK, outline_width=2.0 * scale)


def draw_reindeer(
    draw: ImageDraw.ImageDraw,
    cx: float,
    cy: float,
    time_value: float,
    phase: float,
    scale: float,
    body_color: str,
    lead: bool = False,
) -> None:
    s = scale

    # Tail.
    tail_x, tail_y = cx - 52 * s, cy - 4 * s
    stroke(
        draw,
        [(tail_x + 15 * s, tail_y), (tail_x, tail_y - 10 * s)],
        body_color,
        8 * s,
        outline=INK,
        outline_width=3 * s,
    )
    draw_ellipse(draw, tail_x - 2 * s, tail_y - 11 * s, 8 * s, 7 * s, CREAM, outline=INK, width=3 * s)

    # Galloping legs.
    leg_specs = [
        (-31, 13, 0.0),
        (-17, 16, math.pi),
        (24, 15, math.pi),
        (39, 10, 0.0),
    ]
    for leg_x, leg_y, leg_phase in leg_specs:
        swing = 0.48 * math.sin(time_value * 9.8 + phase + leg_phase)
        start = (cx + leg_x * s, cy + leg_y * s)
        end = (
            start[0] + math.sin(swing) * 30 * s,
            start[1] + math.cos(swing) * 32 * s,
        )
        stroke(draw, [start, end], body_color, 7 * s, outline=INK, outline_width=3 * s)
        draw_ellipse(draw, end[0], end[1], 5.5 * s, 4.5 * s, INK)

    # Antlers and ears sit behind the head.
    head_x, head_y = cx + 47 * s, cy - 21 * s
    draw_antler(draw, head_x - 13 * s, head_y - 15 * s, -1, s)
    draw_antler(draw, head_x + 12 * s, head_y - 17 * s, 1, s)
    ear_left = [
        (head_x - 16 * s, head_y - 14 * s),
        (head_x - 31 * s, head_y - 31 * s),
        (head_x - 4 * s, head_y - 21 * s),
    ]
    ear_right = [
        (head_x + 12 * s, head_y - 17 * s),
        (head_x + 30 * s, head_y - 30 * s),
        (head_x + 23 * s, head_y - 8 * s),
    ]
    draw_polygon(draw, ear_left, body_color, outline=INK, width=4 * s)
    draw_polygon(draw, ear_right, body_color, outline=INK, width=4 * s)

    # Body.
    draw_ellipse(draw, cx, cy, 53 * s, 26 * s, body_color, outline=INK, width=5.5 * s)
    draw_ellipse(draw, cx + 8 * s, cy + 8 * s, 35 * s, 13 * s, mix_rgb(hex_rgb(body_color), (255, 245, 225), 0.25))

    # Neck and head.
    neck = [
        (cx + 27 * s, cy - 5 * s),
        (cx + 50 * s, cy - 30 * s),
        (cx + 64 * s, cy - 17 * s),
        (cx + 42 * s, cy + 11 * s),
    ]
    draw_polygon(draw, neck, body_color, outline=INK, width=5 * s)
    draw_ellipse(draw, head_x, head_y, 25 * s, 20 * s, body_color, outline=INK, width=5 * s)
    snout_x, snout_y = head_x + 19 * s, head_y + 6 * s
    draw_ellipse(draw, snout_x, snout_y, 18 * s, 12.5 * s, "#D9A77C", outline=INK, width=4 * s)

    # Harness and collar.
    collar = [(cx + 23 * s, cy - 19 * s), (cx + 43 * s, cy + 5 * s)]
    draw_line(draw, collar, RED, 6 * s)
    draw_line(draw, [(cx - 2 * s, cy - 25 * s), (cx + 6 * s, cy + 24 * s)], RED, 5 * s)
    draw_ellipse(draw, cx + 4 * s, cy + 16 * s, 5 * s, 5 * s, GOLD, outline=INK, width=2 * s)

    # Face.
    draw_ellipse(draw, head_x + 7 * s, head_y - 5 * s, 3.7 * s, 4.2 * s, "#20171D")
    draw_ellipse(draw, head_x + 8 * s, head_y - 6.5 * s, 1.2 * s, 1.2 * s, "#FFFFFF")
    nose_x, nose_y = snout_x + 14 * s, snout_y - 1 * s
    if lead:
        draw_ellipse(draw, nose_x, nose_y, 8.5 * s, 8.5 * s, "#FF4155", outline=INK, width=3 * s)
        draw_ellipse(draw, nose_x - 2 * s, nose_y - 2 * s, 2.5 * s, 2.5 * s, "#FFD9D9")
    else:
        draw_ellipse(draw, nose_x, nose_y, 5 * s, 4.5 * s, "#3A2227")
    mouth = [(nose_x - 1 * s, nose_y + 3 * s), (snout_x + 5 * s, snout_y + 8 * s)]
    draw_line(draw, mouth, INK, 2.5 * s)


def draw_santa_sleigh(
    draw: ImageDraw.ImageDraw,
    time_value: float,
    duration: float,
) -> None:
    progress = clamp(time_value / duration)
    ox = 118.0 + 602.0 * progress
    oy = 205.0 + 14.0 * math.sin(time_value * 1.85) + 7.0 * math.sin(time_value * 3.7)

    # Twinkling stardust behind the sleigh.
    for index in range(4):
        trail_x = ox - 112 - index * 19
        trail_y = oy + 8 + 12 * math.sin(time_value * 3.0 + index)
        radius = 2.0 + 1.8 * (0.5 + 0.5 * math.sin(time_value * 5.0 + index * 1.6))
        draw_ellipse(draw, trail_x, trail_y, radius, radius, "#FFE8A0")

    second_x, second_y = ox + 235.0, oy + 8.0
    lead_x, lead_y = ox + 357.0, oy - 3.0

    # Reins and harness lines.
    stroke(
        draw,
        [(ox + 63, oy + 2), (second_x - 75, second_y + 4), (second_x - 45, second_y + 2)],
        GOLD_DARK,
        4,
        outline=INK,
        outline_width=2,
    )
    stroke(
        draw,
        [(second_x + 41, second_y + 2), (lead_x - 72, lead_y + 4), (lead_x - 43, lead_y + 2)],
        GOLD_DARK,
        4,
        outline=INK,
        outline_width=2,
    )

    draw_reindeer(
        draw,
        second_x,
        second_y,
        time_value,
        1.5,
        0.84,
        "#8E5A46",
        lead=False,
    )
    draw_reindeer(
        draw,
        lead_x,
        lead_y,
        time_value,
        0.2,
        0.94,
        "#AA603B",
        lead=True,
    )

    # Sleigh runners.
    runner = [
        (ox - 96, oy + 48),
        (ox - 89, oy + 57),
        (ox - 58, oy + 61),
        (ox + 36, oy + 61),
        (ox + 59, oy + 53),
        (ox + 72, oy + 34),
        (ox + 84, oy + 34),
        (ox + 80, oy + 49),
    ]
    stroke(draw, runner, GOLD, 6, outline=INK, outline_width=3)
    draw_line(draw, [(ox - 81, oy + 51), (ox + 47, oy + 51)], GOLD, 4)
    draw_line(draw, [(ox - 58, oy + 34), (ox - 54, oy + 50)], INK, 5)
    draw_line(draw, [(ox + 30, oy + 34), (ox + 34, oy + 50)], INK, 5)

    # Seat back.
    rounded_rect(
        draw,
        ox - 94,
        oy - 77,
        ox - 58,
        oy + 4,
        12,
        RED,
        outline=INK,
        width=6,
    )
    draw_line(draw, [(ox - 87, oy - 63), (ox - 64, oy - 63)], GOLD, 5)

    # Main red sleigh body.
    sleigh_body = [
        (ox - 100, oy - 7),
        (ox - 78, oy - 29),
        (ox - 37, oy - 35),
        (ox + 18, oy - 29),
        (ox + 70, oy - 7),
        (ox + 61, oy + 32),
        (ox + 43, oy + 43),
        (ox - 68, oy + 43),
        (ox - 94, oy + 27),
    ]
    draw_polygon(draw, sleigh_body, RED, outline=INK, width=7)
    draw_line(
        draw,
        [(ox - 83, oy - 9), (ox - 35, oy - 21), (ox + 15, oy - 16), (ox + 55, oy)],
        GOLD,
        6,
    )
    draw_line(
        draw,
        [(ox - 76, oy + 30), (ox - 27, oy + 36), (ox + 42, oy + 31)],
        "#F58A6C",
        5,
    )

    # Presents piled in the back.
    draw_gift(draw, ox - 62, oy - 71, 35, 34, "#3B9B70", GOLD, "dots")
    draw_gift(draw, ox - 40, oy - 64, 31, 28, "#4D86CA", "#FF7890", "stripes")

    # Santa's body.
    rounded_rect(
        draw,
        ox - 29,
        oy - 67,
        ox + 24,
        oy - 7,
        18,
        RED,
        outline=INK,
        width=6,
    )
    draw_line(draw, [(ox - 28, oy - 36), (ox + 23, oy - 36)], "#2D2632", 8)
    rounded_rect(draw, ox - 5, oy - 43, ox + 10, oy - 29, 3, GOLD, outline=INK, width=3)
    rounded_rect(draw, ox - 3, oy - 41, ox + 8, oy - 31, 2, "#2D2632")

    # Santa's arm and mitten.
    arm_points = [(ox + 17, oy - 57), (ox + 48, oy - 47), (ox + 66, oy - 36)]
    stroke(draw, arm_points, RED, 13, outline=INK, outline_width=4)
    draw_ellipse(draw, ox + 68, oy - 34, 10, 10, CREAM, outline=INK, width=4)
    stroke(
        draw,
        [(ox + 72, oy - 35), (ox + 115, oy - 25), (ox + 165, oy - 3)],
        GOLD_DARK,
        3,
        outline=INK,
        outline_width=1.5,
    )

    # Head, beard, hat and face.
    head_x, head_y = ox - 4.0, oy - 89.0
    draw_ellipse(draw, head_x - 2, head_y + 15, 29, 25, CREAM, outline=INK, width=5)
    draw_ellipse(draw, head_x, head_y, 23, 22, "#F3C6A4", outline=INK, width=5)
    draw_ellipse(draw, head_x - 13, head_y + 11, 16, 12, CREAM, outline=INK, width=4, angle=-15)
    draw_ellipse(draw, head_x + 13, head_y + 11, 16, 12, CREAM, outline=INK, width=4, angle=15)
    draw_ellipse(draw, head_x - 8, head_y - 2, 3.2, 3.8, "#261A20")
    draw_ellipse(draw, head_x + 8, head_y - 2, 3.2, 3.8, "#261A20")
    draw_ellipse(draw, head_x, head_y + 6, 5, 4.5, "#E98C88")

    hat_points = [
        (head_x - 27, head_y - 15),
        (head_x + 20, head_y - 18),
        (head_x - 33, head_y - 49),
    ]
    draw_polygon(draw, hat_points, RED, outline=INK, width=5)
    rounded_rect(
        draw,
        head_x - 30,
        head_y - 24,
        head_x + 24,
        head_y - 11,
        7,
        CREAM,
        outline=INK,
        width=5,
    )
    draw_ellipse(draw, head_x - 37, head_y - 50, 11, 11, CREAM, outline=INK, width=4)


def draw_tree_lights(draw: ImageDraw.ImageDraw, time_value: float) -> None:
    # Garland strings.
    for garland in TREE_GARLANDS:
        points = []
        for index in range(49):
            u = index / 48.0
            x = float(garland["x0"]) + (float(garland["x1"]) - float(garland["x0"])) * u
            y = float(garland["y"]) + float(garland["amp"]) * math.sin(4.0 * math.pi * u)
            points.append((x, y))
        draw_line(draw, points, "#B19346", 3)

    # Twinkling bulbs.
    for bulb in TREE_BULBS:
        brightness = 0.55 + 0.45 * (0.5 + 0.5 * math.sin(time_value * 4.7 + float(bulb["phase"])))
        base = hex_rgb(str(bulb["color"]))
        outer = mix_rgb((127, 96, 50), base, brightness)
        x, y = float(bulb["x"]), float(bulb["y"])
        radius = 6.0 + 2.5 * brightness
        draw_ellipse(draw, x, y, radius + 3.0, radius + 3.0, "#5B512D")
        draw_ellipse(draw, x, y, radius, radius, outer, outline="#4C4024", width=2)
        draw_ellipse(draw, x - radius * 0.28, y - radius * 0.3, radius * 0.34, radius * 0.34, "#FFFBE7")

    # Pulsing star on top.
    pulse = 0.5 + 0.5 * math.sin(time_value * 5.2)
    center_x, center_y = 285.0, 94.0
    ray_length = 33.0 + 7.0 * pulse
    for index in range(12):
        theta = index * math.tau / 12.0 + time_value * 0.18
        length = ray_length if index % 2 == 0 else ray_length * 0.72
        draw_line(
            draw,
            [
                (center_x + 9 * math.cos(theta), center_y + 9 * math.sin(theta)),
                (center_x + length * math.cos(theta), center_y + length * math.sin(theta)),
            ],
            GOLD,
            4,
        )
    star_points = []
    outer_radius = 27.0 + 3.0 * pulse
    inner_radius = 12.0
    for index in range(10):
        theta = -math.pi / 2.0 + index * math.pi / 5.0
        radius = outer_radius if index % 2 == 0 else inner_radius
        star_points.append(
            (center_x + radius * math.cos(theta), center_y + radius * math.sin(theta))
        )
    draw_polygon(draw, star_points, "#FFE16B", outline=RED_DARK, width=5)
    draw_ellipse(draw, center_x - 4, center_y - 4, 5.5, 5.5, "#FFFBE7")

    # Extra sparkles around the star.
    for index, (cx, cy) in enumerate(((204, 146), (368, 152), (230, 62), (342, 57))):
        size = 3.5 + 2.5 * (0.5 + 0.5 * math.sin(time_value * 4.2 + index * 1.3))
        color = "#FFF1A8" if index % 2 == 0 else "#FFB3C8"
        draw_line(draw, [(cx - size, cy), (cx + size, cy)], color, 2.5)
        draw_line(draw, [(cx, cy - size), (cx, cy + size)], color, 2.5)


def draw_child(draw: ImageDraw.ImageDraw, time_value: float, beat: float) -> None:
    bounce = 4.0 * abs(math.sin(math.pi * beat))
    root_x = 560.0
    root_y = 646.0 - bounce

    def p(x: float, y: float) -> tuple[float, float]:
        return root_x + x, root_y + y

    def local_ellipse(x: float, y: float, rx: float, ry: float, fill, outline=None, width=0.0):
        gx, gy = p(x, y)
        draw_ellipse(draw, gx, gy, rx, ry, fill, outline=outline, width=width)

    def local_rect(x0: float, y0: float, x1: float, y1: float, radius: float, fill, outline=None, width=0.0):
        gx0, gy0 = p(x0, y0)
        gx1, gy1 = p(x1, y1)
        rounded_rect(draw, gx0, gy0, gx1, gy1, radius, fill, outline=outline, width=width)

    draw_ellipse(draw, root_x, 652, 51 - bounce * 2, 11, "#BFD6E5")

    # Boots and legs.
    for side in (-1, 1):
        local_rect(side * 21 - 10, -42, side * 21 + 10, -8, 7, "#34446F", outline=INK, width=4)
        local_rect(
            side * 22 - 16,
            -14,
            side * 22 + 16,
            2,
            8,
            "#5A382F",
            outline=INK,
            width=4,
        )

    # Left arm holding a candy cane.
    left_arm = [p(-35, -103), p(-55, -79), p(-61, -54)]
    stroke(draw, left_arm, RED, 13, outline=INK, outline_width=5)
    draw_ellipse(draw, *p(-62, -49), 11, 11, CREAM, outline=INK, width=4)
    candy_x, candy_y = p(-67, -51)
    stroke(
        draw,
        [(candy_x + 2, candy_y + 25), (candy_x + 2, candy_y - 52), (candy_x + 12, candy_y - 62), (candy_x + 23, candy_y - 54)],
        "#FFF8EB",
        8,
        outline=INK,
        outline_width=3,
    )
    for offset in (-36, -19, -2):
        draw_line(
            draw,
            [(candy_x - 3, candy_y + offset), (candy_x + 8, candy_y + offset - 5)],
            RED,
            5,
        )

    # Red winter coat.
    local_rect(-41, -119, 41, -35, 20, RED, outline=INK, width=6)
    local_rect(-39, -45, 39, -35, 5, CREAM, outline=INK_SOFT, width=2)
    draw_line(draw, [p(0, -106), p(0, -48)], "#B92F43", 4)
    for button_y in (-91, -69, -49):
        local_ellipse(0, button_y, 5, 5, GOLD, outline=INK, width=2)

    # Scarf and animated tail.
    scarf_tail_wave = 9.0 * math.sin(time_value * 7.0) + 5.0 * math.sin(time_value * 3.1)
    scarf_tail = [
        p(-33, -115),
        p(-58, -110 + scarf_tail_wave * 0.4),
        p(-78, -99 + scarf_tail_wave),
    ]
    stroke(draw, scarf_tail, TEAL, 12, outline=INK, outline_width=4)
    local_rect(-42, -127, 42, -106, 9, TEAL, outline=INK, width=5)
    for stripe_x in (-25, 0, 25):
        draw_line(draw, [p(stripe_x, -123), p(stripe_x, -110)], "#E8FFF9", 3)

    # Waving right arm.
    wave_angle = 0.42 * math.sin(time_value * 7.6) + 0.12
    shoulder = p(37, -101)
    elbow = p(64, -132)
    hand_x = elbow[0] + 42.0 * math.sin(wave_angle)
    hand_y = elbow[1] - 42.0 * math.cos(wave_angle)
    stroke(
        draw,
        [shoulder, elbow, (hand_x, hand_y)],
        RED,
        13,
        outline=INK,
        outline_width=5,
    )
    draw_ellipse(draw, hand_x, hand_y, 11, 11, CREAM, outline=INK, width=4)

    # Head.
    head_x, head_y = p(0, -153)
    draw_ellipse(draw, head_x, head_y, 36, 36, "#F2C5A4", outline=INK, width=6)
    draw_ellipse(draw, head_x - 21, head_y + 9, 7, 5, "#F19193")
    draw_ellipse(draw, head_x + 21, head_y + 9, 7, 5, "#F19193")
    for eye_x in (-13, 13):
        draw_ellipse(draw, head_x + eye_x, head_y - 4, 3.5, 4.2, "#25191F")
        draw_ellipse(draw, head_x + eye_x - 1, head_y - 5.5, 1.1, 1.1, "#FFFFFF")
    smile = [
        (head_x - 12, head_y + 12),
        (head_x, head_y + 19),
        (head_x + 12, head_y + 12),
    ]
    draw_line(draw, smile, INK, 4)
    draw_ellipse(draw, head_x, head_y + 6, 3, 2.5, "#D77A78")

    # Yellow beanie, brim and pom-pom.
    beanie = [
        (head_x - 38, head_y - 18),
        (head_x - 31, head_y - 48),
        (head_x, head_y - 59),
        (head_x + 31, head_y - 48),
        (head_x + 38, head_y - 18),
    ]
    draw_polygon(draw, beanie, GOLD, outline=INK, width=6)
    rounded_rect(
        draw,
        head_x - 40,
        head_y - 25,
        head_x + 40,
        head_y - 11,
        8,
        CREAM,
        outline=INK,
        width=5,
    )
    draw_ellipse(draw, head_x, head_y - 66, 11, 11, CREAM, outline=INK, width=4)


def draw_dog(draw: ImageDraw.ImageDraw, time_value: float, beat: float) -> None:
    hop = 3.0 * abs(math.sin(math.pi * beat + 0.6))
    root_x = 724.0
    root_y = 646.0 - hop

    def p(x: float, y: float) -> tuple[float, float]:
        return root_x + x, root_y + y

    draw_ellipse(draw, root_x, 653, 65 - hop * 2, 11, "#BCD4E4")

    # Wagging tail.
    wag = 12.0 * math.sin(time_value * 8.5)
    tail = [p(-38, -36), p(-65, -50 + wag * 0.25), p(-73, -73 + wag)]
    stroke(draw, tail, ORANGE, 12, outline=INK, outline_width=5)
    draw_ellipse(draw, *tail[-1], 10, 10, CREAM, outline=INK, width=4)

    # Ears behind head.
    head_x, head_y = 43.0, -68.0
    left_ear = [p(19, -86), p(17, -119), p(43, -95)]
    right_ear = [p(51, -91), p(69, -119), p(76, -83)]
    draw_polygon(draw, left_ear, ORANGE, outline=INK, width=5)
    draw_polygon(draw, right_ear, ORANGE, outline=INK, width=5)
    draw_polygon(draw, [p(23, -91), p(22, -109), p(36, -96)], "#F4A6A0")
    draw_polygon(draw, [p(60, -94), p(67, -109), p(70, -90)], "#F4A6A0")

    # Legs and body.
    for leg_x in (-28, 17):
        leg = [p(leg_x, -18), p(leg_x - 2, 1)]
        stroke(draw, leg, ORANGE, 11, outline=INK, outline_width=4)
        draw_ellipse(draw, *p(leg_x - 2, 4), 12, 7, CREAM, outline=INK, width=3)
    gx, gy = p(0, -36)
    draw_ellipse(draw, gx, gy, 49, 30, ORANGE, outline=INK, width=6)
    draw_ellipse(draw, *p(9, -29), 29, 18, CREAM)

    # Head, muzzle and face.
    hx, hy = p(head_x, head_y)
    draw_ellipse(draw, hx, hy, 35, 31, ORANGE, outline=INK, width=6)
    draw_ellipse(draw, *p(58, -59), 23, 18, CREAM, outline=INK, width=4)
    draw_ellipse(draw, *p(74, -61), 7, 5.5, "#2A1C21")
    for eye_x, eye_y in ((33, -73), (55, -74)):
        ex, ey = p(eye_x, eye_y)
        draw_ellipse(draw, ex, ey, 4, 4.7, "#24191F")
        draw_ellipse(draw, ex - 1.2, ey - 1.5, 1.2, 1.2, "#FFFFFF")
    smile = [p(55, -52), p(67, -46), p(80, -51)]
    draw_line(draw, smile, INK, 4)
    draw_ellipse(draw, *p(77, -47), 6, 5, "#F17F8E")

    # Festive collar.
    collar = [p(22, -40), p(48, -25), p(64, -43)]
    draw_line(draw, collar, GREEN, 7)
    draw_ellipse(draw, *p(46, -29), 7, 7, GOLD, outline=INK, width=3)


def draw_bunny(draw: ImageDraw.ImageDraw, time_value: float, beat: float) -> None:
    hop = 8.0 * abs(math.sin(math.pi * beat + 0.9))
    root_x = 886.0
    root_y = 657.0 - hop

    def p(x: float, y: float) -> tuple[float, float]:
        return root_x + x, root_y + y

    draw_ellipse(draw, root_x, 662, 40 - hop * 1.4, 8, "#BBD3E3")

    # Tail.
    tx, ty = p(-27, -31)
    draw_ellipse(draw, tx, ty, 12, 12, "#FFFFFF", outline=INK, width=4)

    # Long ears.
    ear_sway = 5.0 * math.sin(time_value * 4.7)
    for side, center_x, angle in ((-1, -12, -11 + ear_sway), (1, 12, 11 - ear_sway)):
        ex, ey = p(center_x, -96)
        draw_ellipse(draw, ex, ey, 9, 31, "#E8EEF4", outline=INK, width=5, angle=angle)
        draw_ellipse(draw, ex, ey, 4, 21, "#F3A7B7", angle=angle)

    # Feet and body.
    for foot_x in (-16, 16):
        fx, fy = p(foot_x, -5)
        draw_ellipse(draw, fx, fy, 16, 8, "#E8EEF4", outline=INK, width=4)
    bx, by = p(0, -36)
    draw_ellipse(draw, bx, by, 28, 39, "#E8EEF4", outline=INK, width=6)
    draw_ellipse(draw, *p(0, -29), 18, 27, "#FFFFFF")
    for arm_x in (-27, 27):
        arm = [p(arm_x, -48), p(arm_x + (9 if arm_x > 0 else -9), -30)]
        stroke(draw, arm, "#E8EEF4", 10, outline=INK, outline_width=4)

    # Red scarf.
    sx, sy = p(0, -53)
    rounded_rect(draw, sx - 25, sy - 7, sx + 25, sy + 8, 7, RED, outline=INK, width=4)
    scarf_tail = [p(18, -50), p(34, -40 + 5 * math.sin(time_value * 6)), p(39, -28)]
    stroke(draw, scarf_tail, RED, 10, outline=INK, outline_width=4)

    # Head and face.
    hx, hy = p(0, -69)
    draw_ellipse(draw, hx, hy, 28, 26, "#E8EEF4", outline=INK, width=6)
    for eye_x in (-10, 10):
        ex, ey = p(eye_x, -73)
        draw_ellipse(draw, ex, ey, 3.3, 4.0, "#24191F")
        draw_ellipse(draw, ex - 1, ey - 1.4, 1, 1, "#FFFFFF")
    draw_ellipse(draw, *p(0, -64), 5, 4, "#E9859B", outline=INK, width=2)
    draw_line(draw, [p(0, -60), p(0, -55)], INK, 3)
    draw_line(draw, [p(0, -55), p(-9, -50)], INK, 3)
    draw_line(draw, [p(0, -55), p(9, -50)], INK, 3)


def render_video(background: Image.Image, foreground: Image.Image) -> None:
    command = [
        "ffmpeg",
        "-y",
        "-loglevel",
        "error",
        "-f",
        "rawvideo",
        "-vcodec",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        f"{WIDTH}x{HEIGHT}",
        "-r",
        str(FPS),
        "-i",
        "-",
        "-i",
        str(AUDIO_PATH),
        "-vf",
        "fade=t=in:st=0:d=0.35,fade=t=out:st=13.72:d=0.88",
        "-c:v",
        "libx264",
        "-preset",
        "medium",
        "-crf",
        "17",
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        "-metadata",
        "title=圣诞快乐",
        "-movflags",
        "+faststart",
        "-shortest",
        str(VIDEO_PATH),
    ]
    process = subprocess.Popen(command, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    assert process.stdin is not None
    poster_frame = int(round(8.2 * FPS))

    try:
        for frame_index in range(FRAME_COUNT):
            time_value = frame_index / FPS
            beat = time_value / BEAT_SECONDS

            frame = background.copy()
            draw = ImageDraw.Draw(frame)
            draw_twinkling_stars(draw, time_value)
            draw_snow(draw, time_value, near=False)
            draw_santa_sleigh(draw, time_value, DURATION)

            frame = Image.alpha_composite(frame.convert("RGBA"), foreground).convert("RGB")
            draw = ImageDraw.Draw(frame)
            draw_tree_lights(draw, time_value)
            draw_child(draw, time_value, beat)
            draw_dog(draw, time_value, beat)
            draw_bunny(draw, time_value, beat)
            draw_snow(draw, time_value, near=True)

            final_frame = frame.resize((WIDTH, HEIGHT), Image.Resampling.LANCZOS)
            if frame_index == poster_frame:
                final_frame.save(POSTER_PATH, quality=95)
            process.stdin.write(final_frame.tobytes())
    finally:
        process.stdin.close()

    stderr = process.stderr.read().decode("utf-8", errors="replace") if process.stderr else ""
    return_code = process.wait()
    if return_code != 0:
        raise RuntimeError(f"ffmpeg failed with code {return_code}: {stderr}")


def add_sound(
    mix: np.ndarray,
    signal: np.ndarray,
    start: float,
    gain: float,
    sample_rate: int,
    pan: float = 0.0,
) -> None:
    start_index = int(round(start * sample_rate))
    if start_index >= len(mix):
        return
    count = min(len(signal), len(mix) - start_index)
    if count <= 0:
        return
    pan = clamp(pan, -1.0, 1.0)
    left_gain = math.sqrt((1.0 - pan) * 0.5)
    right_gain = math.sqrt((1.0 + pan) * 0.5)
    mix[start_index : start_index + count, 0] += signal[:count] * gain * left_gain
    mix[start_index : start_index + count, 1] += signal[:count] * gain * right_gain


def normalize_signal(signal: np.ndarray, peak: float = 1.0) -> np.ndarray:
    maximum = float(np.max(np.abs(signal)))
    return signal if maximum < 1e-8 else signal * (peak / maximum)


def build_soundtrack() -> None:
    sample_rate = 44100
    sample_count = int(round(DURATION * sample_rate))
    mix = np.zeros((sample_count, 2), dtype=np.float64)
    rng = np.random.default_rng(1225)

    def make_bell(frequency: float, duration: float = 0.9) -> np.ndarray:
        t = np.arange(int(sample_rate * duration)) / sample_rate
        phase = math.tau * frequency * t
        wave_shape = (
            np.sin(phase)
            + 0.36 * np.sin(phase * 2.01)
            + 0.16 * np.sin(phase * 4.02)
            + 0.08 * np.sin(phase * 5.97)
        )
        envelope = (1.0 - np.exp(-t * 520.0)) * np.exp(-t * 4.5)
        return normalize_signal(wave_shape * envelope, 0.9)

    def make_pad(frequencies: list[float], duration: float) -> np.ndarray:
        t = np.arange(int(sample_rate * duration)) / sample_rate
        wave_shape = np.zeros_like(t)
        for frequency in frequencies:
            phase = math.tau * frequency * t
            wave_shape += np.sin(phase)
            wave_shape += 0.28 * np.sin(phase * 2.0 + 0.12)
            wave_shape += 0.10 * np.sin(phase * 3.0)
        wave_shape /= len(frequencies)
        attack = np.clip(t / 0.16, 0.0, 1.0)
        release = np.clip((duration - t) / 0.2, 0.0, 1.0)
        shimmer = 0.86 + 0.14 * np.sin(math.tau * 2.0 * t)
        return normalize_signal(wave_shape * attack * release * shimmer, 0.85)

    def make_bass(frequency: float, duration: float = 0.46) -> np.ndarray:
        t = np.arange(int(sample_rate * duration)) / sample_rate
        phase = math.tau * frequency * t
        wave_shape = np.sin(phase) + 0.32 * np.sin(phase * 2.0) + 0.10 * np.sin(phase * 3.0)
        envelope = (1.0 - np.exp(-t * 160.0)) * np.exp(-t * 5.2)
        return normalize_signal(wave_shape * envelope, 0.9)

    def make_jingle(duration: float = 0.20) -> np.ndarray:
        t = np.arange(int(sample_rate * duration)) / sample_rate
        noise = rng.normal(0.0, 1.0, len(t))
        bright = np.diff(np.diff(noise, prepend=noise[0]), prepend=noise[0])
        metal = (
            0.52 * np.sin(math.tau * 3180.0 * t + 0.2 * np.sin(math.tau * 38.0 * t))
            + 0.36 * np.sin(math.tau * 4270.0 * t)
            + 0.28 * np.sin(math.tau * 5340.0 * t)
        )
        bursts = np.zeros_like(t)
        for offset, strength in ((0.0, 1.0), (0.042, 0.72), (0.088, 0.50)):
            shifted = np.clip(t - offset, 0.0, None)
            bursts += strength * np.exp(-shifted * 55.0) * (t >= offset)
        wave_shape = (0.34 * bright + metal) * bursts
        return normalize_signal(wave_shape, 0.8)

    # Frequencies in C major.
    E4, F4, G4, C5 = 329.63, 349.23, 392.00, 523.25
    D4 = 293.66

    melody = [
        (0.0, 1.0, E4),
        (1.0, 1.0, E4),
        (2.0, 1.0, E4),
        (3.0, 1.0, E4),
        (4.0, 1.0, E4),
        (5.0, 1.0, E4),
        (6.0, 1.0, E4),
        (7.0, 1.0, G4),
        (8.0, 1.0, C5),
        (9.0, 1.0, D4),
        (10.0, 1.0, E4),
        (11.0, 1.0, F4),
        (12.0, 1.0, F4),
        (13.0, 1.0, F4),
        (14.0, 1.0, F4),
        (15.0, 1.0, E4),
        (16.0, 1.0, E4),
        (17.0, 1.0, E4),
        (18.0, 1.0, E4),
        (19.0, 1.0, D4),
        (20.0, 1.0, D4),
        (21.0, 1.0, E4),
        (22.0, 1.0, D4),
        (23.0, 1.0, G4),
        (24.0, 1.0, E4),
        (25.0, 1.0, E4),
        (26.0, 1.0, E4),
        (27.0, 1.0, G4),
        (28.0, 1.0, C5),
        (29.0, 1.0, D4),
        (30.0, 1.0, E4),
        (31.0, 1.35, C5),
    ]

    bars = [
        (130.81, [130.81, 164.81, 196.00]),  # C
        (130.81, [130.81, 164.81, 196.00]),  # C
        (130.81, [130.81, 164.81, 196.00]),  # C
        (174.61, [174.61, 220.00, 261.63]),  # F
        (130.81, [130.81, 164.81, 196.00]),  # C
        (174.61, [174.61, 220.00, 261.63]),  # F
        (196.00, [196.00, 246.94, 293.66]),  # G
        (130.81, [130.81, 164.81, 196.00]),  # C
    ]

    for bar_index, (bass_frequency, pad_frequencies) in enumerate(bars):
        bar_start = bar_index * 4.0 * BEAT_SECONDS
        bar_duration = 4.0 * BEAT_SECONDS + 0.16
        add_sound(mix, make_pad(pad_frequencies, bar_duration), bar_start, 0.16, sample_rate)
        for local_beat in (0.0, 2.0):
            add_sound(
                mix,
                make_bass(bass_frequency / 2.0, BEAT_SECONDS * 1.2),
                bar_start + local_beat * BEAT_SECONDS,
                0.24,
                sample_rate,
            )

    for start_beat, beat_length, frequency in melody:
        note_duration = max(0.58, BEAT_SECONDS * beat_length * 1.65)
        note = make_bell(frequency, note_duration)
        pan = 0.16 * math.sin(start_beat * 0.8)
        add_sound(
            mix,
            note,
            start_beat * BEAT_SECONDS,
            0.34,
            sample_rate,
            pan=pan,
        )

    jingles = [make_jingle(), make_jingle(), make_jingle(), make_jingle()]
    for eighth in range(64):
        jingle = jingles[eighth % len(jingles)]
        gain = 0.15 if eighth % 2 == 0 else 0.105
        pan = -0.28 if eighth % 2 == 0 else 0.28
        add_sound(
            mix,
            jingle,
            eighth * BEAT_SECONDS * 0.5,
            gain,
            sample_rate,
            pan=pan,
        )

    # Final high bell sparkle and a soft music-box run.
    for index, frequency in enumerate((523.25, 659.25, 783.99, 1046.50)):
        add_sound(
            mix,
            make_bell(frequency, 0.72),
            31.0 * BEAT_SECONDS + index * BEAT_SECONDS * 0.25,
            0.20,
            sample_rate,
            pan=(-0.35 + index * 0.22),
        )

    # Simple room echo for a snow-globe feeling.
    dry = mix.copy()
    for delay_seconds, gain in ((0.12, 0.11), (0.24, 0.065), (0.38, 0.035)):
        delay = int(round(delay_seconds * sample_rate))
        if delay < sample_count:
            mix[delay:, 0] += dry[:-delay, 1] * gain
            mix[delay:, 1] += dry[:-delay, 0] * gain

    time_axis = np.arange(sample_count) / sample_rate
    fade = np.ones(sample_count)
    fade *= np.clip(time_axis / 0.35, 0.0, 1.0)
    fade *= np.clip((DURATION - time_axis) / 0.92, 0.0, 1.0) ** 1.25
    mix *= fade[:, None]
    mix -= mix.mean(axis=0, keepdims=True)
    peak = float(np.max(np.abs(mix)))
    mix = np.tanh(mix / peak * 1.18)
    mix *= 0.90 / float(np.max(np.abs(mix)))

    pcm = np.int16(np.clip(mix, -1.0, 1.0) * 32767.0)
    with wave.open(str(AUDIO_PATH), "wb") as wav_file:
        wav_file.setnchannels(2)
        wav_file.setsampwidth(2)
        wav_file.setframerate(sample_rate)
        wav_file.writeframes(pcm.tobytes())


def main() -> None:
    print("Building Christmas soundtrack...")
    build_soundtrack()
    print("Building layered winter scene...")
    background = build_base_background()
    foreground = build_foreground_layer()
    print("Rendering video...")
    render_video(background, foreground)
    print(f"Saved video: {VIDEO_PATH}")
    print(f"Saved poster: {POSTER_PATH}")
    print(f"Saved soundtrack: {AUDIO_PATH}")


if __name__ == "__main__":
    main()
