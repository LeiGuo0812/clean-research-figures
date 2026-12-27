"""Original example entry point. The implementation ships in the installed skill."""
from pathlib import Path
import sys

if __name__ == "__main__":
    import matplotlib
    matplotlib.use("Agg")

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills" / "clean-research-figures"))
from templates.study import (
    N, WEEKS, MS, GROUPS, simulate, summarize, traces, follow_up, distributions,
    potentials, contrasts, CAPTION, render, cf, plt, main, study_figure
)

if __name__ == "__main__":
    main()
