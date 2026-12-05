#!/usr/bin/env python3
"""Judge scoring sheet for the Launch Lab showcase: a radar-chart rubric.

    python3 scripts/make_scoresheet.py [out_dir]     (default: docs/)

Writes:
  judge-scoring-sheet.pdf   page 1: the sheet judges mark up; page 2: how to use and read it
  judge-radar.png           the blank radar on its own, for slides and docs

The five axes and their anchors live in AXES below. Edit them there and rerun.
Style follows the Launch Labs email: black band, red rule, grey cards, red accents.
"""
import math
import os
import sys
import textwrap

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import Circle, Polygon, Rectangle

BLACK, RED, CARD, TEXT, MUTED, LINE = "#0E0C0D", "#B82B35", "#F7F7F9", "#3A393D", "#6E6D73", "#D9D8DD"
plt.rcParams["font.family"] = ["Liberation Sans", "DejaVu Sans"]
plt.rcParams["pdf.fonttype"] = 42  # keep text as real text in the PDF

# ---------------------------------------------------------------- the rubric
AXES = [
    dict(key="A", name="Technical Depth",
         short=["Well designed? Hard parts solved?"],
         q="Is the design or method sound, and were the hard parts really solved?",
         anchors=["Mostly stitched-together parts; the mechanism is unclear.",
                  "Sound design; some choices justified, some hand-waved.",
                  "Clear mechanism; hard parts solved; alternatives weighed."],
         inn="What we built · Key technical decision",
         res="Hypotheses · Method and setup · Data and testbed",
         five="Clear mechanism, defensible choices, hard parts solved, data handled with care"),
    dict(key="B", name="Evidence",
         short=["Does it work?", "How do we know?"],
         q="Does it work, and how do we know?",
         anchors=["Claims and a demo, but nothing measured.",
                  "Real measurements, but baseline, sample size or variation missing.",
                  "Method, baseline and sample size shown; results support the claim."],
         inn="Live demo · Evidence",
         res="Walkthrough · Results",
         five="Works in front of the room (a recording is fine if the reason is stated); numbers have method, baseline, n"),
    dict(key="C", name="Execution",
         short=["Delivered what", "the plan promised?"],
         q="Did they deliver the intake plan, or decide well when they couldn't?",
         anchors=["Most milestones missed with no clear reason; plan dropped quietly.",
                  "A mix of met, partial and missed, with reasons given.",
                  "Ambitious milestones met, or STOPPED with well-reasoned evidence."],
         inn="Milestones",
         res="Milestones",
         five="Ambitious milestones met, or a well-reasoned STOPPED decision. MISSED lowers this score"),
    dict(key="D", name="Candor",
         short=["Limits named?", "Claims match proof?"],
         q="Do they name what doesn't work, and keep claims within the evidence?",
         anchors=["Limits hidden or found by judges; claims outrun the evidence.",
                  "Some limits named, mostly when asked.",
                  "Unbuilt parts, misses and threats named unprompted; claims match proof."],
         inn="Honest limits · unbuilt parts on the architecture slide",
         res="Threats to validity · unbuilt parts on the method slide",
         five="Team names its own weak spots before the judges do; claims are no bigger than the evidence"),
    dict(key="E", name="Communication",
         short=["Clear talk, honest Q&A,", "who did what?"],
         q="Can the audience follow it, and do we know who did what?",
         anchors=["Hard to follow; well over time; questions deflected.",
                  "Clear in parts; about on time; most questions answered.",
                  "Clear, on time, direct answers (even “we don't know”); roles are clear."],
         inn="Whole talk · Team",
         res="Whole talk · Team",
         five="Audience can say what it is and why; on time; direct answers; each person's contribution is clear"),
]
N = len(AXES)

EXAMPLES = [  # invented profiles, to teach how to read the shape
    ("Polished, unproven", [3, 2, 3, 2, 5], "Great talk, thin proof. Ask what was actually measured, and against what."),
    ("Honest, behind plan", [3, 2, 2, 5, 4], "Clear-eyed about a rough semester. Reward the candor; check the reasoning behind each miss."),
    ("Strong build, quiet about limits", [5, 4, 4, 2, 3], "Excellent build and proof. Push on weak spots, and on who did what."),
]


# ---------------------------------------------------------------- helpers
def wrap(text, width_in, fs):
    return textwrap.wrap(text, max(10, int(width_in * 72 / (fs * 0.50))))


def page(w=11.0, h=8.5):
    fig = plt.figure(figsize=(w, h))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, w)
    ax.set_ylim(h, 0)  # y grows downward, units are inches
    ax.axis("off")
    return fig, ax


def rect(ax, x, y, w, h, color, **kw):
    ax.add_patch(Rectangle((x, y), w, h, facecolor=color, edgecolor=kw.pop("edge", "none"), **kw))


def txt(ax, x, y, s, size=8, color=TEXT, weight="normal", ha="left", va="center", style="normal", **kw):
    return ax.text(x, y, s, fontsize=size, color=color, fontweight=weight, ha=ha, va=va, fontstyle=style, **kw)


def tracked(s):
    return " ".join(s)  # hair spaces: cheap letter-spacing for small caps labels


def header(ax, right):
    rect(ax, 0, 0, 11, 0.62, BLACK)
    rect(ax, 0, 0.62, 11, 0.07, RED)
    txt(ax, 0.5, 0.31, "NU", 11, "white", "bold")
    txt(ax, 0.83, 0.31, tracked("LAUNCH LABS"), 11, RED, "bold")
    txt(ax, 10.5, 0.31, right, 9, "#A9A8AE", ha="right")


def footer(ax, n):
    txt(ax, 0.5, 8.3, "Proposed rubric · Fall 2026 · draft for officer review", 7, MUTED)
    txt(ax, 5.5, 8.3, tracked("BUILD  ◆  GROW  ◆  CONNECT"), 7.5, RED, "bold", ha="center")
    txt(ax, 10.5, 8.3, f"{n} / 2", 7, MUTED, ha="right")


def vertex(cx, cy, r, i):
    a = math.radians(90 - 360 / N * i)
    return cx + r * math.cos(a), cy - r * math.sin(a)


def draw_radar(ax, cx, cy, R, scores=None, labels="full", bubbles=True):
    """Pentagon radar, rings 1-5. `labels`: 'full' (name + question), 'letters', or None."""
    ax.add_patch(Polygon([vertex(cx, cy, R, i) for i in range(N)], closed=True, facecolor=CARD, edgecolor="none"))
    for lvl in range(1, 6):
        pts = [vertex(cx, cy, R * lvl / 5, i) for i in range(N)]
        ax.add_patch(Polygon(pts, closed=True, fill=False, edgecolor=MUTED if lvl == 5 else LINE,
                             linewidth=1.1 if lvl == 5 else 0.8))
    for i in range(N):
        x, y = vertex(cx, cy, R, i)
        ax.plot([cx, x], [cy, y], color=LINE, linewidth=0.8, zorder=1)

    rb = 0.095 if bubbles else 0
    if scores:
        pts = [vertex(cx, cy, R * s / 5, i) for i, s in enumerate(scores)]
        ax.add_patch(Polygon(pts, closed=True, facecolor=RED, alpha=0.16, edgecolor="none", zorder=2))
        ax.add_patch(Polygon(pts, closed=True, fill=False, edgecolor=RED, linewidth=2.0, zorder=3))
        for (x, y) in pts:
            ax.add_patch(Circle((x, y), 0.045, facecolor=RED, edgecolor="white", linewidth=0.8, zorder=4))
    if bubbles:
        for i in range(N):
            for lvl in range(1, 6):
                x, y = vertex(cx, cy, R * lvl / 5, i)
                ax.add_patch(Circle((x, y), rb, facecolor="white", edgecolor=LINE, linewidth=0.7, zorder=5))
                txt(ax, x, y + 0.004, str(lvl), 6.3, MUTED, ha="center", zorder=6)

    if labels is None:
        return
    for i, a in enumerate(AXES):
        vx, vy = vertex(cx, cy, R, i)
        if labels == "letters":
            ox, oy = vertex(cx, cy, R + 0.17, i)
            txt(ax, ox, oy, a["key"], 8, RED, "bold", ha="center")
            continue
        head = f'{a["key"]}  {a["name"]}'
        if i == 0:  # top
            yy = vy - 0.2
            txt(ax, vx, yy, a["short"][0] if len(a["short"]) == 1 else " ".join(a["short"]), 7, MUTED, ha="center", va="bottom")
            txt(ax, vx, yy - 0.16, head, 10, BLACK, "bold", ha="center", va="bottom")
        elif i in (1, N - 1):  # sides, upper
            ha = "left" if i == 1 else "right"
            x0 = vx + (0.16 if i == 1 else -0.16)
            txt(ax, x0, vy - 0.02, head, 10, BLACK, "bold", ha=ha, va="bottom")
            for k, line in enumerate(a["short"]):
                txt(ax, x0, vy + 0.03 + 0.13 * k, line, 7, MUTED, ha=ha, va="top")
        else:  # bottom pair
            yy = vy + 0.2
            txt(ax, vx, yy, head, 10, BLACK, "bold", ha="center", va="top")
            for k, line in enumerate(a["short"]):
                txt(ax, vx, yy + 0.19 + 0.13 * k, line, 7, MUTED, ha="center", va="top")


# ---------------------------------------------------------------- page 1
def page_one():
    fig, ax = page()
    header(ax, "Launch Lab Showcase · Judge scoring sheet")
    txt(ax, 0.5, 0.98, tracked("JUDGE SCORING SHEET"), 9, RED, "bold")
    txt(ax, 0.5, 1.30, "Score five axes from 1 to 5, then join the dots.", 20, BLACK, "bold")

    # fields
    y = 1.92
    txt(ax, 0.5, y, tracked("TEAM"), 7, RED, "bold")
    ax.plot([0.95, 3.5], [y + 0.09, y + 0.09], color=MUTED, linewidth=0.8)
    txt(ax, 3.8, y, tracked("TRACK"), 7, RED, "bold")
    for x0, lab in ((4.3, "Innovation"), (5.3, "Research")):
        rect(ax, x0, y - 0.06, 0.12, 0.12, "white", edge=MUTED, linewidth=0.8)
        txt(ax, x0 + 0.19, y, lab, 8, TEXT)
    txt(ax, 6.1, y, tracked("JUDGE"), 7, RED, "bold")
    ax.plot([6.55, 8.5], [y + 0.09, y + 0.09], color=MUTED, linewidth=0.8)
    txt(ax, 8.75, y, tracked("DATE"), 7, RED, "bold")
    ax.plot([9.1, 10.5], [y + 0.09, y + 0.09], color=MUTED, linewidth=0.8)

    # radar
    draw_radar(ax, 3.2, 4.62, 1.6)
    txt(ax, 3.2, 4.62, "", 1)

    # notes box
    txt(ax, 0.5, 6.78, tracked("ONE QUESTION I'D ASK THIS TEAM"), 7, RED, "bold")
    for yy in (7.15, 7.5, 7.85):
        ax.plot([0.5, 5.6], [yy, yy], color=LINE, linewidth=0.8)

    # anchor cards
    x0, w, y0, rh, gap = 6.1, 4.4, 2.25, 0.88, 0.07
    for k, a in enumerate(AXES):
        y = y0 + k * (rh + gap)
        rect(ax, x0, y, w, rh, CARD)
        rect(ax, x0, y, w, 0.035, RED)
        ax.add_patch(Circle((x0 + 0.22, y + 0.2), 0.115, facecolor=RED, edgecolor="none"))
        txt(ax, x0 + 0.22, y + 0.205, a["key"], 8, "white", "bold", ha="center")
        txt(ax, x0 + 0.42, y + 0.2, a["name"], 9.5, BLACK, "bold")
        txt(ax, x0 + 0.42, y + 0.37, a["q"], 7, MUTED, style="italic")
        for j, (lvl, s) in enumerate(zip((1, 3, 5), a["anchors"])):
            yy = y + 0.53 + 0.13 * j
            txt(ax, x0 + 0.42, yy, str(lvl), 7, RED, "bold")
            txt(ax, x0 + 0.58, yy, s, 7, TEXT)

    # right-bottom strip
    y = 7.1
    txt(ax, x0, y, "Score after Q&A. 2 and 4 sit between the anchors. Whole numbers only.", 8, TEXT)
    txt(ax, x0, y + 0.3, tracked("MEAN OF A–E"), 7, RED, "bold")
    ax.plot([x0 + 0.9, x0 + 1.9], [y + 0.39, y + 0.39], color=MUTED, linewidth=0.8)
    txt(ax, x0 + 1.98, y + 0.3, "/ 5   (optional; read the shape first)", 8, TEXT)
    txt(ax, x0, y + 0.62, "Page 2 explains how to read the outline.", 7.5, MUTED)
    footer(ax, 1)
    return fig


# ---------------------------------------------------------------- page 2
def page_two():
    fig, ax = page()
    header(ax, "Launch Lab Showcase · Judge scoring sheet")
    txt(ax, 0.5, 0.98, tracked("HOW TO USE IT"), 9, RED, "bold")
    txt(ax, 0.5, 1.30, "Mark it, join the dots, read the shape.", 20, BLACK, "bold")

    steps = [
        "Take notes during the talk. Score after Q&A, because questions are where Evidence and Candor get tested.",
        "On each axis A–E, circle one score from 1 (weak) to 5 (exceptional). 3 means solid. Use whole numbers.",
        "Join the circled dots. The outline is the team's profile.",
        "Compare outlines across judges. If two judges differ by 2 or more on an axis, talk it through before finalizing.",
        "Read the shape, not the area. A bigger polygon isn't automatically better: area depends on the order of the axes. For one number, use the mean of the five scores.",
    ]
    y = 1.85
    for n, s in enumerate(steps, 1):
        lines = wrap(s, 3.55, 8.5)
        ax.add_patch(Circle((0.62, y + 0.02), 0.12, facecolor=RED, edgecolor="none"))
        txt(ax, 0.62, y + 0.025, str(n), 8, "white", "bold", ha="center")
        for k, ln in enumerate(lines):
            txt(ax, 0.88, y + 0.15 * k, ln, 8.5, TEXT, va="center")
        y += 0.15 * len(lines) + 0.2
    note = wrap("All five axes count equally. If officers want different weights, apply them to the numbers; keep the chart as it is.", 3.8, 7.5)
    for k, ln in enumerate(note):
        txt(ax, 0.5, y + 0.05 + 0.14 * k, ln, 7.5, MUTED, style="italic")

    # example profiles
    txt(ax, 4.75, 1.85, "THREE ILLUSTRATIVE PROFILES  (invented, not real teams)", 7, RED, "bold")
    centers = [5.75, 7.6, 9.45]
    for cx, (title, sc, read) in zip(centers, EXAMPLES):
        draw_radar(ax, cx, 3.15, 0.72, scores=sc, labels="letters", bubbles=False)
        txt(ax, cx, 4.18, title, 8.5, BLACK, "bold", ha="center")
        for k, ln in enumerate(wrap(read, 1.75, 7.5)):
            txt(ax, cx, 4.38 + 0.13 * k, ln, 7.5, TEXT, ha="center")
        txt(ax, cx, 4.98, "  ".join(f"{a['key']}{s}" for a, s in zip(AXES, sc)), 7, MUTED, ha="center")

    # where to look
    txt(ax, 0.5, 5.35, tracked("WHERE TO LOOK"), 7, RED, "bold")
    cols = [(0.5, 1.6, "AXIS"), (2.1, 2.5, "INNOVATION SLIDES"), (4.6, 2.55, "RESEARCH SLIDES"), (7.15, 3.35, "WHAT A 5 LOOKS LIKE")]
    rect(ax, 0.5, 5.5, 10.0, 0.28, BLACK)
    for x, _, lab in cols:
        txt(ax, x + 0.08, 5.64, lab, 7, "white", "bold")
    y = 5.78
    rh = 0.37
    for k, a in enumerate(AXES):
        rect(ax, 0.5, y, 10.0, rh, CARD if k % 2 == 0 else "white")
        txt(ax, cols[0][0] + 0.08, y + rh / 2, f'{a["key"]}  {a["name"]}', 8, BLACK, "bold")
        for (x, w, _), s in zip(cols[1:], (a["inn"], a["res"], a["five"])):
            lines = wrap(s, w - 0.12, 7.3)[:3]
            top = y + rh / 2 - 0.065 * (len(lines) - 1)
            for j, ln in enumerate(lines):
                txt(ax, x + 0.08, top + 0.13 * j, ln, 7.3, TEXT)
        y += rh
    txt(ax, 0.5, y + 0.14, "A negative research result can still score 5 on Evidence and Candor if it is clearly shown and well understood. "
        "STOPPED is not MISSED: judge the reasoning under Execution.", 7.3, MUTED, style="italic")
    footer(ax, 2)
    return fig


def standalone_radar(path):
    fig, ax = page(6.4, 6.2)
    draw_radar(ax, 3.2, 3.25, 1.7)
    fig.savefig(path, dpi=220, facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "..", "docs")
    os.makedirs(out, exist_ok=True)
    with PdfPages(os.path.join(out, "judge-scoring-sheet.pdf")) as pdf:
        for f in (page_one(), page_two()):
            pdf.savefig(f, facecolor="white")
            plt.close(f)
    standalone_radar(os.path.join(out, "judge-radar.png"))
    print("wrote", os.path.abspath(out))
