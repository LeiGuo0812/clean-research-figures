"""Lateral and medial surfaces for a verified left fsaverage5 Yeo7 annotation."""
from pathlib import Path
from . import brain_maps as bm
from .brain_maps import cf, fetch_surf_fsaverage, nib, np, plt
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


def plot_yeo(views, palette=None):
    """Keep the native atlas by default. Supply both projections from geometry()."""
    cf.style(neural_maps=True)
    colors = cf.neuro_categories("Yeo7", palette=palette)
    fig = plt.figure(figsize=(183 / 25.4, 89 / 25.4))
    for i, (mp, side) in enumerate(zip(views, ("Left lateral", "Left medial"), strict=True)):
        x = .015 + i * .50
        cf.panel(fig, "AB"[i], x, .985)
        cf.mark_label(cf.key_label(fig.text(x + .235, .944, side, ha="center")), "location")
        ax = fig.add_axes([x, .205, .47, .715])
        image = surface(mp, colors)
        ax.imshow(image, interpolation="none")
        ax.set_axis_off()
        for j, (u, v, _) in enumerate(mp["xy"]):
            rgb = image[int(v * 660), int(u * 900)] / 255
            ink = "white" if cf.luminance(rgb) < .18 else "black"
            ax.text(u, 1 - v, str(j+1), ha="center", va="center", transform=ax.transAxes,
                    color=ink, size=8, weight="bold")
    from matplotlib.patches import Patch
    fig.legend(handles=[Patch(facecolor=c, label=f"{j}  {name}")
                        for j, (name,c) in enumerate(colors.items(), 1)],
               loc="lower center", bbox_to_anchor=(.5, .013), ncol=4,
               columnspacing=2.2, handlelength=1.2, frameon=False)
    return fig


def demo(annot):
    fig = plot_yeo(geometry(annot))
    return fig, ("Left fsaverage5 cortex with the supplied Yeo seven-network annotation. "
                 "(A) Lateral and (B) medial views use the original atlas colors. "
                 "Numbers refer to the network key. Gray denotes the medial wall. "
                 "Only the surfaces use relief shading. No participant data are shown.")
