"""Court-Ordered Path header: puts the founder's Bexar County Courthouse photo (sharp) behind the gavel and the
"Same Focus. Same Goal." note, in place of the generic courthouse. Everything else in the artwork is untouched.
Needs OpenCV for the gavel cut-out:  pip install --target /tmp/cvlib opencv-python-headless
Run: PYTHONPATH=/tmp/cvlib python scripts/build_court_header.py
"""
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageFilter

SRC = Path("/app/scripts/video_sources")
ORIGINAL = SRC / "court-journey-original.webp"  # the artwork before this change
PHOTO = SRC / "bexar-county-courthouse.webp"
OUT = Path("/app/frontend/public/images")
TABLE_Y, BOOKS_TOP, BOOKS_RIGHT = 381, 298, 618  # far edge of the table; the book stack on the left
FADE_FROM, RAMP_FROM, FADE_TO = 470, 500, 620  # photo fades in from the white left panel, clear of the words
PHOTO_BOX = (348, 850, 1507, 1678)  # bench, sign, seal and flags (2000px photo)


def blur(mask, r):
    return np.asarray(Image.fromarray((mask * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r))) / 255.0


def gavel_mask(img):
    """Gavel head + handle above the table (GrabCut seeded with a box around it)."""
    mask = np.zeros(img.shape[:2], np.uint8)
    bgd, fgd = np.zeros((1, 65), np.float64), np.zeros((1, 65), np.float64)
    cv2.grabCut(img[..., ::-1].copy(), mask, (604, 206, 158, 186), bgd, fgd, 6, cv2.GC_INIT_WITH_RECT)
    m = ((mask == cv2.GC_FGD) | (mask == cv2.GC_PR_FGD)).astype(np.uint8)
    n, labels, stats, _ = cv2.connectedComponentsWithStats(m)
    keep = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
    return cv2.morphologyEx((labels == keep).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))


def note_mask(img):
    """The lavender note card: the convex outline of its light area, so its writing and soft edge stay clean."""
    box = img[200:420, 730:1015].astype(int)
    light = ((box.min(axis=2) > 205) & (box[..., 2] >= box[..., 0])).astype(np.uint8)
    contours, _ = cv2.findContours(light, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    full = np.zeros(img.shape[:2], np.uint8)
    hull = cv2.convexHull(max(contours, key=cv2.contourArea))
    cv2.drawContours(full[200:420, 730:1015], [hull], -1, 1, thickness=cv2.FILLED)
    return cv2.dilate(full, np.ones((3, 3), np.uint8))


def text_mask(img):
    """Purple headline/body letters on the left panel."""
    a = img.astype(int)
    m = ((a[..., 2] - a[..., 0] > 25) & (a[..., 0] < 150)).astype(np.uint8)
    m[:, 560:] = 0
    return cv2.dilate(m, np.ones((13, 13), np.uint8))


def main():
    img = np.asarray(Image.open(ORIGINAL).convert("RGB"))
    h, w = img.shape[:2]
    photo = Image.open(PHOTO).convert("RGB").crop(PHOTO_BOX)
    width = w - FADE_FROM
    photo = np.asarray(photo.resize((width, round(width * photo.height / photo.width)), Image.LANCZOS)).astype(float)
    band = np.zeros((h, w, 3))
    band[:photo.shape[0], FADE_FROM:] = photo[:h]
    panel = img[:, 4:12].astype(float).mean(axis=1, keepdims=True)  # the left panel's own colour, row by row
    ramp = np.clip((np.arange(w) - RAMP_FROM) / (FADE_TO - RAMP_FROM), 0, 1)[None, :, None]
    backdrop = panel * (1 - ramp) + band * ramp

    area = np.zeros((h, w))
    area[:TABLE_Y, FADE_FROM:] = 1
    area[BOOKS_TOP:, :BOOKS_RIGHT] = 0
    area = blur(area, 3)
    area[:, :FADE_FROM - 12] = 0
    keep = np.maximum.reduce([gavel_mask(img), note_mask(img), text_mask(img)]).astype(float)
    alpha = (area * (1 - blur(keep, 1.2)))[..., None]
    out = np.clip(img * (1 - alpha) + backdrop * alpha, 0, 255).astype(np.uint8)
    full = Image.fromarray(out)
    full.save(OUT / "court-journey.webp", quality=88, method=6)
    full.resize((640, 960), Image.LANCZOS).save(OUT / "court-journey-640.webp", quality=88, method=6)
    full.crop((380, 0, 1024, 470)).save("/tmp/court_header_check.png")
    print("saved")


if __name__ == "__main__":
    main()
