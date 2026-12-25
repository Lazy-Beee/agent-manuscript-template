"""Shared plot style + helpers for the manuscript figure set.

Every fig_<content>.py imports this, so the whole set restyles from one place: change
the font sizes / line widths / DPI / panel aspect here and re-run the figure scripts.

Design intent: author each figure AT its final size in the manuscript docx (width
<= FIG_W_MAX = 6.5 in, the text-column width) so that every font size below is the
size the reader sees: 10 pt DejaVu Sans matches the 12 pt Aptos body text in x-height
and letter width (11 pt matched only the cap height and read visibly larger than the
body). Rendered at high DPI so it stays crisp when zoomed in.

Trial mode draws the figures from new data without touching the draft's images or figdata/:
`--trial` on the command line of a figure script or of make_all.py (or FIG_TRIAL=1 in the
environment) reads figdata_trial/ and writes to figures/trial/. To try a new style on the
present data, copy figdata/ to figdata_trial/ first.

Only the core style, the panel and stacking helpers and save() are here; add shared helpers
(scale bars, annotation arrows, series colours) to this module as figures need them, so
every script draws them the same way.
"""

import io
import os
import sys

import matplotlib as mpl
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
if "--trial" in sys.argv:         # taken off, so that a script's own arguments stay as they are
    sys.argv.remove("--trial")
    os.environ["FIG_TRIAL"] = "1"
TRIAL = os.environ.get("FIG_TRIAL", "") not in ("", "0")
DATA_DIR = os.path.join(HERE, "figdata_trial" if TRIAL else "figdata")

SAVE_PDF = False              # set True for vector copies alongside the PNGs
DPI = 600                     # main figures
OUT_DIR = os.path.join(os.path.dirname(HERE), "trial") if TRIAL else os.path.dirname(HERE)   # figures/
if TRIAL:
    os.makedirs(OUT_DIR, exist_ok=True)

PANEL_LABEL_SIZE = 11         # the a) b) c) ... panel tags (bold, one step above the 10 pt text)
PANEL_BOX_ASPECT = 3 / 4      # chart panel height/width = 3/4 -> 4:3 landscape
LINE_W = 1.6                  # data line / errorbar width

# The manuscript docx places every figure at the text-column width, 6.5 in (Letter page,
# 1 in margins; pandoc scales wider images down to it and leaves narrower ones at their
# native size). A figure saved wider than FIG_W_MAX is shrunk in the document and every
# font size is shrunk with it, so each script lays its panels out inside this width and
# save() warns when the tight-bbox output overshoots it.
FIG_W_MAX = 6.5


def _check_width(png_path, name):
    """Report the saved PNG width in inches at DPI and warn when it exceeds FIG_W_MAX."""
    try:
        from PIL import Image
        w_px, h_px = Image.open(png_path).size
    except Exception:
        return
    w_in, h_in = w_px / DPI, h_px / DPI
    flag = ("  <-- WIDER THAN %.2f in: shrunk in the docx, fonts shrink with it" % FIG_W_MAX
            if w_in > FIG_W_MAX + 0.01 else "")
    print(f"  {name}.png: {w_in:.2f} x {h_in:.2f} in{flag}")


def apply_style():
    """House style for the whole figure set. Tweak here to restyle everything."""
    mpl.rcParams.update({
        "figure.dpi": 110,
        "savefig.dpi": DPI,
        # every text element at 10 pt = the docx body size (12 pt Aptos) in x-height and
        # letter width; the figure is placed unscaled, so these are the sizes on the page
        "font.size": 10,
        "axes.titlesize": 10,
        "axes.titlelocation": "left",
        "axes.labelsize": 10,
        "legend.fontsize": 10,
        "xtick.labelsize": 10,
        "ytick.labelsize": 10,
        "lines.linewidth": LINE_W,
        "lines.markersize": 6,
        "axes.linewidth": 0.9,
        "axes.grid": False,
        "savefig.bbox": "tight",
    })


def set_box(ax):
    """Give a chart panel the shared box aspect (PANEL_BOX_ASPECT)."""
    ax.set_box_aspect(PANEL_BOX_ASPECT)


def panel_label(ax, letter, in_layout=True):
    """Bold upper-left panel tag, e.g. panel_label(ax, 'a') -> 'a)'. Returns the tag.

    in_layout=False leaves the tag out of the tight or constrained layout, so the rows of a
    panel grid can close up until the tag of a lower panel sits beside the x label of the panel
    above. Keep the top row in the layout, so that its tags stay inside the figure."""
    if in_layout:
        return ax.set_title(f"{letter})", loc="left", fontsize=PANEL_LABEL_SIZE, fontweight="bold")
    # the constrained layout counts an axes title whatever its in_layout flag, so the free tag
    # is a plain text at the place of the title (axes top left, raised by the title pad)
    from matplotlib.transforms import offset_copy
    place = offset_copy(ax.transAxes, fig=ax.figure, y=plt.rcParams["axes.titlepad"], units="points")
    tag = ax.text(0.0, 1.0, f"{letter})", transform=place, ha="left", va="baseline",
                  fontsize=PANEL_LABEL_SIZE, fontweight="bold")
    tag.set_in_layout(False)
    return tag


def shared_legend(fig, ax, ncol=2, y=0.0, markerscale=1, loc="lower center"):
    """One figure-level legend (centred, bottom by default) built from `ax`'s handles,
    so the per-panel legends can be dropped. Reserve room with tight_layout(rect=...)."""
    handles, labels = ax.get_legend_handles_labels()
    return fig.legend(handles, labels, loc=loc, ncol=ncol,
                      frameon=False, bbox_to_anchor=(0.5, y), markerscale=markerscale)


def _label_artists(fig):
    """The default extra artists of the figure and every axis label that is not empty.

    matplotlib collapses the WIDTH of every axis label when it computes the tight bbox
    (Axes.get_tightbbox -> for_layout_only), so an x-label wider than its panel that runs
    past the figure edge is cut off; listing the labels as extra artists puts their full
    extent back (a bare list REPLACES the default artist set, so start from that set)."""
    return (list(fig.get_default_bbox_extra_artists())
            + [lab for ax in fig.axes for lab in (ax.xaxis.label, ax.yaxis.label) if lab.get_text()])


def to_image(fig):
    """Render the figure as save() does into a PIL image and close it, for a figure that is put
    together from parts with their own layouts (stack_images)."""
    from PIL import Image
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=DPI, facecolor="white", bbox_inches="tight", pad_inches=0.02,
                bbox_extra_artists=_label_artists(fig))
    plt.close(fig)
    buf.seek(0)
    return Image.open(buf).convert("RGB")


def stack_images(images, name, width_in=FIG_W_MAX, gap_in=0.12, align=None):
    """Stack rendered parts (to_image) from top to bottom into figures/<name>.png, `width_in` wide,
    with `gap_in` of white between them. A wider part is shrunk to that width, as the docx would
    shrink it, and its text shrinks with it. A narrower part keeps its size and is centred, or set
    by `align` (one of 'center', 'left', 'right' per part)."""
    from PIL import Image
    w = int(round(width_in * DPI))
    parts = [im.resize((w, int(round(im.height * w / im.width))), Image.LANCZOS) if im.width > w else im
             for im in images]
    gap = int(round(gap_in * DPI))
    out = Image.new("RGB", (w, sum(p.height for p in parts) + gap * (len(parts) - 1)), "white")
    y = 0
    for part, side in zip(parts, align or ["center"] * len(parts)):
        x = {"center": (w - part.width) // 2, "left": 0, "right": w - part.width}[side]
        out.paste(part, (x, y))
        y += part.height + gap
    path = os.path.join(OUT_DIR, name + ".png")
    out.save(path, dpi=(DPI, DPI))
    print(f"  wrote {name}.png")
    _check_width(path, name)


def save(fig, name, into_figures=True):
    """Write <name>.png (and .pdf if SAVE_PDF) into the parent figures/ folder
    (overwriting the manuscript PNG). Pass into_figures=False to keep it in scripts/."""
    out_root = OUT_DIR if into_figures else HERE
    out = os.path.join(out_root, name)
    extra = _label_artists(fig)
    fig.savefig(out + ".png", dpi=DPI, facecolor="white", bbox_inches="tight", pad_inches=0.02,
                bbox_extra_artists=extra)
    if SAVE_PDF:
        fig.savefig(out + ".pdf", facecolor="white", bbox_inches="tight", pad_inches=0.02,
                    bbox_extra_artists=extra)
    plt.close(fig)
    print(f"  wrote {name}.png")
    _check_width(out + ".png", name)


def data_path(*parts):
    return os.path.join(DATA_DIR, *parts)
