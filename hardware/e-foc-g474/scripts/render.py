#!/usr/bin/env python3
"""Render the board turning once round its axis: docs/board.gif, shown in the README.

    python3 scripts/render.py [--out docs/board.gif] [--frames 72] [--size 480x640] [--fps 12]

As on e-inverted-pendulum. It renders a copy of the board without the parts outside the outline. The parts' 3D models come from
KiCad's library at MODELS_REF, fetched once into .cache/kicad-3dmodels/ (not in git). A part whose model the library lacks
gets the nearest one (SUBSTITUTES, for the picture only). The heatsink is left out: it would hide the bridge.
Each frame turns the board 360 / frames degrees more. Pillow joins the frames into one looping GIF with one palette.
"""

import argparse
import os
import pathlib
import re
import shutil
import subprocess
import tempfile
import urllib.request
from concurrent.futures import ThreadPoolExecutor

ROOT = pathlib.Path(__file__).resolve().parents[1]
BOARD = ROOT / "e-foc-g474.kicad_pcb"
GIF = ROOT / "docs" / "board.gif"
MODELS = ROOT.parents[1] / ".cache" / "kicad-3dmodels"
MODELS_REF = "10.0.0"   # KiCad's 3D library tag (gitlab.com/kicad/libraries/kicad-packages3D)
MODELS_URL = "https://gitlab.com/kicad/libraries/kicad-packages3D/-/raw/{ref}/{path}"
MODEL_VAR = "KICAD10_3DMODEL_DIR"
SUBSTITUTES = {          # model missing from the library -> (nearest model, scale x, y, z)
    "TerminalBlock_CUI.3dshapes/TerminalBlock_CUI_TB007-508-02_1x02_P5.08mm_Horizontal.step":
        ("TerminalBlock_Phoenix.3dshapes/TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal.step", 1, 1, 1),
    "TerminalBlock_CUI.3dshapes/TerminalBlock_CUI_TB007-508-03_1x03_P5.08mm_Horizontal.step":
        ("TerminalBlock_Phoenix.3dshapes/TerminalBlock_Phoenix_MKDS-1,5-3-5.08_1x03_P5.08mm_Horizontal.step", 1, 1, 1),
    "TerminalBlock.3dshapes/TerminalBlock_Xinya_XY308-2.54-3P_1x03_P2.54mm_Horizontal.step":
        ("TerminalBlock_Phoenix.3dshapes/TerminalBlock_Phoenix_MPT-0,5-3-2.54_1x03_P2.54mm_Horizontal.step", 1, 1, 1),
    "TerminalBlock.3dshapes/TerminalBlock_Xinya_XY308-2.54-5P_1x05_P2.54mm_Horizontal.step":
        ("TerminalBlock_Phoenix.3dshapes/TerminalBlock_Phoenix_MPT-0,5-5-2.54_1x05_P2.54mm_Horizontal.step", 1, 1, 1),
    "TerminalBlock.3dshapes/TerminalBlock_Xinya_XY308-2.54-6P_1x06_P2.54mm_Horizontal.step":
        ("TerminalBlock_Phoenix.3dshapes/TerminalBlock_Phoenix_MPT-0,5-6-2.54_1x06_P2.54mm_Horizontal.step", 1, 1, 1),
}
ADDED = {                # project footprints without a model -> nearest model, turned about Z
    "Infineon_TSDSON-8FL_3.3x3.3mm_P0.65mm": ("Package_SON.3dshapes/VSON-8_3.3x3.3mm_P0.65mm_NexFET.step", 90),
}
TILT = -15               # degrees about X: the upright board seen a little from above
BACKGROUND = (255, 255, 255)


def blocks(text, head):
    """(start, end) of each top-level `(head ...` block in a .kicad_pcb, by balanced brackets."""
    out, depth, start = [], 0, None
    for m in re.finditer(r'"(?:[^"\\]|\\.)*"|[()]', text):
        token = m.group()
        if token == "(":
            depth += 1
            if depth == 2 and text.startswith(head, m.end()):
                start = m.start()
        elif token == ")":
            if depth == 2 and start is not None:
                out.append((start, m.end()))
                start = None
            depth -= 1
    return out


def outline_box(text):
    xs, ys = [], []
    for start, end in blocks(text, "gr_"):
        block = text[start:end]
        if '(layer "Edge.Cuts")' in block:
            for x, y in re.findall(r"\((?:start|end|mid|center|xy) (-?[\d.]+) (-?[\d.]+)\)", block):
                xs.append(float(x))
                ys.append(float(y))
    return min(xs), min(ys), max(xs), max(ys)


def board_copy(board, folder):
    """The board with only the parts inside its outline, and substitute models; returns its path and models."""
    text = board.read_text(encoding="utf-8")
    x0, y0, x1, y1 = outline_box(text)
    kept, dropped = [], 0
    last = 0
    for start, end in blocks(text, "footprint"):
        x, y = map(float, re.search(r"\(at (-?[\d.]+) (-?[\d.]+)", text[start:end]).groups())
        if x0 <= x <= x1 and y0 <= y <= y1:
            for name, (model, turn) in ADDED.items():
                if f':{name}"' in text[start:end].split("\n", 1)[0]:
                    kept.append(text[last:end - 1] + f'(model "${{{MODEL_VAR}}}/{model}" (offset (xyz 0 0 0)) (scale (xyz 1 1 1)) '
                                f'(rotate (xyz 0 0 {turn}))))')
                    last = end
            continue
        kept.append(text[last:start])
        last = end
        dropped += 1
    text = "".join(kept) + text[last:]
    for old, (new, sx, sy, sz) in SUBSTITUTES.items():
        text = re.sub(r'\(model "\$\{%s\}/%s"(\s*\(offset\s*\(xyz [^)]*\)\s*\))\s*\(scale\s*\(xyz [^)]*\)\s*\)'
                      % (MODEL_VAR, re.escape(old)),
                      lambda m: f'(model "${{{MODEL_VAR}}}/{new}"{m.group(1)} (scale (xyz {sx:.4f} {sy:.4f} {sz:.4f}))',
                      text)
    copy = folder / board.name
    copy.write_text(text, encoding="utf-8")
    for suffix in (".kicad_pro", ".kicad_prl"):
        if board.with_suffix(suffix).exists():
            shutil.copy(board.with_suffix(suffix), copy.with_suffix(suffix))
    models = sorted(set(re.findall(r'\(model "\$\{%s\}/([^"]+)"' % MODEL_VAR, text)))
    print(f"{board.name}: {dropped} parts outside the outline left out of the picture")
    return copy, models


def fetch_models(models, cache):
    for path in models:
        target = cache / path
        if target.exists():
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        try:
            with urllib.request.urlopen(MODELS_URL.format(ref=MODELS_REF, path=path), timeout=60) as response:
                target.write_bytes(response.read())
        except OSError as error:
            print(f"no 3D model {path} at {MODELS_REF} ({error}); the part shows as bare pads")


def render_gif(out, board, frames, size, fps):
    width, height = (int(v) for v in size.lower().split("x"))
    from PIL import Image

    with tempfile.TemporaryDirectory() as tmp:
        folder = pathlib.Path(tmp)
        copy, models = board_copy(board, folder)
        fetch_models(models, MODELS)
        env = dict(os.environ, **{MODEL_VAR: str(MODELS)})

        def frame(n):
            png = folder / f"frame_{n:03d}.png"
            subprocess.run(["kicad-cli", "pcb", "render", "--width", str(width), "--height", str(height), "--quality",
                            "high", "--background", "transparent", "--rotate", f"{TILT},{360.0 * n / frames:.2f},0",
                            "--zoom", "0.75", "-o", str(png), str(copy)], check=True, capture_output=True, env=env)
            image = Image.new("RGBA", (width, height), BACKGROUND + (255,))
            image.alpha_composite(Image.open(png).convert("RGBA"))
            return image.convert("RGB")

        with ThreadPoolExecutor(2) as pool:                              # kicad-cli uses several cores itself
            images = list(pool.map(frame, range(frames)))
        strip = Image.new("RGB", (width, height * len(images)))
        for n, image in enumerate(images):
            strip.paste(image, (0, n * height))
        palette = strip.quantize(colors=255, method=Image.Quantize.MEDIANCUT)
        frames_p = [image.quantize(palette=palette, dither=Image.Dither.NONE) for image in images]
        out.parent.mkdir(parents=True, exist_ok=True)
        frames_p[0].save(out, save_all=True, append_images=frames_p[1:], duration=round(1000 / fps), loop=0,
                         optimize=True, disposal=1)
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--out", type=pathlib.Path, default=GIF)
    parser.add_argument("--frames", type=int, default=72)
    parser.add_argument("--size", default="480x640", help="frame width x height, px")
    parser.add_argument("--fps", type=float, default=12)
    parser.add_argument("--board", type=pathlib.Path, default=BOARD)
    args = parser.parse_args()
    path = render_gif(args.out.resolve(), args.board.resolve(), args.frames, args.size, args.fps)
    print(f"{path}: {path.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
