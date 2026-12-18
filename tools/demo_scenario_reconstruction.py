#!/usr/bin/env python3
"""
Demonstration of the FricMaps scenario reconstruction (barrier removal) on a
heterogeneous landscape with known reference values.

Principle
---------
1. Tiles of 1 km x 1 km are selected in the Epinal weighted resistance raster,
   away from any transport infrastructure or fence (classes 35-40) and NoData,
   and ranked by landscape heterogeneity (Shannon diversity of resistance values).
2. A synthetic straight road (random orientation through the tile centre) is
   burnt into each tile. The resistance values under the road are therefore
   known: they are the reference values.
3. The road pixels are reconstructed with the FricMaps procedure (modal value of
   valid neighbours in an 11 x 11 pixel window), in two variants:
     - "v1.2.0": neighbours ignored only if NoData / 10000 (current release);
     - "fixed" : neighbours belonging to the removed class are also ignored.
4. Reconstructed values are compared with the reference values.

The reconstruction loop reproduces replace_obstacle_friction_by_local_interp()
(fricmaps_plugin/core/raster_processing.py) on NumPy arrays, without GDAL.

Usage
-----
    python3 demo_scenario_reconstruction.py BENCH_DIR OUT_DIR
BENCH_DIR contains run_res{5,10,30}_buf5000_r*/ folders from tools/benchmark.py
(--keep-outputs).
"""

import csv
import glob
import json
import os
import sys

import numpy as np
from PIL import Image

Image.MAX_IMAGE_PIXELS = None

WINDOW = 11  # FricMaps window size (pixels), fixed in full_pipeline.py
NODATA = 0
MAX_RES = 10000
TILE_M = 1000  # tile size (m)
N_TILES = 30
EXCLUDED_CLASSES = list(range(35, 41))  # railways, roads, motorways, HSR, PV, fences
ROADS = {
    # name: (width in metres, resistance value burnt into the raster)
    "main_road": (10.0, 500),
    "motorway": (40.0, 10000),
}
SEED = 42


def read(path):
    return np.array(Image.open(path))


def shannon(values):
    _, c = np.unique(values, return_counts=True)
    p = c / c.sum()
    return float(-(p * np.log(p)).sum())


def select_tiles(lc, fr, res):
    """Return the top-N heterogeneous tiles (row, col of upper-left corner, in pixels)."""
    t = int(round(TILE_M / res))
    margin = WINDOW  # keep a margin so that windows never leave the raster
    cands = []
    for r0 in range(margin, lc.shape[0] - t - margin, t):
        for c0 in range(margin, lc.shape[1] - t - margin, t):
            sub_lc = lc[r0 - margin : r0 + t + margin, c0 - margin : c0 + t + margin]
            sub_fr = fr[r0 : r0 + t, c0 : c0 + t]
            if np.isin(sub_lc, EXCLUDED_CLASSES).any() or (sub_lc == NODATA).any():
                continue
            cands.append((shannon(sub_fr), r0, c0))
    cands.sort(reverse=True)
    return cands[:N_TILES]


def road_mask(t, res, width_m, angle):
    """Straight road through the tile centre; at least one pixel wide."""
    yy, xx = np.mgrid[0:t, 0:t]
    cy = cx = (t - 1) / 2
    # distance (m) from pixel centres to the line through the centre
    d = np.abs((xx - cx) * np.sin(angle) - (yy - cy) * np.cos(angle)) * res
    half = max(width_m / 2.0, res / 2.0)
    return d <= half


def reconstruct(friction, target, exclude_target):
    """FricMaps modal reconstruction on arrays (window fixed in pixels)."""
    pad = WINDOW // 2
    pf = np.pad(friction, pad, mode="reflect")
    pt = np.pad(target, pad, mode="reflect")
    out = friction.copy()
    kept = 0
    for i, j in np.argwhere(target):
        w = pf[i : i + WINDOW, j : j + WINDOW].ravel()
        m = pt[i : i + WINDOW, j : j + WINDOW].ravel()
        w = np.delete(w, w.size // 2)
        m = np.delete(m, m.size // 2)
        ok = (w != NODATA) & (w != MAX_RES) & ~np.isnan(w)
        if exclude_target:
            ok &= ~m
        v = w[ok]
        if v.size:
            vals, cnt = np.unique(v, return_counts=True)
            out[i, j] = vals[np.argmax(cnt)]  # ties -> lowest value
        else:
            kept += 1
    return out, kept


def main(bench, outdir):
    os.makedirs(outdir, exist_ok=True)
    rng = np.random.default_rng(SEED)
    rows, examples = [], {}
    # tiles are selected once at 5 m and reused (same ground extent) at 10 / 30 m
    tiles_5m = None
    angles = None
    for res in (5, 10, 30):
        run = sorted(glob.glob(os.path.join(bench, f"run_res{res}_buf5000_r*")))[0]
        lc = read(os.path.join(run, "Land_Cover_ca_d_epinal.tif"))
        fr = read(os.path.join(run, "Friction_Weighted_ca_d_epinal.tif")).astype(np.float32)
        if tiles_5m is None:
            tiles_5m = select_tiles(lc, fr, res)
            angles = rng.uniform(0, np.pi, size=len(tiles_5m))
            print(
                f"{len(tiles_5m)} tiles selected (Shannon {tiles_5m[-1][0]:.2f}-{tiles_5m[0][0]:.2f})"
            )
        f = 5.0 / res
        t = int(round(TILE_M / res))
        pad = WINDOW // 2
        for road, (width, value) in ROADS.items():
            acc = {
                v: {"n": 0, "exact": 0, "abs_log": [], "reproduced": 0, "kept": 0}
                for v in ("v1.2.0", "fixed")
            }
            for k, (_, r5, c5) in enumerate(tiles_5m):
                r0, c0 = int(round(r5 * f)), int(round(c5 * f))
                # crop with margin so that the window sees the real surroundings
                big = fr[r0 - pad : r0 + t + pad, c0 - pad : c0 + t + pad].copy()
                ref = big.copy()
                tgt = np.zeros_like(big, dtype=bool)
                tgt[pad : pad + t, pad : pad + t] = road_mask(t, res, width, angles[k])
                big[tgt] = value
                for variant, excl in (("v1.2.0", False), ("fixed", True)):
                    rec, kept = reconstruct(big, tgt, excl)
                    a = acc[variant]
                    a["n"] += int(tgt.sum())
                    a["exact"] += int((rec[tgt] == ref[tgt]).sum())
                    a["abs_log"] += list(np.abs(np.log10(rec[tgt]) - np.log10(ref[tgt])))
                    a["reproduced"] += int((rec[tgt] == value).sum() - (ref[tgt] == value).sum())
                    a["kept"] += kept
                    if k == 0 and road == "main_road":
                        examples[f"{res}m_{variant}"] = rec[pad : pad + t, pad : pad + t]
                if k == 0 and road == "main_road":
                    examples[f"{res}m_reference"] = ref[pad : pad + t, pad : pad + t]
                    examples[f"{res}m_with_road"] = big[pad : pad + t, pad : pad + t]
            for variant, a in acc.items():
                rows.append(
                    {
                        "resolution_m": res,
                        "window_extent_m": WINDOW * res,
                        "road": road,
                        "road_width_m": width,
                        "variant": variant,
                        "road_pixels": a["n"],
                        "exact_match_pct": round(100 * a["exact"] / a["n"], 1),
                        "mean_abs_log10_error": round(float(np.mean(a["abs_log"])), 3),
                        "error_gt_factor2_pct": round(
                            100 * float((np.array(a["abs_log"]) > np.log10(2)).mean()), 1
                        ),
                        "obstacle_reproduced_pct": round(100 * max(a["reproduced"], 0) / a["n"], 1),
                        "no_valid_neighbour_pct": round(100 * a["kept"] / a["n"], 1),
                        "tiles": len(tiles_5m),
                        "median_tile_shannon": round(float(np.median([x[0] for x in tiles_5m])), 2),
                    }
                )
                print(rows[-1])
        del lc, fr
    # ---- Real network check: scenario "No LTI" at 5 m, both variants -----------
    run = sorted(glob.glob(os.path.join(bench, "run_res5_buf5000_r*")))[0]
    lc = read(os.path.join(run, "Land_Cover_ca_d_epinal.tif"))
    fr = read(os.path.join(run, "Friction_Weighted_ca_d_epinal.tif")).astype(np.float32)
    target = np.isin(lc, [35, 36, 37, 38])
    idx = np.argwhere(target)
    sub = idx[rng.choice(len(idx), size=min(200000, len(idx)), replace=False)]
    pad = WINDOW // 2
    real = []
    for variant, excl in (("v1.2.0", False), ("fixed", True)):
        new_vals, old_vals, cls = [], [], []
        for i, j in sub:
            if i < pad or j < pad or i >= lc.shape[0] - pad or j >= lc.shape[1] - pad:
                continue
            w = fr[i - pad : i + pad + 1, j - pad : j + pad + 1].ravel()
            m = target[i - pad : i + pad + 1, j - pad : j + pad + 1].ravel()
            w = np.delete(w, w.size // 2)
            m = np.delete(m, m.size // 2)
            ok = (w != NODATA) & (w != MAX_RES)
            if excl:
                ok &= ~m
            v = w[ok]
            if v.size:
                vals, cnt = np.unique(v, return_counts=True)
                nv = vals[np.argmax(cnt)]
            else:
                nv = fr[i, j]
            new_vals.append(nv)
            old_vals.append(fr[i, j])
            cls.append(lc[i, j])
        new_vals, old_vals, cls = map(np.array, (new_vals, old_vals, cls))
        for c in (35, 36, 37, 38, "all"):
            sel = np.ones_like(cls, bool) if c == "all" else cls == c
            if not sel.any():
                continue
            real.append(
                {
                    "variant": variant,
                    "class": c,
                    "pixels_sampled": int(sel.sum()),
                    "value_unchanged_pct": round(
                        100 * float((new_vals[sel] == old_vals[sel]).mean()), 1
                    ),
                    "new_value_ge_500_pct": round(100 * float((new_vals[sel] >= 500).mean()), 1),
                }
            )
            print(real[-1])
    with open(os.path.join(outdir, "real_network_check.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(real[0]))
        w.writeheader()
        w.writerows(real)

    with open(os.path.join(outdir, "demo_results.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    np.savez_compressed(os.path.join(outdir, "demo_example_tile.npz"), **examples)
    with open(os.path.join(outdir, "demo_tiles.json"), "w") as fh:
        json.dump(
            [
                {"shannon": s, "row_5m": r, "col_5m": c, "angle_rad": float(a)}
                for (s, r, c), a in zip(tiles_5m, angles)
            ],
            fh,
            indent=1,
        )


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
