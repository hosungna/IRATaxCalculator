#!/usr/bin/env python3
"""Generate Play Store + Android launcher icons for IRA Tax Calculator.

Source art: downloads/irataxcalc-icon-raw2.png (1024x1024, full-bleed
slate-teal #122e3d -> emerald #0b6b4a gradient with a white calculator,
lime buttons, lime coin and green piggy bank — AI-generated, no text).

Outputs:
  downloads/irataxcalc-icon-512.png            (512x512 Play Console icon)
  downloads/irataxcalc-icon-1024.png           (1024x1024 iOS AppIcon, no alpha)
  downloads/irataxcalc-feature-1024x500.png    (1024x500 Play feature graphic)
  app/src/main/res/mipmap-{mdpi..xxxhdpi}/ic_launcher.png, ic_launcher_round.png, ic_launcher_foreground.png
"""
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WS = os.path.dirname(REPO)
DOWNLOADS = os.path.join(WS, "downloads")
RES = os.path.join(REPO, "app", "src", "main", "res")
SRC = os.path.join(DOWNLOADS, "irataxcalc-icon-raw2.png")
FONT_BOLD = "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"
FONT_REG = "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"

NAVY = (0x12, 0x2E, 0x3D)
EMERALD = (0x0B, 0x6B, 0x4A)
LIME = (0xC8, 0xE6, 0x4A)
MINT = (0x9F, 0xD8, 0xBD)


def circle_alpha(img):
    """Circular mask for the round launcher icon."""
    w, h = img.size
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, w - 1, h - 1), fill=255)
    out = img.convert("RGBA")
    out.putalpha(mask)
    return out


def make_foreground(master, size=1080, scale=0.72):
    """Adaptive-icon foreground: master centered on a transparent 108dp canvas with soft-faded edges."""
    fg = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    inner = int(size * scale)
    im = master.resize((inner, inner), Image.LANCZOS).convert("RGBA")
    # soft alpha vignette on the 4 edges so the square melts into the solid background colour
    a = np.zeros((inner, inner), np.float32)
    fade = max(8, int(inner * 0.075))
    yy, xx = np.mgrid[0:inner, 0:inner]
    d = np.minimum.reduce([xx, yy, inner - 1 - xx, inner - 1 - yy]).astype(np.float32)
    a = np.clip(d / float(fade), 0, 1)
    alpha = Image.fromarray((a * 255).astype(np.uint8), "L")
    im.putalpha(alpha)
    off = (size - inner) // 2
    fg.alpha_composite(im, (off, off))
    return fg


def gradient_bg(w, h):
    """Diagonal navy -> emerald gradient."""
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    t = np.clip((x / w) * 0.55 + (y / h) * 0.45, 0, 1)[..., None]
    c0 = np.array(NAVY, np.float32)
    c1 = np.array(EMERALD, np.float32)
    col = c0 + (c1 - c0) * t
    return Image.fromarray(np.clip(col, 0, 255).astype(np.uint8), "RGB")


def make_feature(master):
    W, H = 1024, 500
    img = gradient_bg(W, H).convert("RGBA")

    # decorative subtle rings top-right
    deco = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dd = ImageDraw.Draw(deco)
    dd.ellipse((820, -160, 1180, 200), outline=(200, 230, 74, 40), width=26)
    dd.ellipse((-140, 340, 180, 660), outline=(255, 255, 255, 20), width=22)
    img.alpha_composite(deco)

    # left emblem: circular icon in a lime ring
    ring_cx, ring_cy, ring_r = 200, 250, 168
    d = ImageDraw.Draw(img)
    d.ellipse((ring_cx - ring_r - 14, ring_cy - ring_r - 14, ring_cx + ring_r + 14, ring_cy + ring_r + 14),
              outline=LIME + (255,), width=6)
    icon = master.resize((ring_r * 2, ring_r * 2), Image.LANCZOS).convert("RGBA")
    mask = Image.new("L", (ring_r * 2, ring_r * 2), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, ring_r * 2 - 1, ring_r * 2 - 1), fill=255)
    icon.putalpha(mask)
    img.alpha_composite(icon, (ring_cx - ring_r, ring_cy - ring_r))

    d = ImageDraw.Draw(img)
    x0 = 412
    f_title = ImageFont.truetype(FONT_BOLD, 68)
    f_sub = ImageFont.truetype(FONT_BOLD, 30)
    f_tag = ImageFont.truetype(FONT_REG, 25)
    d.text((x0, 78), "IRA Tax Benefit", font=f_title, fill=(255, 255, 255))
    d.text((x0, 150), "Calculator", font=f_title, fill=(255, 255, 255))
    d.line((x0, 248, x0 + 96, 248), fill=LIME, width=6)
    d.text((x0, 270), "Traditional IRA · 2025 & 2026 IRS rules", font=f_sub, fill=LIME)
    d.text((x0, 322), "Deductible amount, phase-out and federal + state", font=f_tag, fill=(214, 232, 222))
    d.text((x0, 356), "tax savings — all 50 states, in one tap.", font=f_tag, fill=(214, 232, 222))
    return img.convert("RGB")


def main():
    os.makedirs(DOWNLOADS, exist_ok=True)
    master = Image.open(SRC).convert("RGB")
    assert master.size == (1024, 1024), master.size

    # Play Console icon 512
    master.resize((512, 512), Image.LANCZOS).save(os.path.join(DOWNLOADS, "irataxcalc-icon-512.png"), "PNG", optimize=True)
    # iOS AppIcon 1024 (no alpha channel)
    master.save(os.path.join(DOWNLOADS, "irataxcalc-icon-1024.png"), "PNG", optimize=True)

    densities = {"mdpi": (48, 108), "hdpi": (72, 162), "xhdpi": (96, 216), "xxhdpi": (144, 324), "xxxhdpi": (192, 432)}
    round_master = circle_alpha(master)
    fg_master = make_foreground(master, 1080, 0.72)
    for name, (legacy_px, fg_px) in densities.items():
        d = os.path.join(RES, f"mipmap-{name}")
        os.makedirs(d, exist_ok=True)
        master.resize((legacy_px, legacy_px), Image.LANCZOS).convert("RGB").save(os.path.join(d, "ic_launcher.png"), "PNG", optimize=True)
        round_master.resize((legacy_px, legacy_px), Image.LANCZOS).save(os.path.join(d, "ic_launcher_round.png"), "PNG", optimize=True)
        fg_master.resize((fg_px, fg_px), Image.LANCZOS).save(os.path.join(d, "ic_launcher_foreground.png"), "PNG", optimize=True)
        print(f"mipmap-{name}: ic_launcher {legacy_px}px, round {legacy_px}px, foreground {fg_px}px")

    feat = make_feature(master)
    feat.save(os.path.join(DOWNLOADS, "irataxcalc-feature-1024x500.png"), "PNG", optimize=True)
    print("downloads/irataxcalc-icon-512.png (512x512), irataxcalc-icon-1024.png, irataxcalc-feature-1024x500.png (1024x500)")


if __name__ == "__main__":
    main()
