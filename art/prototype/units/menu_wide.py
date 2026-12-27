"""Extend the six finished menu backgrounds. Run directly on macOS for proofs."""
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile

import numpy as np

PROTO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROTO))
import menu

ART = PROTO.parent / "design/main_menu/wide"
OUT = PROTO / "out"
SIDE = 1280
OVERLAP = 96


def smooth(x):
    t = np.clip(x, 0, 1)
    return t * t * (3 - 2 * t)


def join(strip, original, name, step):
    """Both strips run from the outside towards the centre."""
    # Reference and paintings share the 2048 x 768 grid. Keep a little
    # extra support for the cubic kernel at the inner end of the crop.
    side = menu.resize(strip[:, :552], 1920, 1380)[:, :SIDE + OVERLAP].copy()
    ref = original[:, :OVERLAP]
    overlap = side[:, SIDE:]
    x = np.arange(-SIDE, OVERLAP, dtype=np.float32)[None, :, None]

    # Correct local colour cast at the join, ignoring changed hardware.
    delta = np.clip(ref - overlap, -18, 18).mean(axis=1, keepdims=True)
    if name == 'menu':
        # The paint is broken at the edges. A per-channel correction
        # would turn gaps in the red stripe cyan.
        delta = delta.mean(axis=2, keepdims=True) * .45
    side += menu.blur(delta, 16) * smooth((x + 320) / 320)
    # Bring up the finer metal grain and taper the outer highlights.
    side += .26 * (side - menu.blur(side, 1.35))
    side *= 1 - .19 * smooth((-x - 125) / 1155)

    # At the upper left of Load Missions the new pipe enters a fitting
    # just inside the original picture. Keep that junction intact.
    centre = np.full((1920, 1, 1), 43, np.float32)
    if name == 'load_missions' and step == 1:
        centre += 33 * smooth((210 - np.arange(1920)[:, None, None]) / 60)
    width = np.minimum(centre, OVERLAP - centre)
    alpha = smooth(.5 + (x[:, SIDE:] - centre) / (2 * width))
    overlap += alpha * (ref - overlap)
    return side


def widen(name, middle):
    """Return a new float RGB panorama, leaving the input untouched."""
    if name not in ('menu', *menu.SCREENS) or middle.shape != (1920, 2560, 3):
        raise ValueError((name, middle.shape))
    drawing = menu.read_image(str(ART / (name + '.png')))
    if drawing.shape != (768, 2048, 3):
        raise ValueError(drawing.shape)
    result = np.empty((1920, 5120, 3), dtype=middle.dtype)
    result[:, SIDE:-SIDE] = middle
    for step in (1, -1):
        result[:, ::step][:, :SIDE + OVERLAP] = join(
            drawing[:, ::step], middle[:, ::step], name, step)
    return np.clip(result, 0, 255, out=result)


def jpeg(path, a):
    # All proof widths are multiples of four, so BMP needs no row padding.
    h, w, _ = a.shape
    size = w * h * 3
    with tempfile.NamedTemporaryFile(dir=OUT, prefix='menu_wide_', suffix='.bmp') as f:
        f.write(struct.pack('<2sIHHIIiiHHIIiiII', b'BM', size + 54, 0, 0, 54,
                            40, w, h, 1, 24, 0, size, 0, 0, 0, 0))
        for row in a[::-1]:
            f.write(np.clip(row[:, ::-1] + .5, 0, 255).astype(np.uint8).tobytes())
        f.flush()
        subprocess.run(['sips', '-s', 'format', 'jpeg', '-s', 'formatOptions', '95',
                        f.name, '--out', str(path)], capture_output=True, check=True)


def previews():
    OUT.mkdir(exist_ok=True)
    os.environ.setdefault('CLANG_MODULE_CACHE_PATH', str(OUT / 'menu_wide_swift'))
    joints = []
    for name in ('menu', *menu.SCREENS):
        middle = menu.background() if name == 'menu' else menu.screen(name, menu.SCREENS[name][1])
        wide = widen(name, middle)
        assert np.array_equal(wide[:, 1380:-1380], middle[:, 100:-100])
        assert 0 <= wide.min() <= wide.max() <= 255
        rows = []
        for width in (5120, 4480, 3416):
            start = (5120 - width) // 2
            rows.append(menu.resize(wide[:, start:start + width], round(1920 * 1600 / width), 1600))
        jpeg(ART / (name + '.jpg'), np.vstack(rows))
        joints.append(np.hstack([wide[:, x - 350:x + 350] for x in (1280, 3840)]))
        print(name, flush=True)
    jpeg(ART / 'joints.jpg', np.vstack(joints))


if __name__ == '__main__':
    previews()
