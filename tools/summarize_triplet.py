"""Export aggregate fit statistics for a matched A-B-A recording. Requires NumPy and FFmpeg."""
import argparse
import json
from pathlib import Path
import subprocess

import numpy as np


def clip_blocks(path):
    stream = json.loads(subprocess.check_output([
        "ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
        "stream=width,height,pix_fmt,color_range", "-of", "json", str(path),
    ]))["streams"][0]
    if (stream["width"], stream["height"], stream["pix_fmt"], stream["color_range"]) != (
        4096, 2160, "yuv422p10le", "pc"
    ):
        raise ValueError("Expected full-range C4K 10-bit 4:2:2 input")
    frames = []
    area = 4096 * 2160
    for t in (0.6, 1.0, 1.4, 1.8):
        raw = subprocess.check_output([
            "ffmpeg", "-nostdin", "-v", "error", "-ss", str(t), "-i", str(path),
            "-map", "0:v:0", "-frames:v", "1", "-pix_fmt", "yuv422p10le", "-f", "rawvideo", "-",
        ])
        if len(raw) != 4 * area:
            raise ValueError("Missing complete sample frame")
        planes = np.split(np.frombuffer(raw, dtype="<u2"), [area, 3*area//2])
        frames.append(np.stack([p.reshape(54, 40, 64, w//64).mean(axis=(1,3))
                                for p,w in zip(planes, (4096,2048,2048))], axis=-1))
    y, cb, cr = np.mean(frames, axis=0).reshape(-1,3).T
    r = y + 1.5748 * (cr-512)
    b = y + 1.8556 * (cb-512)
    g = (y - .2126*r - .0722*b) / .7152
    return np.column_stack((r,g,b))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for label in ("baseline_a", "candidate", "baseline_b"):
        parser.add_argument(label, type=Path)
    args = parser.parse_args()
    a,b,c = (clip_blocks(p) for p in (args.baseline_a,args.candidate,args.baseline_b))
    ref = (a+c)/2
    r,g,blue = ref.T
    x = np.column_stack((np.ones(len(r)),g-r,blue-r))
    delta = b-ref
    result = dict(blocks=len(r), xtx=(x.T@x).tolist(), xty=(x.T@delta).tolist(),
                  repeat_ss=((a-c)**2).sum(axis=0).tolist(),
                  response_ss=(delta**2).sum(axis=0).tolist())
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
