"""Generates a bold, high-contrast neon gaming .ico and .png icon for Midnight Launcher."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter


def make_games_icon(out_ico: Path, out_png: Path):
    s = 512
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))

    # Bold squircle base with deep midnight-indigo gradient
    pad = 18
    rad = 112
    mask = Image.new("L", (s, s), 0)
    ImageDraw.Draw(mask).rounded_rectangle([pad, pad, s - pad, s - pad], radius=rad, fill=255)

    grad = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    dg = ImageDraw.Draw(grad)
    for y in range(s):
        t = y / max(1, s - 1)
        r = int(18 * (1 - t) + 7 * t)
        g = int(12 * (1 - t) + 22 * t)
        b = int(46 * (1 - t) + 52 * t)
        dg.line([(0, y), (s, y)], fill=(r, g, b, 255))
    img.paste(grad, (0, 0), mask)

    # Rich diagonal neon plasma glow behind emblem (vivid at 16px & 32px!)
    glow_bg = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    gb = ImageDraw.Draw(glow_bg)
    gb.ellipse([48, 72, 330, 355], fill=(139, 92, 246, 210))     # Electric Violet
    gb.ellipse([190, 150, 470, 430], fill=(14, 165, 233, 215))   # Cyber Cyan
    gb.ellipse([145, 220, 370, 440], fill=(236, 72, 153, 150))   # Neon Magenta
    glow_bg = glow_bg.filter(ImageFilter.GaussianBlur(58))
    clipped = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    clipped.paste(glow_bg, (0, 0), mask)
    img = Image.alpha_composite(img, clipped)

    # Thick vibrant gradient rim (Cyan -> Violet -> Magenta)
    rim_grad = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    rd = ImageDraw.Draw(rim_grad)
    for x in range(s):
        t = x / max(1, s - 1)
        if t < 0.5:
            u = t * 2
            r = int(56 * (1 - u) + 168 * u)
            g = int(189 * (1 - u) + 85 * u)
            b = int(248 * (1 - u) + 247 * u)
        else:
            u = (t - 0.5) * 2
            r = int(168 * (1 - u) + 244 * u)
            g = int(85 * (1 - u) + 63 * u)
            b = int(247 * (1 - u) + 94 * u)
        rd.line([(x, 0), (x, s)], fill=(r, g, b, 255))

    stroke_mask = Image.new("L", (s, s), 0)
    ImageDraw.Draw(stroke_mask).rounded_rectangle([pad, pad, s - pad, s - pad], radius=rad, outline=255, width=18)
    rim = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    rim.paste(rim_grad, (0, 0), stroke_mask)
    img = Image.alpha_composite(img, rim)

    # Crisp futuristic beveled gamepad silhouette (large enough to stay crystal clear at 16px!)
    body = [
        (126, 174), (386, 174),
        (430, 224), (452, 336), (420, 404), (356, 412),
        (312, 344), (200, 344),
        (156, 412), (92, 404), (60, 336), (82, 224),
    ]
    # Outer neon halo around controller
    halo = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    ImageDraw.Draw(halo).polygon(body, fill=(255, 255, 255, 190))
    halo = halo.filter(ImageFilter.GaussianBlur(14))
    img = Image.alpha_composite(img, halo)

    d = ImageDraw.Draw(img)
    d.polygon(body, fill=(10, 14, 28, 255))

    # Vivid smooth dual-tone controller outline (rounded joints!)
    for i in range(len(body)):
        p1 = body[i]
        p2 = body[(i + 1) % len(body)]
        col = (56, 189, 248, 255) if (p1[0] + p2[0]) < 512 else (244, 63, 94, 255)
        d.line([p1, p2], fill=col, width=14)
    for (vx, vy) in body:
        col = (56, 189, 248, 255) if vx < 256 else (244, 63, 94, 255)
        d.ellipse([vx - 7, vy - 7, vx + 7, vy + 7], fill=col)

    # Bright D-pad (left)
    d.rounded_rectangle([114, 244, 196, 276], radius=9, fill=(56, 189, 248, 255))
    d.rounded_rectangle([139, 219, 171, 301], radius=9, fill=(56, 189, 248, 255))
    d.ellipse([146, 251, 164, 269], fill=(10, 14, 28, 255))

    # Bright glowing action buttons (right — spaced cleanly from Play ring)
    btns = [
        ((358, 222), (250, 204, 21)),  # Gold
        ((390, 256), (244, 63, 94)),   # Crimson
        ((358, 290), (52, 211, 153)),  # Emerald
        ((326, 256), (192, 132, 252)), # Violet
    ]
    for (cx, cy), col in btns:
        d.ellipse([cx - 17, cy - 17, cx + 17, cy + 17], fill=col + (255,))
        d.ellipse([cx - 7, cy - 9, cx + 4, cy - 1], fill=(255, 255, 255, 220))

    # Iconic glowing center Play Core (instantly recognizable on taskbar!)
    cg = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    ImageDraw.Draw(cg).ellipse([204, 206, 308, 310], fill=(255, 255, 255, 170))
    cg = cg.filter(ImageFilter.GaussianBlur(12))
    img = Image.alpha_composite(img, cg)

    d = ImageDraw.Draw(img)
    d.ellipse([212, 214, 300, 302], fill=(24, 24, 54, 255), outline=(255, 255, 255, 255), width=8)
    d.polygon([(241, 232), (241, 284), (285, 258)], fill=(255, 255, 255, 255))

    # Subtle top-right lightning crest / highlight sheen
    sheen = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    ImageDraw.Draw(sheen).ellipse([40, -110, 472, 170], fill=(255, 255, 255, 36))
    sc = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    sc.paste(sheen, (0, 0), mask)
    img = Image.alpha_composite(img, sc)

    out_png.parent.mkdir(parents=True, exist_ok=True)
    img.resize((256, 256), Image.Resampling.LANCZOS).save(out_png)
    img.save(
        out_ico,
        format="ICO",
        sizes=[(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (24, 24), (16, 16)],
    )


if __name__ == "__main__":
    root = Path(__file__).resolve().parent.parent
    make_games_icon(root / "ui" / "my_games.ico", root / "ui" / "my_games.png")
    print("Midnight Launcher bold gaming icon generated successfully.")
