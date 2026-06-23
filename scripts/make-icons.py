#!/usr/bin/env python3
"""Generate KNSL app icons (favicon, PWA, Apple touch) from the brand mark.

Brand palette (matches the in-site SVG):
  obsidian bg  #0a0a0a
  ring         #c9cbd1 @ 0.7
  sphere       radial #f3f4f6 -> #85878d -> #1c1d1f (highlight upper-left)
  wordmark     #d7d9de
"""
import os
import sys

try:
    import numpy as np
except ImportError:
    sys.exit("Error: numpy is required. Install with: pip install numpy")

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:
    sys.exit("Error: Pillow is required. Install with: pip install pillow")

OUT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONT = "/mnt/skills/examples/canvas-design/canvas-fonts/GeistMono-Bold.ttf"

if not os.path.isdir(OUT):
    sys.exit(f"Error: Output directory does not exist: {OUT}")
if not os.path.isfile(FONT):
    print(f"Warning: Font not found at {FONT}; wordmark will use default font.",
          file=sys.stderr)

BG      = (10, 10, 10)        # #0a0a0a
RING    = (201, 203, 209)     # #c9cbd1
WORD    = (215, 217, 222)     # #d7d9de
G0      = np.array([243, 244, 246], float)  # #f3f4f6
G55     = np.array([133, 135, 141], float)  # #85878d
G100    = np.array([28, 29, 31], float)      # #1c1d1f


def lerp(a, b, t):
    return a + (b - a) * t[..., None]


def render(size, *, wordmark=True, maskable=False):
    """Render the mark at `size` px using 4x supersampling."""
    S = size * 4
    img = Image.new("RGBA", (S, S), BG + (255,))

    cx = cy = S / 2
    # content scale: tighter for maskable so it survives the safe-zone crop
    content = 0.62 if maskable else 0.74
    R = S * 0.205 * (content / 0.74)          # sphere radius
    if wordmark:
        cy = S * (0.445 if not maskable else 0.455)  # lift sphere to make room for text

    # --- sphere via offset radial gradient (numpy) ---
    y, x = np.mgrid[0:S, 0:S].astype(float)
    fx = cx - R * 0.24          # highlight offset (upper-left), ~ (38%,32%) of bbox
    fy = cy - R * 0.34
    d = np.sqrt((x - fx) ** 2 + (y - fy) ** 2) / (R * 1.42)
    d = np.clip(d, 0, 1)
    col = np.where(
        (d <= 0.55)[..., None],
        lerp(G0, G55, d / 0.55),
        lerp(G55, G100, (d - 0.55) / 0.45),
    )
    inside = ((x - cx) ** 2 + (y - cy) ** 2) <= R ** 2
    sphere = np.zeros((S, S, 4), np.uint8)
    sphere[..., :3] = col.astype(np.uint8)
    sphere[..., 3] = np.where(inside, 255, 0)
    img.alpha_composite(Image.fromarray(sphere, "RGBA"))

    draw = ImageDraw.Draw(img)
    # --- titanium ring around the sphere ---
    rr = R * 1.46
    lw = max(2, int(S * 0.006))
    draw.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], outline=RING + (180,), width=lw)

    # --- wordmark ---
    if wordmark:
        text = "KNSL"
        tracking = int(S * 0.018)
        fsize = int(S * 0.092)
        try:
            font = ImageFont.truetype(FONT, fsize)
        except (OSError, IOError) as e:
            print(f"Warning: Cannot load font ({e}); falling back to default.",
                  file=sys.stderr)
            font = ImageFont.load_default()
        # measure with manual tracking
        widths = [draw.textlength(ch, font=font) for ch in text]
        total = sum(widths) + tracking * (len(text) - 1)
        tx = cx - total / 2
        ty = cy + rr + S * 0.055
        for ch, w in zip(text, widths):
            draw.text((tx, ty), ch, font=font, fill=WORD + (255,))
            tx += w + tracking

    return img.resize((size, size), Image.LANCZOS)


def save(img, name):
    p = os.path.join(OUT, name)
    try:
        img.save(p)
    except OSError as e:
        sys.exit(f"Error: Failed to write {p}: {e}")
    print("wrote", name, img.size)


def main():
    # PWA + Apple icons (full-bleed, with wordmark)
    save(render(512), "icon-512.png")
    save(render(192), "icon-192.png")
    save(render(180), "apple-touch-icon.png")
    # Maskable variant (Android adaptive icons crop to a circle/squircle)
    save(render(512, maskable=True), "icon-512-maskable.png")
    # Favicons (mark only — wordmark is illegible at tiny sizes)
    save(render(32, wordmark=False), "favicon-32x32.png")
    save(render(16, wordmark=False), "favicon-16x16.png")
    # Multi-res .ico
    ico = render(64, wordmark=False)
    try:
        ico.save(os.path.join(OUT, "favicon.ico"),
                 sizes=[(16, 16), (32, 32), (48, 48)])
    except OSError as e:
        sys.exit(f"Error: Failed to write favicon.ico: {e}")
    print("wrote favicon.ico")


if __name__ == "__main__":
    main()
