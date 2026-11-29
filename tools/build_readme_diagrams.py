"""Regenerate the two README figures in docs/img/.

Prose is set in Helvetica, and everything that is a formula — the loyalty
update, the capital update, the Q-learning target, and every single letter that
stands for a variable — is set in Computer Modern through matplotlib's
mathtext, so the maths reads the way it would in a paper rather than as ASCII
with the Greek letters pasted in.

Every glyph is exported as an outline, so the files render identically on a
machine that has neither Helvetica nor Computer Modern installed.

    python tools/build_readme_diagrams.py
"""

from __future__ import annotations

import re
from pathlib import Path as FilePath

import matplotlib

matplotlib.use("svg")
matplotlib.rcParams.update({
    "svg.fonttype": "path",   # outlines, not font references
    "svg.hashsalt": "millbrook",  # stable element ids, so re-running is a no-op
    "text.hinting": "none",   # measure what we draw
    "mathtext.fontset": "cm",
})

import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.backends.backend_agg import FigureCanvasAgg  # noqa: E402
from matplotlib.patches import FancyArrowPatch, Rectangle  # noqa: E402
from matplotlib.path import Path  # noqa: E402

OUT = FilePath(__file__).resolve().parent.parent / "docs" / "img"
SANS = ["Helvetica Neue", "Helvetica", "Arial", "DejaVu Sans"]
INK = "#000000"


# ---------------------------------------------------------------- runs ----
# A line of text is a list of runs. `sans` is prose, `mathematics` is a
# mathtext expression (written without the enclosing $), `gap` is bare space.

def sans(s, size=13.5, weight="normal", track=0.0):
    return {"kind": "sans", "s": s, "size": size, "weight": weight, "track": track}


def mathematics(s, size=13.5):
    return {"kind": "math", "s": s, "size": size}


def gap(width):
    return {"kind": "gap", "w": width}


class Sheet:
    """A pixel-for-pixel canvas: one unit is one SVG user unit."""

    def __init__(self, width, height):
        self.width, self.height = width, height
        self.fig = plt.figure(figsize=(width / 72, height / 72), dpi=72)
        self.fig.patch.set_facecolor("white")
        self.ax = self.fig.add_axes([0, 0, 1, 1])
        self.ax.set_xlim(0, width)
        self.ax.set_ylim(height, 0)          # y grows downward, as in SVG
        self.ax.axis("off")
        FigureCanvasAgg(self.fig)
        self.renderer = self.fig.canvas.get_renderer()

    # -- measuring -------------------------------------------------------
    def _measure(self, s, size, weight="normal", math=False):
        if math:
            t = self.ax.text(0, 0, f"${s}$", fontsize=size, math_fontfamily="cm")
        else:
            t = self.ax.text(0, 0, s, fontsize=size, family=SANS, fontweight=weight)
        w = t.get_window_extent(self.renderer).width
        t.remove()
        return w

    def width_of(self, run):
        if run["kind"] == "gap":
            return run["w"]
        if run["kind"] == "math":
            return self._measure(run["s"], run["size"], math=True)
        w = self._measure(run["s"], run["size"], run["weight"])
        if run["track"]:
            w += run["track"] * run["size"] * (len(run["s"]) - 1)
        return w

    def width(self, runs):
        return sum(self.width_of(r) for r in runs)

    # -- drawing ---------------------------------------------------------
    def _place(self, x, y, run):
        if run["kind"] == "gap":
            return
        if run["kind"] == "math":
            self.ax.text(x, y, f"${run['s']}$", fontsize=run["size"], color=INK,
                         math_fontfamily="cm", ha="left", va="baseline")
            return
        if not run["track"]:
            self.ax.text(x, y, run["s"], fontsize=run["size"], color=INK,
                         family=SANS, fontweight=run["weight"],
                         ha="left", va="baseline")
            return
        # Letter-spacing: matplotlib has no tracking, so set the characters
        # one at a time at their measured advances plus the extra space.
        extra = run["track"] * run["size"]
        for i, ch in enumerate(run["s"]):
            if ch != " ":
                dx = self._measure(run["s"][:i], run["size"], run["weight"]) if i else 0.0
                self.ax.text(x + dx + i * extra, y, ch, fontsize=run["size"],
                             color=INK, family=SANS, fontweight=run["weight"],
                             ha="left", va="baseline")

    def line(self, x, y, runs, align="left"):
        """Set one line of mixed runs. `y` is the baseline, as in SVG."""
        if not isinstance(runs, list):
            runs = [runs]
        widths = [self.width_of(r) for r in runs]
        total = sum(widths)
        x0 = {"left": x, "center": x - total / 2, "right": x - total}[align]
        for run, w in zip(runs, widths):
            self._place(x0, y, run)
            x0 += w

    def box(self, x, y, w, h, lw=1.7):
        self.ax.add_patch(Rectangle((x, y), w, h, fill=False, ec=INK, lw=lw,
                                    joinstyle="miter"))

    def rule(self, pts, lw=1.0, dashes=None):
        xs, ys = zip(*pts)
        extra = {"dashes": dashes} if dashes else {}
        self.ax.plot(xs, ys, color=INK, lw=lw, solid_capstyle="butt",
                     zorder=2, **extra)

    def arrow(self, pts, lw=1.7, head=11):
        self.ax.add_patch(FancyArrowPatch(
            path=Path(pts), arrowstyle="-|>", mutation_scale=head,
            lw=lw, color=INK, shrinkA=0, shrinkB=0, joinstyle="miter",
            capstyle="butt"))

    def save(self, name):
        path = OUT / name
        self.fig.savefig(path, format="svg", facecolor="white",
                         metadata={"Date": None})
        svg = path.read_text()
        svg = re.sub(r"<metadata>.*?</metadata>\s*", "", svg, flags=re.S)
        svg = re.sub(r'width="[\d.]+pt" height="[\d.]+pt"',
                     f'width="{self.width:g}" height="{self.height:g}"', svg, count=1)
        path.write_text(svg)
        print(f"{path}  ({len(svg) / 1024:.0f} KB)")
        plt.close(self.fig)


# ------------------------------------------------------------ figure 1 ----
def one_week():
    """One week as a single step: state, action, reward, next state."""
    s = Sheet(1000, 530)

    # --- the two week headers and their brackets
    s.line(400, 34, [sans("WEEK", 14, "bold", 0.14), gap(6), mathematics("t", 14)], "center")
    s.line(895, 34, [sans("WEEK", 14, "bold", 0.14), gap(6), mathematics("t+1", 14)], "center")
    s.rule([(16, 42), (16, 50), (784, 50), (784, 42)])
    s.rule([(808, 42), (808, 50), (982, 50), (982, 42)])
    s.rule([(796, 60), (796, 310)], dashes=(4, 4))

    # --- the five panels
    lefts = [16, 214, 412, 610, 808]
    for x in lefts:
        s.box(x, 70, 174, 222)
    for x in [192, 390, 588, 786]:
        s.arrow([(x, 181), (x + 14, 181)], head=10)

    heads = [
        (103, [sans("STATE", 15, "bold", 0.04), gap(5), mathematics("s_t", 15)], "what the seller sees"),
        (301, [sans("ACTION", 15, "bold", 0.04), gap(5), mathematics("a_t", 15)], "posted for the week"),
        (499, [sans("THE WEEK RUNS", 15, "bold", 0.04)], "the environment"),
        (697, [sans("REWARD", 15, "bold", 0.04), gap(5), mathematics("r_t", 15)], "the only reward"),
        (895, [sans("STATE", 15, "bold", 0.04), gap(5), mathematics("s_{t+1}", 15)], "what carries on"),
    ]
    for cx, head, sub in heads:
        s.line(cx, 100, head, "center")
        s.line(cx, 120, sans(sub, 11.5), "center")

    # state
    for y, text in [(152, "loyal_fraction"), (180, "last_arm"),
                    (208, "last_profit"), (236, "season_fraction")]:
        s.line(31, y, sans(text))

    # action
    s.line(229, 152, sans("price multiplier"))
    s.line(229, 180, sans("0.8×   0.9×   1.0×"))
    s.line(229, 204, sans("1.1×   1.2×"))
    s.line(229, 238, [mathematics(r"\varepsilon", 14.5), sans("-greedy over "), mathematics("Q", 14.5)])
    s.line(229, 266, mathematics(r"\varepsilon: 0.5 \rightarrow 0.05"))

    # the week runs
    for y, text in [(148, "100 buyers shop,"), (172, "or stay home"),
                    (200, "each walks the"), (224, "stalls in random"),
                    (248, "order and buys if"), (272, "its draw clears")]:
        s.line(427, y, sans(text))

    # reward
    s.line(625, 152, sans("revenue"))
    s.line(625, 180, sans("− unit_cost × sold"))
    s.line(625, 208, sans("− fixed weekly cost"))
    s.line(625, 248, sans("÷ 30 into the"))
    s.line(625, 272, [mathematics("Q", 14.5), sans("-network")])

    # next state
    s.line(823, 152, mathematics(r"L \leftarrow \rho L + (1-\rho)\,\mathbf{1}\{\mathrm{buy}\}", 13.5))
    s.line(823, 180, mathematics(r"\mathrm{capital} \leftarrow \mathrm{capital} + r_t", 13.5))
    s.line(823, 208, [sans("exit if "), mathematics(r"\mathrm{capital} \leq 0", 13.5)])
    s.line(823, 236, sans("a rival may copy in"))
    s.line(823, 264, sans("budget, stock reset"))

    # --- the learning signal that closes the week
    s.arrow([(895, 292), (895, 392), (301, 392), (301, 300)])
    s.line(598, 352, [sans("fit ", 14), mathematics("Q(s_t, a_t)", 15),
                      sans(" toward ", 14),
                      mathematics(r"r_t + \gamma\,\max_{a'}\, Q(s_{t+1}, a')", 15)], "center")
    s.line(598, 376, [mathematics(r"\gamma = 0.9", 12.5), sans(", a ten-week horizon", 12)], "center")

    # --- what survives the week
    s.box(16, 412, 966, 90)
    s.rule([(16, 457), (982, 457)])
    s.rule([(252, 412), (252, 502)])
    s.line(32, 441, sans("CARRIES ACROSS WEEKS", 12, "bold", 0.08))
    s.line(32, 486, sans("RESETS EVERY WEEK", 12, "bold", 0.08))
    s.line(270, 441, sans("loyalty · capital · posted price · the seller set · each buyer's last stall"))
    s.line(270, 486, sans("budget · inventory"))
    s.line(430, 486, sans("taste is drawn once per season, not per week"))

    s.save("one_week.svg")


# ------------------------------------------------------------ figure 2 ----
def asymmetric_loop():
    """What each side carries: the seller learns, the buyer does not."""
    s = Sheet(900, 372)

    s.box(18, 18, 864, 332)
    for x in (178, 530):
        s.rule([(x, 18), (x, 350)])
    for y in (78, 150, 206, 278):
        s.rule([(18, y), (882, y)])

    s.line(354, 46, sans("SELLER", 17, "bold", 0.05), "center")
    s.line(354, 66, sans("a reinforcement learner", 13), "center")
    s.line(706, 46, sans("BUYER", 17, "bold", 0.05), "center")
    s.line(706, 66, sans("a stateful policy", 13), "center")

    for y, label in [(118, "STATE"), (182, "ACTION"), (246, "REWARD"), (318, "LEARNS")]:
        s.line(34, y, sans(label, 12, "bold", 0.08))

    B = 14
    s.line(196, 108, sans("loyal fraction · last arm", B))
    s.line(196, 133, sans("last profit · season fraction", B))
    s.line(548, 108, sans("budget · taste · loyalty", B))
    s.line(548, 133, sans("what it has bought already today", B))

    s.line(196, 183, sans("price multiplier, 0.8× to 1.2×", B))
    s.line(548, 183, sans("buy one unit, or don't", B))

    s.line(196, 236, sans("weekly profit", B))
    s.line(196, 261, [mathematics(r"\gamma = 0.9", B + 1), sans(", a ten-week horizon", B)])
    s.line(548, 236, sans("none", 16, "bold"))
    s.line(548, 261, sans("there is nothing to maximise", B))

    s.line(196, 308, [mathematics(r"\varepsilon", B + 1), sans("-greedy · UCB1 · LinUCB", B)])
    s.line(196, 333, [mathematics("Q", B + 1), sans("-network on discounted return", B)])
    s.line(548, 308, sans("nothing. It is a hand-written rule,", B))
    s.line(548, 333, sans("a distilled network, or an LLM", B))

    s.save("asymmetric_loop.svg")


if __name__ == "__main__":
    one_week()
    asymmetric_loop()
