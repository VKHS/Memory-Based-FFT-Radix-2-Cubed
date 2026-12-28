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
    "10-bank-map": "fig_banks",
    "11-memory-radix-8-clocks": "fig_schedule8",
    "12-one-tone": "fig_tone",
    "13-moving-rotations": "fig_move",
    "14-radix-2-3-flow-graph": "fig_flow23",
    "15-r2-3sdf-registers": "fig_r23sdf",
    "16-adders-at-work": "fig_duty",
    "17-memory-radix-2-3": "fig_memory23",
    "18-words-per-clock": "fig_parallelism",
    "19-timetables": "fig_timetables",
    "20-comparison": "fig_compare",
    "film-1-fft": "film_fft",
    "film-2-r8sdf": "film_sdf:draw_r8",
    "film-3-r8mdc": "film_mdc",
    "film-4-memory-radix-8": "film_memory:draw_r8",
    "film-5-r2-3sdf": "film_sdf:draw_r2",
    "film-6-memory-radix-2-3": "film_memory:draw_r2",
    "film-7-one-word": "film_folded",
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
