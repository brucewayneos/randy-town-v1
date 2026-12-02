"""Correct the expression faces and make the talking / blinking variants.

    python tools/fix_faces.py            fix + (re)make every variant in assets/generated/faces
    python tools/fix_faces.py --check    only report what is wrong (exit 1 if something is)

What was wrong: the brows of the named expressions were swapped. `angry`, `furious` and `evil` had the raised-inner-end
brows ("/ \\", which read as sad or pleading) and `sad`, `worried`, `terror`, `teary`, `cry`, `sob` and `blushing`
had the angry V ("\\ /"). The script measures the slant of each brow and flips it (in place, upside down) until it
matches what the expression means (BROWS below). It is safe to run again: a brow that is already right is left alone.

Variants (made from the corrected faces, so the brows and eyes stay the same):
    <face>_talk.png          the mouth open (the mouth of talk.png), for a character who is speaking
    <face>_blink.png         the eyes shut, for a 3-frame blink
    <face>_talk_blink.png    both
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FACES = os.path.join(ROOT, "assets", "generated", "faces")

# what the brows must do: "low" = inner ends low (angry V, "\ /"), "high" = inner ends raised (sad / worried, "/ \")
BROWS = {"angry": "low", "furious": "low", "evil": "low",
         "sad": "high", "worried": "high", "terror": "high", "teary": "high", "cry": "high", "sob": "high",
         "blushing": "high", "pain": "high"}
# faces that get an open-mouth variant (they have a small or closed mouth) / a blink variant (round open eyes)
TALK = ("neutral", "angry", "sad", "worried", "happy", "blank", "smug", "sus", "blushing", "terror", "teary")
BLINK = ("neutral", "talk", "angry", "furious", "blank", "blushing", "happy", "worried", "sad")

MOUTH_BOX = (380, 690, 650, 830)            # x0, y0, x1, y1 where the mouth lives (stays clear of tears and blush)
INK_LUM = 90


def load(name):
    return np.array(Image.open(os.path.join(FACES, name + ".png")).convert("RGBA"))


def save(name, arr):
    Image.fromarray(arr, "RGBA").save(os.path.join(FACES, name + ".png"), optimize=True)


def lum(arr):
    return arr[..., :3].astype(np.float32) @ np.array([0.299, 0.587, 0.114], np.float32)


def brow_boxes(arr):
    """The two brows (left, right) as (x0, y0, x1, y1, mask-in-box). None if the face has no angled brows."""
    dark = (arr[..., 3] > 128) & (lum(arr) < INK_LUM)
    band = np.zeros_like(dark)
    band[190:345, :] = dark[190:345, :]
    lab, n = ndi.label(band)
    found = []
    for i in range(1, n + 1):
        ys, xs = np.where(lab == i)
        w, h = xs.max() - xs.min() + 1, ys.max() - ys.min() + 1
        if w > 150 and h < 130 and len(ys) > 3000:
            found.append((xs.min(), ys.min(), xs.max(), ys.max(), lab == i))
    found.sort(key=lambda b: b[0])
    return found if len(found) == 2 else None


def slope(box):
    x0, y0, x1, y1, mask = box
    ys, xs = np.where(mask)
    return float(np.polyfit(xs, ys, 1)[0])          # image y points down: + = the right end is lower


def brow_kind(boxes):
    left, right = boxes
    return "low" if slope(left) > 0.05 and slope(right) < -0.05 else ("high" if slope(left) < -0.05 and slope(right) > 0.05 else "flat")


def flip_brows(arr, boxes):
    out = arr.copy()
    for x0, y0, x1, y1, mask in boxes:
        pad = 4
        m = ndi.binary_dilation(mask, iterations=3)
        ys, xs = np.where(m)
        ya, yb, xa, xb = ys.min() - pad, ys.max() + pad, xs.min() - pad, xs.max() + pad
        sub = arr[ya:yb + 1, xa:xb + 1].copy()
        msub = m[ya:yb + 1, xa:xb + 1]
        out[ya:yb + 1, xa:xb + 1][msub] = 0
        flipped, mflip = sub[::-1], msub[::-1]
        region = out[ya:yb + 1, xa:xb + 1]
        region[mflip] = flipped[mflip]
    return out


def fix_brows(check_only):
    bad = []
    for name, want in BROWS.items():
        arr = load(name)
        boxes = brow_boxes(arr)
        if not boxes:
            bad.append("%s: no brows found" % name)
            continue
        have = brow_kind(boxes)
        if have != want:
            bad.append("%s: brows are %s, should be %s" % (name, have, want))
            if not check_only:
                save(name, flip_brows(arr, boxes))
                print("  flipped the brows of %-9s (%s -> %s)" % (name, have, want))
    return bad


def mouth_template():
    arr = load("talk")
    x0, y0, x1, y1 = MOUTH_BOX
    sub = arr[y0:y1, x0:x1]
    ys, xs = np.where(sub[..., 3] > 20)
    return sub[ys.min() - 4:ys.max() + 5, xs.min() - 4:xs.max() + 5].copy(), (x0 + xs.min() - 4, y0 + ys.min() - 4)


def open_mouth(arr, tpl, pos):
    out = arr.copy()
    x0, y0, x1, y1 = MOUTH_BOX
    sub = out[y0:y1, x0:x1]
    ink = (sub[..., 3] > 20) & (lum(sub) < 140)
    ink = ndi.binary_dilation(ink, iterations=3)
    sub[ink] = 0
    th, tw = tpl.shape[:2]
    px, py = pos
    layer = Image.fromarray(out, "RGBA")
    layer.alpha_composite(Image.fromarray(tpl, "RGBA"), (px, py))
    return np.array(layer)


def blink(arr):
    """Eyes shut: clear the two eyes and draw a short curved lid line where each one was. None if the eyes are not
    plain round eyes."""
    white = (arr[..., 3] > 200) & (lum(arr) > 235)
    white[:340, :] = False
    white[640:, :] = False
    lab, n = ndi.label(white)
    eyes = []
    for i in range(1, n + 1):
        ys, xs = np.where(lab == i)
        if len(ys) > 20000:
            eyes.append((xs.min(), ys.min(), xs.max(), ys.max()))
    eyes.sort()
    if len(eyes) != 2:
        return None
    out = arr.copy()
    shape_lab, _ = ndi.label(arr[..., 3] > 10)             # the whole eye (outline + white + pupil) is one shape
    ink_pixels = arr[(arr[..., 3] > 200) & (lum(arr) < 40)]
    ink = tuple(int(v) for v in (ink_pixels[:, :3].mean(0) if len(ink_pixels) else (20, 20, 20)))
    S = 4
    layer = Image.new("RGBA", (arr.shape[1] * S, arr.shape[0] * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for x0, y0, x1, y1 in eyes:
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        eye = ndi.binary_dilation(shape_lab == shape_lab[int(cy), int(cx)], iterations=3)
        out[eye] = 0
        w = (x1 - x0) * 0.78
        pts = []
        for k in range(21):
            u = k / 20
            pts.append(((cx - w / 2 + w * u) * S, (cy + 12 + 26 * np.sin(np.pi * u)) * S))
        d.line(pts, fill=ink + (255,), width=int(22 * S), joint="curve")
        for px, py in (pts[0], pts[-1]):
            r = 11 * S
            d.ellipse((px - r, py - r, px + r, py + r), fill=ink + (255,))
    layer = layer.resize((arr.shape[1], arr.shape[0]), Image.LANCZOS)
    base = Image.fromarray(out, "RGBA")
    base.alpha_composite(layer)
    return np.array(base)


def variants():
    tpl, pos = mouth_template()
    made = []
    for name in TALK:
        base = load(name)
        save(name + "_talk", open_mouth(base, tpl, pos))
        made.append(name + "_talk")
    for name in BLINK:
        for suffix in ("", "_talk"):
            src = name + suffix
            if not os.path.exists(os.path.join(FACES, src + ".png")):
                continue
            b = blink(load(src))
            if b is None:
                print("  no blink for", src)
                continue
            save(src + "_blink", b)
            made.append(src + "_blink")
    return made


def main():
    check_only = "--check" in sys.argv
    bad = fix_brows(check_only)
    if check_only:
        print("\n".join(bad) or "all brows are right")
        sys.exit(1 if bad else 0)
    made = variants()
    print("made %d variants: %s" % (len(made), ", ".join(made)))


if __name__ == "__main__":
    main()
