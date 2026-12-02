"""Publication-grade styles, colorblind-safe palettes, and journal geometry presets."""

from __future__ import annotations

import os
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from typing import Any

import matplotlib
from cycler import cycler

matplotlib.use("Agg")
import matplotlib.pyplot as plt

# Curated colorblind-safe qualitative palettes (Okabe-Ito, Paul Tol).
PALETTES: dict[str, list[str]] = {
    "okabe_ito": [
        "#0072B2",  # blue
        "#E69F00",  # orange
        "#009E73",  # bluish green
        "#D55E00",  # vermilion
        "#CC79A7",  # reddish purple
        "#56B4E9",  # sky blue
        "#F0E442",  # yellow
        "#000000",  # black
    ],
    "tol_bright": [
        "#4477AA",
        "#EE6677",
        "#228833",
        "#CCBB44",
        "#66CCEE",
        "#AA3377",
        "#BBBBBB",
    ],
    "tol_muted": [
        "#332288",
        "#88CCEE",
        "#44AA99",
        "#117733",
        "#999933",
        "#DDCC77",
        "#CC6677",
        "#882255",
        "#AA4499",
    ],
}

# Recommended continuous colormaps by data semantics.
COLORMAPS: dict[str, str] = {
    "sequential": "viridis",
    "sequential_cvd": "cividis",
    "diverging": "RdBu_r",
    "diverging_cvd": "PuOr",
}

# Recommended fluorescence/microscopy channel palettes (never pure red + green).
FLUORESCENCE_PALETTES: dict[str, tuple[str, ...]] = {
    "magenta_green": ("#E600E6", "#00C800"),
    "cyan_yellow": ("#00BFFF", "#FFD700"),
    "magenta_cyan_yellow": ("#E600E6", "#00BFFF", "#FFD700"),
}

MARKERS = ("o", "s", "^", "D", "v", "P", "X")
LINESTYLES = ("-", "--", "-.", ":")
HATCHES = ("", "///", "\\\\\\", "xxx", "...", "+++")


@dataclass(frozen=True)
class JournalPreset:
    journal: str
    publisher: str
    single_mm: float
    one_half_mm: float | None
    double_mm: float
    max_height_mm: float
    panel_case: str  # "lower" or "upper"
    min_font_pt: float
    rec_font_pt: float
    dpi: int
    status: str  # "VERIFIED" or "PROVISIONAL"

    def resolve_width_mm(self, width: str | float) -> float:
        if isinstance(width, (int, float)):
            return float(width)
        key = str(width).lower().strip()
        if key in {"single", "1col", "single_column"}:
            return self.single_mm
        if key in {"1.5", "1.5col", "one_half", "medium"} and self.one_half_mm:
            return self.one_half_mm
        if key in {"double", "2col", "double_column", "full"}:
            return self.double_mm
        raise ValueError(f"unknown width preset '{width}' for journal '{self.journal}'")


JOURNAL_PRESETS: dict[str, JournalPreset] = {
    "nature": JournalPreset(
        journal="nature",
        publisher="springer_nature",
        single_mm=89.0,
        one_half_mm=120.0,
        double_mm=183.0,
        max_height_mm=170.0,
        panel_case="lower",
        min_font_pt=5.0,
        rec_font_pt=7.0,
        dpi=450,
        status="VERIFIED",
    ),
    "science": JournalPreset(
        journal="science",
        publisher="aaas",
        single_mm=55.0,
        one_half_mm=120.0,
        double_mm=175.0,
        max_height_mm=225.0,
        panel_case="upper",
        min_font_pt=6.0,
        rec_font_pt=7.0,
        dpi=450,
        status="PROVISIONAL",
    ),
    "cell": JournalPreset(
        journal="cell",
        publisher="elsevier",
        single_mm=85.0,
        one_half_mm=114.0,
        double_mm=174.0,
        max_height_mm=230.0,
        panel_case="upper",
        min_font_pt=6.0,
        rec_font_pt=8.0,
        dpi=450,
        status="PROVISIONAL",
    ),
    "pnas": JournalPreset(
        journal="pnas",
        publisher="pnas",
        single_mm=87.0,
        one_half_mm=114.0,
        double_mm=178.0,
        max_height_mm=225.0,
        panel_case="upper",
        min_font_pt=6.0,
        rec_font_pt=8.0,
        dpi=450,
        status="PROVISIONAL",
    ),
    "ieee": JournalPreset(
        journal="ieee",
        publisher="ieee",
        single_mm=88.9,
        one_half_mm=None,
        double_mm=181.6,
        max_height_mm=230.0,
        panel_case="lower",
        min_font_pt=6.0,
        rec_font_pt=8.0,
        dpi=600,
        status="PROVISIONAL",
    ),
    "generic": JournalPreset(
        journal="generic",
        publisher="generic",
        single_mm=89.0,
        one_half_mm=120.0,
        double_mm=180.0,
        max_height_mm=220.0,
        panel_case="lower",
        min_font_pt=6.0,
        rec_font_pt=7.5,
        dpi=450,
        status="UNVERIFIED",
    ),
}

MEDIUM_SCALE: dict[str, float] = {
    "paper": 1.0,
    "slides": 1.6,
    "poster": 2.2,
}


def get_preset(journal: str) -> JournalPreset:
    key = journal.lower().strip()
    if key not in JOURNAL_PRESETS:
        return JOURNAL_PRESETS["generic"]
    return JOURNAL_PRESETS[key]


def get_palette(name: str = "okabe_ito") -> list[str]:
    key = name.lower().strip()
    if key not in PALETTES:
        raise ValueError(f"unknown palette '{name}'; choose from {', '.join(PALETTES)}")
    return list(PALETTES[key])


def publication_rc(
    *,
    font_pt: float = 7.0,
    medium: str = "paper",
    palette: str = "okabe_ito",
    font_family: str | None = None,
) -> dict[str, Any]:
    """Return Matplotlib rcParams designed at exact physical print dimensions."""
    if medium not in MEDIUM_SCALE:
        raise ValueError(f"unknown medium '{medium}'; choose from {', '.join(MEDIUM_SCALE)}")
    scale = MEDIUM_SCALE[medium]
    base = font_pt * scale
    tick = max(6.0, (font_pt - 0.5) * scale)
    legend = max(6.0, (font_pt - 0.5) * scale)
    title = (font_pt + 0.5) * scale
    lw = 0.65 * scale
    data_lw = 1.15 * scale
    colors = get_palette(palette)

    env_font = os.environ.get("RFIG_FONT")
    sans_chain = [f for f in [font_family, env_font, "Arial", "Helvetica", "DejaVu Sans"] if f]

    return {
        "font.family": "sans-serif",
        "font.sans-serif": sans_chain,
        "font.size": base,
        "axes.labelsize": base,
        "axes.titlesize": title,
        "axes.titleweight": "bold",
        "axes.linewidth": lw,
        "axes.edgecolor": "#222222",
        "axes.labelcolor": "#111111",
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.prop_cycle": cycler(color=colors),
        "axes.axisbelow": True,
        "xtick.labelsize": tick,
        "ytick.labelsize": tick,
        "xtick.major.width": lw,
        "ytick.major.width": lw,
        "xtick.major.size": 2.8 * scale,
        "ytick.major.size": 2.8 * scale,
        "xtick.direction": "out",
        "ytick.direction": "out",
        "xtick.color": "#222222",
        "ytick.color": "#222222",
        "lines.linewidth": data_lw,
        "lines.markersize": 3.8 * scale,
        "patch.linewidth": lw,
        "legend.fontsize": legend,
        "legend.frameon": False,
        "legend.handlelength": 1.6,
        "legend.handletextpad": 0.5,
        "legend.borderaxespad": 0.4,
        "savefig.dpi": 450,
        "savefig.facecolor": "white",
        "figure.facecolor": "white",
        "pdf.fonttype": 42,
        "ps.fonttype": 42,
        "svg.fonttype": "none",
        "mathtext.default": "regular",
    }


@contextmanager
def apply_style(
    *,
    journal: str = "nature",
    font_pt: float | None = None,
    medium: str = "paper",
    palette: str = "okabe_ito",
    font_family: str | None = None,
) -> Iterator[JournalPreset]:
    preset = get_preset(journal)
    rc = publication_rc(
        font_pt=font_pt if font_pt is not None else preset.rec_font_pt,
        medium=medium,
        palette=palette,
        font_family=font_family,
    )
    with matplotlib.rc_context(rc):
        yield preset


def despine(ax: plt.Axes, *, top: bool = True, right: bool = True) -> None:
    if top:
        ax.spines["top"].set_visible(False)
    if right:
        ax.spines["right"].set_visible(False)
