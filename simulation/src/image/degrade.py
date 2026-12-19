"""Camera-trap style degradations applied to real photos.

Each function takes and returns a PIL RGB image. `degrade()` chooses degradations from the
real conditions of the event (night, rain, fog) plus a severity level, and returns the list
of what it applied so it can be stored as ground truth.
"""
from __future__ import annotations

import io

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageOps
from scipy import ndimage

FRAME = (512, 384)   # 4:3, typical camera-trap aspect


def frame(img: Image.Image, rng: np.random.Generator, edge_shift: float = 0.0) -> Image.Image:
    """Crop to 4:3 and resize. edge_shift in [0,1] pushes the subject towards the frame edge."""
    img = ImageOps.exif_transpose(img).convert("RGB")
    w, h = img.size
    tw, th = (w, int(w * 3 / 4)) if w * 3 / 4 <= h else (int(h * 4 / 3), h)
    if edge_shift > 0:
        # zoom in, then slide the crop window so the (usually central) subject is cut by the edge
        tw, th = int(tw * (1 - 0.35 * edge_shift)), int(th * (1 - 0.35 * edge_shift))
        side = rng.choice([-1, 1])
        cx = w / 2 + side * edge_shift * 0.45 * w
        cy = h / 2
    else:
        cx = w / 2 + rng.uniform(-0.05, 0.05) * w
        cy = h / 2 + rng.uniform(-0.05, 0.05) * h
    left = int(np.clip(cx - tw / 2, 0, w - tw))
    top = int(np.clip(cy - th / 2, 0, h - th))
    return img.crop((left, top, left + tw, top + th)).resize(FRAME, Image.BILINEAR)


def night_ir(img: Image.Image, rng: np.random.Generator) -> Image.Image:
    a = np.asarray(ImageOps.grayscale(img), dtype=np.float32) / 255
    a = np.clip(a ** 0.8 * 1.15, 0, 1)
    h, w = a.shape
    yy, xx = np.mgrid[0:h, 0:w]
    r = np.sqrt(((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2)
    a = a * np.clip(1.1 - 0.55 * r ** 2, 0.25, 1)                  # IR flash fall-off
    a = a + rng.normal(0, 0.05, a.shape)                           # sensor noise at high gain
    a = ndimage.gaussian_filter(np.clip(a, 0, 1), 0.7)
    g = (a * 255).astype(np.uint8)
    return Image.merge("RGB", [Image.fromarray(g)] * 3)


def fog(img: Image.Image, strength: float) -> Image.Image:
    a = np.asarray(img, dtype=np.float32) / 255
    h = a.shape[0]
    grad = np.linspace(1.0, 0.6, h)[:, None, None]               # thicker towards the top
    t = np.clip(strength * grad, 0, 0.92)
    haze = np.array([0.82, 0.84, 0.86], dtype=np.float32)
    out = a * (1 - t) + haze * t
    return Image.fromarray((out * 255).astype(np.uint8))


def rain(img: Image.Image, strength: float, rng: np.random.Generator) -> Image.Image:
    w, h = img.size
    layer = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(layer)
    n = int(300 * strength) + 50
    angle = rng.uniform(-0.3, 0.3)
    for _ in range(n):
        x, y = rng.uniform(0, w), rng.uniform(0, h)
        L = rng.uniform(10, 30)
        d.line([(x, y), (x + L * angle, y + L)], fill=int(rng.uniform(120, 220)), width=1)
    layer = layer.filter(ImageFilter.GaussianBlur(0.8))
    a = np.asarray(img, dtype=np.float32)
    s = np.asarray(layer, dtype=np.float32)[..., None] / 255
    out = a * (1 - 0.5 * s) + 230 * 0.5 * s
    return Image.fromarray(np.clip(out * 0.92, 0, 255).astype(np.uint8))


def motion_blur(img: Image.Image, length: int) -> Image.Image:
    a = np.asarray(img, dtype=np.float32)
    a = ndimage.uniform_filter1d(a, size=max(length, 1), axis=1)
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def defocus(img: Image.Image, radius: float) -> Image.Image:
    return img.filter(ImageFilter.GaussianBlur(radius))


def occlusion(img: Image.Image, frac: float, rng: np.random.Generator) -> Image.Image:
    """Foreground vegetation: dark green leaf-like blobs covering about `frac` of the frame."""
    w, h = img.size
    mask = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(mask)
    target = frac * w * h
    covered = 0.0
    edge = rng.choice(["left", "right", "bottom"])
    while covered < target:
        rx, ry = rng.uniform(25, 90), rng.uniform(10, 35)
        if edge == "left":
            cx, cy = rng.uniform(0, w * 0.55), rng.uniform(0, h)
        elif edge == "right":
            cx, cy = rng.uniform(w * 0.45, w), rng.uniform(0, h)
        else:
            cx, cy = rng.uniform(0, w), rng.uniform(h * 0.45, h)
        d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=255)
        covered += np.pi * rx * ry * 0.6
    mask = mask.filter(ImageFilter.GaussianBlur(2))
    leaf = Image.new("RGB", (w, h), (int(rng.uniform(20, 45)), int(rng.uniform(45, 80)), int(rng.uniform(15, 35))))
    tex = Image.fromarray(rng.integers(0, 40, (h, w), dtype=np.uint8)).convert("RGB")
    leaf = Image.blend(leaf, tex, 0.25)
    return Image.composite(leaf, img, mask)


def sensor_noise(img: Image.Image, sigma: float, rng: np.random.Generator) -> Image.Image:
    a = np.asarray(img, dtype=np.float32) + rng.normal(0, sigma, (img.size[1], img.size[0], 3))
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def jpeg(img: Image.Image, quality: int) -> Image.Image:
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=quality)
    buf.seek(0)
    return Image.open(buf).convert("RGB")


def degrade(img: Image.Image, rng: np.random.Generator, *, night: bool, raining: float,
            foggy: float, severity: int) -> tuple[Image.Image, list[str]]:
    """Apply condition-driven and severity-driven degradations. severity 0 (clean) to 5."""
    applied = []
    s = severity / 5
    edge = rng.random() < 0.15 + 0.25 * s
    img = frame(img, rng, edge_shift=rng.uniform(0.4, 1.0) if edge else 0.0)
    if edge:
        applied.append("edge_crop")
    if rng.random() < 0.15 + 0.5 * s:
        f = rng.uniform(0.1, 0.25 + 0.35 * s)
        img = occlusion(img, f, rng)
        applied.append(f"occlusion_{f:.2f}")
    if rng.random() < 0.1 + 0.4 * s:
        L = int(rng.uniform(5, 10 + 30 * s))
        img = motion_blur(img, L)
        applied.append(f"motion_blur_{L}")
    elif rng.random() < 0.1 + 0.3 * s:
        r = rng.uniform(1, 1.5 + 3 * s)
        img = defocus(img, r)
        applied.append(f"defocus_{r:.1f}")
    if foggy > 0:
        img = fog(img, foggy)
        applied.append(f"fog_{foggy:.2f}")
    if raining > 0:
        img = rain(img, raining, rng)
        applied.append(f"rain_{raining:.2f}")
    if night:
        img = night_ir(img, rng)
        applied.append("night_ir")
    sigma = 2 + 10 * s
    img = sensor_noise(img, sigma, rng)
    q = int(90 - 55 * s)
    img = jpeg(img, q)
    applied.append(f"jpeg_q{q}")
    return img, applied
