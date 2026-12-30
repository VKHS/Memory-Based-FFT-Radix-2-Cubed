"""Draw every graphic of the README and the page clock-by-clock.html.

    python -m drawing.build            everything
    python -m drawing.build 06 film    only the graphics whose names start like this
"""
import importlib
import os
import sys

from . import player
from .theme import Theme

GRAPHICS = {                             # file name: module, and the function if it is not draw()
    "01-overview": "fig_overview",
    "02-index-map": "fig_index",
    "03-radix-8-butterfly": "fig_butterfly8",
    "04-radix-8-flow-graph": "fig_flow8",
    "05-folding": "fig_folding",
    "06-r8sdf-registers": "fig_r8sdf",
    "07-r8sdf-clocks": "fig_r8sdf_time",
    "08-r8mdc": "fig_r8mdc",
    "09-memory-radix-8": "fig_memory8",
    "10-three-ways-to-wait": "fig_waiting",
    "11-seven-delays-one-memory": "fig_delays",
    "12-bank-map": "fig_banks",
    "13-memory-radix-8-clocks": "fig_schedule8",
    "14-three-passes": "fig_cube",
    "15-one-tone": "fig_tone",
    "16-moving-rotations": "fig_move",
    "17-radix-2-3-flow-graph": "fig_flow23",
    "18-r2-3sdf-registers": "fig_r23sdf",
    "19-tower-or-steps": "fig_spread",
    "20-adders-at-work": "fig_duty",
    "21-memory-radix-2-3": "fig_memory23",
    "22-words-per-clock": "fig_parallelism",
    "23-between-recall-and-store": "fig_between",
    "24-memory-after-every-clock": "fig_landscapes",
    "25-timetables": "fig_timetables",
    "26-comparison": "fig_compare",
    "27-verilog-three-machines": "fig_code",
    "28-verilog-radix-2-3": "fig_code23",
    "29-verilog-waveforms": "fig_waves",
    "film-01-processor-in-3d": "film_land",
    "film-02-fft": "film_fft",
    "film-03-r8sdf": "film_sdf:draw_r8",
    "film-04-r8mdc": "film_mdc",
    "film-05-belt-and-shelf": "film_shelf",
    "film-06-stored-and-recalled": "film_recall",
    "film-07-memory-radix-8": "film_memory:draw_r8",
    "film-08-butterfly-opens": "film_open",
    "film-09-r2-3sdf": "film_sdf:draw_r2",
    "film-10-same-clock": "film_both",
    "film-11-memory-radix-2-3": "film_memory:draw_r2",
    "film-12-one-word": "film_folded",
    "film-13-four-bits": "film_control",
    "film-14-slow-motion": "film_inside",
    "film-15-pipeline-in-3d": "film_river",
}
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "figures")


def draw(name):
    module, _, function = GRAPHICS[name].partition(":")
    return getattr(importlib.import_module(f"drawing.{module}"), function or "draw")(Theme())


def main(wanted):
    os.makedirs(OUT, exist_ok=True)
    for name in GRAPHICS:
        if wanted and not any(name.startswith(w) for w in wanted):
            continue
        draw(name).save(os.path.join(OUT, name + ".svg"))
        print(name)
    films = {}
    for name, _, _ in player.FILMS:
        with open(os.path.join(OUT, name + ".svg"), encoding="utf-8") as fh:
            films[name] = fh.read()
    with open(os.path.join(ROOT, "clock-by-clock.html"), "w", encoding="utf-8") as fh:
        fh.write(player.page(films))


if __name__ == "__main__":
    main(sys.argv[1:])
