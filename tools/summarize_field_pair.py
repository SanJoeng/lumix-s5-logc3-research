"""Fit one signed single-field pair. Inputs are full-range C4K movies in minus/plus order."""
import argparse
import json
from pathlib import Path

import numpy as np

from summarize_triplet import clip_blocks


def fit_pair(minus, plus, low, high):
    if high <= low:
        raise ValueError("high must exceed low")
    ref = (plus + minus) / 2
    r, g, b = ref.T
    x = np.column_stack((np.ones(len(r)), g - r, b - r))
    d = (plus - minus) / (high - low)
    if not np.any(d):
        raise ValueError("identical input frames have no measurable response")
    coef, _, rank, _ = np.linalg.lstsq(x, d, rcond=None)
    if rank < 3:
        raise ValueError("scene has insufficient colour contrast for this fit")
    residual = np.linalg.norm(d - x @ coef) / np.linalg.norm(d)
    return coef[1:].T.ravel(), float(residual)


if __name__ == "__main__":
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("minus", type=Path)
    args.add_argument("plus", type=Path)
    args.add_argument("--low", required=True, type=int)
    args.add_argument("--high", required=True, type=int)
    p = args.parse_args()
    slopes, residual = fit_pair(clip_blocks(p.minus), clip_blocks(p.plus), p.low, p.high)
    print(json.dumps(dict(slopes=slopes.tolist(), relative_fit_residual=residual), indent=2))
