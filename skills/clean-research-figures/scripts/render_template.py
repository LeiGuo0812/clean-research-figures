"""List the local catalog or export one synthetic example. No network by default."""
import argparse
import importlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]


def catalog():
    return json.loads((ROOT / "manifest.json").read_text(encoding="utf-8"))


def render(key, out, *, annot=None):
    record = catalog()[key]
    if bool(annot) != (key == "yeo"):
        raise ValueError("Only yeo takes and requires --annot lh.Yeo2011_7Networks_N1000.annot")
    import matplotlib as mpl
    import matplotlib.pyplot as plt
    import cleanfig as cf

    sys.path.insert(0, str(ROOT))
    try:
        module = importlib.import_module("templates." + Path(record["source"]).stem)
    finally:
        sys.path.pop(0)
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    preferred = cf.PREFERRED_PALETTES[0]
    base = out / (f"study_{preferred}" if key == "study" else key)
    with mpl.rc_context():
        if key == "study":
            module.render(preferred, out)
        elif key in ("continuous", "brain_maps", "connectivity", "eeg_topomap"):
            module.render(out)
        else:
            fig, caption = module.demo(annot) if key == "yeo" else module.DEMOS[key]()
            try:
                cf.export(fig, base, caption)
            finally:
                plt.close(fig)
    return base


def main():
    entries = catalog()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("key", nargs="?", choices=list(entries))
    parser.add_argument("--out", type=Path, default=Path("outputs"))
    parser.add_argument("--annot", type=Path, help="Left Yeo7 fsaverage5 annotation")
    parser.add_argument("--info", action="store_true", help="Inspect one recipe without loading its dependencies")
    args = parser.parse_args()
    if not args.key:
        for key, entry in entries.items():
            print(f"{entry['task']:12} {key:16} {entry['title']}")
        return
    entry = entries[args.key]
    if args.info:
        print(json.dumps(dict(entry, preview=f"assets/{args.key}.png"), indent=2, ensure_ascii=False))
        return
    if bool(args.annot) != bool(entry.get("argument")):
        parser.error("Only yeo takes and requires --annot lh.Yeo2011_7Networks_N1000.annot")
    if args.annot and not args.annot.is_file():
        parser.error(f"Missing annotation: {args.annot}")
    try:
        import matplotlib
        matplotlib.use("Agg")
        print(render(args.key, args.out, annot=args.annot))
    except ModuleNotFoundError as exc:
        needed = " ".join(["numpy", "matplotlib"] + entry.get("requires", []))
        parser.error(f"{exc}. Check this template's environment: {needed}")


if __name__ == "__main__":
    main()
