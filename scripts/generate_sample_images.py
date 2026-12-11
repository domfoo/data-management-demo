"""Generate deterministic synthetic bathroom sample images with PIL.

Run once to create the images in data/images/:
    uv run python scripts/generate_sample_images.py

The images are intentionally simple, synthetic renderings of a bathroom
wall, floor and room view (tiles, cracks, moisture stains, mold spots).
They exist so the demo is fully reproducible without external assets.
"""

from __future__ import annotations

import random
from pathlib import Path

from PIL import Image, ImageDraw

DATA_DIR = Path(__file__).resolve().parent.parent / "data" / "images"


def draw_tiles(width: int, height: int, tile_w: int, tile_h: int,
               base: tuple[int, int, int], grout: tuple[int, int, int],
               rng: random.Random) -> Image.Image:
    """Draw a simple tiled surface."""
    img = Image.new("RGB", (width, height), grout)
    d = ImageDraw.Draw(img)
    for y in range(0, height, tile_h):
        for x in range(0, width, tile_w):
            shade = rng.randint(-12, 12)
            color = tuple(max(0, min(255, c + shade)) for c in base)
            d.rectangle([x + 2, y + 2, min(x + tile_w - 2, width), min(y + tile_h - 2, height)],
                        fill=color)
    return img


def add_crack(img: Image.Image, start: tuple[int, int], rng: random.Random) -> None:
    """Draw a jagged crack across the surface."""
    d = ImageDraw.Draw(img)
    x, y = start
    for _ in range(rng.randint(6, 9)):
        nx = x + rng.randint(-30, 60)
        ny = y + rng.randint(30, 80)
        d.line([x, y, nx, ny], fill=(90, 85, 80), width=3)
        x, y = nx, ny


def add_stains(img: Image.Image, spots: list[tuple[int, int, int]],
               color: tuple[int, int, int]) -> None:
    """Draw soft dark stains (moisture / mold)."""
    d = ImageDraw.Draw(img)
    for cx, cy, r in spots:
        for i in range(r, 0, -2):
            alpha = int(120 * (1 - i / r)) + 30
            d.ellipse([cx - i, cy - i, cx + i, cy + i],
                      fill=tuple(max(0, c - alpha // 8) for c in color))


def wall_image(rng: random.Random) -> Image.Image:
    """Bathroom wall: white tiles, one cracked tile, moisture stains at the bottom."""
    img = draw_tiles(640, 480, 128, 64, (225, 225, 220), (168, 168, 160), rng)
    add_crack(img, (400, 150), rng)
    add_stains(img, [(320, 420, 90), (200, 450, 60), (500, 440, 70)], (110, 105, 95))
    return img


def floor_image(rng: random.Random) -> Image.Image:
    """Bathroom floor: old discolored covering with mold spots and worn patches."""
    img = draw_tiles(640, 480, 106, 106, (140, 135, 128), (95, 92, 88), rng)
    add_stains(img, [(450, 160, 110), (180, 320, 80), (520, 380, 70)], (70, 80, 60))
    d = ImageDraw.Draw(img)
    for _ in range(40):  # worn, patchy look
        x, y = rng.randint(0, 640), rng.randint(0, 480)
        d.point((x, y), fill=(160, 155, 148))
    return img


def room_image(rng: random.Random) -> Image.Image:
    """Bathroom room view: tiled lower wall, painted upper wall, bathtub silhouette."""
    img = Image.new("RGB", (640, 480), (232, 228, 220))
    d = ImageDraw.Draw(img)
    # upper painted wall with a window
    d.rectangle([430, 60, 570, 180], fill=(200, 220, 235), outline=(180, 180, 175))
    d.line([500, 60, 500, 180], fill=(180, 180, 175), width=3)
    d.line([430, 120, 570, 120], fill=(180, 180, 175), width=3)
    # tiled lower wall
    tiles = draw_tiles(640, 160, 128, 64, (215, 218, 214), (170, 170, 165), rng)
    img.paste(tiles, (0, 300))
    d.line([0, 300, 640, 300], fill=(150, 150, 145), width=3)
    # bathtub silhouette
    d.rounded_rectangle([40, 250, 320, 330], radius=20, fill=(250, 250, 248),
                        outline=(190, 190, 185), width=3)
    # dark grout discoloration near the tub edge
    add_stains(img, [(90, 310, 40), (150, 315, 30)], (120, 115, 100))
    return img


def main() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    rng = random.Random(42)
    wall_image(rng).save(DATA_DIR / "bathroom_wall_shower.jpg", quality=90)
    floor_image(rng).save(DATA_DIR / "bathroom_floor.jpg", quality=90)
    room_image(rng).save(DATA_DIR / "bathroom_room.jpg", quality=90)
    print(f"Wrote 3 images to {DATA_DIR}")


if __name__ == "__main__":
    main()
