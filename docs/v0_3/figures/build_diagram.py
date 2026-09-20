"""Render the English Seed v0.3 architecture summary; no simulation is run."""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

OUT = Path(__file__).resolve().parent
plt.rcParams.update({"font.family": "DejaVu Sans", "svg.fonttype": "none"})
fig, ax = plt.subplots(figsize=(16, 16.6))
fig.patch.set_facecolor("#f5f7fb")
ax.set(xlim=(0, 1600), ylim=(1660, 0))
ax.set_axis_off()
fig.subplots_adjust(left=0, right=1, bottom=0, top=1)
ink, muted = "#15263b", "#4c6075"
blue, teal, purple = "#235eb1", "#107e79", "#7542aa"

def text(x, y, content, size=17, color=ink, weight="normal", **kw):
    return ax.text(x, y, content, fontsize=size, color=color, fontweight=weight,
                   va="top", linespacing=1.5, **kw)

def box(x, y, w, h, face="white", edge="#d8e1eb", lw=1.4):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=16",
                              facecolor=face, edgecolor=edge, linewidth=lw))

def arrow(points, color=muted, dashed=False, width=1.8):
    for a, b in zip(points[:-2], points[1:-1]):
        ax.plot([a[0], b[0]], [a[1], b[1]], color=color, linewidth=width,
                linestyle="--" if dashed else "-")
    ax.add_patch(FancyArrowPatch(points[-2], points[-1], arrowstyle="-|>",
                                mutation_scale=17, color=color, linewidth=width,
                                linestyle="--" if dashed else "-"))

text(65, 42, "SEED MODEL  /  v0.3", 14, muted, "bold")
text(65, 84, "Instinct, orientation and memory", 32, weight="bold")
text(65, 142, "Simple mechanisms · acquired experience · observed system behavior", 18, muted)

box(65, 202, 1470, 94, "#eaf0f8")
text(88, 220, "PERMITTED SIGNALS", 13, muted, "bold")
text(88, 250, "Local binocular rays + bodily energy  |  Completed body-frame motion through an ideal sensor", 17)
for x, col in [(285, blue), (800, teal), (1315, purple)]:
    arrow([(x, 296), (x, 330)], col)

cards = [(65, blue, "01  INSTINCT"), (580, teal, "02  ORIENTATION"), (1095, purple, "03  MEMORY")]
for x, color, title in cards:
    box(x, 335, 440, 380)
    text(x+24, 358, title, 21, color, "bold")

text(89, 409, "Installed action rules", 18, weight="bold")
text(89, 452, "Local survival ROM\nBounded recovery from blockage\nInstalled return/search steering*", 16)
text(89, 565, "PROVIDES", 12, blue, "bold")
text(89, 595, "Default actions, escape responses\nand rules for using a destination.", 16)
text(89, 665, "*The destination must be acquired.", 12, muted)

text(604, 409, "An internal reference", 18, weight="bold")
text(604, 452, "Integrates completed body motion\nBirth-relative position + heading\nPersists across feeding", 16)
text(604, 565, "PROVIDES", 12, teal, "bold")
text(604, 595, "A reference for displacement\nand a bearing to the anchor.", 16)
text(604, 665, "Ideal precision; no global pose input.", 12, muted)

text(1119, 409, "Bounded acquired state", 18, weight="bold")
text(1119, 452, "Association: energy-based scores\nfor visible local candidates.\nSpatial: one positive-gain place.", 16)
text(1119, 565, "PROVIDES", 12, purple, "bold")
text(1119, 595, "Candidate ranking and a\nremembered return destination.", 16)
text(1119, 665, "No route history or source-value list.", 12, muted)

arrow([(800, 715), (800, 750), (1180, 750), (1180, 715)], teal)
text(830, 755, "Internal reference → spatial memory", 12, teal)
arrow([(285, 715), (285, 807)], blue)
arrow([(1410, 715), (1410, 807)], purple)

box(65, 812, 1470, 148, "#182d45", "#182d45")
text(90, 835, "ACTION AUTHORITY", 13, "#b9d0e8", "bold")
text(90, 873, "Recovery  >  Avoidance  >  Visible approach*  >  Return/search  >  Persist/explore", 19, "white", "bold")
text(90, 918, "Exhaustion stops action.  *Association ranks candidates only here.  Return uses installed steering.", 14, "#d9e5f3")
arrow([(800, 960), (800, 1003)])

box(65, 1008, 1470, 108)
text(90, 1028, "BODY + WORLD RESOLUTION", 13, muted, "bold")
text(90, 1067, "Weakness and collisions → actual movement  |  Metabolism + food contact → capped energy", 18)
arrow([(1535, 1062), (1570, 1062), (1570, 245), (1535, 245)], teal, True)
text(65, 1133, "Feedback updates internal state after action. Feeding preserves the life; a newborn resets its state.", 14, muted)

text(65, 1194, "OBSERVED SYSTEM PATTERNS", 19, weight="bold")
text(65, 1234, "Outcomes of the composition in fixed-source S0 worlds; installed steering is not a learned route.", 15, muted)

for x in [65, 565, 1065]:
    box(x, 1282, 470, 224)
text(88, 1306, "Recovery from local traps", 18, blue, "bold")
text(88, 1350, "EXP-003 · 512 transitions", 13, muted, "bold")
text(88, 1386, "Recovery: 64/64 horizon survivors\nLegacy ROM: 63/64\nFour-corner engineering checks passed.", 15)

text(588, 1306, "Improved energy reserves", 18, teal, "bold")
text(588, 1350, "EXP-003 · spatial package vs local", 13, muted, "bold")
text(588, 1386, "Mean paired reserve gain: +0.03287\n95% interval: [+0.02993, +0.03622]\nAll 64 paired differences positive.", 15)

text(1088, 1306, "Sustained access to food", 18, purple, "bold")
text(1088, 1350, "EXP-004 · near-high · 1,024 steps", 13, muted, "bold")
text(1088, 1386, "Survivors: recovery 43 · local 59\nSpatial 64 (each out of 64 lives)\nBoth sources found in every spatial life.*", 15)

text(65, 1530, "*Across all three EXP-004 conditions. Nutritional preference, optimal paths and learned routes remain unestablished.", 13, muted)
text(65, 1570, "Evidence snapshot: EXP-003 + EXP-004  |  2026-09-20  |  Full definitions and sources in ARCHITECTURE_AND_OBSERVED_BEHAVIOR.md", 11, muted)
fig.savefig(OUT / "seed_v03_architecture.svg", facecolor=fig.get_facecolor())
fig.savefig(OUT / "seed_v03_architecture.png", dpi=150, facecolor=fig.get_facecolor())
plt.close(fig)
print("Rendered seed_v03_architecture.svg and seed_v03_architecture.png")
