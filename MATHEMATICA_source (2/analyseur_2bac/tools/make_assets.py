"""Génère l'identité visuelle : logo.png, icon.ico, splash.png (Pillow). Usage : python tools/make_assets.py"""
import math, os, random, shutil
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
A = os.path.join(ROOT, "assets")
os.makedirs(os.path.join(A, "fonts"), exist_ok=True)
NAVY, MID, CYAN, VIOLET = (7, 13, 36), (15, 27, 66), (56, 214, 255), (150, 110, 255)


def font(name, size):
    for p in (os.path.join(A, "fonts", name), f"/usr/share/fonts/opentype/inter/{name}", "C:/Windows/Fonts/segoeui.ttf",
              "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def symfont(size):
    for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "C:/Windows/Fonts/seguisym.ttf", "C:/Windows/Fonts/segoeui.ttf"):
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def gradient(w, h, c1, c2, diag=True):
    im = Image.new("RGB", (w, h))
    px = im.load()
    for y in range(h):
        for x in range(w):
            t = (x / w * 0.5 + y / h * 0.5) if diag else y / h
            px[x, y] = lerp(c1, c2, t)
    return im


def logo(size=1024):
    S = size
    bg = gradient(S, S, (14, 32, 90), (60, 30, 140))
    mask = Image.new("L", (S, S), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, S - 1, S - 1), radius=int(S * 0.22), fill=255)
    out = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    out.paste(bg, (0, 0), mask)
    d = ImageDraw.Draw(out)
    # axes
    ax = (255, 255, 255, 70)
    d.line((S * .18, S * .70, S * .85, S * .70), fill=ax, width=int(S * .012))
    d.line((S * .30, S * .15, S * .30, S * .85), fill=ax, width=int(S * .012))
    # courbe lisse (glow + trait dégradé)
    pts = []
    for i in range(0, 241):
        t = i / 240
        x = S * (.22 + .62 * t)
        y = S * (.70 - .38 * (math.sin(t * math.pi * 1.35 - .35) * (.55 + .45 * t)))
        pts.append((x, y))
    glow = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ImageDraw.Draw(glow).line(pts, fill=CYAN + (200,), width=int(S * .06), joint="curve")
    out = Image.alpha_composite(out, glow.filter(ImageFilter.GaussianBlur(S * .035)))
    d = ImageDraw.Draw(out)
    n = len(pts)
    rr = S * .016
    for i in range(n):
        d.ellipse((pts[i][0] - rr, pts[i][1] - rr, pts[i][0] + rr, pts[i][1] + rr), fill=lerp(CYAN, VIOLET, i / n) + (255,))
    # point remarquable (extremum)
    k = max(range(n), key=lambda i: -pts[i][1])
    cx, cy = pts[k]
    r = S * .035
    d.ellipse((cx - r * 1.8, cy - r * 1.8, cx + r * 1.8, cy + r * 1.8), fill=(255, 255, 255, 60))
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(255, 255, 255, 255))
    d.line((cx, cy, cx, S * .70), fill=(255, 255, 255, 90), width=int(S * .008))
    # liseré
    d.rounded_rectangle((2, 2, S - 3, S - 3), radius=int(S * .22), outline=(255, 255, 255, 50), width=int(S * .006))
    return out


def splash(W=960, H=540):
    im = gradient(W, H, NAVY, (28, 22, 78)).convert("RGBA")
    rnd = random.Random(7)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    sf = symfont(46)
    for _ in range(26):
        d.text((rnd.randint(0, W), rnd.randint(0, H)), rnd.choice("∫∑π√∞Δ∂≈∈"), font=sf, fill=(120, 160, 255, rnd.randint(14, 34)))
    for k in range(5):  # courbes décoratives
        pts = [(x, H * (.55 + .06 * k) + 40 * math.sin(x / 90 + k)) for x in range(0, W, 6)]
        d.line(pts, fill=(80, 200, 255, 26), width=2)
    d.line((60, H - 90, W - 60, H - 90), fill=(255, 255, 255, 22), width=1)
    im = Image.alpha_composite(im, ov)
    lg = logo(512).resize((190, 190), Image.LANCZOS)
    im.alpha_composite(lg, (70, 120))
    d = ImageDraw.Draw(im)
    d.text((290, 135), "MATHÉMATICA", font=font("Inter-Bold.otf", 62), fill=(240, 246, 255))
    d.text((294, 220), "Advanced Function Analyzer", font=font("Inter-Medium.otf", 28), fill=CYAN)
    d.text((294, 266), "Understand. Calculate. Visualize.", font=font("Inter-Regular.otf", 22), fill=(170, 185, 225))
    d.rounded_rectangle((0, 0, W - 1, H - 1), radius=18, outline=(255, 255, 255, 40), width=2)
    return im


def main():
    for f in ("Inter-Regular.otf", "Inter-Medium.otf", "Inter-SemiBold.otf", "Inter-Bold.otf"):
        src = f"/usr/share/fonts/opentype/inter/{f}"
        if os.path.exists(src):
            shutil.copy(src, os.path.join(A, "fonts", f))
    big = logo(1024)
    big.resize((512, 512), Image.LANCZOS).save(os.path.join(A, "logo.png"))
    big.save(os.path.join(A, "icon.ico"), sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
    splash().convert("RGB").save(os.path.join(A, "splash.png"))
    print("assets générés dans", A)


if __name__ == "__main__":
    main()
