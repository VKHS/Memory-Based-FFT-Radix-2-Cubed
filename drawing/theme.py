"""Colours of the figures.

Three families carry the meaning in every figure:

* cool colours are data: eight steps for the values 0..7 of a digit,
* warm colours are rotations: vermilion = full complex multiplier, amber = the fixed
  45-degree rotation W8, an empty outline = -j, which is only a swap and a sign,
* ink is arithmetic: butterflies are dark blocks.
"""


def mix(a, b, t):
    """Colour a, moved by t towards colour b."""
    a, b = a.lstrip("#"), b.lstrip("#")
    return "#" + "".join(
        f"{round(int(a[i:i + 2], 16) * (1 - t) + int(b[i:i + 2], 16) * t):02x}" for i in (0, 2, 4))


class Theme:
    def __init__(self, dark=False):
        self.dark = dark
        if not dark:
            self.bg, self.panel, self.card = "#ffffff", "#f5f7fb", "#ffffff"
            self.ink, self.ink2, self.ink3 = "#172033", "#525d73", "#8591a6"
            self.row, self.hair, self.edge = "#c3cbd9", "#e2e7ef", "#a9b4c7"
            self.bf, self.on_bf, self.bf2 = "#1d2a47", "#ffffff", "#e8ecf5"
            self.data = ["#2c965d", "#4acaad", "#0087ab", "#6dbbe8", "#3453d3", "#ab93ed", "#9634b1", "#f080b8"]
            self.tint = [mix(c, "#ffffff", 0.66) for c in self.data]
            self.on_data = ["#ffffff", "#172033", "#ffffff", "#172033", "#ffffff", "#172033", "#ffffff", "#172033"]
            self.gen, self.on_gen, self.gen_t, self.gen_d = "#d1440c", "#ffffff", "#fbe3d8", "#a83306"
            self.w8, self.on_w8, self.w8_t, self.w8_d = "#f6b73c", "#172033", "#fdf0d3", "#8a5a00"
            self.mj, self.on_mj = "#c98a12", "#172033"
        else:
            self.bg, self.panel, self.card = "#0d1117", "#151c29", "#111826"
            self.ink, self.ink2, self.ink3 = "#e9edf6", "#a7b1c5", "#74809a"
            self.row, self.hair, self.edge = "#3a465e", "#232c3d", "#55627d"
            self.bf, self.on_bf, self.bf2 = "#dfe6f5", "#121a2b", "#1f293c"
            self.data = ["#37a86a", "#5fd8bc", "#1b9cc2", "#86caf0", "#5b78ee", "#b9a5f2", "#b257cd", "#f391c2"]
            self.tint = [mix(c, "#0d1117", 0.62) for c in self.data]
            self.on_data = ["#0d1117"] * 8
            self.gen, self.on_gen, self.gen_t, self.gen_d = "#f0703c", "#0d1117", "#40221a", "#ff9a6e"
            self.w8, self.on_w8, self.w8_t, self.w8_d = "#f6bd4b", "#0d1117", "#3a2f17", "#f6c96b"
            self.mj, self.on_mj = "#c99a3c", "#e9edf6"

    @property
    def name(self):
        return "dark" if self.dark else "light"
