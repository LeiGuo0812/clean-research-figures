"""Original example entry point. The implementation ships in the installed skill."""
from pathlib import Path
import sys

if __name__ == "__main__":
    import matplotlib
    matplotlib.use("Agg")

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills" / "clean-research-figures"))
from templates.brain_maps import (
    WIDTH, HEIGHT, subdivide, raster, simulate, colorize, render, cf, plt, main,
    fetch_surf_fsaverage, nib, np
)

if __name__ == "__main__":
    main()
