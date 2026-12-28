#!/usr/bin/env python3
"""Renders the Sparks and Lightning typing effects to PNG frames and GIFs.

The motion math below is a line-by-line port of
`crates/core/src/composer_particles.rs` and the painting mirrors
`paint_sparks` / `paint_lightning` in
`crates/app/src/features/session/view/composer.rs`, so the images show the
effect the app draws, not a hand-drawn approximation. Frame timing copies the
composer's throttle: one burst per typed character, at most one every 90 ms
and 10 in the air.

Usage: python tools/render_effects.py   (needs Pillow)
"""
from __future__ import annotations

import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

SCALE = 2
W, H = 520 * SCALE, 150 * SCALE
FPS = 25
FRAME_MS = 1000 // FPS

SPARKS_LIFE = 0.75
LIGHTNING_LIFE = 0.34
SPARKS_GRAVITY = 420.0
EMBER_TRAIL = 0.024
TRAIL_STEPS = 3
PARTICLE_GAP = 0.09
PARTICLES_MAX = 10
CHAR_GAP = 0.11

BG = (0x17, 0x17, 0x17)
PANEL = (0x19, 0x19, 0x19)
BORDER = (0x2E, 0x2E, 0x2E)
TEXT = (0xF5, 0xF5, 0xF5)
MUTED = (0x9C, 0x9C, 0x9C)


def noise(i: int, salt: int) -> float:
    x = ((i * 0x9E3779B9) & 0xFFFFFFFF) ^ ((salt * 0x85EBCA6B) & 0xFFFFFFFF)
    x ^= x >> 15
    x = (x * 0x2C1B3C6D) & 0xFFFFFFFF
    x ^= x >> 12
    return (x & 0xFFFF) / 65535.0


def ember_color(heat: float, alpha: float):
    hue = (20.0 + 26.0 * heat) / 360.0
    sat = 0.95 - 0.25 * heat
    light = 0.48 + 0.42 * heat * heat
    return hsla(hue, sat, light, alpha)


def bolt_core(alpha: float):
    return hsla(210.0 / 360.0, 0.95, 0.82, alpha)


def bolt_glow(alpha: float):
    return hsla(215.0 / 360.0, 0.90, 0.55, alpha)


def hsla(h: float, s: float, l: float, a: float):
    """CSS hsla -> (r, g, b, alpha 0..255)."""
    def channel(m1: float, m2: float, hue: float) -> float:
        hue = hue % 1.0
        if hue * 6 < 1:
            return m1 + (m2 - m1) * hue * 6
        if hue * 2 < 1:
            return m2
        if hue * 3 < 2:
            return m1 + (m2 - m1) * (2 / 3 - hue) * 6
        return m1

    if s == 0:
        r = g = b = l
    else:
        m2 = l * (1 + s) if l < 0.5 else l + s - l * s
        m1 = 2 * l - m2
        r = channel(m1, m2, h + 1 / 3)
        g = channel(m1, m2, h)
        b = channel(m1, m2, h - 1 / 3)
    return (
        round(max(0.0, min(1.0, r)) * 255),
        round(max(0.0, min(1.0, g)) * 255),
        round(max(0.0, min(1.0, b)) * 255),
        round(max(0.0, min(1.0, a)) * 255),
    )


def spark_embers(seed: int, count: int, age: float):
    life = min(max(age, 0.0), 1.0)
    if life >= 1.0:
        return []
    t = life * SPARKS_LIFE
    fade = (1.0 - life) / 0.4 if life > 0.6 else 1.0
    out = []
    for k in range(count):
        s = seed * 17 + k * 5
        angle = -math.pi / 2 + (noise(s, 1) * 2.0 - 1.0) * 1.1
        speed = 80.0 + 150.0 * noise(s, 2)
        vx, vy = math.cos(angle) * speed, math.sin(angle) * speed
        size = 0.8 + 1.5 * noise(s, 3)
        for step in range(TRAIL_STEPS):
            back = step * EMBER_TRAIL
            if t < back:
                continue
            at = t - back
            heat = 1.0 - min(max(at / SPARKS_LIFE, 0.0), 1.0)
            alpha = fade * (1.0 - step / TRAIL_STEPS) * (0.4 + 0.6 * heat)
            out.append(
                (
                    vx * at,
                    vy * at + 0.5 * SPARKS_GRAVITY * at * at,
                    size * (0.55 + 0.45 * heat),
                    min(max(alpha, 0.0), 1.0),
                    heat,
                )
            )
    return out


def spark_flare(seed: int, age: float):
    t = min(max(age, 0.0), 1.0) * SPARKS_LIFE
    life = 0.14 + 0.09 * noise(seed, 7)
    if t >= life:
        return None
    p = t / life
    pop = 1.0 - (1.0 - p) ** 3
    dot = (0.5 + 0.6 * noise(seed, 9)) * (0.45 + 0.55 * pop)
    return dot, (1.0 - p) ** 1.2


def bolt_reveal(age: float) -> float:
    return min(min(max(age, 0.0), 1.0) / 0.35, 1.0)


def bolt_alpha(seed: int, age: float) -> float:
    life = min(max(age, 0.0), 1.0)
    if life >= 1.0:
        return 0.0
    fade = (1.0 - life) / 0.55 if life > 0.45 else 1.0
    flicker = 0.55 + 0.45 * noise(seed * 37 + int(life * 30.0), 17)
    return min(max(fade * flicker, 0.0), 1.0)


def bolt_strokes(seed: int):
    base = -math.pi / 2 + (noise(seed, 11) * 2.0 - 1.0) * 0.55
    main = [(0.0, 0.0)]
    at = (0.0, 0.0)
    for step in range(5):
        s = seed * 23 + step
        angle = base + (noise(s, 12) * 2.0 - 1.0) * 0.85
        length = 5.0 + 5.0 * noise(s, 13)
        at = (at[0] + math.cos(angle) * length, at[1] + math.sin(angle) * length)
        main.append(at)
    side = 1.0 if noise(seed, 14) > 0.5 else -1.0
    branch = [main[3]]
    frm = main[3]
    for step in range(3):
        s = seed * 31 + step
        angle = base + side * (0.7 + 0.5 * noise(s, 15))
        length = 3.0 + 3.0 * noise(s, 16)
        frm = (frm[0] + math.cos(angle) * length, frm[1] + math.sin(angle) * length)
        branch.append(frm)
    return [main, branch]


SPARK_STAR = (
    "...#...",
    "...#...",
    "..###..",
    "#######",
    "..###..",
    "...#...",
    "...#...",
)


class Canvas:
    def __init__(self, image: Image.Image):
        self.image = image
        self.draw = ImageDraw.Draw(image, "RGBA")

    def rect(self, cx: float, cy: float, size: float, color):
        half = max(size * SCALE / 2, 0.5)
        x, y = round(cx * SCALE - half), round(cy * SCALE - half)
        self.draw.rectangle([x, y, x + max(round(size * SCALE), 1) - 1, y + max(round(size * SCALE), 1) - 1], fill=color)

    def dot(self, cx: float, cy: float, size: float, color):
        self.rect(cx, cy, size, color)

    def stroke(self, a, b, width: float, color):
        dx, dy = b[0] - a[0], b[1] - a[1]
        length = math.hypot(dx, dy)
        if length <= 1e-6:
            return
        steps = max(1, math.ceil(length / max(width * 0.5, 0.6)))
        for i in range(steps + 1):
            t = i / steps
            self.dot(a[0] + dx * t, a[1] + dy * t, width, color)

    def sprite(self, rows, cx: float, cy: float, dot: float, color):
        n_rows, n_cols = len(rows), len(rows[0])
        left = cx - n_cols * dot / 2
        top = cy - n_rows * dot / 2
        for y, row in enumerate(rows):
            for x, cell in enumerate(row):
                if cell != "#":
                    continue
                px = left + x * dot + dot / 2
                py = top + y * dot + dot / 2
                self.rect(px, py, dot * 0.9, color)


def paint_sparks(canvas: Canvas, fx: float, fy: float, seed: int, age: float):
    flare = spark_flare(seed, age)
    if flare:
        dot, alpha = flare
        hot = hsla(48.0 / 360.0, 1.0, 0.9, alpha)
        canvas.sprite(SPARK_STAR, fx, fy, dot * 1.5, hot)
    for dx, dy, dot, alpha, heat in spark_embers(seed, 4, age):
        canvas.dot(fx + dx, fy + dy, dot, ember_color(heat, alpha))


def paint_lightning(canvas: Canvas, fx: float, fy: float, seed: int, age: float):
    alpha = bolt_alpha(seed, age)
    reveal = bolt_reveal(age)
    if alpha > 0:
        for stroke in bolt_strokes(seed):
            total = sum(math.dist(a, b) for a, b in zip(stroke, stroke[1:]))
            left = total * reveal
            for p0, p1 in zip(stroke, stroke[1:]):
                if left <= 0:
                    break
                length = math.dist(p0, p1)
                t = min(left / length, 1.0)
                tip = (p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t)
                a = (fx + p0[0], fy + p0[1])
                b = (fx + tip[0], fy + tip[1])
                canvas.stroke(a, b, 3.2, bolt_glow(alpha * 0.22))
                canvas.stroke(a, b, 1.1, bolt_core(alpha))
                left -= length
    for dx, dy, dot, alpha, heat in spark_embers(seed, 2, age):
        canvas.dot(fx + dx, fy + dy, dot, ember_color(heat, alpha))


def compose_frame(typed: str, bursts, now: float, effect: str, label: str, font, bold):
    image = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(image, "RGBA")
    panel = [24 * SCALE, 62 * SCALE, W - 24 * SCALE, H - 22 * SCALE]
    draw.rounded_rectangle(panel, radius=14 * SCALE, fill=PANEL, outline=BORDER, width=SCALE)

    draw.text((26 * SCALE, 20 * SCALE), label, font=bold, fill=MUTED)
    text_xy = ((40 * SCALE), (62 * SCALE + 34 * SCALE))
    draw.text(text_xy, typed, font=font, fill=TEXT)
    caret_x = text_xy[0] + draw.textlength(typed, font=font)
    caret_top = text_xy[1] - 2 * SCALE
    caret_bottom = caret_top + (font.size + 8 * SCALE)
    draw.rectangle(
        [caret_x, caret_top, caret_x + 2 * SCALE, caret_bottom], fill=TEXT
    )

    canvas = Canvas(image)
    life = SPARKS_LIFE if effect == "sparks" else LIGHTNING_LIFE
    for born, seed, fx, fy in bursts:
        age = (now - born) / life
        if age < 0.0 or age >= 1.0:
            continue
        if effect == "sparks":
            paint_sparks(canvas, fx, fy, seed, age)
        else:
            paint_lightning(canvas, fx, fy, seed, age)
    return image


def font_pair():
    for name in ("consola.ttf", "DejaVuSansMono.ttf", "menlo.ttc"):
        try:
            base = ImageFont.truetype(name, 15 * SCALE)
            bold = ImageFont.truetype(name, 13 * SCALE)
            return base, bold
        except OSError:
            continue
    base = ImageFont.load_default(size=15 * SCALE)
    return base, base


def simulate(text: str, effect: str, font, measure: ImageDraw.ImageDraw):
    """Typed characters and the bursts they throw, as the composer does."""
    life = SPARKS_LIFE if effect == "sparks" else LIGHTNING_LIFE
    runs = []
    threshold = 0.5 if effect == "sparks" else 0.425
    x0 = 40 * SCALE
    y_base = 62 * SCALE + 34 * SCALE - 2 * SCALE
    seed = 0
    for k in range(1, len(text) + 1):
        when = 0.15 + (k - 1) * CHAR_GAP
        alive = [r for r in runs if when - r[0] < life]
        if alive and when - alive[-1][0] < PARTICLE_GAP:
            continue
        if len(alive) >= PARTICLES_MAX:
            continue
        caret_x = x0 + measure.textlength(text[:k], font=font)
        runs.append((when, seed, caret_x / SCALE, y_base / SCALE))
        seed += 1
    end = (0.15 + (len(text) - 1) * CHAR_GAP) + life + 0.25
    return runs, end


def render(effect: str, text: str, label: str, out_dir: Path):
    font, bold = font_pair()
    probe = ImageDraw.Draw(Image.new("RGB", (W, H)))
    bursts, end = simulate(text, effect, font, probe)
    frames, times = [], []
    now = 0.0
    while now <= end:
        typed = text[: max(0, min(len(text), math.floor((now - 0.15) / CHAR_GAP) + 1))]
        frames.append(compose_frame(typed, bursts, now, effect, label, font, bold))
        times.append(now)
        now += 1 / FPS

    # The still: the moment with the most particles in the air that are not
    # hidden behind the newest burst.
    life = SPARKS_LIFE if effect == "sparks" else LIGHTNING_LIFE
    mid = 0.15 + (len(text) - 1) * CHAR_GAP / 2
    still_index = min(range(len(times)), key=lambda i: abs(times[i] - mid))
    png_path = out_dir / f"{effect}.png"
    frames[still_index].save(png_path)

    gif_path = out_dir / f"{effect}.gif"
    # The palette must come from frames that actually hold the effect: the
    # first frame is empty, and a palette built from it turns embers and bolts
    # grey. Sample the whole clip, then palette every frame from that.
    sampled = [frames[i] for i in range(0, len(frames), max(1, len(frames) // 12))]
    montage = Image.new("RGB", (W, H * len(sampled)))
    for i, frame in enumerate(sampled):
        montage.paste(frame, (0, i * H))
    source = montage.quantize(colors=255, method=Image.MEDIANCUT)
    paletted = [f.quantize(palette=source, dither=Image.NONE) for f in frames]
    paletted[0].save(
        gif_path,
        save_all=True,
        append_images=paletted[1:],
        duration=FRAME_MS,
        loop=0,
        optimize=True,
        disposal=2,
    )
    print(f"{effect}: {len(frames)} frames, {len(bursts)} bursts -> {gif_path.name}, {png_path.name}")


def main():
    out_dir = Path(__file__).resolve().parent.parent / "assets"
    out_dir.mkdir(parents=True, exist_ok=True)
    render("sparks", 'const effect = "sparks";', "Sparks", out_dir)
    render("lightning", 'const effect = "lightning";', "Lightning", out_dir)


if __name__ == "__main__":
    main()
