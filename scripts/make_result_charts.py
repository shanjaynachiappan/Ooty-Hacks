"""Draws assets/image_results.png from the published summary figures only. Nothing is scored. Run: python scripts/make_result_charts.py"""
import json
from pathlib import Path
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
R = Path(__file__).resolve().parents[1]; M = json.loads((R / "Models/Registry/experimental_photo_models.json").read_text(encoding="utf-8"))["models"]
INK, SOFT, GRID, BLUE, BG = "#191919", "#666666", "#e3e3e3", "#257de0", "#ffffff"
plt.rcParams.update({"font.family": "sans-serif", "text.color": INK, "axes.labelcolor": SOFT, "xtick.color": SOFT, "ytick.color": INK, "figure.facecolor": BG, "axes.facecolor": BG})


def bars(ax, names, values, title, note, ranges=None):
    y = range(len(names))[::-1]; ax.barh(y, values, height=.42, color=BLUE, zorder=2)
    for i, v in zip(y, values):
        end = v
        if ranges: lo, hi = ranges[len(names) - 1 - i]; ax.plot([lo, hi], [i, i], color=INK, lw=2, zorder=3); end = hi
        ax.text(end + 2, i, f"{v:.1f}%" if ranges else f"{v:.0f}%", va="center", fontsize=11)
    ax.set_yticks(list(y), names, fontsize=10); ax.set_xlim(0, 112); ax.set_ylim(-.6, len(names) - .4); ax.set_xticks(range(0, 101, 25), [f"{t}%" for t in range(0, 101, 25)], fontsize=9); ax.grid(axis="x", color=GRID, lw=.8, zorder=0); ax.tick_params(length=0)
    for s in ax.spines.values(): s.set_visible(False)
    ax.set_title(title, loc="left", fontsize=12, fontweight="bold", pad=10); ax.set_xlabel(note, loc="left", fontsize=9, labelpad=8)


b, a = M["birds"]["sealed_test"], M["animals"]["sealed_test"]; u = M["animals"]["sealed_unknown_test"]
f, ax = plt.subplots(1, 2, figsize=(12, 3.7), layout="constrained"); f.get_layout_engine().set(wspace=.08)
bars(ax[0], [f"Birds\n{b['photos']} photos, 30 of 30 species", f"Other animals\n{a['photos']} photos, {a['species_tested']} of 55 species"], [100 * b["accuracy"], 100 * a["accuracy"]], "Known species: right name first", "Black lines: 95% range, by photographer. Do not compare the\nrows: they use different photos and species.", [[100 * q for q in t["accuracy_range"]] for t in (b, a)])
bars(ax[1], ["Ambiguous", "Wrongly given a known name", "Potentially unfamiliar"], [100 * u[k] for k in ("ambiguous", "wrongly_named", "potentially_unfamiliar")], "Unfamiliar animals: result given", f"{u['photos']} photos of {u['species']} animal species the model never saw.\nThere is no such sealed test for birds.")
(R / "assets").mkdir(exist_ok=True); f.savefig(R / "assets/image_results.png", dpi=130); print("saved assets/image_results.png")
