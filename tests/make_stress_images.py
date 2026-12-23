"""
Creates degraded copies of test_images/nutrition/label1.png (blur, rotation,
low resolution, noise, JPEG compression, uneven lighting, perspective tilt)
and adds them to truth.json with the same expected values.

Run once from the project root:  python tests/make_stress_images.py
Then:                            python tests/eval_nutrition_images.py

These simulate bad phone photos. They are NOT a substitute for photos of
real packs, but they show which kinds of damage break the OCR.
"""
import json
import os

import cv2
import numpy as np

FOLDER = os.path.join("test_images", "nutrition")
SOURCE = os.path.join(FOLDER, "label1.png")
TRUTH = os.path.join(FOLDER, "truth.json")

img = cv2.imread(SOURCE)
if img is None:
    raise SystemExit("Cannot read " + SOURCE)

h, w = img.shape[:2]
rng = np.random.default_rng(42)


def rotate(angle):
    m = cv2.getRotationMatrix2D((w / 2, h / 2), angle, 1.0)
    return cv2.warpAffine(img, m, (w, h), borderValue=(255, 255, 255))


def low_res(factor):
    small = cv2.resize(img, None, fx=factor, fy=factor, interpolation=cv2.INTER_AREA)
    return small


def noise(sigma):
    n = rng.normal(0, sigma, img.shape)
    return np.clip(img.astype(np.float32) + n, 0, 255).astype(np.uint8)


def shadow():
    grad = np.tile(np.linspace(0.45, 1.0, w, dtype=np.float32), (h, 1))
    return (img.astype(np.float32) * grad[:, :, None]).astype(np.uint8)


def perspective():
    src = np.float32([[0, 0], [w, 0], [w, h], [0, h]])
    dst = np.float32([[40, 30], [w - 10, 0], [w - 50, h - 20], [10, h - 40]])
    m = cv2.getPerspectiveTransform(src, dst)
    return cv2.warpPerspective(img, m, (w, h), borderValue=(255, 255, 255))


def low_contrast():
    return cv2.convertScaleAbs(img, alpha=0.4, beta=120)


variants = {
    "blur_light.png": cv2.GaussianBlur(img, (0, 0), 1.5),
    "blur_heavy.png": cv2.GaussianBlur(img, (0, 0), 3.0),
    "rotate_3deg.png": rotate(3),
    "rotate_8deg.png": rotate(8),
    "lowres_50pct.png": low_res(0.5),
    "lowres_30pct.png": low_res(0.3),
    "noise_20.png": noise(20),
    "shadow.png": shadow(),
    "perspective.png": perspective(),
    "low_contrast.png": low_contrast(),
}

for name, image in variants.items():
    cv2.imwrite(os.path.join(FOLDER, name), image)
# JPEG compression artefacts
cv2.imwrite(os.path.join(FOLDER, "jpeg_q15.jpg"), img, [cv2.IMWRITE_JPEG_QUALITY, 15])

with open(TRUTH, encoding="utf-8") as f:
    truth = json.load(f)

base = truth["label1.png"]
for name in list(variants) + ["jpeg_q15.jpg"]:
    truth[name] = dict(base)

with open(TRUTH, "w", encoding="utf-8") as f:
    json.dump(truth, f, indent=2)

print(f"Created {len(variants) + 1} stress images and updated truth.json")