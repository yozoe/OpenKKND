"""Legacy Evolved infantry buttons. Run with Blender's Python and -B."""
import os
import struct
import subprocess
import tempfile
from pathlib import Path

import numpy as np

NAME = 'sidebar_extra'
ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / 'art/prototype/out'
DESIGN = ROOT / 'art/design' / NAME
PACK = ROOT / 'bin/HD' / (NAME + '.hds')
POSITIONS = (4, 0x244, 0x250)


def check_keys(keys):
    count = 0
    for path in sorted(PACK.parent.glob('*.hds')):
        if path == PACK:
            continue
        with path.open('rb') as stream:
            magic, version, scale, n, _ = struct.unpack('<4s4I', stream.read(20))
            assert (magic, version, scale) == (b'KHDS', 1, 4), path
            for entry in struct.iter_unpack('<4I20x', stream.read(36*n)):
                assert entry not in keys, (path, entry)
            count += 1
    print('Checked', count, 'other packs')


def original(s, pos):
    frame = s.frames[pos]
    assert struct.unpack_from('<ii', s.level.d, frame) == (0, 0)
    w, h, pixels, *_ = s.level.sprite(s.level.u(frame+12))
    return s.palette[np.frombuffer(pixels, 'B').reshape(h, w)]


def main(s):
    # 0 and 12 are unused single-colour placeholders. The active production
    # lookup 2808 is already handled by sidebar.hds.
    assert s.key(4) == s.key(16)
    assert [s.lookup(2744, i) for i in range(2)] == list(POSITIONS[1:])
    originals = [original(s, pos) for pos in POSITIONS]
    labels = s.m.labels([f'0x{pos:X}   frame 0' for pos in POSITIONS], 272, 36, 16)
    ref = np.full((304, 816, 3), [29, 31, 35], 'f')
    for i, a in enumerate(originals):
        h, w = a.shape[0]*8, a.shape[1]*8
        y, x = 136-h//2, i*272 + 136-w//2
        ref[y:y+h, x:x+w] = a.repeat(8, 0).repeat(8, 1)
        ref[268:, i*272:(i+1)*272] += labels[i, ..., None]*[202, 183, 151]
    s.m.write_image(str(DESIGN/'original.png'), ref)

    keys = {s.key(pos) for pos in POSITIONS[1:]}
    check_keys(keys)
    figure = s.cut(DESIGN.parent/'berserker/gameview.png')
    canvas = s.tile.copy()
    s.stamp(canvas, s.crop(figure[:round(.62*len(figure))]), size=112)
    p = s.Sidebar()
    p.pair(2744, 'berserker', canvas, team=True)
    assert p.sprites.keys() == keys
    s.packfile = PACK
    p.save()
    images = s.read_pack()
    assert images.keys() == keys
    proof = np.full((2*304, 544, 3), [29, 31, 35], 'f')
    for i, pos in enumerate(POSITIONS[1:]):
        x, y, rgba, mask = images[s.key(pos)]
        assert (x, y, rgba.shape) == (0, 0, (128, 128, 4))
        assert np.all(rgba[..., 3] == 255) and mask.any()
        print(hex(pos), 'offset', x, y, 'mask pixels', np.count_nonzero(mask))
        row = proof[i*304:(i+1)*304]
        row[:, :272] = ref[:, (i+1)*272:(i+2)*272]
        row[8:264, 280:536] = rgba[..., :3].repeat(2, 0).repeat(2, 1)
        row[268:, 272:] += labels[i+1, ..., None]*[202, 183, 151]
    preview = OUT / 'sidebar_extra_check.png'
    s.m.write_image(str(preview), proof)
    subprocess.run(['sips', '-s', 'format', 'jpeg', '-s', 'formatOptions', '97',
                    str(preview), '--out', str(DESIGN/'check.jpg')], check=True)


if __name__ == '__main__':
    with tempfile.TemporaryDirectory(dir=OUT, prefix=NAME+'_') as tmp:
        tempfile.tempdir = tmp
        import sidebar
        os.environ['CLANG_MODULE_CACHE_PATH'] = tmp + '/modules'
        main(sidebar)
        sidebar.m.labels.dir.cleanup()
