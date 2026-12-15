"""SolarGridCheck GOV.UK institutional technical palette & Matplotlib styling helpers."""

from __future__ import annotations

from typing import Dict

from matplotlib.axes import Axes
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.figure import Figure

PALETTE: Dict[str, str] = {
    "black": "#0b0c0c",
    "dark_grey": "#505a5f",
    "mid_grey": "#b1b4b6",
    "light_grey": "#f3f2f1",
    "white": "#ffffff",
    "blue": "#1d70b8",
    "blue_dark": "#003078",
    "blue_light": "#5694ca",
    "green": "#00703c",
    "green_dark": "#005a30",
    "green_light": "#53a374",
    "yellow": "#ffdd00",
    "red": "#d4351c",
}


def solar_yield_colormap() -> LinearSegmentedColormap:
    """Institutional GOV.UK sequential luminance colormap for solar yield heatmaps."""
    return LinearSegmentedColormap.from_list(
        "solargridcheck_yield",
        [
            (0.00, "#f3f2f1"),
            (0.28, "#b8d4ea"),
            (0.58, "#1d70b8"),
            (0.84, "#00703c"),
            (1.00, "#0b4f2a"),
        ],
    )


def apply_institutional_axes(ax: Axes, *, grid_axis: str = "y") -> None:
    """Style a Matplotlib Axes in SolarGridCheck's clean GOV.UK institutional register."""
    ax.set_facecolor(PALETTE["white"])
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color(PALETTE["black"])
    ax.spines["bottom"].set_color(PALETTE["black"])
    ax.spines["left"].set_linewidth(0.9)
    ax.spines["bottom"].set_linewidth(0.9)
    ax.tick_params(colors=PALETTE["black"], labelsize=9.5, length=4, width=0.8)
    ax.xaxis.label.set_color(PALETTE["black"])
    ax.yaxis.label.set_color(PALETTE["black"])
    if grid_axis in ("x", "y", "both"):
        ax.grid(axis=grid_axis, color=PALETTE["mid_grey"], linestyle="--", linewidth=0.6, alpha=0.55)
        ax.set_axisbelow(True)


def add_header_and_footer(
    fig: Figure,
    *,
    title: str,
    subtitle: str,
    footer: str,
    accent_bar: bool = True,
) -> None:
    """Add SolarGridCheck's crisp yellow-accent header and disclaimer footer."""
    fig.patch.set_facecolor(PALETTE["white"])
    if accent_bar:
        # Thin institutional yellow + black rule at top margin
        fig.lines.append(
            fig.add_artist(
                __import__("matplotlib.lines", fromlist=["Line2D"]).Line2D(
                    [0.04, 0.96],
                    [0.975, 0.975],
                    transform=fig.transFigure,
                    color=PALETTE["black"],
                    linewidth=2.5,
                )
            )
        )
        fig.lines.append(
            fig.add_artist(
                __import__("matplotlib.lines", fromlist=["Line2D"]).Line2D(
                    [0.04, 0.16],
                    [0.975, 0.975],
                    transform=fig.transFigure,
                    color=PALETTE["yellow"],
                    linewidth=2.5,
                )
            )
        )
    fig.text(
        0.04,
        0.945,
        title,
        fontsize=13.5,
        fontweight="bold",
        color=PALETTE["black"],
        ha="left",
        va="top",
    )
    fig.text(
        0.04,
        0.902,
        subtitle,
        fontsize=9.5,
        color=PALETTE["dark_grey"],
        ha="left",
        va="top",
    )
    fig.text(
        0.04,
        0.016,
        footer,
        fontsize=7.6,
        color=PALETTE["dark_grey"],
        ha="left",
        va="bottom",
        linespacing=1.35,
    )
