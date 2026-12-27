"""Draw the reviewed category palettes on a shared fsaverage5 left hemisphere.

Supply lh.Yeo2011_7Networks_N1000.annot from the fsaverage5 release.
The swatches use the library values directly. Only the surface has relief.
"""

import argparse
import csv
from pathlib import Path

import brain_maps as bm
from brain_maps import cf, fetch_surf_fsaverage, nib, np, plt
from matplotlib.patches import Rectangle
from numba import njit
from scipy import ndimage as nd

raster = njit(bm.raster)


@njit
def winners(vertices, mesh, parent, nx, ny):
    """Choose the parent vertex with the largest barycentric weight on the visible triangle."""
    depth = np.full((ny, nx), -1000, np.float32)
    src = np.full((ny, nx), -1, np.int32)
    n = len(parent)
    for idx in range(len(mesh)):
        i, j, k = mesh[idx]
        x0, y0, z0 = vertices[i]
        x1, y1, z1 = vertices[j]
        x2, y2, z2 = vertices[k]
        det = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
        if abs(det) < 1e-8:
            continue
        left, right = int(np.ceil(min(x0, x1, x2))), int(max(x0, x1, x2))
        for y in range(int(np.ceil(min(y0, y1, y2))), int(max(y0, y1, y2)) + 1):
            for x in range(left, right + 1):
                r = ((x - x0) * (y2 - y0) - (y - y0) * (x2 - x0)) / det
                s = ((x1 - x0) * (y - y0) - (y1 - y0) * (x - x0)) / det
                t = 1 - r - s
                if min(t, r, s) < -1e-8:
                    continue
                z = t * z0 + r * z1 + s * z2
                if z > depth[y, x]:
                    depth[y, x] = z
                    child = idx // n
                    # Corner subtriangles share a dominant parent. In the central
                    # triangle the weights for A,B,C are (1-r,1-s,1-t)/2.
                    if child == 3:
                        child = 0 if r <= s and r <= t else 1 if s <= t else 2
                    src[y, x] = parent[idx % n, child]
    return src


def project(labels, medial=False, *, parcel_count=None):
    surf = fetch_surf_fsaverage("fsaverage5")
    xyz, F = nib.load(surf.pial_left).agg_data()
    points, mesh, field = bm.subdivide(xyz.astype(float), F.astype(int), np.zeros(len(xyz)))
    v0, v1, v2 = points[mesh].transpose(1, 0, 2)
    normals = np.zeros_like(points)
    cross = np.cross(v1 - v0, v2 - v0)
    for col in mesh.T:
        np.add.at(normals, col, cross)
    normals /= np.maximum(np.linalg.norm(normals, axis=1)[:, None], 1e-9)
    sign = 1 if medial else -1
    light = 0.82 * np.clip(normals @ [sign * 0.82, -sign * 0.29, 0.45], 0, 1) + 0.18 * np.clip(
        sign * normals[:, 0], 0, 1
    )
    nx, ny = 1800, 1320
    vertices = points[:, [1, 2, 0]] * np.array([sign, -1, sign])
    xy = vertices[:, :2]
    xy -= xy.min(axis=0)
    xy *= min((nx - 24) / xy[:, 0].max(), (ny - 24) / xy[:, 1].max())
    xy += (np.array([nx, ny]) - xy.max(axis=0)) * 0.5
    depth, _, shade = raster(vertices, mesh, field, light, nx, ny)
    src = winners(vertices, mesh, F.astype(np.int64), nx, ny)
    assert np.array_equal(src < 0, depth == -1000)
    values = labels[src].astype(np.int32)
    values[src < 0] = 8 if parcel_count is None else parcel_count + 1
    delta = np.clip(nd.maximum_filter(depth, size=45) - depth, 0, 10.5)
    ambient = nd.gaussian_filter(np.clip(1 - delta / 10.5, 0, 1), sigma=9)
    illum = np.clip(0.655 + 0.285 * shade + 0.093 * ambient, 0, 1)
    edges = nd.maximum_filter(values, 3) != nd.minimum_filter(values, 3)
    xy = None
    if parcel_count is None:
        dist = nd.distance_transform_edt(~edges)
        positions = nd.maximum_position(dist, labels=values, index=range(1, 8))
        xy = np.array([(x / nx, y / ny, dist[y, x] / nx) for y, x in positions])
    return {
        "values": values,
        "light": np.rint(illum * 255).astype("uint8"),
        "edges": edges,
        "xy": xy,
    }


def surface(mp, mapping, names=None):
    masked = "#E1E5E9"
    if names is None:
        names = list(cf.neuro_categories("Yeo7"))
    colors = [masked] + [mapping.get(n, masked) for n in names] + ["#FFFFFF"]
    lut = np.array([[int(c[i : i + 2], 16) for i in (1, 3, 5)] for c in colors], np.float32)
    pixels = lut[mp["values"]]
    pixels *= ((mp["light"] / 255 * 0.78 + 0.22)[..., None]).astype("float32")
    pixels[mp["edges"]] = pixels[mp["edges"]] * 0.52 + 255 * 0.48
    pixels[mp["values"] == len(names) + 1] = 255
    return np.rint(pixels.reshape(660, 2, 900, 2, 3).mean((1, 3))).astype("uint8")


def render(out, views):
    cf.style()
    labels = list(cf.neuro_categories("Yeo7"))
    palettes = cf.neuro_category_palettes()
    width, height = 822, 31 + 149 * len(palettes) + 38
    rows = []
    fig = plt.figure(figsize=(width / 72, height / 72), facecolor="white")

    def text(x, y, value, size=10, *, ha="left", ink="black", weight="bold"):
        return fig.text(
            x / width,
            1 - y / height,
            value,
            color=ink,
            fontsize=size,
            weight=weight,
            ha=ha,
            va="center",
        )

    def box(x, y, w, h, color):
        fig.add_artist(
            Rectangle(
                (x / width, 1 - (y + h) / height),
                w / width,
                h / height,
                transform=fig.transFigure,
                fc=color,
                ec="none",
            )
        )

    cf.mark_label(text(126, 17, "Left lateral", 12, ha="center"), "location")
    cf.mark_label(text(311, 17, "Left medial", 12, ha="center"), "location")
    cf.mark_label(text(422, 17, "Yeo 7", 12), "header")
    for j, (x, label) in enumerate(zip((12, 92, 206, 348, 561, 642, 729), labels)):
        text(x, height - 19, f"{j + 1}  {label}", 9.8)
    for i, (key, rec) in enumerate(palettes.items()):
        top = 31 + 149 * i
        indices = rec["yeo7_indices"]
        mapping = cf.neuro_categories("Yeo7", palette=key)
        box(12, top, width - 24, 0.6, "#D8DFE5")
        cf.panel(fig, chr(65 + i), 12 / width, 1 - (top + 10) / height, size=15)
        for x, mp in zip((38, 223), views):
            pixels = surface(mp, mapping)
            w, h = 176, 176 * 11 / 15
            ax = fig.add_axes([x / width, 1 - (top + 10 + h) / height, w / width, h / height])
            ax.imshow(pixels, interpolation="none")
            ax.set_axis_off()
            for j, (u, v, _) in enumerate(mp["xy"]):
                rgb = pixels[int(v * 660), int(u * 900)] / 255
                ink = "white" if cf.luminance(rgb) < 0.18 else "black"
                text(x + w * u, top + 10 + h * v, str(j + 1), 9.5, ha="center", ink=ink)
        text(422, top + 23, key, 16)
        for j, label in enumerate(labels):
            c = mapping[label]
            rows.append((key, "Yeo7", label, indices[j], c))
            x = 490 + j * 46
            box(x, top + 11, 44, 24, c)
            ink = "white" if cf.luminance(c) < 0.18 else "black"
            text(
                x + 22,
                top + 23,
                str(j + 1),
                10.5,
                ha="center",
                ink=ink,
            )
        text(422, top + 51, f"Source swatches  /  {len(rec['colors'])}", 10.4)
        # Fit all source values in two rows, preserving the original HEX strings.
        cols = (len(rec["colors"]) + 1) // 2
        stride = (width - 12 - 422 + 2) / cols
        for pos, color in enumerate(rec["colors"]):
            x, y = 422 + stride * (pos % cols), top + 63 + 40 * (pos // cols)
            box(x, y, stride - 2, 18, color)
            text(x + (stride - 2) / 2, y + 27, color, 9.4, ha="center", weight="normal")
    box(12, height - 38, width - 24, 0.6, "#D8DFE5")
    keys = ", ".join(f"({chr(65 + i)}) {key}" for i, key in enumerate(palettes))
    caption = (
        f"Rows {keys} show the same left fsaverage5 Yeo 7 surface. "
        "Numbers identify networks in both views and the upper strip of each row. "
        "In CR03 and B5, network 7 (Default) reuses the first swatch of network 1 (Visual). "
        "The lower strips list every original swatch in source order. "
        "The accompanying table links each network to its reviewed source swatch. "
        "Gray masks the medial wall. Only the brain surfaces include shading. "
        "These optional display palettes do not replace the official atlas lookup table."
    )
    review = cf.export(fig, Path(out) / "neuro_categories", caption, dpi=216)
    plt.close(fig)
    with (Path(out) / "neuro_categories.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["palette", "atlas", "label", "swatch", "hex"])
        writer.writerows(rows)
    return review


def geometry(annot):
    labels, table, _ = nib.freesurfer.read_annot(annot)
    expected = list(cf.neuro_categories("Yeo7").values())
    observed = ["#{:02X}{:02X}{:02X}".format(*tuple(rgb)) for rgb in table[1:, :3]]
    if (
        labels.shape != (10242,)
        or sorted(set(labels)) != list(range(8))
        or observed != [s.upper() for s in expected]
        or not Path(annot).name.startswith("lh.")
    ):
        raise ValueError("Use the left Yeo 7 annotation for fsaverage5 in original ID order")
    return [project(labels, medial) for medial in (False, True)]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--annot", required=True, type=Path)
    parser.add_argument("--out", type=Path, default=Path("outputs"))
    args = parser.parse_args()
    print(render(args.out, geometry(args.annot)))
