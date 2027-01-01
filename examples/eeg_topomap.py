"""Original example entry point. The implementation ships in the installed skill."""
from pathlib import Path
import sys

if __name__ == "__main__":
    import matplotlib
    matplotlib.use("Agg")

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills" / "clean-research-figures"))
from templates.eeg_topomap import (
    N, LIMIT, LABELS, HIGHLIGHT_COLOR, montage, simulate, draw, render, cf, plt, main
)

if __name__ == "__main__":
    main()
