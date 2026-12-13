#!/usr/bin/env python3
"""Procedurally generate OBLIVION OS wallpapers and background elements.

No external images or image-generation services are used: everything is
drawn with QPainter + numpy, deterministically (fixed seeds), so the assets
are reproducible and licence-clean.

    python3 scripts/generate_assets.py            # all assets
    python3 scripts/generate_assets.py --quick    # 1920x1080 only
"""
from __future__ import annotations

import argparse
import math
import os
import random
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import numpy as np  # noqa: E402
from PySide6.QtCore import QPointF, QRectF, Qt  # noqa: E402
from PySide6.QtGui import (QBrush, QColor, QFont, QFontDatabase, QGuiApplication, QImage, QLinearGradient,  # noqa: E402
                           QPainter, QPainterPath, QPen, QRadialGradient)

ROOT = Path(__file__).resolve().parents[1]
WALL = ROOT / "branding" / "wallpapers"
BG = ROOT / "assets" / "backgrounds"

OBSIDIAN = QColor("#05090D")
GRAPHITE = QColor("#0B1219")
CYAN = QColor("#00D9FF")
ICE = QColor("#73E8FF")
STEEL = QColor("#126B91")
WHITE = QColor("#EAF7FC")


def c(col: QColor, a: float) -> QColor:
    q = QColor(col)
    q.setAlphaF(max(0.0, min(1.0, a)))
    return q


def new_image(w: int, h: int, fill: QColor = OBSIDIAN) -> QImage:
    img = QImage(w, h, QImage.Format.Format_ARGB32_Premultiplied)
    img.fill(fill)
    return img


def painter(img: QImage) -> QPainter:
    p = QPainter(img)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
    return p


def stars(p: QPainter, w: int, h: int, n: int, rng: random.Random, ymax: float = 1.0) -> None:
    p.setPen(Qt.PenStyle.NoPen)
    for _ in range(n):
        x, y = rng.uniform(0, w), rng.uniform(0, h * ymax)
        r = rng.choice([0.6, 0.8, 1.0, 1.0, 1.4, 2.0])
        p.setBrush(c(WHITE if rng.random() < 0.7 else ICE, rng.uniform(0.15, 0.85)))
        p.drawEllipse(QPointF(x, y), r, r)


def vignette(p: QPainter, w: int, h: int, strength: float = 0.75) -> None:
    g = QRadialGradient(QPointF(w / 2, h / 2), max(w, h) * 0.75)
    g.setColorAt(0.55, c(OBSIDIAN, 0))
    g.setColorAt(1.0, c(OBSIDIAN, strength))
    p.fillRect(0, 0, w, h, QBrush(g))


def fbm_noise(w: int, h: int, seed: int, octaves: int = 5) -> np.ndarray:
    rng = np.random.default_rng(seed)
    out = np.zeros((h, w), dtype=np.float32)
    amp, total = 1.0, 0.0
    for o in range(octaves):
        gh, gw = 3 * 2 ** o + 1, int(3 * 2 ** o * w / h) + 1
        grid = rng.random((gh, gw)).astype(np.float32)
        ys = np.linspace(0, gh - 1, h)
        xs = np.linspace(0, gw - 1, w)
        y0 = np.floor(ys).astype(int); x0 = np.floor(xs).astype(int)
        y1 = np.minimum(y0 + 1, gh - 1); x1 = np.minimum(x0 + 1, gw - 1)
        fy = (ys - y0)[:, None]; fx = (xs - x0)[None, :]
        fy = fy * fy * (3 - 2 * fy); fx = fx * fx * (3 - 2 * fx)
        a = grid[y0][:, x0]; b = grid[y0][:, x1]; cc = grid[y1][:, x0]; d = grid[y1][:, x1]
        layer = (a * (1 - fx) + b * fx) * (1 - fy) + (cc * (1 - fx) + d * fx) * fy
        out += amp * layer
        total += amp
        amp *= 0.5
    return out / total


def array_to_image(rgba: np.ndarray) -> QImage:
    h, w, _ = rgba.shape
    buf = np.ascontiguousarray(rgba.astype(np.uint8))
    img = QImage(buf.data, w, h, 4 * w, QImage.Format.Format_RGBA8888)
    return img.copy()


# --------------------------------------------------------------- wallpapers
def earth_horizon(w: int, h: int) -> QImage:
    rng = random.Random(11)
    img = new_image(w, h)
    p = painter(img)
    sky = QLinearGradient(0, 0, 0, h)
    sky.setColorAt(0, QColor("#03060A")); sky.setColorAt(0.6, QColor("#071521")); sky.setColorAt(1, QColor("#0A2233"))
    p.fillRect(0, 0, w, h, QBrush(sky))
    stars(p, w, h, int(w * h / 2600), rng, 0.75)
    # moon
    mx, my, mr = w * 0.80, h * 0.17, h * 0.07
    mg = QRadialGradient(QPointF(mx - mr * 0.3, my - mr * 0.3), mr * 1.3)
    mg.setColorAt(0, QColor("#9DB4C2")); mg.setColorAt(0.7, QColor("#3E5868")); mg.setColorAt(1, QColor("#16222B"))
    p.setPen(Qt.PenStyle.NoPen); p.setBrush(QBrush(mg)); p.drawEllipse(QPointF(mx, my), mr, mr)
    # planet
    R = w * 1.15
    cx, cy = w * 0.5, h * 0.78 + R
    glow = QRadialGradient(QPointF(cx, cy), R * 1.08)
    glow.setColorAt(R / (R * 1.08) - 0.003, c(CYAN, 0.0))
    glow.setColorAt(R / (R * 1.08) - 0.0005, c(ICE, 0.9))
    glow.setColorAt(R / (R * 1.08) + 0.004, c(CYAN, 0.35))
    glow.setColorAt(1.0, c(CYAN, 0.0))
    p.setBrush(QBrush(glow)); p.drawEllipse(QPointF(cx, cy), R * 1.08, R * 1.08)
    body = QRadialGradient(QPointF(cx, cy - R * 0.2), R)
    body.setColorAt(0.0, QColor("#020508")); body.setColorAt(0.93, QColor("#06121C")); body.setColorAt(1.0, QColor("#0E3A52"))
    p.setBrush(QBrush(body)); p.drawEllipse(QPointF(cx, cy), R, R)
    # latitude arcs + city lights on the planet
    clip = QPainterPath(); clip.addEllipse(QPointF(cx, cy), R, R)
    p.setClipPath(clip)
    pen = QPen(c(CYAN, 0.08)); pen.setWidthF(1.0); p.setPen(pen); p.setBrush(Qt.BrushStyle.NoBrush)
    for k in range(1, 9):
        rr = R - k * h * 0.035
        p.drawEllipse(QPointF(cx, cy + k * h * 0.012), rr, rr)
    p.setPen(Qt.PenStyle.NoPen)
    for _ in range(int(w * 0.9)):
        ang = rng.uniform(-0.62, 0.62) - math.pi / 2
        dist = R - abs(rng.gauss(0, h * 0.09))
        x, y = cx + math.cos(ang) * dist, cy + math.sin(ang) * dist
        p.setBrush(c(ICE if rng.random() < 0.8 else WHITE, rng.uniform(0.1, 0.6)))
        p.drawEllipse(QPointF(x, y), rng.uniform(0.5, 1.6), rng.uniform(0.5, 1.6))
    p.setClipping(False)
    vignette(p, w, h, 0.6)
    p.end()
    return img


def cyber_grid(w: int, h: int) -> QImage:
    img = new_image(w, h)
    p = painter(img)
    bg = QLinearGradient(0, 0, 0, h)
    bg.setColorAt(0, QColor("#04080C")); bg.setColorAt(0.5, QColor("#061826")); bg.setColorAt(1, QColor("#03070A"))
    p.fillRect(0, 0, w, h, QBrush(bg))
    hy = h * 0.52
    hg = QLinearGradient(0, hy - h * 0.12, 0, hy + h * 0.04)
    hg.setColorAt(0, c(CYAN, 0)); hg.setColorAt(0.85, c(CYAN, 0.22)); hg.setColorAt(1, c(CYAN, 0))
    p.fillRect(QRectF(0, hy - h * 0.12, w, h * 0.16), QBrush(hg))
    # perspective floor
    vx = w / 2
    for i in range(-40, 41):
        x_bottom = vx + i * w * 0.06
        pen = QPen(c(CYAN, 0.32 - abs(i) * 0.005)); pen.setWidthF(1.1); p.setPen(pen)
        p.drawLine(QPointF(vx + i * w * 0.004, hy), QPointF(x_bottom, h))
    for j in range(1, 26):
        t = (j / 26) ** 2.2
        y = hy + t * (h - hy)
        pen = QPen(c(CYAN, 0.08 + t * 0.35)); pen.setWidthF(1.0 + t); p.setPen(pen)
        p.drawLine(QPointF(0, y), QPointF(w, y))
    # ceiling hex lattice
    pen = QPen(c(STEEL, 0.22)); pen.setWidthF(1); p.setPen(pen)
    s = h * 0.035
    for row in range(0, int(hy / (s * 1.5)) + 2):
        for col in range(0, int(w / (s * 1.732)) + 2):
            x = col * s * 1.732 + (s * 0.866 if row % 2 else 0)
            y = row * s * 1.5
            fade = 1 - y / hy
            if fade <= 0.05:
                continue
            path = QPainterPath()
            for k in range(7):
                a = math.pi / 6 + k * math.pi / 3
                pt = QPointF(x + s * math.cos(a), y + s * math.sin(a))
                path.moveTo(pt) if k == 0 else path.lineTo(pt)
            p.setPen(QPen(c(STEEL, 0.28 * fade), 1))
            p.drawPath(path)
    # data pillars
    rng = random.Random(5)
    for _ in range(26):
        x = rng.uniform(0, w); bh = rng.uniform(h * 0.04, h * 0.18)
        g = QLinearGradient(0, hy - bh, 0, hy)
        g.setColorAt(0, c(ICE, 0)); g.setColorAt(1, c(ICE, 0.35))
        p.fillRect(QRectF(x, hy - bh, rng.uniform(1, 3), bh), QBrush(g))
    vignette(p, w, h, 0.7)
    p.end()
    return img


def digital_city(w: int, h: int) -> QImage:
    rng = random.Random(23)
    img = new_image(w, h)
    p = painter(img)
    sky = QLinearGradient(0, 0, 0, h)
    sky.setColorAt(0, QColor("#03070B")); sky.setColorAt(0.55, QColor("#0A1E2C")); sky.setColorAt(1, QColor("#05101A"))
    p.fillRect(0, 0, w, h, QBrush(sky))
    stars(p, w, h, int(w * h / 4000), rng, 0.5)
    # big disc
    dx, dy, dr = w * 0.5, h * 0.42, h * 0.3
    dg = QRadialGradient(QPointF(dx, dy), dr)
    dg.setColorAt(0, c(ICE, 0.55)); dg.setColorAt(0.9, c(CYAN, 0.35)); dg.setColorAt(1, c(CYAN, 0.0))
    p.setPen(Qt.PenStyle.NoPen); p.setBrush(QBrush(dg)); p.drawEllipse(QPointF(dx, dy), dr, dr)
    # horizontal light streaks
    for _ in range(16):
        y = rng.uniform(h * 0.08, h * 0.5)
        x = rng.uniform(-w * 0.1, w * 0.8)
        L = rng.uniform(w * 0.05, w * 0.3)
        g = QLinearGradient(x, 0, x + L, 0)
        g.setColorAt(0, c(STEEL, 0)); g.setColorAt(0.5, c(CYAN, rng.uniform(0.12, 0.3))); g.setColorAt(1, c(STEEL, 0))
        p.fillRect(QRectF(x, y, L, rng.uniform(1, 3)), QBrush(g))
    # skyline layers: back to front
    layers = [(0.40, QColor("#0B2333"), 0.05, 0.16), (0.52, QColor("#08192A"), 0.035, 0.11), (0.66, QColor("#050E17"), 0.025, 0.07)]
    for top, col, minw, maxw in layers:
        x = -20.0
        while x < w:
            bw = rng.uniform(w * minw * 0.4, w * maxw * 0.4)
            dist_center = abs((x + bw / 2) - w / 2) / (w / 2)
            bh = h * (1 - top) * rng.uniform(0.35, 1.0) * (1.25 - 0.45 * dist_center)
            by = h - bh
            p.setPen(Qt.PenStyle.NoPen); p.setBrush(col)
            path = QPainterPath()
            path.addRect(QRectF(x, by, bw, bh))
            if rng.random() < 0.35:  # spire
                path.moveTo(x + bw * 0.45, by); path.lineTo(x + bw * 0.5, by - h * rng.uniform(0.03, 0.09)); path.lineTo(x + bw * 0.55, by)
            p.drawPath(path)
            # edge highlight
            p.setPen(QPen(c(CYAN, 0.25), 1)); p.drawLine(QPointF(x + bw, by), QPointF(x + bw, h))
            p.setPen(Qt.PenStyle.NoPen)
            # windows
            cols, rows = max(2, int(bw / 9)), max(3, int(bh / 12))
            for r in range(rows):
                for cc in range(cols):
                    if rng.random() < 0.13:
                        p.setBrush(c(ICE if rng.random() < 0.85 else WHITE, rng.uniform(0.25, 0.9)))
                        p.drawRect(QRectF(x + 3 + cc * (bw - 6) / cols, by + 6 + r * (bh - 8) / rows, 2.2, 3.2))
            x += bw + rng.uniform(0, w * 0.006)
    # ground mist
    mist = QLinearGradient(0, h * 0.82, 0, h)
    mist.setColorAt(0, c(CYAN, 0)); mist.setColorAt(1, c(CYAN, 0.18))
    p.fillRect(QRectF(0, h * 0.82, w, h * 0.18), QBrush(mist))
    vignette(p, w, h, 0.65)
    p.end()
    return img


def neural_network(w: int, h: int) -> QImage:
    rng = random.Random(42)
    img = new_image(w, h)
    p = painter(img)
    bg = QRadialGradient(QPointF(w * 0.5, h * 0.5), w * 0.7)
    bg.setColorAt(0, QColor("#081B29")); bg.setColorAt(1, QColor("#03060A"))
    p.fillRect(0, 0, w, h, QBrush(bg))
    nodes = []
    for _ in range(260):
        z = rng.random()
        nodes.append((rng.uniform(-0.05, 1.05) * w, rng.uniform(-0.05, 1.05) * h, z))
    nodes.sort(key=lambda n: n[2])
    for i, (x, y, z) in enumerate(nodes):
        near = sorted(nodes, key=lambda n: (n[0] - x) ** 2 + (n[1] - y) ** 2)[1:4]
        for (x2, y2, z2) in near:
            a = 0.05 + 0.25 * min(z, z2)
            pen = QPen(c(CYAN if z > 0.5 else STEEL, a)); pen.setWidthF(0.6 + z); p.setPen(pen)
            p.drawLine(QPointF(x, y), QPointF(x2, y2))
    p.setPen(Qt.PenStyle.NoPen)
    for (x, y, z) in nodes:
        r = 1.2 + z * 4
        g = QRadialGradient(QPointF(x, y), r * 4)
        g.setColorAt(0, c(ICE, 0.25 * z + 0.05)); g.setColorAt(1, c(ICE, 0))
        p.setBrush(QBrush(g)); p.drawEllipse(QPointF(x, y), r * 4, r * 4)
        p.setBrush(c(WHITE if z > 0.85 else ICE, 0.35 + 0.6 * z)); p.drawEllipse(QPointF(x, y), r, r)
    vignette(p, w, h, 0.7)
    p.end()
    return img


def deep_space(w: int, h: int) -> QImage:
    sw, sh = w // 4, h // 4
    n1 = fbm_noise(sw, sh, 3, 6)
    n2 = fbm_noise(sw, sh, 9, 5)
    neb = np.clip((n1 - 0.42) * 2.4, 0, 1) ** 1.6
    neb2 = np.clip((n2 - 0.5) * 2.2, 0, 1) ** 2
    rgba = np.zeros((sh, sw, 4), dtype=np.float32)
    rgba[..., 0] = 5 + neb * 10 + neb2 * 20
    rgba[..., 1] = 9 + neb * 90 + neb2 * 70
    rgba[..., 2] = 13 + neb * 140 + neb2 * 120
    rgba[..., 3] = 255
    small = array_to_image(rgba)
    img = small.scaled(w, h, Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation)
    img = img.convertToFormat(QImage.Format.Format_ARGB32_Premultiplied)
    p = painter(img)
    rng = random.Random(77)
    stars(p, w, h, int(w * h / 1800), rng)
    # bright stars with cross flare
    for _ in range(18):
        x, y = rng.uniform(0, w), rng.uniform(0, h)
        g = QRadialGradient(QPointF(x, y), 14)
        g.setColorAt(0, c(WHITE, 0.9)); g.setColorAt(1, c(ICE, 0))
        p.setPen(Qt.PenStyle.NoPen); p.setBrush(QBrush(g)); p.drawEllipse(QPointF(x, y), 14, 14)
        p.setPen(QPen(c(ICE, 0.35), 1)); p.drawLine(QPointF(x - 22, y), QPointF(x + 22, y)); p.drawLine(QPointF(x, y - 22), QPointF(x, y + 22))
    # faint intelligence rings (echo of the AI core)
    cx, cy = w * 0.68, h * 0.46
    p.setBrush(Qt.BrushStyle.NoBrush)
    for k, (rr, a) in enumerate([(0.30, 0.10), (0.24, 0.14), (0.18, 0.08), (0.12, 0.16)]):
        pen = QPen(c(CYAN, a)); pen.setWidthF(1.5 if k % 2 else 1); p.setPen(pen)
        R = h * rr
        p.drawArc(QRectF(cx - R, cy - R, 2 * R, 2 * R), int((k * 40) * 16), int(280 * 16))
    vignette(p, w, h, 0.6)
    p.end()
    return img


def login_background(w: int, h: int) -> QImage:
    img = earth_horizon(w, h)
    p = painter(img)
    p.fillRect(0, 0, w, h, c(OBSIDIAN, 0.35))
    p.end()
    return img


# ---------------------------------------------------------- background elements
def tech_grid_tile(size: int = 256) -> QImage:
    img = new_image(size, size, QColor(0, 0, 0, 0))
    p = painter(img)
    p.setPen(QPen(c(CYAN, 0.06), 1))
    step = size // 8
    for i in range(0, size + 1, step):
        p.drawLine(i, 0, i, size); p.drawLine(0, i, size, i)
    p.setPen(QPen(c(CYAN, 0.16), 1))
    p.drawLine(0, 0, size, 0); p.drawLine(0, 0, 0, size)
    p.setPen(Qt.PenStyle.NoPen); p.setBrush(c(ICE, 0.25))
    for i in range(0, size, step * 2):
        for j in range(0, size, step * 2):
            p.drawEllipse(QPointF(i, j), 1.2, 1.2)
    p.end()
    return img


def particles_layer(w: int, h: int) -> QImage:
    img = new_image(w, h, QColor(0, 0, 0, 0))
    p = painter(img)
    rng = random.Random(3)
    p.setPen(Qt.PenStyle.NoPen)
    for _ in range(900):
        p.setBrush(c(ICE, rng.uniform(0.05, 0.4)))
        r = rng.uniform(0.5, 1.8)
        p.drawEllipse(QPointF(rng.uniform(0, w), rng.uniform(0, h)), r, r)
    p.end()
    return img


def network_lines(w: int, h: int) -> QImage:
    img = new_image(w, h, QColor(0, 0, 0, 0))
    p = painter(img)
    rng = random.Random(8)
    pts = [(rng.uniform(0, w), rng.uniform(0, h)) for _ in range(90)]
    for (x, y) in pts:
        for (x2, y2) in sorted(pts, key=lambda q: (q[0] - x) ** 2 + (q[1] - y) ** 2)[1:3]:
            p.setPen(QPen(c(CYAN, 0.18), 1)); p.drawLine(QPointF(x, y), QPointF(x2, y2))
        p.setPen(Qt.PenStyle.NoPen); p.setBrush(c(ICE, 0.6)); p.drawEllipse(QPointF(x, y), 2, 2)
    p.end()
    return img


def data_texture(w: int, h: int) -> QImage:
    img = new_image(w, h, QColor(0, 0, 0, 0))
    p = painter(img)
    rng = random.Random(12)
    f = QFont("JetBrains Mono"); f.setPixelSize(11); p.setFont(f)
    for row in range(0, h, 16):
        x = 0
        while x < w:
            txt = " ".join(f"{rng.randrange(256):02X}" for _ in range(rng.randint(2, 6)))
            p.setPen(c(CYAN, rng.uniform(0.04, 0.2)))
            p.drawText(QPointF(x, row + 12), txt)
            x += len(txt) * 7 + rng.randint(20, 120)
    p.end()
    return img


def dotted_globe(size: int) -> QImage:
    """Cybersecurity map element: an orthographic dotted sphere with graticule."""
    img = new_image(size, size, QColor(0, 0, 0, 0))
    p = painter(img)
    R = size * 0.46
    cx = cy = size / 2
    p.setPen(QPen(c(CYAN, 0.25), 1)); p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawEllipse(QPointF(cx, cy), R, R)
    tilt = math.radians(18)
    p.setPen(Qt.PenStyle.NoPen)
    for lat in range(-80, 81, 5):
        for lon in range(0, 360, 4):
            la, lo = math.radians(lat), math.radians(lon)
            x = math.cos(la) * math.sin(lo)
            y = math.sin(la)
            z = math.cos(la) * math.cos(lo)
            y, z = y * math.cos(tilt) - z * math.sin(tilt), y * math.sin(tilt) + z * math.cos(tilt)
            if z < 0:
                continue
            p.setBrush(c(ICE, 0.15 + 0.6 * z))
            p.drawEllipse(QPointF(cx + x * R, cy - y * R), 0.8 + z, 0.8 + z)
    p.end()
    return img


RINGS_SVG = """<svg xmlns="http://www.w3.org/2000/svg" width="800" height="800" viewBox="0 0 800 800">
<title>OBLIVION OS - holographic rings element</title>
<g fill="none" stroke="#00D9FF" stroke-linecap="butt">
 <circle cx="400" cy="400" r="380" stroke-opacity="0.25" stroke-width="1"/>
 <circle cx="400" cy="400" r="340" stroke-opacity="0.6" stroke-width="6" stroke-dasharray="180 40 60 40"/>
 <circle cx="400" cy="400" r="300" stroke-opacity="0.35" stroke-width="1" stroke-dasharray="2 6"/>
 <circle cx="400" cy="400" r="250" stroke="#126B91" stroke-width="4" stroke-dasharray="120 30"/>
 <circle cx="400" cy="400" r="190" stroke-opacity="0.8" stroke-width="2" stroke-dasharray="300 90"/>
 <circle cx="400" cy="400" r="120" stroke="#73E8FF" stroke-opacity="0.6" stroke-width="1.5"/>
</g></svg>
"""


def save(img: QImage, path: Path, quality: int = -1) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    ok = img.save(str(path), None, quality)
    if not ok:
        raise SystemExit(f"failed to write {path}")
    print("wrote", path.relative_to(ROOT))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true")
    args = ap.parse_args()
    app = QGuiApplication.instance() or QGuiApplication(sys.argv[:1])
    for f in (ROOT / "assets" / "fonts").glob("*.ttf"):
        QFontDatabase.addApplicationFont(str(f))
    sizes = [(1920, 1080)] if args.quick else [(1920, 1080), (2560, 1440)]
    walls = {"earth-horizon": earth_horizon, "cyber-grid": cyber_grid, "digital-city": digital_city,
             "neural-network": neural_network, "deep-space": deep_space}
    for name, fn in walls.items():
        for (w, h) in sizes:
            img = fn(w, h)
            save(img.convertToFormat(QImage.Format.Format_RGB32), WALL / f"{name}-{w}x{h}.jpg", 92)
            if (w, h) == (1920, 1080):
                save(img.scaled(480, 270, Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation),
                     WALL / "thumbs" / f"{name}.jpg", 88)
    for (w, h) in sizes:
        save(login_background(w, h).convertToFormat(QImage.Format.Format_RGB32), BG / f"login-background-{w}x{h}.jpg", 90)
    save(tech_grid_tile(), BG / "tech-grid-tile.png")
    save(particles_layer(1920, 1080), BG / "particles.png")
    save(network_lines(1920, 1080), BG / "network-lines.png")
    save(data_texture(1024, 512), BG / "data-texture.png")
    save(dotted_globe(800), ROOT / "assets" / "illustrations" / "dotted-globe.png")
    (BG / "holographic-rings.svg").write_text(RINGS_SVG)
    print("wrote assets/backgrounds/holographic-rings.svg")
    del app


if __name__ == "__main__":
    main()
