"""Render the figures of the examples in examples/ for the documentation.

Runs every example twice and saves its figure for furo's light and its dark theme,
as docs/source/examples/figures/<example>-<theme>.png. The second run replays the
HTTP responses of the first, so that both figures show the same data. The examples
themselves stay plain matplotlib: the themes only change the defaults, and the
diverging colormap. The figures are saved with a palette of 256 colors, which keeps
them at less than half the size.

The examples need SEISMIQ_USERNAME, SEISMIQ_PASSWORD and SEISMIQ_SENSOR_UID. Pass
the names of examples to render only those:

    just example_figures ppsd hv_spectra
"""

from __future__ import annotations

import io
import os
import runpy
import sys
import tempfile
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt  # noqa: E402
import requests  # noqa: E402
from cycler import cycler  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402
from PIL import Image  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "examples"
FIGURES = ROOT / "docs" / "source" / "examples" / "figures"

# The page backgrounds of furo's themes, and inks, series colors and ramps that
# validate against them (CVD-safe in this order).
SEQUENTIAL_BLUE = ["#cce3fd", "#84b9f3", "#338ced", "#1b64be", "#0e3d7e"]
THEMES: dict[str, dict[str, Any]] = {
    "light": {
        "surface": "#ffffff",
        "text": "#191919",
        "secondary": "#666666",
        "axis": "#c2c2c2",
        "grid": "#e7e7e7",
        "series": ["#257de0", "#f47230", "#00b894"],
        "sequential": SEQUENTIAL_BLUE,
        "diverging": ["#1757ac", "#efefef", "#c62f30"],
    },
    "dark": {
        "surface": "#131416",
        "text": "#efefef",
        "secondary": "#9c9c9c",
        "axis": "#474747",
        "grid": "#303030",
        "series": ["#338ced", "#e76624", "#00a888"],
        "sequential": SEQUENTIAL_BLUE[::-1],
        "diverging": ["#519ced", "#383838", "#eb6263"],
    },
}


def theme_params(name: str) -> dict[str, Any]:
    """Return the matplotlib rcParams of a theme."""
    theme = THEMES[name]
    sequential = LinearSegmentedColormap.from_list(
        f"sequential-{name}", theme["sequential"]
    )
    if sequential.name not in matplotlib.colormaps:
        matplotlib.colormaps.register(sequential)
    return {
        "figure.facecolor": theme["surface"],
        "savefig.facecolor": theme["surface"],
        "axes.facecolor": theme["surface"],
        "axes.edgecolor": theme["axis"],
        "axes.labelcolor": theme["secondary"],
        "axes.titlecolor": theme["text"],
        "axes.prop_cycle": cycler(color=theme["series"]),
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": True,
        "axes.axisbelow": True,
        "grid.color": theme["grid"],
        "grid.linewidth": 0.6,
        "text.color": theme["text"],
        "xtick.color": theme["axis"],
        "ytick.color": theme["axis"],
        "xtick.labelcolor": theme["secondary"],
        "ytick.labelcolor": theme["secondary"],
        "legend.frameon": False,
        "legend.labelcolor": theme["secondary"],
        "image.cmap": sequential.name,
        "font.size": 9,
    }


class Recorder:
    """Record the HTTP responses of a run, or replay them in the same order."""

    def __init__(self) -> None:
        """Start recording."""
        self.responses: list[requests.Response] = []
        self.replaying = False
        self._get = requests.get
        self._post = requests.post

    def _wrap(self, send: Any) -> Any:
        def wrapper(*args: Any, **kwargs: Any) -> requests.Response:
            if self.replaying:
                return self.responses.pop(0)
            response = send(*args, **kwargs)
            self.responses.append(response)
            return response

        return wrapper

    def __enter__(self) -> Recorder:
        """Patch requests."""
        requests.get = self._wrap(self._get)
        requests.post = self._wrap(self._post)
        return self

    def __exit__(self, *exc: object) -> None:
        """Restore requests."""
        requests.get = self._get
        requests.post = self._post


def render(example: Path, theme: str) -> Path:
    """Run an example in a theme and save its figure."""
    output = FIGURES / f"{example.stem}-{theme}.png"
    diverging = LinearSegmentedColormap.from_list(
        f"diverging-{theme}", THEMES[theme]["diverging"]
    )

    def save(*args: Any, **kwargs: Any) -> None:
        figure = plt.gcf()
        for ax in figure.axes:
            for artist in ax.collections + ax.images:
                if artist.get_cmap().name == "RdBu_r":
                    artist.set_cmap(diverging)
        png = io.BytesIO()
        figure.savefig(png, dpi=150)
        image = Image.open(png).convert("RGB")
        image.quantize(colors=256, dither=Image.Dither.NONE).save(output, optimize=True)

    with plt.rc_context(theme_params(theme)):
        show = plt.show
        plt.show = save
        try:
            runpy.run_path(str(example), run_name="__main__")
        finally:
            plt.show = show
            plt.close("all")
    return output


def main(names: list[str]) -> None:
    """Render the figures of the given examples, or of all."""
    examples = sorted(EXAMPLES.glob("*.py"))
    if names:
        examples = [example for example in examples if example.stem in names]
    FIGURES.mkdir(parents=True, exist_ok=True)
    cwd = Path.cwd()
    with tempfile.TemporaryDirectory() as workdir:
        # The examples download files into the working directory.
        os.chdir(workdir)
        try:
            for example in examples:
                with Recorder() as recorder:
                    print(render(example, "light").relative_to(ROOT))
                    recorder.replaying = True
                    print(render(example, "dark").relative_to(ROOT))
        finally:
            os.chdir(cwd)


if __name__ == "__main__":
    main(sys.argv[1:])
