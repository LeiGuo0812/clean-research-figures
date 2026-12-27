"""Seven color families on one simulated left-hemisphere surface.

Run python templates/brain_maps.py --out outputs [--reverse]
The optional surface example uses nilearn (including nibabel and scipy).
No subject data, parcellation file, or GPU is needed.
"""
import argparse
from pathlib import Path
import sys

import matplotlib as mpl
if __name__ == "__main__":
    mpl.use("Agg")
import matplotlib.pyplot as plt
import nibabel as nib
from nilearn.datasets import fetch_surf_fsaverage
import numpy as np
from scipy.ndimage import gaussian_filter, maximum_filter
from scipy.sparse import coo_matrix

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
try:
    import cleanfig as cf
finally:
    sys.path.pop(0)

WIDTH, HEIGHT = 1200, 880


def subdivide(points, faces, signal):
    """One Loop subdivision of a closed surface. Interpolate the scalar at edge midpoints."""
    pairs = faces[:, [0, 1, 1, 2, 2, 0]].reshape(-1, 2)
    edges, inverse = np.unique(np.sort(pairs, axis=1), axis=0, return_inverse=True)
    inverse = inverse.ravel()
    opposite = np.zeros((len(edges), 3))
    np.add.at(opposite, inverse, points[faces[:, [2, 0, 1]].ravel()])
    mid = .375 * points[edges].sum(axis=1) + .125 * opposite
    a, b = edges.T
    adj = coo_matrix((np.ones(len(a) * 2), (np.r_[a, b], np.r_[b, a])),
                     shape=(len(points), len(points))).tocsr()
    weight = .375 / np.asarray(adj.sum(axis=1))
    xyz = np.vstack([.625 * points + weight * (adj @ points), mid])
    a, b, c = faces.T
    ab, bc, ca = inverse.reshape(-1, 3).T + len(points)
    mesh = np.vstack([np.c_[a, ab, ca], np.c_[b, bc, ab],
                      np.c_[c, ca, bc], np.c_[ab, bc, ca]])
    return xyz, mesh, np.r_[signal, signal[edges].mean(axis=1)]


def raster(vertices, faces, values, lights, nx, ny):
    """Orthographic depth test with interpolated intensity and illumination."""
    depth = np.full((ny, nx), -1000, np.float32)
    field = np.zeros_like(depth)
    shade = np.zeros_like(depth)
    for i, j, k in faces:
        x0, y0, z0 = vertices[i]
        x1, y1, z1 = vertices[j]
        x2, y2, z2 = vertices[k]
        det = (x1-x0)*(y2-y0) - (x2-x0)*(y1-y0)
        if abs(det) < 1e-8:
            continue
        left, right = int(np.ceil(min(x0, x1, x2))), int(max(x0, x1, x2))
        for y in range(int(np.ceil(min(y0, y1, y2))), int(max(y0, y1, y2))+1):
            for x in range(left, right+1):
                r = ((x-x0)*(y2-y0) - (y-y0)*(x2-x0)) / det
                s = ((x1-x0)*(y-y0) - (y1-y0)*(x-x0)) / det
                t = 1-r-s
                if min(r, s, t) < -1e-8:
                    continue
                d = t*z0 + r*z1 + s*z2
                if d > depth[y, x]:
                    depth[y, x] = d
                    field[y, x] = t*values[i] + r*values[j] + s*values[k]
                    shade[y, x] = t*lights[i] + r*lights[j] + s*lights[k]
    return depth, field, shade


def simulate():
    surface = fetch_surf_fsaverage("fsaverage5")
    inflated, _ = nib.load(surface.infl_left).agg_data()
    a, b = inflated[:, 1] / 80, inflated[:, 2] / 65
    signal = .5 + .26*a + .18*np.sin(4*a+1.2*b) - .16*np.cos(3*b-a) + .12*np.sin(7*b-2*a)
    lo, hi = np.percentile(signal, [1, 99])
    return project_field(np.clip((signal-lo) / (hi-lo), 0, 1))


def project_field(signal):
    """Project normalized left fsaverage5 vertex values in original vertex order."""
    surface = fetch_surf_fsaverage("fsaverage5")
    xyz, faces = nib.load(surface.pial_left).agg_data()
    signal = np.asanyarray(signal)
    if (signal.shape != (len(xyz),) or np.ma.is_masked(signal)
            or not np.isfinite(signal).all() or signal.min() < 0 or signal.max() > 1):
        raise ValueError("Supply complete normalized values [0, 1] aligned to left fsaverage5.")
    signal = signal.astype(np.result_type(signal.dtype, np.float32), copy=False)
    points, faces, values = subdivide(xyz.astype(float), faces.astype(int), signal)
    v0, v1, v2 = points[faces].transpose(1, 0, 2)
    normals = np.zeros_like(points)
    cross = np.cross(v1-v0, v2-v0)
    for col in faces.T:
        np.add.at(normals, col, cross)
    normals /= np.maximum(np.linalg.norm(normals, axis=1)[:, None], 1e-9)
    light = (.82 * np.clip(normals @ [-.82, .29, .45], 0, 1)
             + .18 * np.clip(-normals[:, 0], 0, 1))

    # Anterior at left. Rasterize at twice the output resolution in both directions.
    nx, ny = 2 * WIDTH, 2 * HEIGHT
    vertices = -points[:, [1, 2, 0]]
    xy = vertices[:, :2]
    xy -= xy.min(axis=0)
    xy *= min((nx-26) / xy[:, 0].max(), (ny-26) / xy[:, 1].max())
    xy += (np.array([nx, ny]) - xy.max(axis=0)) * .5
    depth, field, shade = raster(vertices, faces, values, light, nx, ny)
    delta = np.clip(maximum_filter(depth, size=61) - depth, 0, 14)
    ambient = gaussian_filter(np.clip(1-delta/14, 0, 1), sigma=12)
    illumination = np.clip(.655 + .285*shade + .093*ambient, 0, 1)
    return (np.rint(field * 4095).astype(np.uint16),
            (illumination * 255 + .5).astype(np.uint8), depth == -1000)


def colorize(cmap, field, light, background):
    rgb = cmap(field, bytes=True)[..., :3].astype(np.uint16) * light[..., None]
    rgb[background] = 255 * 255
    sums = rgb.reshape(HEIGHT, 2, WIDTH, 2, 3).sum(axis=(1, 3), dtype=np.uint32)
    return ((sums + 4*127) // (4*255)).astype(np.uint8)


def plot_field(projection, *, reverse=False):
    """Compare seven color scales after project_field(), without changing the input."""
    cf.style(neural_maps=True)
    fig = plt.figure(figsize=(8.8, 4.32))
    # Preserve existing A–G labels when the recommendation order changes.
    codes = ["N03", "G01", "G02", "G03", "G04", "G07", "G08"]
    for i, code in enumerate(codes):
        row, col = divmod(i, 4)
        offset = (4 - min(4, len(codes) - 4*row)) / 2
        x = .016 + (col + offset) * .247
        y = .989 - row * .50
        cmap = cf.neuro_cmap(code, reverse=reverse)
        cf.panel(fig, chr(65 + i), x, y)
        key = fig.text(x + .224, y - .003, cmap.name, va="top", ha="right", fontsize=9)
        cf.mark_label(cf.key_label(key), "key")
        ax = fig.add_axes([x, y - .389, .225, .336])
        ax.imshow(colorize(cmap, *projection), interpolation="antialiased")
        ax.set_axis_off()
        bar = fig.add_axes([x, y - .419, .225, .021])
        bar.imshow(np.linspace(0, 1, 4096)[None, :], cmap=cmap, vmin=0, vmax=1,
                   aspect="auto", interpolation="nearest")
        bar.set(yticks=[], xticks=[0, 2047.5, 4095], xticklabels=["0", "0.5", "1"])
        bar.tick_params(length=0, pad=1, labelsize=6.6)
        for spine in bar.spines.values():
            spine.set_visible(False)
    return fig, codes


def render(out, *, reverse=False):
    fig, codes = plot_field(simulate(), reverse=reverse)
    labels = [code + ("_r" if reverse else "") for code in codes]
    caption = (
        "The same simulated field is shown on the left lateral fsaverage5 surface "
        "distributed with Nilearn, anterior to the left. "
        f"(A–G) {', '.join(labels[:-1])} and {labels[-1]} use the same normalized values from 0 to 1. "
        "Dark tones below CIELAB lightness 52 are lightened before surface shading. "
        "The unshaded bars show the color scales. Surface illumination indicates folds. "
        "N03, G04 and G07 interpolate discrete colors for this comparison. "
        "The white center of G08 corresponds to 0.5 here. No participant data are shown."
    )
    suffix = "_r" if reverse else ""
    cf.export(fig, out / ("brain_maps" + suffix), caption, dpi=225)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("outputs"))
    parser.add_argument("--reverse", action="store_true", help="Reverse colors, preserving data and limits")
    args = parser.parse_args()
    with mpl.rc_context():
        render(args.out, reverse=args.reverse)


if __name__ == "__main__":
    main()
