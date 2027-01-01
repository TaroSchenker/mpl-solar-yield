"""Domain Matplotlib plotting functions for UK solar PV and home battery analysis."""

from __future__ import annotations

from datetime import datetime
from typing import Optional, Sequence, Tuple

import matplotlib.pyplot as plt
from matplotlib.axes import Axes
from matplotlib.figure import Figure
from matplotlib.patches import Patch

from .model import (
    DOMESTIC_SELF_USE_SHARE,
    ESTIMATE_DISCLAIMER,
    ORIENTATION_LABELS,
    ORIENTATION_ORDER,
    STANDARD_BATTERY_CAPACITIES_KWH,
    UK_MONTH_LABELS,
    UK_MONTHLY_GENERATION_WEIGHTS,
    UK_SOLAR_REGIONS,
    YIELD_SOURCE_LABEL,
    estimate_battery_sizing_options,
    estimate_solar_yield,
    get_effective_orientation_factor,
    get_pitch_factor,
    js_round,
    resolve_region,
    resolve_sizing_tariff,
)
from .style import PALETTE, add_header_and_footer, apply_institutional_axes, solar_yield_colormap

CREDIT = "Contains Ofgem and DESNZ information © Crown copyright, Open Government Licence v3.0."


def _footer(*lines: Optional[str]) -> str:
    return "\n".join(
        [
            f"Source: {YIELD_SOURCE_LABEL} (solargridcheck.co.uk).",
            *(line for line in lines if line),
            f"{ESTIMATE_DISCLAIMER} {CREDIT}",
        ]
    )


def plot_monthly_generation_curve(
    region: str = "south-west",
    *,
    system_kwp: float = 4.0,
    orientation: str = "south",
    pitch_deg: float = 35.0,
    battery_kwh: float = 0.0,
    ax: Optional[Axes] = None,
    now: Optional[datetime] = None,
) -> Tuple[Figure, Axes]:
    """Plot estimated UK monthly solar PV generation split by self-consumption vs export."""
    est = estimate_solar_yield(
        region,
        system_kwp=system_kwp,
        orientation=orientation,
        pitch_deg=pitch_deg,
        battery_kwh=battery_kwh,
        now=now,
    )
    annual_kwh = int(est["estimated_annual_kwh"])
    self_frac = float(est["self_consumption_percent"]) / 100.0

    monthly_total = [annual_kwh * w for w in UK_MONTHLY_GENERATION_WEIGHTS]
    monthly_self = [m * self_frac for m in monthly_total]
    monthly_export = [m - s for m, s in zip(monthly_total, monthly_self)]

    owned_fig = ax is None
    if ax is None:
        fig, ax = plt.subplots(figsize=(10.5, 6.2), dpi=160)
        fig.subplots_adjust(left=0.09, right=0.96, top=0.81, bottom=0.19)
    else:
        fig = ax.figure

    x = list(range(len(UK_MONTH_LABELS)))
    width = 0.66
    ax.bar(
        x,
        monthly_self,
        width=width,
        color=PALETTE["green"],
        edgecolor=PALETTE["black"],
        linewidth=0.5,
        label=f"Self-consumed ({est['self_consumption_percent']}% · {est['self_consumed_kwh']:,} kWh/yr)",
    )
    ax.bar(
        x,
        monthly_export,
        width=width,
        bottom=monthly_self,
        color=PALETTE["blue"],
        edgecolor=PALETTE["black"],
        linewidth=0.5,
        label=f"Exported to grid ({100 - int(est['self_consumption_percent'])}% · {est['exported_kwh']:,} kWh/yr)",
    )

    peak_month = max(monthly_total)
    ax.set_ylim(0, peak_month * 1.24)
    for idx, total in enumerate(monthly_total):
        ax.text(
            idx,
            total + peak_month * 0.025,
            f"{js_round(total)}",
            ha="center",
            va="bottom",
            fontsize=8.3,
            fontweight="bold",
            color=PALETTE["black"],
        )

    ax.set_xticks(x)
    ax.set_xticklabels(UK_MONTH_LABELS)
    ax.set_ylabel("Estimated monthly generation (kWh)", fontsize=10, fontweight="bold")
    ax.set_xlabel("Month (indicative UK northern-latitude seasonal profile)", fontsize=9.5, labelpad=6)
    apply_institutional_axes(ax, grid_axis="y")

    ax.legend(
        loc="upper right",
        frameon=True,
        facecolor=PALETTE["light_grey"],
        edgecolor=PALETTE["mid_grey"],
        fontsize=8.8,
    )

    bat_note = f" + {battery_kwh:g} kWh battery" if battery_kwh > 0 else " (solar only)"
    benefit = est["total_annual_benefit_gbp"]
    summary_box = (
        f"Annual generation: {annual_kwh:,} kWh  |  "
        + (f"Benefit: £{benefit:,}/yr  |  " if benefit is not None else "")
        +         f"CO2 offset: {int(est['estimated_co2_saved_kg']):,} kg/yr"
    )
    ax.text(
        0.015,
        0.955,
        summary_box,
        transform=ax.transAxes,
        fontsize=8.6,
        fontweight="bold",
        color=PALETTE["black"],
        va="top",
        ha="left",
        bbox={"boxstyle": "square,pad=0.38", "facecolor": PALETTE["light_grey"], "edgecolor": PALETTE["mid_grey"]},
    )

    if owned_fig:
        add_header_and_footer(
            fig,
            title=f"UK Monthly Solar PV Generation & Export Curve — {est['region']}",
            subtitle=(
                f"{system_kwp:g} kWp array{bat_note} · {ORIENTATION_LABELS[str(est['orientation'])]}-facing · "
                f"{pitch_deg:g}° pitch · Specific yield {est['specific_yield_kwh_per_kwp']} kWh/kWp/yr"
            ),
            footer=_footer(est["tariff_basis"] or est["financials_unavailable"]),
        )
    return fig, ax


def plot_roof_azimuth_tilt_heatmap(
    region: str = "london",
    *,
    system_kwp: float = 4.0,
    pitches_deg: Sequence[float] = (0, 10, 20, 30, 35, 40, 45, 50, 60, 75, 90),
    ax: Optional[Axes] = None,
) -> Tuple[Figure, Axes]:
    """Plot a 2D heatmap of UK roof orientation × tilt effective specific yield (kWh/kWp/yr)."""
    reg = resolve_region(region)
    pitch_list = [float(p) for p in pitches_deg]
    matrix = []
    for orient in ORIENTATION_ORDER:
        row = []
        for pitch in pitch_list:
            o_fac = get_effective_orientation_factor(orient, pitch)
            p_fac = get_pitch_factor(pitch)
            row.append(js_round(reg.base_yield_kwh_per_kwp * o_fac * p_fac))
        matrix.append(row)

    owned_fig = ax is None
    if ax is None:
        fig, ax = plt.subplots(figsize=(11.2, 5.8), dpi=160)
        fig.subplots_adjust(left=0.12, right=0.88, top=0.80, bottom=0.18)
    else:
        fig = ax.figure

    vmin = min(min(r) for r in matrix)
    vmax = max(max(r) for r in matrix)
    cmap = solar_yield_colormap()
    im = ax.imshow(matrix, cmap=cmap, aspect="auto", vmin=vmin * 0.97, vmax=vmax)

    ax.set_xticks(range(len(pitch_list)))
    ax.set_xticklabels([f"{int(p)}°" for p in pitch_list], fontsize=9.2)
    ax.set_yticks(range(len(ORIENTATION_ORDER)))
    ax.set_yticklabels([ORIENTATION_LABELS[o] for o in ORIENTATION_ORDER], fontsize=9.5, fontweight="bold")
    ax.set_xlabel("Roof pitch (degrees from horizontal)", fontsize=10, fontweight="bold", labelpad=7)
    ax.set_ylabel("Roof orientation", fontsize=10, fontweight="bold", labelpad=7)

    # Grid lines between cells for clean GOV.UK tabular legibility
    ax.set_xticks([i - 0.5 for i in range(1, len(pitch_list))], minor=True)
    ax.set_yticks([i - 0.5 for i in range(1, len(ORIENTATION_ORDER))], minor=True)
    ax.grid(which="minor", color=PALETTE["white"], linestyle="-", linewidth=1.4)
    ax.tick_params(which="minor", length=0)

    mid_threshold = vmin + (vmax - vmin) * 0.52
    for row_idx, row in enumerate(matrix):
        for col_idx, val in enumerate(row):
            pct = js_round((val / reg.base_yield_kwh_per_kwp) * 100.0)
            txt_color = PALETTE["white"] if val >= mid_threshold else PALETTE["black"]
            ax.text(
                col_idx,
                row_idx,
                f"{val}\n({pct}%)",
                ha="center",
                va="center",
                fontsize=8.0,
                fontweight="bold" if pct == 100 else "normal",
                color=txt_color,
            )

    cbar = fig.colorbar(im, ax=ax, fraction=0.032, pad=0.025)
    cbar.set_label("Effective yield (kWh/kWp/yr)", fontsize=9.5, fontweight="bold", color=PALETTE["black"])
    cbar.ax.tick_params(labelsize=8.8, colors=PALETTE["black"])

    if owned_fig:
        add_header_and_footer(
            fig,
            title=f"UK Roof Orientation × Tilt Effective Solar Yield Heatmap — {reg.name}",
            subtitle=(
                f"Base South 35° benchmark: {reg.base_yield_kwh_per_kwp} kWh/kWp/yr "
                f"({js_round(reg.base_yield_kwh_per_kwp * system_kwp):,} kWh/yr for {system_kwp:g} kWp) · "
                "Cell shows kWh/kWp/yr and % of optimal South 35°"
            ),
            footer=_footer(),
        )
    return fig, ax


def plot_regional_yield_comparison(
    *,
    system_kwp: float = 4.0,
    orientation: str = "south",
    pitch_deg: float = 35.0,
    ax: Optional[Axes] = None,
    now: Optional[datetime] = None,
) -> Tuple[Figure, Axes]:
    """Plot all 12 UK regions' conservative benchmark yields and indicative domestic payback ranges."""
    rows = [
        estimate_solar_yield(
            r.slug,
            system_kwp=system_kwp,
            orientation=orientation,
            pitch_deg=pitch_deg,
            battery_kwh=0.0,
            now=now,
        )
        for r in UK_SOLAR_REGIONS
    ]
    # Ascending order so highest-yield region sits cleanly at the top of barh
    rows_asc = list(reversed(rows))
    names = [str(r["region"]) for r in rows_asc]
    yields = [int(r["specific_yield_kwh_per_kwp"]) for r in rows_asc]

    owned_fig = ax is None
    if ax is None:
        fig, ax = plt.subplots(figsize=(11.6, 7.1), dpi=160)
        fig.subplots_adjust(left=0.155, right=0.96, top=0.79, bottom=0.175)
    else:
        fig = ax.figure

    y = list(range(len(names)))
    max_y = max(yields)
    bar_colors = [
        PALETTE["green"] if val >= 940 else (PALETTE["blue"] if val >= 865 else PALETTE["dark_grey"])
        for val in yields
    ]
    ax.barh(y, yields, height=0.66, color=bar_colors, edgecolor=PALETTE["black"], linewidth=0.5)

    ax.set_xlim(0, max_y * 1.72)
    for idx, row in enumerate(rows_asc):
        val = int(row["specific_yield_kwh_per_kwp"])
        label = (
            f" {val} kWh/kWp  ·  {int(row['estimated_annual_kwh']):,} kWh/yr  ·  "
            + (
                "no money figures"
                if row["financials_unavailable"]
                else f"£{row['total_annual_benefit_gbp']}/yr  ·  "
                f"payback {row['payback_min_years']:.1f}–{row['payback_max_years']:.1f} yrs"
            )
        )
        ax.text(
            val + max_y * 0.012,
            idx,
            label,
            va="center",
            ha="left",
            fontsize=8.2,
            color=PALETTE["black"],
        )

    ax.set_yticks(y)
    ax.set_yticklabels(names, fontsize=9.5, fontweight="bold")
    ax.set_xlabel("Specific annual yield (kWh/kWp/yr)", fontsize=10, fontweight="bold", labelpad=6)
    apply_institutional_axes(ax, grid_axis="x")

    legend_handles = [
        Patch(facecolor=PALETTE["green"], edgecolor=PALETTE["black"], linewidth=0.5, label="High yield (≥ 940 kWh/kWp)"),
        Patch(facecolor=PALETTE["blue"], edgecolor=PALETTE["black"], linewidth=0.5, label="Mid yield (865–939 kWh/kWp)"),
        Patch(facecolor=PALETTE["dark_grey"], edgecolor=PALETTE["black"], linewidth=0.5, label="Northern / Scottish (< 865 kWh/kWp)"),
    ]
    ax.legend(
        handles=legend_handles,
        loc="lower left",
        bbox_to_anchor=(0.0, 1.015),
        ncol=3,
        frameon=True,
        facecolor=PALETTE["light_grey"],
        edgecolor=PALETTE["mid_grey"],
        fontsize=8.3,
    )

    if owned_fig:
        basis = next((str(r["tariff_basis"]) for r in rows if r["tariff_basis"]), None)
        notes = list(dict.fromkeys(str(r["financials_unavailable"]) for r in rows if r["financials_unavailable"]))
        add_header_and_footer(
            fig,
            title="UK Regional Solar PV Benchmark Yields & Indicative Payback (All 12 Regions)",
            subtitle=(
                f"{system_kwp:g} kWp solar-only array · {ORIENTATION_LABELS[orientation.strip().lower()]}-facing · "
                f"{pitch_deg:g}° pitch · {rows[0]['self_consumption_percent']}% self-consumption"
            ),
            footer=_footer(basis, *notes),
        )
    return fig, ax


def plot_battery_soc_and_payback(
    *,
    annual_bill_gbp: float = 1400.0,
    solar_size_kwp: float = 4.0,
    tariff_type: Optional[str] = None,
    peak_rate_gbp_per_kwh: Optional[float] = None,
    off_peak_rate_gbp_per_kwh: Optional[float] = None,
    has_solar: bool = True,
    capacities_kwh: Tuple[float, ...] = STANDARD_BATTERY_CAPACITIES_KWH,
    now: Optional[datetime] = None,
) -> Tuple[Figure, Tuple[Axes, Axes]]:
    """Plot home battery self-consumption lift and annual savings / payback across installed UK capacities.

    Give the home's own day and night rates in GBP per kWh. Without them the Ofgem price cap is used.
    """
    options = estimate_battery_sizing_options(
        annual_bill_gbp=annual_bill_gbp,
        has_solar=has_solar,
        solar_size_kwp=solar_size_kwp,
        tariff_type=tariff_type,
        peak_rate_gbp_per_kwh=peak_rate_gbp_per_kwh,
        off_peak_rate_gbp_per_kwh=off_peak_rate_gbp_per_kwh,
        capacities_kwh=capacities_kwh,
        now=now,
    )
    tariff = resolve_sizing_tariff(tariff_type, peak_rate_gbp_per_kwh, off_peak_rate_gbp_per_kwh, now)

    fig, (ax_left, ax_right) = plt.subplots(1, 2, figsize=(12.6, 6.5), dpi=160)
    fig.subplots_adjust(left=0.07, right=0.96, top=0.79, bottom=0.23, wspace=0.24)

    # Left panel: Solar self-consumption lift (Solar-only baseline + 4 standard battery sizes)
    base_pct = js_round(DOMESTIC_SELF_USE_SHARE * 100.0) if has_solar and solar_size_kwp > 0 else 0
    left_labels = ["Solar\nonly\n(0 kWh)"] + [str(o["short_label"]) for o in options]
    left_vals = [base_pct] + [int(o["self_consumption_percent"]) for o in options]
    left_colors = [PALETTE["mid_grey"]] + [PALETTE["green"] for _ in options]
    lx = list(range(len(left_labels)))

    ax_left.bar(lx, left_vals, width=0.58, color=left_colors, edgecolor=PALETTE["black"], linewidth=0.5)
    ax_left.set_ylim(0, 114)
    ax_left.set_xticks(lx)
    ax_left.set_xticklabels(left_labels, fontsize=8.1)
    ax_left.set_ylabel("Solar self-consumption (%)", fontsize=9.8, fontweight="bold")
    ax_left.set_title("A. Solar Self-Consumption Lift", fontsize=10.8, fontweight="bold", color=PALETTE["black"], pad=10)
    apply_institutional_axes(ax_left, grid_axis="y")
    for idx, val in enumerate(left_vals):
        ax_left.text(idx, val + 2.5, f"{val}%", ha="center", va="bottom", fontsize=8.8, fontweight="bold", color=PALETTE["black"])

    # Right panel: Annual savings (£/yr) + installed midpoint cost & payback annotation
    right_labels = [str(o["short_label"]) for o in options]
    savings = [int(o["annual_savings_gbp"]) for o in options]
    rx = list(range(len(right_labels)))
    max_sav = max(savings, default=0) or 100

    bars = ax_right.bar(rx, savings, width=0.54, color=PALETTE["blue"], edgecolor=PALETTE["black"], linewidth=0.5)
    # Highlight lowest payback option with GOV.UK Green
    valid_pbs = [(i, o["payback_years"]) for i, o in enumerate(options) if o["payback_years"] is not None]
    if valid_pbs:
        best_idx = min(valid_pbs, key=lambda pair: float(pair[1]))[0]
        bars[best_idx].set_facecolor(PALETTE["green"])

    ax_right.set_ylim(0, max_sav * 1.32)
    ax_right.set_xticks(rx)
    ax_right.set_xticklabels(right_labels, fontsize=8.2)
    ax_right.set_ylabel("Indicative annual battery savings (£/yr)", fontsize=9.8, fontweight="bold")
    ax_right.set_title("B. Annual Savings & Indicative Payback", fontsize=10.8, fontweight="bold", color=PALETTE["black"], pad=10)
    apply_institutional_axes(ax_right, grid_axis="y")

    for idx, opt in enumerate(options):
        sav = int(opt["annual_savings_gbp"])
        pb = opt["payback_years"]
        pb_txt = f"{pb:.1f} yrs" if pb is not None else ">15 yrs"
        cost_mid = int(round(float(opt["avg_cost_gbp"])))
        ax_right.text(
            idx,
            sav + max_sav * 0.03,
            f"£{sav}/yr\n({pb_txt})\n~£{cost_mid:,}",
            ha="center",
            va="bottom",
            fontsize=8.0,
            fontweight="bold",
            color=PALETTE["black"],
        )

    add_header_and_footer(
        fig,
        title="UK Home Battery Capacity Comparison — Self-Consumption Lift & Savings",
        subtitle=(
            f"£{int(round(annual_bill_gbp)):,}/yr electricity bill · "
            f"{f'{solar_size_kwp:g} kWp solar PV' if has_solar else 'no solar PV'} · "
            f"{tariff.label} · One installed unit"
        ),
        footer=(
            "Battery prices: SolarGridCheck's own ranges, checked 23 Sep 2026 (0% VAT to Mar 2027), not quotes. "
            "90% round-trip efficiency, 330 cycles/yr. Export 13p/kWh, Ofgem's average SEG payment. (solargridcheck.co.uk)\n"
            + (f"{tariff.note} " if tariff.note else "")
            + f"{ESTIMATE_DISCLAIMER} Does not model summer surplus curtailment.\n{CREDIT}"
        ),
    )
    return fig, (ax_left, ax_right)
