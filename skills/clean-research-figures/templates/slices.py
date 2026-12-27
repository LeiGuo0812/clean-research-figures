"""Orthogonal grid in RAS+ space. Axial views show anatomical left at viewer left."""
import numpy as np
import matplotlib.pyplot as plt

import cleanfig as cf


def plot_slices(backdrop, statistic, z_mm, *, limit, unit):
    """Plot three axial planes from two aligned 3D NIfTIs. Mask hidden voxels with NaN."""
    import nibabel as nib
    from nibabel.affines import apply_affine

    if (len(backdrop.shape) != 3 or backdrop.shape != statistic.shape
            or not np.allclose(backdrop.affine, statistic.affine, rtol=0, atol=1e-5)):
        raise ValueError("Supply 3D volumes on one verified grid. No implicit resampling.")
    if len(z_mm) != 3 or not np.isfinite(z_mm).all() or not 0 < limit < np.inf:
        raise ValueError("Supply three finite z coordinates and a positive shared limit.")
    ref, img = [nib.as_closest_canonical(v, enforce_diag=True) for v in (backdrop, statistic)]
    xyz = ref.affine
    indices = np.rint((np.asarray(z_mm) - xyz[2, 3]) / xyz[2, 2]).astype(int)
    if np.any(indices < 0) or np.any(indices >= img.shape[2]) or len(set(indices)) < 3:
        raise ValueError("Choose three distinct slices inside the field of view.")
    data, values = (v.get_fdata() for v in (ref, img))
    clipped = np.ma.masked_invalid(values)
    if not clipped.count() or np.max(np.abs(clipped)) > limit:
        raise ValueError("Check the data and the requested shared limit.")
    theme = cf.style(neural_maps=True)
    fig = plt.figure(figsize=(183 / 25.4, 78 / 25.4))
    # Display a single shared window for anatomy. Masked and zero effects remain distinct.
    lo, hi = np.nanmin(data), np.nanmax(data)
    for i, k in enumerate(indices):
        x = .014 + .325 * i
        cf.panel(fig, "ABC"[i], x, .98)
        ax = fig.add_axes([x, .215, .316, .678])
        ax.imshow(data[:, :, k].T, cmap="gray", origin="lower", vmin=lo, vmax=hi,
                  interpolation="nearest")
        layer = ax.imshow(clipped[:, :, k].T, cmap=theme.div,
                          origin="lower", norm=cf.signed_norm(limit=limit), interpolation="nearest")
        ax.set_aspect(xyz[1, 1] / xyz[0, 0])
        ax.set_axis_off()
        z = apply_affine(xyz, [0, 0, k])[2]
        cf.mark_label(cf.key_label(fig.text(x+.158, .945, f"z = {z:+g} mm", ha="center",
                                           va="center")), "location")
        for xx, side in ((.055, "L"), (.945, "R")):
            cf.mark_label(ax.text(xx, .91, side, color="white", weight="bold",
                                   transform=ax.transAxes, ha="center", va="center"), "location")
    bar = fig.colorbar(layer, cax=fig.add_axes([.28, .143, .44, .038]),
                       orientation="horizontal", ticks=np.linspace(-limit, limit, 5))
    bar.set_label(unit, labelpad=1)
    return fig


def demo():
    import nibabel as nib
    from nilearn.datasets import load_mni152_template

    ref = load_mni152_template(resolution=2)
    i, j, k = np.ogrid[tuple(slice(n) for n in ref.shape)]
    a = ref.affine
    x, y, z = [a[m, m] * u + a[m, 3] for m, u in enumerate((i, j, k))]
    field = np.zeros(ref.shape)
    for cx, cy, cz, amp in [(-32, 22, 20, 3.7), (34, 16, 23, -3.5), (-9, -50, 26, -3.6),
                            (41, -38, 12, 3.3), (-42, -34, 10, 2.7), (3, 25, 35, 2.8)]:
        field += amp * np.exp(-.5 * (((x-cx)/9)**2 + ((y-cy)/12)**2 + ((z-cz)/11)**2))
    field[np.abs(field) < 1.25] = np.nan
    fig = plot_slices(ref, nib.Nifti1Image(field, a), [10, 22, 34], limit=4, unit="Contrast (a.u.)")
    return fig, ("Simulated signed fields on the Nilearn MNI152 template at 2 mm resolution. "
                 "(A–C) Axial planes use neurological display with left at viewer left. "
                 "Blue denotes negative values and red positive. Values below 1.25 in absolute magnitude are masked for display only. "
                 "These Gaussian fields are illustrative and carry no inferential threshold.")


DEMOS = {"slices": demo}
