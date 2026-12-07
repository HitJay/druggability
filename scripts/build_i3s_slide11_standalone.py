#!/usr/bin/env python3
"""
Build standalone 1-page Slide 11 for the GRB14 PPI Campaign Proposal (v2.3)
strictly compliant with Novo Nordisk September 2026 CVI (`novo-ppt-cvi` skill).

Biology-first revision per user feedback:
- Remove CS/ML benchmark jargon (no recall%, AUCPR, A100, paired MSA, RF2-PPI/Boltz-2 jargon).
- Highlight BIOLOGICAL VALUE of AA sequence AI prediction: closing the "crystal-structure gap"
  by recovering biologically important partners in unresolved / flexible regions (e.g., GRB14
  N-terminal TNKS2 interaction linking INSR regulation to GLUT4 vesicle trafficking) alongside
  known crystal-resolved interfaces (GRB14-INSR 2AUH and GIGYF1-GRB10/14 7RUQ).
- Unified, lightweight 3-column layout: all 3 columns share identical "top visual + caption + 2 concise bullets".
- Standalone single-slide PPTX + matching PDF + @2x PNG preview.
"""

from __future__ import annotations

import base64
import glob
import os
import shutil
import subprocess
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image
import pymupdf
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

# Paths
WORK_DIR = Path("/das/user/QYJI/druggability/reports/i3s_slide11_v22")
WORK_DIR.mkdir(parents=True, exist_ok=True)

ORIG_COL1_IMG = Path("/tmp/qyji_i3s/extracted_imgs/s11_Picture_53.png")
ORIG_COL2_IMG = Path("/tmp/qyji_i3s/extracted_imgs/s11_Picture_58.png")

COL1_CANVAS_PNG = WORK_DIR / "col1_pathway_visual.png"
COL2_CANVAS_PNG = WORK_DIR / "col2_network_visual.png"
COL3_AI_PNG = WORK_DIR / "col3_ai_biology_visual.png"

BASE_NAME = "GRB14_PPI_campaign_proposal_slide11_2026-11-27"
LOCAL_PPTX = WORK_DIR / f"{BASE_NAME}.pptx"
LOCAL_PDF = WORK_DIR / f"{BASE_NAME}.pdf"
LOCAL_PNG = WORK_DIR / f"{BASE_NAME}_preview@2x.png"
PRINT_HTML = WORK_DIR / "_slide11_print.html"

SHARED_DIR = Path("/TDE_TV/shared_folder/QYJI/I3S")

SLIDE_W, SLIDE_H = 13.333, 7.500
FONT_PPT = "NovoOffice"

# Official Sept 2026 Novo Nordisk CVI Palette
HEX_LASTING = "#00008F"      # Primary Lasting Blue
HEX_WHITE = "#FFFFFF"        # Primary White
HEX_WARM25 = "#F6F4F2"       # Secondary Warm Grey 25%
HEX_WARM50 = "#EEEAE4"       # Secondary Warm Grey 50%
HEX_NORDIC25 = "#E4F3FF"     # Secondary Nordic Blue 25%
HEX_NORDIC50 = "#C9E6FF"     # Secondary Nordic Blue 50%
HEX_ICE25 = "#EDFBFF"        # Secondary Ice Blue 25%
HEX_DEEP_NORDIC = "#0878CF"  # Tertiary Deep Nordic Blue
HEX_DEEP_ICE = "#0080A0"     # Tertiary Deep Ice Blue
HEX_DEEP_CORAL = "#C94900"   # Tertiary Deep Coral
HEX_INK = "#252A33"          # Body neutral ink
HEX_MUTED = "#64748B"        # Muted metadata / captions
HEX_RULE = "#D8E0EB"         # Thin structural rule

RGB_WHITE = RGBColor(0xFF, 0xFF, 0xFF)
RGB_LASTING = RGBColor(0x00, 0x00, 0x8F)
RGB_WARM25 = RGBColor(0xF6, 0xF4, 0xF2)
RGB_NORDIC25 = RGBColor(0xE4, 0xF3, 0xFF)
RGB_NORDIC_SOFT = RGBColor(0x90, 0xC2, 0xF9)
RGB_DEEP_NORDIC = RGBColor(0x08, 0x78, 0xCF)
RGB_DEEP_ICE = RGBColor(0x00, 0x80, 0xA0)
RGB_DEEP_CORAL = RGBColor(0xC9, 0x49, 0x00)
RGB_INK = RGBColor(0x25, 0x2A, 0x33)
RGB_MUTED = RGBColor(0x64, 0x74, 0x8B)
RGB_RULE = RGBColor(0xD8, 0xE0, 0xEB)


def assert_clean_4_edges(png_path: Path, margin_px: int = 6) -> None:
    arr = np.asarray(Image.open(png_path).convert("RGB"))
    non_white = np.any(arr < 250, axis=2)
    top = int(non_white[:margin_px, :].sum())
    bot = int(non_white[-margin_px:, :].sum())
    left = int(non_white[:, :margin_px].sum())
    right = int(non_white[:, -margin_px:].sum())
    print(f"[EDGE PROBE] {png_path.name}: top={top}, bot={bot}, left={left}, right={right}")
    assert top == 0 and bot == 0 and left == 0 and right == 0, (
        f"Edge clipping in {png_path.name}: top={top}, bot={bot}, left={left}, right={right}"
    )


def prepare_uniform_image_box(src_png: Path, dst_png: Path, box_w_in: float = 3.92, box_h_in: float = 3.52, dpi: int = 300, pad_frac: float = 0.04) -> None:
    target_w = int(round(box_w_in * dpi))
    target_h = int(round(box_h_in * dpi))
    canvas = Image.new("RGB", (target_w, target_h), (255, 255, 255))

    im = Image.open(src_png).convert("RGBA")
    bg = Image.new("RGBA", im.size, (255, 255, 255, 255))
    flat = Image.alpha_composite(bg, im).convert("RGB")

    avail_w = int(target_w * (1.0 - 2 * pad_frac))
    avail_h = int(target_h * (1.0 - 2 * pad_frac))
    scale = min(avail_w / flat.width, avail_h / flat.height)
    new_w = max(1, int(round(flat.width * scale)))
    new_h = max(1, int(round(flat.height * scale)))
    resized = flat.resize((new_w, new_h), Image.Resampling.LANCZOS)

    ox = (target_w - new_w) // 2
    oy = (target_h - new_h) // 2
    canvas.paste(resized, (ox, oy))
    canvas.save(dst_png, dpi=(dpi, dpi))


def build_col3_biology_visual(dst_png: Path, box_w_in: float = 3.92, box_h_in: float = 3.52, dpi: int = 300) -> None:
    """
    Biology-first schematic for Column 3 (3.92" x 3.52"):
    Shows how AA sequence-based AI fills co-crystal blind spots across full-length GRB14 (540 AA)
    and the insulin signaling pathway:
    - Even when individual domains have apo crystals, most biological PPIs lack solved CO-CRYSTAL
      complex structures (e.g., GRB14 N-terminal tail + TNKS2, or transient/post-receptor scaffolds).
    - Sequence AI recovers those co-crystal-free PPI complexes so they are not missed in target triage.
    """
    plt.rcParams["font.sans-serif"] = ["Liberation Sans", "DejaVu Sans"]

    fig = plt.figure(figsize=(box_w_in, box_h_in), dpi=dpi, facecolor=HEX_WHITE)
    ax = fig.add_axes([0.03, 0.03, 0.94, 0.94])
    ax.set_xlim(0, 10.0)
    ax.set_ylim(0, 9.2)
    ax.axis("off")

    # Header inside visual
    ax.text(
        0.20, 8.92, "Recovering PPIs without solved co-crystal structures",
        fontsize=8.2, fontweight="normal", color=HEX_LASTING, ha="left", va="top"
    )

    # Legend pills
    p_leg1 = mpatches.FancyBboxPatch((0.20, 8.08), 4.25, 0.44, boxstyle="round,pad=0.04,rounding_size=0.10",
                                     facecolor=HEX_WARM25, edgecolor=HEX_RULE, lw=0.8)
    ax.add_patch(p_leg1)
    ax.scatter([0.50], [8.30], s=24, color=HEX_MUTED, zorder=4)
    ax.text(0.75, 8.30, "Solved co-crystal (PDB)", fontsize=6.4, color=HEX_INK, va="center", ha="left")

    p_leg2 = mpatches.FancyBboxPatch((4.65, 8.08), 5.13, 0.44, boxstyle="round,pad=0.04,rounding_size=0.10",
                                     facecolor=HEX_NORDIC25, edgecolor="#90C2F9", lw=0.9)
    ax.add_patch(p_leg2)
    ax.scatter([4.94], [8.30], s=26, color=HEX_LASTING, zorder=4)
    ax.text(5.19, 8.30, "No co-crystal: added by sequence AI", fontsize=6.4, fontweight="bold", color=HEX_LASTING, va="center", ha="left")

    # ── Partner Callout Cards (Top Row, y = 5.50 to 7.72) ──
    # Left Card: Co-crystal-free partner rescued by Sequence AI
    c_left = mpatches.FancyBboxPatch(
        (0.20, 5.52), 5.42, 2.22, boxstyle="round,pad=0.06,rounding_size=0.16",
        facecolor=HEX_NORDIC25, edgecolor="#90C2F9", lw=1.05
    )
    ax.add_patch(c_left)

    b_tag1 = mpatches.FancyBboxPatch(
        (0.38, 7.24), 3.35, 0.34, boxstyle="round,pad=0.02,rounding_size=0.08",
        facecolor=HEX_LASTING, edgecolor="none"
    )
    ax.add_patch(b_tag1)
    ax.text(2.055, 7.41, "NO CO-CRYSTAL (AI RESCUE)", fontsize=5.6, fontweight="bold", color=HEX_WHITE, ha="center", va="center")

    ax.text(0.38, 6.86, "GRB14 + TNKS2 complex", fontsize=7.4, fontweight="bold", color=HEX_LASTING, ha="left", va="center")
    ax.text(0.38, 6.44, "GLUT4 vesicle trafficking", fontsize=6.5, color=HEX_INK, ha="left", va="center")
    ax.text(0.38, 5.92, "No experimental co-crystal\nSequence AI builds 3D interface", fontsize=6.1, color=HEX_MUTED, ha="left", va="center", linespacing=1.26)

    # Mini 3D docked complex icon cleanly positioned on far right of Left Card (x = 4.45..5.45)
    lobe1 = mpatches.Ellipse((4.68, 6.46), 0.62, 0.80, angle=14, facecolor=HEX_WHITE, edgecolor=HEX_LASTING, lw=1.05)
    lobe2 = mpatches.Ellipse((5.12, 6.46), 0.56, 0.72, angle=-14, facecolor="#C9E6FF", edgecolor=HEX_DEEP_ICE, lw=1.05)
    ax.add_patch(lobe1)
    ax.add_patch(lobe2)
    ax.scatter([4.90, 4.91], [6.60, 6.32], s=13, color=HEX_DEEP_CORAL, zorder=5)

    # Right Card: Known co-crystal partner (BPS-INSR PDB 2AUH)
    c_right = mpatches.FancyBboxPatch(
        (5.84, 5.52), 3.94, 2.22, boxstyle="round,pad=0.06,rounding_size=0.16",
        facecolor=HEX_WARM25, edgecolor=HEX_RULE, lw=0.9
    )
    ax.add_patch(c_right)
    b_tag2 = mpatches.FancyBboxPatch(
        (6.02, 7.24), 2.58, 0.34, boxstyle="round,pad=0.02,rounding_size=0.08",
        facecolor="#64748B", edgecolor="none"
    )
    ax.add_patch(b_tag2)
    ax.text(7.31, 7.41, "SOLVED CO-CRYSTAL", fontsize=5.6, fontweight="bold", color=HEX_WHITE, ha="center", va="center")

    ax.text(6.02, 6.86, "GRB14 + INSR kinase", fontsize=7.4, fontweight="bold", color=HEX_INK, ha="left", va="center")
    ax.text(6.02, 6.44, "Direct receptor brake (2AUH)", fontsize=6.5, color=HEX_INK, ha="left", va="center")
    ax.text(6.02, 5.92, "Captured by co-crystal screen\nalone (BPS-SH2 clamp)", fontsize=6.1, color=HEX_MUTED, ha="left", va="center", linespacing=1.26)

    # Clean non-overlapping connectors from Partner Cards down to GRB14 Domain Track
    ax.annotate(
        "", xy=(1.75, 4.62), xytext=(1.75, 5.46),
        arrowprops=dict(arrowstyle="-|>,head_width=0.19,head_length=0.21", lw=1.15, color=HEX_LASTING)
    )
    ax.annotate(
        "", xy=(7.15, 4.62), xytext=(7.15, 5.46),
        arrowprops=dict(arrowstyle="-|>,head_width=0.19,head_length=0.21", lw=1.0, color=HEX_MUTED)
    )

    # Label placed cleanly between the two vertical connectors (no collision)
    ax.text(4.55, 5.04, "Full-length GRB14 (540 AA)", fontsize=6.4, fontweight="bold", color=HEX_MUTED, ha="center", va="center")

    # ── Middle Track: Full-Length Human GRB14 Architecture (AA 1 - 540) ──
    ax.plot([0.25, 9.75], [4.16, 4.16], color="#94A3B8", lw=2.4, zorder=1)

    domains = [
        (0.25, 3.10, "N-term flexible region", "AA 1–110 (no co-crystal)", HEX_NORDIC25, HEX_LASTING, HEX_LASTING, True),
        (3.52, 2.30, "RA–PH domains", "AA 111–344", HEX_WARM25, HEX_RULE, HEX_MUTED, False),
        (6.00, 2.20, "BPS region", "AA 345–430 (2AUH)", HEX_WARM50, "#94A3B8", HEX_INK, False),
        (8.36, 1.39, "SH2", "438–540", HEX_WARM25, HEX_RULE, HEX_MUTED, False),
    ]
    for dx, dw, dlbl, dsub, dfill, dedge, dtcol, is_dash in domains:
        box = mpatches.FancyBboxPatch(
            (dx, 3.74), dw, 0.82, boxstyle="round,pad=0.03,rounding_size=0.10",
            facecolor=dfill, edgecolor=dedge, lw=1.1 if is_dash else 0.85,
            linestyle="--" if is_dash else "-", zorder=3
        )
        ax.add_patch(box)
        ax.text(dx + dw / 2, 4.29, dlbl, fontsize=6.4, fontweight="bold" if is_dash else "normal", color=dtcol, ha="center", va="center", zorder=4)
        ax.text(dx + dw / 2, 3.94, dsub, fontsize=5.7, color=HEX_DEEP_NORDIC if is_dash else HEX_MUTED, ha="center", va="center", zorder=4)

    # Subtle divider
    ax.plot([0.20, 9.78], [3.32, 3.32], color=HEX_RULE, lw=0.8)

    # ── Bottom Biological Value Strip: Co-crystal-only vs + Sequence AI ──
    ax.text(
        0.20, 3.00, "Target triage coverage: closing the co-crystal gap",
        fontsize=7.7, fontweight="normal", color=HEX_LASTING, ha="left", va="center"
    )

    # Row 1: Co-crystal-only filter (Incomplete)
    r1_bg = mpatches.FancyBboxPatch((0.20, 1.76), 9.58, 0.92, boxstyle="round,pad=0.04,rounding_size=0.12",
                                    facecolor=HEX_WARM25, edgecolor=HEX_RULE, lw=0.8)
    ax.add_patch(r1_bg)
    ax.text(0.42, 2.36, "Co-crystal only", fontsize=6.8, fontweight="bold", color=HEX_INK, ha="left", va="center")
    ax.text(0.42, 1.98, "Requires solved complex", fontsize=5.9, color=HEX_MUTED, ha="left", va="center")

    pill_c1 = mpatches.FancyBboxPatch((3.35, 1.92), 2.70, 0.60, boxstyle="round,pad=0.03,rounding_size=0.10",
                                      facecolor=HEX_WHITE, edgecolor="#94A3B8", lw=0.8)
    ax.add_patch(pill_c1)
    ax.text(4.70, 2.22, "INSR & GIGYF1\n(solved co-crystals)", fontsize=6.0, color=HEX_INK, ha="center", va="center", linespacing=1.18)

    pill_miss = mpatches.FancyBboxPatch((6.25, 1.92), 3.32, 0.60, boxstyle="round,pad=0.03,rounding_size=0.10",
                                        facecolor="#FFF5F0", edgecolor=HEX_DEEP_CORAL, lw=0.85, linestyle="--")
    ax.add_patch(pill_miss)
    ax.text(7.91, 2.22, "Missed: PPIs without\na co-crystal structure", fontsize=6.0, color=HEX_DEEP_CORAL, ha="center", va="center", linespacing=1.18)

    # Row 2: + AA Sequence AI (Complete biological candidate set)
    r2_bg = mpatches.FancyBboxPatch((0.20, 0.54), 9.58, 1.00, boxstyle="round,pad=0.04,rounding_size=0.12",
                                    facecolor=HEX_NORDIC25, edgecolor="#90C2F9", lw=1.0)
    ax.add_patch(r2_bg)
    ax.text(0.42, 1.20, "+ AA sequence AI", fontsize=6.8, fontweight="bold", color=HEX_LASTING, ha="left", va="center")
    ax.text(0.42, 0.80, "No co-crystal needed", fontsize=5.9, color=HEX_DEEP_NORDIC, ha="left", va="center")

    pill_s1 = mpatches.FancyBboxPatch((3.35, 0.72), 2.70, 0.64, boxstyle="round,pad=0.03,rounding_size=0.10",
                                      facecolor=HEX_WHITE, edgecolor="#90C2F9", lw=0.85)
    ax.add_patch(pill_s1)
    ax.text(4.70, 1.04, "Keeps co-crystal PPIs\n(INSR, GIGYF1)", fontsize=6.0, color=HEX_INK, ha="center", va="center", linespacing=1.18)

    pill_s2 = mpatches.FancyBboxPatch((6.25, 0.72), 3.32, 0.64, boxstyle="round,pad=0.03,rounding_size=0.10",
                                      facecolor=HEX_LASTING, edgecolor="none")
    ax.add_patch(pill_s2)
    ax.text(7.91, 1.04, "Recovers TNKS2 & novel\nco-crystal-free PPIs", fontsize=6.0, fontweight="bold", color=HEX_WHITE, ha="center", va="center", linespacing=1.18)

    ax.text(
        5.00, 0.12,
        "Prevents missing functional PPIs that lack experimental co-crystal complexes",
        ha="center", va="bottom", fontsize=6.1, color=HEX_MUTED
    )

    fig.savefig(dst_png, dpi=dpi, facecolor=HEX_WHITE)
    plt.close(fig)


def add_rect(slide, x: float, y: float, w: float, h: float, fill_rgb: RGBColor | None = None, line_rgb: RGBColor | None = None, line_pt: float = 0.75, rounded: bool = False):
    shape_type = MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE
    sh = slide.shapes.add_shape(shape_type, Inches(x), Inches(y), Inches(w), Inches(h))
    if rounded and hasattr(sh, "adjustments") and len(sh.adjustments) > 0:
        sh.adjustments[0] = 0.02
    if fill_rgb is not None:
        sh.fill.solid()
        sh.fill.fore_color.rgb = fill_rgb
    else:
        sh.fill.background()
    if line_rgb is not None:
        sh.line.color.rgb = line_rgb
        sh.line.width = Pt(line_pt)
    else:
        sh.line.fill.background()
    sh.shadow.inherit = False
    return sh


def add_textbox(slide, x: float, y: float, w: float, h: float, paragraphs: list[list[tuple[str, bool, RGBColor]]], font_size: float = 10.0, line_spacing: float = 13.5, space_after: float = 4.0, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = Inches(0.02)
    tf.margin_top = tf.margin_bottom = Inches(0.02)

    for idx, runs in enumerate(paragraphs):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = Pt(line_spacing)
        p.space_after = Pt(space_after if idx < len(paragraphs) - 1 else 0)
        for text, is_bold, color in runs:
            r = p.add_run()
            r.text = text
            r.font.name = FONT_PPT
            r.font.size = Pt(font_size)
            r.font.bold = is_bold
            r.font.color.rgb = color
    return tb


def build_standalone_pptx() -> None:
    prs = Presentation()
    prs.slide_width = Inches(SLIDE_W)
    prs.slide_height = Inches(SLIDE_H)
    slide = prs.slides.add_slide(prs.slide_layouts[6])  # Blank layout

    bg = slide.background
    bg.fill.solid()
    bg.fill.fore_color.rgb = RGB_WHITE

    # Subtle top Lasting Blue brand rule
    add_rect(slide, 0.0, 0.0, SLIDE_W, 0.045, fill_rgb=RGB_LASTING)

    # Slide Title (Regular weight, Lasting Blue #00008F, sentence case, no trailing period)
    add_textbox(
        slide, 0.48, 0.26, 11.20, 0.44,
        [[("Why AA sequence-based AI completes the GRB14 PPI candidate set", False, RGB_LASTING)]],
        font_size=20.5, line_spacing=24.0, space_after=0
    )
    add_textbox(
        slide, 0.48, 0.69, 11.40, 0.26,
        [[("Filtering by solved co-crystal structures alone misses functional partners, whereas sequence AI recovers co-crystal-free PPIs", False, RGB_MUTED)]],
        font_size=10.5, line_spacing=13.0, space_after=0
    )
    add_textbox(
        slide, 11.75, 0.30, 1.10, 0.26,
        [[("Slide 11", False, RGB_MUTED)]],
        font_size=9.5, line_spacing=12.0, space_after=0, align=PP_ALIGN.RIGHT
    )

    # Header thin separator rule
    add_rect(slide, 0.48, 1.03, 12.37, 0.012, fill_rgb=RGB_RULE)

    # 3 Equal-Width Columns with identical visual-plus-text anatomy
    col_w = 3.92
    col_gap = 0.305
    col_xs = [0.48 + i * (col_w + col_gap) for i in range(3)]

    columns_spec = [
        {
            "step": "01  CURATED BIOLOGY",
            "title": "Canonical signaling pathways",
            "img": COL1_CANVAS_PNG,
            "caption": "Literature-curated insulin receptor signaling map",
            "highlight": False,
            "bullets": [
                ("Covers: ", RGB_LASTING, "defines classical insulin receptor biology and GRB14 BPS inhibition with a solved co-crystal (PDB 2AUH)"),
                ("Gap: ", RGB_DEEP_CORAL, "restricted to previously annotated pathway nodes and existing co-crystal structures, missing novel partners"),
            ],
        },
        {
            "step": "02  EXPERIMENTAL INTERACTOME",
            "title": "System-wide unbiased PPI network",
            "img": COL2_CANVAS_PNG,
            "caption": "High-throughput affinity purification and PPI network",
            "highlight": False,
            "bullets": [
                ("Covers: ", RGB_LASTING, "expands candidate partners beyond textbook maps across vesicle trafficking and metabolic scaffolds"),
                ("Gap: ", RGB_DEEP_CORAL, "provides flat connectivity without co-crystal interfaces, missing weak or context-dependent interactions"),
            ],
        },
        {
            "step": "03  GAP-FILLING BY SEQUENCE AI",
            "title": "AA sequence AI-based prediction",
            "img": COL3_AI_PNG,
            "caption": "Recovering co-crystal-free PPIs and 3D interfaces from sequence",
            "highlight": True,
            "bullets": [
                ("Fills the gap: ", RGB_LASTING, "recovers functional PPIs lacking solved co-crystal structures, such as GRB14-TNKS2 on the flexible N-terminus"),
                ("Role in campaign: ", RGB_DEEP_ICE, "combines with solved co-crystals (GRB14-INSR, GIGYF1-GRB10) so no key target is missed before wet-lab assays"),
            ],
        },
    ]

    for x, spec in zip(col_xs, columns_spec):
        is_hi = spec["highlight"]
        kicker_col = RGB_DEEP_NORDIC if is_hi else RGB_MUTED
        add_textbox(
            slide, x, 1.18, col_w, 0.20,
            [[(spec["step"], False, kicker_col)]],
            font_size=8.3, line_spacing=10.5, space_after=0
        )

        add_textbox(
            slide, x, 1.39, col_w, 0.32,
            [[(spec["title"], False, RGB_LASTING)]],
            font_size=13.5, line_spacing=16.0, space_after=0
        )

        frame_border = RGB_NORDIC_SOFT if is_hi else RGB_RULE
        add_rect(slide, x, 1.76, col_w, 3.52, fill_rgb=RGB_WHITE, line_rgb=frame_border, line_pt=0.85 if is_hi else 0.75)
        slide.shapes.add_picture(str(spec["img"]), Inches(x + 0.03), Inches(1.79), width=Inches(col_w - 0.06), height=Inches(3.46))

        cap_bg = RGB_NORDIC25 if is_hi else RGB_WARM25
        add_rect(slide, x, 5.28, col_w, 0.26, fill_rgb=cap_bg, line_rgb=frame_border, line_pt=0.75)
        add_textbox(
            slide, x + 0.08, 5.28, col_w - 0.16, 0.26,
            [[(spec["caption"], False, RGB_LASTING if is_hi else RGB_MUTED)]],
            font_size=8.3, line_spacing=10.0, space_after=0, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE
        )

        paras = []
        for lead, lead_rgb, body in spec["bullets"]:
            paras.append([
                ("•  ", False, RGB_MUTED),
                (lead, True, lead_rgb),
                (body, False, RGB_INK),
            ])
        add_textbox(
            slide, x + 0.02, 5.64, col_w - 0.04, 0.98,
            paras, font_size=9.5, line_spacing=13.2, space_after=6.5
        )

    # Bottom synthesis strip (Warm Grey 25% #F6F4F2 with left Lasting Blue accent bar)
    add_rect(slide, 0.48, 6.72, 12.37, 0.50, fill_rgb=RGB_WARM25, line_rgb=RGB_RULE, line_pt=0.5)
    add_rect(slide, 0.48, 6.72, 0.055, 0.50, fill_rgb=RGB_LASTING)
    add_textbox(
        slide, 0.66, 6.72, 12.05, 0.50,
        [[
            ("Biological value for target selection: ", True, RGB_LASTING),
            ("Combining solved co-crystal complexes (GRB14-INSR, GIGYF1-GRB10) with sequence-predicted PPIs that lack co-crystal structures (such as GRB14-TNKS2) prevents missed targets prior to biophysical and cellular validation", False, RGB_INK),
        ]],
        font_size=9.8, line_spacing=13.0, space_after=0, anchor=MSO_ANCHOR.MIDDLE
    )

    slide.notes_slide.notes_text_frame.text = (
        "【Slide 11 中文口播讲稿 — 为什么需要氨基酸序列 AI 预测来为 GRB14 靶点筛选查缺补漏】\n"
        "1. 第一栏（经典胰岛素信号通路）：明确了已知生物学机制，例如 GRB14 通过 BPS 结构域直接抑制胰岛素受体（INSR）激酶活性（有共晶结构 2AUH）。但如果只看经典通路或已有晶体结构，就会漏掉尚未解析结构域上的潜在可成药互作。\n"
        "2. 第二栏（系统级无偏互作组网络）：蛋白质组学高通量实验能够发现教科书通路之外的结合搭档（如囊泡转运和支架蛋白），但它只给出“谁和谁连”的平面网络，没有三维结合位点信息，也容易漏掉瞬时或条件依赖型互作。\n"
        "3. 第三栏（基于氨基酸序列的 AI 查缺补漏）：无需现成晶体结构，直接从全长氨基酸序列出发补齐三维互作假设。以 GRB14 为例，C 端 BPS-INSR 有现成晶体结构，但 N 端 1–110 柔性区缺乏共晶结构；通过序列 AI 建模即可把 N 端与 Tankyrase-2（TNKS2，调控 GLUT4 囊泡转运与蛋白周转）的结合界面补充进候选池。\n"
        "4. 总结（底部结论条）：把“已有晶体结构的明确靶点（如 GRB14-INSR、GIGYF1-GRB10）”与“序列 AI 补回的无晶体互作界面（如 GRB14-TNKS2）”结合，能在进入 SPR 结合验证和细胞功能筛选前最大程度避免遗漏关键生物学调控位点。"
    )

    prs.save(str(LOCAL_PPTX))
    print(f"[SAVED PPTX] {LOCAL_PPTX}")


def _b64_uri(p: Path) -> str:
    return "data:image/png;base64," + base64.b64encode(p.read_bytes()).decode("ascii")


def render_pdf_and_png() -> None:
    u1 = _b64_uri(COL1_CANVAS_PNG)
    u2 = _b64_uri(COL2_CANVAS_PNG)
    u3 = _b64_uri(COL3_AI_PNG)

    html = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<style>
  @page {{ size: 13.3333in 7.5in; margin: 0; }}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{
    width: 1920px; height: 1080px; overflow: hidden;
    background: #FFFFFF; color: #252A33;
    font-family: "Liberation Sans", Arial, sans-serif;
    -webkit-print-color-adjust: exact; print-color-adjust: exact;
  }}
  .slide {{
    position: relative; width: 1920px; height: 1080px; background: #FFFFFF;
  }}
  .top-rule {{
    position: absolute; left: 0; top: 0; width: 1920px; height: 6.5px; background: #00008F;
  }}
  .title {{
    position: absolute; left: 69px; top: 37px; width: 1620px;
    font-size: 27.3px; font-weight: 400; color: #00008F; line-height: 1.18;
  }}
  .subtitle {{
    position: absolute; left: 69px; top: 99px; width: 1660px;
    font-size: 14px; font-weight: 400; color: #64748B; line-height: 1.25;
  }}
  .pnum {{
    position: absolute; right: 69px; top: 43px;
    font-size: 12.7px; color: #64748B; text-align: right;
  }}
  .hdr-line {{
    position: absolute; left: 69px; top: 148px; width: 1781px; height: 1.7px; background: #D8E0EB;
  }}
  .col {{
    position: absolute; top: 170px; width: 564.5px;
  }}
  .kicker {{
    font-size: 11px; letter-spacing: 0.35px; color: #64748B; margin-bottom: 5px;
  }}
  .col.hi .kicker {{ color: #0878CF; }}
  .col-title {{
    font-size: 18px; font-weight: 400; color: #00008F; margin-bottom: 12px; line-height: 1.2;
  }}
  .img-frame {{
    width: 564.5px; height: 506.9px; background: #FFFFFF;
    border: 1px solid #D8E0EB; padding: 4px;
    display: flex; align-items: center; justify-content: center;
  }}
  .col.hi .img-frame {{
    border: 1.1px solid #90C2F9;
  }}
  .img-frame img {{
    width: 100%; height: 100%; object-fit: contain; display: block;
  }}
  .caption {{
    width: 564.5px; height: 37.5px; background: #F6F4F2;
    border: 1px solid #D8E0EB; border-top: none;
    display: flex; align-items: center; justify-content: center;
    font-size: 11.1px; color: #64748B;
  }}
  .col.hi .caption {{
    background: #E4F3FF; border-color: #90C2F9; color: #00008F;
  }}
  .bullets {{
    margin-top: 14px; padding: 0 3px;
  }}
  .bullet {{
    font-size: 12.7px; line-height: 1.38; color: #252A33; margin-bottom: 9px;
  }}
  .bullet .dot {{ color: #64748B; margin-right: 5px; }}
  .bullet strong.lasting {{ color: #00008F; }}
  .bullet strong.coral {{ color: #C94900; }}
  .bullet strong.ice {{ color: #0080A0; }}
  .takeaway {{
    position: absolute; left: 69px; top: 968px; width: 1781px; height: 72px;
    background: #F6F4F2; border: 1px solid #D8E0EB; border-left: 8px solid #00008F;
    padding: 0 22px; display: flex; align-items: center;
    font-size: 13.1px; line-height: 1.35; color: #252A33;
  }}
  .takeaway strong {{ color: #00008F; margin-right: 5px; }}
</style>
</head>
<body>
<div class="slide">
  <div class="top-rule"></div>
  <div class="title">Why AA sequence-based AI completes the GRB14 PPI candidate set</div>
  <div class="subtitle">Filtering by solved co-crystal structures alone misses functional partners, whereas sequence AI recovers co-crystal-free PPIs</div>
  <div class="pnum">Slide 11</div>
  <div class="hdr-line"></div>

  <!-- Column 1 -->
  <div class="col" style="left: 69px;">
    <div class="kicker">01 &nbsp;CURATED BIOLOGY</div>
    <div class="col-title">Canonical signaling pathways</div>
    <div class="img-frame"><img src="{u1}" alt="Canonical signaling pathways" /></div>
    <div class="caption">Literature-curated insulin receptor signaling map</div>
    <div class="bullets">
      <div class="bullet"><span class="dot">&bull;</span><strong class="lasting">Covers:</strong> defines classical insulin receptor biology and GRB14 BPS inhibition with a solved co-crystal (PDB 2AUH)</div>
      <div class="bullet"><span class="dot">&bull;</span><strong class="coral">Gap:</strong> restricted to previously annotated pathway nodes and existing co-crystal structures, missing novel partners</div>
    </div>
  </div>

  <!-- Column 2 -->
  <div class="col" style="left: 677.5px;">
    <div class="kicker">02 &nbsp;EXPERIMENTAL INTERACTOME</div>
    <div class="col-title">System-wide unbiased PPI network</div>
    <div class="img-frame"><img src="{u2}" alt="System-wide unbiased PPI network" /></div>
    <div class="caption">High-throughput affinity purification and PPI network</div>
    <div class="bullets">
      <div class="bullet"><span class="dot">&bull;</span><strong class="lasting">Covers:</strong> expands candidate partners beyond textbook maps across vesicle trafficking and metabolic scaffolds</div>
      <div class="bullet"><span class="dot">&bull;</span><strong class="coral">Gap:</strong> provides flat connectivity without co-crystal interfaces, missing weak or context-dependent interactions</div>
    </div>
  </div>

  <!-- Column 3 -->
  <div class="col hi" style="left: 1286px;">
    <div class="kicker">03 &nbsp;GAP-FILLING BY SEQUENCE AI</div>
    <div class="col-title">AA sequence AI-based prediction</div>
    <div class="img-frame"><img src="{u3}" alt="AA sequence AI-based prediction" /></div>
    <div class="caption">Recovering co-crystal-free PPIs and 3D interfaces from sequence</div>
    <div class="bullets">
      <div class="bullet"><span class="dot">&bull;</span><strong class="lasting">Fills the gap:</strong> recovers functional PPIs lacking solved co-crystal structures, such as GRB14-TNKS2 on the flexible N-terminus</div>
      <div class="bullet"><span class="dot">&bull;</span><strong class="ice">Role in campaign:</strong> combines with solved co-crystals (GRB14-INSR, GIGYF1-GRB10) so no key target is missed before wet-lab assays</div>
    </div>
  </div>

  <div class="takeaway">
    <div><strong>Biological value for target selection:</strong> Combining solved co-crystal complexes (GRB14-INSR, GIGYF1-GRB10) with sequence-predicted PPIs that lack co-crystal structures (such as GRB14-TNKS2) prevents missed targets prior to biophysical and cellular validation</div>
  </div>
</div>
</body>
</html>
"""
    PRINT_HTML.write_text(html, encoding="utf-8")
    chromes = sorted(glob.glob(os.path.expanduser("~/.cache/ms-playwright/chromium-*/chrome-linux64/chrome")))
    if not chromes:
        raise FileNotFoundError("Headless Chromium not found under ~/.cache/ms-playwright/")
    subprocess.run(
        [
            chromes[-1], "--headless", "--disable-gpu", "--no-sandbox", "--disable-dev-shm-usage",
            "--no-pdf-header-footer", f"--print-to-pdf={LOCAL_PDF}", "--window-size=1920,1080",
            PRINT_HTML.resolve().as_uri(),
        ],
        check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
    )
    doc = pymupdf.open(str(LOCAL_PDF))
    assert len(doc) == 1, f"Expected 1-page PDF, got {len(doc)}"
    doc[0].get_pixmap(matrix=pymupdf.Matrix(2.0, 2.0), alpha=False).save(str(LOCAL_PNG))
    doc.close()
    PRINT_HTML.unlink(missing_ok=True)
    print(f"[RENDERED] {LOCAL_PDF.name}, {LOCAL_PNG.name}")


def copy_to_cifs_shared() -> None:
    for src in (LOCAL_PPTX, LOCAL_PDF, LOCAL_PNG):
        dst = SHARED_DIR / src.name
        shutil.copyfile(src, dst)
        print(f"[PUBLISHED CIFS] {dst} ({dst.stat().st_size:,} bytes)")


def main() -> None:
    prepare_uniform_image_box(ORIG_COL1_IMG, COL1_CANVAS_PNG)
    prepare_uniform_image_box(ORIG_COL2_IMG, COL2_CANVAS_PNG)
    build_col3_biology_visual(COL3_AI_PNG)

    assert_clean_4_edges(COL1_CANVAS_PNG, margin_px=6)
    assert_clean_4_edges(COL2_CANVAS_PNG, margin_px=6)
    assert_clean_4_edges(COL3_AI_PNG, margin_px=6)

    build_standalone_pptx()
    render_pdf_and_png()
    copy_to_cifs_shared()


if __name__ == "__main__":
    main()
