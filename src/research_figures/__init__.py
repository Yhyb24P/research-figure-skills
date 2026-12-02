"""Research Figure: evidence-bound, publication-grade scientific figure toolkit and auditor."""

from ._version import __version__
from .audit import (
    check_figure,
    format_audit_markdown,
    inspect,
    save_cvd_proof,
    screen_image_duplication,
    summarize_dataset,
)
from .board import (
    FigureBoard,
    plot_dotplot,
    plot_ecdf_compare,
    plot_heatmap_annotated,
    plot_kaplan_meier,
    plot_line_ci,
    plot_paired_slope,
    plot_raincloud_box,
    plot_strip_bar,
    plot_volcano,
    primary_integrity,
)
from .stats import (
    annotate_significance,
    draft_caption_from_contract,
    format_p_value,
    kaplan_meier,
)
from .style import (
    FLUORESCENCE_PALETTES,
    JOURNAL_PRESETS,
    PALETTES,
    apply_style,
    despine,
    get_palette,
    get_preset,
    publication_rc,
)

__all__ = [
    "FLUORESCENCE_PALETTES",
    "JOURNAL_PRESETS",
    "PALETTES",
    "FigureBoard",
    "__version__",
    "annotate_significance",
    "apply_style",
    "check_figure",
    "despine",
    "draft_caption_from_contract",
    "format_audit_markdown",
    "format_p_value",
    "get_palette",
    "get_preset",
    "inspect",
    "kaplan_meier",
    "plot_dotplot",
    "plot_ecdf_compare",
    "plot_heatmap_annotated",
    "plot_kaplan_meier",
    "plot_line_ci",
    "plot_paired_slope",
    "plot_raincloud_box",
    "plot_strip_bar",
    "plot_volcano",
    "primary_integrity",
    "publication_rc",
    "save_cvd_proof",
    "screen_image_duplication",
    "summarize_dataset",
]
