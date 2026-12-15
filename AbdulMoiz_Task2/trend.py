"""The embedded Matplotlib chart uses one point per saved measurement."""

import tkinter as tk

from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
from matplotlib.ticker import MaxNLocator

from storage import Record


class Trend(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg="white")
        self.figure = Figure(figsize=(4, 1.6), dpi=100)
        self.canvas = FigureCanvasTkAgg(self.figure, master=self)
        self.canvas.get_tk_widget().place(relwidth=1, relheight=1)
        self.axes = self.figure.add_axes([0.115, 0.20, 0.835, 0.72])

    def draw(self, records: list[Record], failed=False):
        ax = self.axes
        ax.clear()
        ax.set_axis_on()
        ax.spines[:].set_visible(False)
        ax.tick_params(length=0, pad=8, labelsize=9, colors="#536979")
        ax.set_axisbelow(True)
        ax.yaxis.grid(True, color="#E4ECEF", linewidth=0.9)
        if failed:
            ax.set_axis_off()
            ax.text(0.5, 0.5, "History unavailable", transform=ax.transAxes,
                    ha="center", va="center", color="#536979")
        elif not records:
            ax.set_xticks([])
            ax.set_yticks([])
            for y in (0.07, 0.22, 0.78, 0.93):
                ax.axhline(y, color="#EAF0F2", linestyle="--")
            ax.text(0.5, 0.55, "No measurements yet", transform=ax.transAxes,
                    ha="center", va="center", size=12, weight="bold", color="#324C5D")
            ax.text(0.5, 0.38, "Save a record to start your chart.", transform=ax.transAxes,
                    ha="center", va="center", size=10, color="#536979")
        else:
            values = [float(record.measurement.bmi) for record in records]
            x = range(len(values))
            margin = max(0.5, (max(values) - min(values)) * 0.24)
            bottom = max(0, min(values) - margin)
            ax.set_ylim(bottom, max(values) + margin)
            ax.set_xlim(-0.5, len(values) - 0.5)
            ax.yaxis.set_major_locator(MaxNLocator(nbins=5))
            ax.ticklabel_format(axis="y", useOffset=False)
            ax.fill_between(x, bottom, values, color="#E2F6F1")
            ax.plot(x, values, color="#007D70", linewidth=2.3, marker="o",
                    markersize=7 if len(values) < 45 else 3, markeredgecolor="white")
            ax.scatter(len(values)-1, values[-1], s=65, color="#007D70",
                       edgecolors="white", linewidths=1.5, zorder=3)
            # Equally spaced entries keep multiple readings on one date visible.
            last = len(values) - 1
            same_year = records[0].day.year == records[-1].day.year
            fmt = "%d %b" if same_year else "%d %b %y"
            intervals = min(last, 4 if same_year else 3)
            while intervals > 1 and (last // intervals) / len(values) < (0.17 if same_year else 0.22):
                intervals -= 1
            ticks = [round(i * last / intervals) for i in range(intervals + 1)] if last else [0]
            ax.set_xticks(ticks, [records[i].day.strftime(fmt) for i in ticks])
        self.canvas.draw_idle()
