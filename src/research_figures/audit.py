"""Standalone artifact preflight, CVD/grayscale proof, geometry checks, and claim-data audit."""

from __future__ import annotations

import re
import tempfile
from pathlib import Path
from typing import Any

import matplotlib
import numpy as np
import pandas as pd
import pymupdf
from lxml import etree
from PIL import Image, ImageDraw

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from .contracts import FigureContract, RfigError
from .style import get_preset

# Machado et al. (2009) severity=1.0 CVD simulation matrices in linear sRGB.
_CVD_MATRICES: dict[str, np.ndarray] = {
    "deuteranopia": np.array(
        [
            [0.367322, 0.860646, -0.227968],
            [0.280085, 0.672501, 0.047413],
            [-0.011820, 0.042940, 0.968881],
        ],
        dtype=np.float32,
    ),
    "protanopia": np.array(
        [
            [0.152286, 1.052583, -0.204868],
            [0.114503, 0.786281, 0.099216],
            [-0.003882, -0.048116, 1.051998],
        ],
        dtype=np.float32,
    ),
    "tritanopia": np.array(
        [
            [1.255528, -0.076749, -0.178779],
            [-0.078411, 0.930809, 0.147602],
            [0.004733, 0.691367, 0.303900],
        ],
        dtype=np.float32,
    ),
}


def _srgb_to_linear(arr: np.ndarray) -> np.ndarray:
    return np.where(arr <= 0.04045, arr / 12.92, np.power((arr + 0.055) / 1.055, 2.4))


def _linear_to_srgb(arr: np.ndarray) -> np.ndarray:
    clipped = np.clip(arr, 0.0, 1.0)
    return np.where(
        clipped <= 0.0031308, clipped * 12.92, 1.055 * np.power(clipped, 1.0 / 2.4) - 0.055
    )


def simulate_cvd(image: Image.Image, mode: str) -> Image.Image:
    """Simulate deuteranopia, protanopia, tritanopia, or Rec.709 grayscale."""
    rgb = np.asarray(image.convert("RGB"), dtype=np.float32) / 255.0
    if mode == "grayscale":
        lum = 0.2126 * rgb[..., 0] + 0.7152 * rgb[..., 1] + 0.0722 * rgb[..., 2]
        out = np.stack([lum, lum, lum], axis=-1)
    elif mode in _CVD_MATRICES:
        lin = _srgb_to_linear(rgb)
        sim = np.einsum("ij,...j->...i", _CVD_MATRICES[mode], lin)
        out = _linear_to_srgb(sim)
    else:
        raise ValueError(f"unsupported CVD mode: {mode}")
    return Image.fromarray(np.clip(out * 255.0, 0, 255).astype(np.uint8), mode="RGB")


def save_cvd_proof(source_image: Path | Image.Image, out_path: Path) -> Path:
    """Write a 2x2 accessibility proof sheet (Original, Deuteranopia, Protanopia, Grayscale)."""
    im = Image.open(source_image) if isinstance(source_image, Path) else source_image
    rgb = im.convert("RGB")
    max_side = 900
    if max(rgb.size) > max_side:
        scale = max_side / max(rgb.size)
        rgb = rgb.resize((max(1, int(rgb.width * scale)), max(1, int(rgb.height * scale))))
    w, h = rgb.size
    header = 24
    pad = 8
    canvas = Image.new("RGB", (w * 2 + pad * 3, (h + header) * 2 + pad * 3), "white")
    draw = ImageDraw.Draw(canvas)
    views = [
        ("Original", rgb),
        ("Deuteranopia (red-green)", simulate_cvd(rgb, "deuteranopia")),
        ("Protanopia (red-green)", simulate_cvd(rgb, "protanopia")),
        ("Grayscale (luminance)", simulate_cvd(rgb, "grayscale")),
    ]
    for idx, (label, panel) in enumerate(views):
        row, col = divmod(idx, 2)
        x = pad + col * (w + pad)
        y = pad + row * (h + header + pad)
        draw.text((x + 4, y + 4), label, fill=(20, 20, 20))
        canvas.paste(panel, (x, y + header))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_path)
    return out_path


def audit_cvd_palette(image: Image.Image) -> dict[str, Any]:
    """Screen a rendered figure for red-green color confusion under deuteranopia."""
    small = image.convert("RGB")
    if max(small.size) > 400:
        scale = 400 / max(small.size)
        small = small.resize((max(1, int(small.width * scale)), max(1, int(small.height * scale))))
    arr = np.asarray(small, dtype=np.float32) / 255.0
    cmax = arr.max(axis=-1)
    cmin = arr.min(axis=-1)
    sat = np.where(cmax > 0, (cmax - cmin) / np.maximum(cmax, 1e-6), 0.0)
    lum = 0.2126 * arr[..., 0] + 0.7152 * arr[..., 1] + 0.0722 * arr[..., 2]
    mask = (sat > 0.35) & (lum > 0.12) & (lum < 0.90)
    chromatic = arr[mask]
    if len(chromatic) < 20:
        return {"status": "PASS", "message": "CVD color separation (monochrome/minimal accents)"}

    red_pixels = chromatic[(chromatic[:, 0] > 0.65) & (chromatic[:, 1] < 0.30) & (chromatic[:, 2] < 0.30)]
    green_pixels = chromatic[(chromatic[:, 1] > 0.55) & (chromatic[:, 0] < 0.35) & (chromatic[:, 2] < 0.35)]
    if len(red_pixels) >= 15 and len(green_pixels) >= 15:
        r_mean = red_pixels.mean(axis=0)
        g_mean = green_pixels.mean(axis=0)
        r_deut = _linear_to_srgb(_CVD_MATRICES["deuteranopia"] @ _srgb_to_linear(r_mean))
        g_deut = _linear_to_srgb(_CVD_MATRICES["deuteranopia"] @ _srgb_to_linear(g_mean))
        dist = float(np.linalg.norm(r_deut - g_deut))
        if dist < 0.18:
            return {
                "status": "WARN",
                "message": f"Potential red-green CVD confusion detected (deuteranopia Δ={dist:.2f})",
            }
    return {"status": "PASS", "message": "CVD color separation"}


def screen_image_duplication(image_path: Path, tile_size: int = 32) -> dict[str, Any]:
    """Screen a primary raster image for exact/near-exact duplicated non-background tiles."""
    with Image.open(image_path) as im:
        gray = np.asarray(im.convert("L"), dtype=np.float32)
    h, w = gray.shape
    if h < tile_size * 2 or w < tile_size * 2:
        return {"status": "PASS", "message": "duplication screening (image smaller than 2 tiles)"}
    seen: dict[bytes, tuple[int, int]] = {}
    duplicates: list[tuple[tuple[int, int], tuple[int, int]]] = []
    for y in range(0, h - tile_size + 1, tile_size):
        for x in range(0, w - tile_size + 1, tile_size):
            tile = gray[y : y + tile_size, x : x + tile_size]
            if float(tile.std()) < 8.0:
                continue
            small = tile.reshape(8, tile_size // 8, 8, tile_size // 8).mean(axis=(1, 3))
            quant = np.round((small - small.mean()) / max(float(small.std()), 1.0) * 4).astype(
                np.int8
            )
            key = quant.tobytes()
            if key in seen:
                duplicates.append((seen[key], (x, y)))
            else:
                seen[key] = (x, y)
    if duplicates:
        return {
            "status": "WARN",
            "message": f"potential duplicated raster regions detected ({len(duplicates)} matching tiles)",
            "matches": duplicates[:5],
        }
    return {"status": "PASS", "message": "no identical non-background raster tiles detected"}


def summarize_dataset(path: Path) -> dict[str, Any]:
    """Inspect a CSV, TSV, or JSON dataset deterministically before writing plot code."""
    if not path.is_file():
        raise RfigError(f"missing dataset: {path}")
    suffix = path.suffix.lower()
    if suffix == ".json":
        df = pd.read_json(path)
    elif suffix == ".tsv":
        df = pd.read_csv(path, sep="\t")
    else:
        df = pd.read_csv(path)
    columns: dict[str, Any] = {}
    for col in df.columns:
        series = df[col]
        info: dict[str, Any] = {
            "dtype": str(series.dtype),
            "non_null": int(series.notna().sum()),
            "missing": int(series.isna().sum()),
            "unique": int(series.nunique(dropna=True)),
        }
        if pd.api.types.is_numeric_dtype(series) and series.notna().any():
            clean = series.dropna().to_numpy(dtype=float)
            info.update(
                {
                    "min": round(float(np.min(clean)), 6),
                    "median": round(float(np.median(clean)), 6),
                    "mean": round(float(np.mean(clean)), 6),
                    "std": round(float(np.std(clean, ddof=1)), 6) if len(clean) > 1 else 0.0,
                    "max": round(float(np.max(clean)), 6),
                }
            )
        else:
            info["sample_values"] = [str(v) for v in series.dropna().unique()[:8]]
        columns[str(col)] = info
    return {"path": str(path), "rows": len(df), "columns": columns}


def _check_pdf_spans(
    page: pymupdf.Page,
) -> tuple[list[dict[str, Any]], list[str], list[str], list[str]]:
    """Extract PDF spans (including off-page text) and detect clipping, overlaps, and pale text."""
    rect = page.rect
    spans_meta: list[dict[str, Any]] = []
    clipped: list[str] = []
    low_contrast: list[str] = []
    text_dict = page.get_text("dict", clip=pymupdf.INFINITE_RECT())
    for b_idx, block in enumerate(text_dict.get("blocks", [])):
        for l_idx, line in enumerate(block.get("lines", [])):
            for span in line.get("spans", []):
                txt = span.get("text", "").strip()
                if not txt:
                    continue
                x0, y0, x1, y1 = span["bbox"]
                color_int = int(span.get("color", 0))
                r = ((color_int >> 16) & 0xFF) / 255.0
                g = ((color_int >> 8) & 0xFF) / 255.0
                b = (color_int & 0xFF) / 255.0
                lum = 0.2126 * r + 0.7152 * g + 0.0722 * b
                # Flag very light grey text (not pure white scale-bar text on dark microscopy images).
                if 0.68 <= lum <= 0.94:
                    low_contrast.append(txt)
                spans_meta.append(
                    {
                        "text": txt,
                        "size": float(span["size"]),
                        "bbox": (x0, y0, x1, y1),
                        "block_idx": b_idx,
                        "line_key": (b_idx, l_idx),
                    }
                )
                tol = 1.0
                if x0 < -tol or y0 < -tol or x1 > rect.width + tol or y1 > rect.height + tol:
                    clipped.append(txt)

    overlaps: list[str] = []
    n = len(spans_meta)
    for i in range(n):
        a = spans_meta[i]
        ax0, ay0, ax1, ay1 = a["bbox"]
        ha = max(1e-6, ay1 - ay0)
        area_a = max(1e-6, (ax1 - ax0) * ha)
        for j in range(i + 1, n):
            b = spans_meta[j]
            if a["line_key"] == b["line_key"]:
                continue
            bx0, by0, bx1, by1 = b["bbox"]
            hb = max(1e-6, by1 - by0)
            if a["block_idx"] == b["block_idx"]:
                cy_sep = abs(((ay0 + ay1) / 2.0) - ((by0 + by1) / 2.0))
                if cy_sep >= 0.72 * min(ha, hb):
                    continue
            iw = min(ax1, bx1) - max(ax0, bx0)
            ih = min(ay1, by1) - max(ay0, by0)
            if iw <= 1.5 or ih <= 1.5:
                continue
            area_b = max(1e-6, (bx1 - bx0) * hb)
            ratio = (iw * ih) / min(area_a, area_b)
            if ratio > 0.35:
                overlaps.append(f"'{a['text']}' vs '{b['text']}' ({ratio:.0%})")
    return spans_meta, clipped, overlaps, low_contrast


def audit_claim_evidence(
    contract: FigureContract, base: Path, *, pdf_tokens: set[str] | None = None
) -> tuple[list[dict[str, str]], dict[str, Any]]:
    """Verify data-vs-claim consistency, panel presence, and data-honesty norms."""
    checks: list[dict[str, str]] = []
    summary: dict[str, Any] = {}
    sources_map = {s.source_id: s for s in contract.sources}
    claim_lower = contract.claim.statement.lower()

    if pdf_tokens is not None and contract.claim.evidence_panel_ids:
        missing_labels = [
            pid
            for pid in contract.claim.evidence_panel_ids
            if pid.lower() not in pdf_tokens and pid.upper() not in pdf_tokens
        ]
        checks.append(
            {
                "status": "FAIL" if missing_labels else "PASS",
                "message": (
                    f"cited evidence panel labels missing from PDF: {', '.join(missing_labels)}"
                    if missing_labels
                    else "cited evidence panel labels present"
                ),
            }
        )

    for panel in contract.panels:
        src = sources_map.get(panel.plot.source)
        if not src or src.kind not in {"csv", "tsv", "json"}:
            continue
        data_path = base / src.path
        if not data_path.is_file():
            continue
        df = (
            pd.read_json(data_path)
            if src.kind == "json"
            else pd.read_csv(data_path, sep="\t" if src.kind == "tsv" else ",")
        )
        panel_info: dict[str, Any] = {"rows": len(df)}
        y = panel.plot.y
        group_col = panel.plot.group or (
            panel.plot.x
            if panel.plot.type in {"bar", "box", "violin", "point_range", "paired_slope"}
            else None
        )
        if (
            y
            and y in df.columns
            and pd.api.types.is_numeric_dtype(df[y])
            and group_col
            and group_col in df.columns
        ):
            group_stats: dict[str, dict[str, float | int]] = {}
            max_n = 0
            for name, frame in df.groupby(group_col, sort=False):
                vals = frame[y].dropna().to_numpy(dtype=float)
                if len(vals) == 0:
                    continue
                max_n = max(max_n, len(vals))
                group_stats[str(name)] = {
                    "n": len(vals),
                    "mean": round(float(np.mean(vals)), 6),
                    "sd": round(float(np.std(vals, ddof=1)), 6) if len(vals) > 1 else 0.0,
                }
            panel_info["groups"] = group_stats
            if panel.plot.type == "bar" and max_n > 1 and not panel.plot.uncertainty:
                checks.append(
                    {
                        "status": "WARN",
                        "message": f"panel {panel.id}: bar chart has replicates (n={max_n}) without declared uncertainty",
                    }
                )
            higher_words = ("higher", "greater", "exceeds", "outperforms")
            lower_words = ("lower", "smaller", "reduces", "decreases")
            is_higher = any(w in claim_lower for w in higher_words)
            is_lower = any(w in claim_lower for w in lower_words)
            if (is_higher ^ is_lower) and len(group_stats) >= 2:
                mentioned = [
                    g
                    for g in group_stats
                    if re.search(rf"\b{re.escape(g.lower())}\b", claim_lower)
                ]
                if len(mentioned) == 1:
                    target_g = mentioned[0]
                    extreme_g = (
                        max(group_stats, key=lambda g: group_stats[g]["mean"])
                        if is_higher
                        else min(group_stats, key=lambda g: group_stats[g]["mean"])
                    )
                    direction = "higher" if is_higher else "lower"
                    checks.append(
                        {
                            "status": "PASS" if extreme_g == target_g else "FAIL",
                            "message": (
                                f"claim direction matches source data ({target_g} mean={group_stats[target_g]['mean']:.4g})"
                                if extreme_g == target_g
                                else f"claim asserts {target_g} is {direction}, but {extreme_g} is {direction} in panel {panel.id}"
                            ),
                        }
                    )
        summary[panel.id] = panel_info

    m = re.search(r"\bn\s*=\s*(\d+)\b", claim_lower)
    if m and summary:
        claimed_n = int(m.group(1))
        observed_ns: set[int] = set()
        for info in summary.values():
            observed_ns.add(int(info["rows"]))
            for g in info.get("groups", {}).values():
                observed_ns.add(int(g["n"]))
        if claimed_n not in observed_ns:
            checks.append(
                {
                    "status": "WARN",
                    "message": f"claim mentions n={claimed_n}, not matching observed counts {sorted(observed_ns)}",
                }
            )
    return checks, summary


def inspect(
    path: Path,
    contract: FigureContract | None = None,
    *,
    journal: str | None = None,
    cvd_proof_path: Path | None = None,
    base_dir: Path | None = None,
    screen_duplication: bool = False,
) -> dict[str, Any]:
    """Audit PDF, SVG, or raster artifact with geometry, typography, CVD, and evidence checks."""
    checks: list[dict[str, str]] = []
    evidence_summary: dict[str, Any] = {}
    proof_file: str | None = None
    pdf_tokens: set[str] | None = None

    def add(status: str, msg: str) -> None:
        checks.append({"status": status, "message": msg})

    if not path.is_file():
        raise RfigError(f"missing artifact: {path}")

    preset = get_preset(
        journal or (contract.journal_context.journal if contract else "generic")
    )
    suffix = path.suffix.lower()

    if suffix == ".pdf":
        doc = pymupdf.open(path)
        page = doc[0]
        spans, clipped, overlaps, low_contrast = _check_pdf_spans(page)
        pdf_tokens = {s["text"] for s in spans}
        min_pt = min((s["size"] for s in spans), default=0.0)
        fonts_full = doc.get_page_fonts(0, full=True)
        has_type3 = any(len(f) > 2 and str(f[2]).lower() == "type3" for f in fonts_full)

        add("PASS" if doc.page_count == 1 else "FAIL", "PDF page count")
        add("PASS" if spans else "FAIL", "PDF text objects")
        add(
            "WARN" if has_type3 else ("PASS" if fonts_full else "WARN"),
            "PDF bitmap Type3 font detected" if has_type3 else "PDF outline fonts embedded",
        )
        if min_pt < preset.min_font_pt:
            add("FAIL", f"minimum font {min_pt:.1f} pt (< {preset.min_font_pt:g} pt floor)")
        elif min_pt < 6.0:
            add("WARN", f"minimum font {min_pt:.1f} pt (recommended >= 7 pt)")
        else:
            add("PASS", f"minimum font {min_pt:.1f} pt")
        add(
            "FAIL" if clipped else "PASS",
            f"PDF text clipped outside page bounds: {', '.join(clipped[:4])}"
            if clipped
            else "PDF text within page bounds",
        )
        add(
            "WARN" if overlaps else "PASS",
            f"PDF overlapping text labels: {', '.join(overlaps[:4])}"
            if overlaps
            else "PDF text overlap check",
        )
        if low_contrast:
            add("WARN", f"low-contrast pale text detected: {', '.join(low_contrast[:4])}")

        # Warn if a data figure PDF is essentially a single rasterized image with no vector paths.
        images = page.get_images(full=True)
        drawings = page.get_drawings()
        if (
            (contract is None or contract.artifact_class == "data_visualization")
            and len(images) == 1
            and len(drawings) < 4
            and len(spans) < 2
        ):
            add("WARN", "PDF appears rasterized rather than vector artwork")

        width_mm = page.rect.width * 25.4 / 72.0
        height_mm = page.rect.height * 25.4 / 72.0
        if contract:
            add(
                "PASS"
                if abs(width_mm - contract.export.width_mm) < 0.6
                and abs(height_mm - contract.export.height_mm) < 0.6
                else "FAIL",
                f"physical page size ({width_mm:.1f}x{height_mm:.1f} mm)",
            )
        elif journal:
            allowed_w = [w for w in (preset.single_mm, preset.one_half_mm, preset.double_mm) if w]
            width_ok = any(abs(width_mm - w) < 1.0 for w in allowed_w)
            height_ok = height_mm <= preset.max_height_mm + 1.0
            add(
                "PASS" if (width_ok and height_ok) else "WARN",
                f"{preset.journal} page dimensions ({width_mm:.1f}x{height_mm:.1f} mm)",
            )

        pix = page.get_pixmap(dpi=150)
        pil_img = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
        cvd_res = audit_cvd_palette(pil_img)
        add(cvd_res["status"], cvd_res["message"])
        if cvd_proof_path is not None:
            proof_file = str(save_cvd_proof(pil_img, cvd_proof_path))
        doc.close()

    if suffix == ".svg":
        try:
            root = etree.parse(str(path)).getroot()
        except etree.XMLSyntaxError:
            add("FAIL", "SVG parseability")
            root = None
        if root is not None:
            texts = root.xpath("//*[local-name()='text']")
            add("PASS" if texts else "FAIL", "SVG editable text")
            add(
                "FAIL"
                if any(
                    str(k).endswith("href") and str(v).startswith(("http://", "https://"))
                    for e in root.iter()
                    for k, v in e.attrib.items()
                )
                else "PASS",
                "external SVG links",
            )
            bad_num = False
            for elem in root.iter():
                for attr in ("x", "y", "x1", "y1", "x2", "y2", "width", "height", "d", "points", "viewBox"):
                    val = elem.get(attr)
                    if val and re.search(r"\b(nan|inf)\b", val, flags=re.IGNORECASE):
                        bad_num = True
                        break
            add("FAIL" if bad_num else "PASS", "SVG finite geometry")

    if suffix in {".png", ".tif", ".tiff", ".jpg", ".jpeg"}:
        with Image.open(path) as im:
            dpi = im.info.get("dpi", (0, 0))
            effective = im.width / (contract.export.width_mm / 25.4) if contract else min(dpi)
            add(
                "PASS" if effective >= (contract.export.dpi if contract else 300) else "FAIL",
                f"effective DPI {effective:.0f}",
            )
            add("PASS" if im.mode in {"RGB", "RGBA"} else "WARN", "raster color mode")
            cvd_res = audit_cvd_palette(im)
            add(cvd_res["status"], cvd_res["message"])
            if cvd_proof_path is not None:
                proof_file = str(save_cvd_proof(im, cvd_proof_path))
        if screen_duplication:
            dup = screen_image_duplication(path)
            add(dup["status"], dup["message"])

    if contract:
        add(
            "WARN" if not contract.accessibility.get("redundant_group_encoding") else "PASS",
            "non-color encoding",
        )
        add("PASS" if (path.parent / "provenance.yaml").is_file() else "FAIL", "provenance")
        contract_base = base_dir or path.parent
        if (path.parent / "figure.contract.yaml").is_file() and base_dir is None:
            for candidate in (path.parent, path.parent.parent, path.parent.parent.parent):
                if all((candidate / s.path).is_file() for s in contract.sources):
                    contract_base = candidate
                    break
        claim_checks, evidence_summary = audit_claim_evidence(
            contract, contract_base, pdf_tokens=pdf_tokens
        )
        checks.extend(claim_checks)

    overall = (
        "TECHNICAL_PASS"
        if all(c["status"] == "PASS" for c in checks)
        else "CONDITIONAL"
        if not any(c["status"] in {"FAIL", "BLOCKED"} for c in checks)
        else "INCOMPLETE"
    )
    report: dict[str, Any] = {
        "artifact": str(path),
        "checks": checks,
        "overall": overall,
        "manual_notice": (
            "Automated checks do not certify editorial acceptance or scientific validity; "
            "re-check current journal instructions before upload."
        ),
    }
    if evidence_summary:
        report["evidence_summary"] = evidence_summary
    if proof_file:
        report["accessibility_proof"] = proof_file
    return report


def format_audit_markdown(report: dict[str, Any]) -> str:
    """Format an audit report dictionary as clean GitHub-flavored Markdown."""
    lines = [
        "# Figure Audit Report",
        "",
        f"- **Artifact**: `{report['artifact']}`",
        f"- **Overall**: `{report['overall']}`",
    ]
    if report.get("accessibility_proof"):
        lines.append(f"- **CVD / Grayscale Proof**: `{report['accessibility_proof']}`")
    lines += ["", "| Status | Check |", "|---|---|"]
    for item in report.get("checks", []):
        lines.append(f"| `{item['status']}` | {item['message']} |")
    if report.get("evidence_summary"):
        lines += ["", "## Data Evidence Summary", ""]
        for pid, info in report["evidence_summary"].items():
            lines.append(f"- **Panel {pid}** (`rows={info.get('rows', 0)}`)")
            for gname, gstat in info.get("groups", {}).items():
                lines.append(
                    f"  - `{gname}`: n={gstat['n']}, mean={gstat['mean']}, sd={gstat['sd']}"
                )
    lines += ["", f"> {report['manual_notice']}", ""]
    return "\n".join(lines)


def check_figure(
    fig: plt.Figure,
    *,
    journal: str = "nature",
    out_dir: Path | str | None = None,
    cvd_proof: bool = True,
    dpi: int = 300,
) -> dict[str, Any]:
    """Standalone mint.check-style audit for any live Matplotlib/Seaborn Figure."""
    board_rc = getattr(fig, "_rfig_rc", None)
    ctx = matplotlib.rc_context(board_rc) if isinstance(board_rc, dict) else matplotlib.rc_context()
    if out_dir is not None:
        target = Path(out_dir)
        target.mkdir(parents=True, exist_ok=True)
        pdf_path = target / "audit_check.pdf"
        proof_path = (target / "accessibility_proof.png") if cvd_proof else None
        with ctx:
            fig.savefig(pdf_path, format="pdf", dpi=dpi)
        return inspect(pdf_path, journal=journal, cvd_proof_path=proof_path)

    with tempfile.TemporaryDirectory(prefix="rfig-check-") as temp:
        pdf_path = Path(temp) / "audit_check.pdf"
        with ctx:
            fig.savefig(pdf_path, format="pdf", dpi=dpi)
        return inspect(pdf_path, journal=journal)
