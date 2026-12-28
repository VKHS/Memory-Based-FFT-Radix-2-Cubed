"""Draw every figure of the README, once for light and once for dark pages.

    python -m drawing.build            all figures
    python -m drawing.build 06 anim    only the figures whose names start like this
"""
import importlib
import os
import sys

from .theme import Theme

FIGURES = {
    "01-overview": "fig_overview",
    "02-index-map": "fig_index",
    "03-radix-8-butterfly": "fig_butterfly8",
    "04-radix-8-flow-graph": "fig_flow8",
    "05-folding": "fig_folding",
    "06-r8sdf-registers": "fig_r8sdf",
    "07-r8sdf-clocks": "fig_r8sdf_time",
    "08-r8mdc": "fig_r8mdc",
    "09-memory-radix-8": "fig_memory8",
    "10-bank-map": "fig_banks",
    "11-memory-radix-8-clocks": "fig_schedule8",
    "12-one-tone": "fig_tone",
    "13-moving-rotations": "fig_move",
    "14-radix-2-3-flow-graph": "fig_flow23",
    "15-r2-3sdf-registers": "fig_r23sdf",
    "16-adders-at-work": "fig_duty",
    "17-memory-radix-2-3": "fig_memory23",
    "18-words-per-clock": "fig_parallelism",
    "19-comparison": "fig_compare",
    "anim-pipelines": "anim_pipelines",
    "anim-memory": "anim_memory",
}
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "figures")


def main(wanted):
    for name, module in FIGURES.items():
        if wanted and not any(name.startswith(w) for w in wanted):
            continue
        draw = importlib.import_module(f"drawing.{module}").draw
        for dark in (False, True):
            theme = Theme(dark)
            folder = os.path.join(OUT, theme.name)
            os.makedirs(folder, exist_ok=True)
            draw(theme).save(os.path.join(folder, name + ".svg"))
        print(name)


if __name__ == "__main__":
    main(sys.argv[1:])
