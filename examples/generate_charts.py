#!/usr/bin/env python3
"""Generate all 4 high-DPI example PNG charts for mpl-solar-yield."""

from __future__ import annotations

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from mpl_solar_yield import (  # noqa: E402
    plot_battery_soc_and_payback,
    plot_monthly_generation_curve,
    plot_regional_yield_comparison,
    plot_roof_azimuth_tilt_heatmap,
)


def main() -> int:
    out_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "examples"
    out_dir.mkdir(parents=True, exist_ok=True)

    charts = [
        (
            "monthly_generation_curve.png",
            plot_monthly_generation_curve("south-west", system_kwp=4.0, orientation="south", pitch_deg=35.0, battery_kwh=0.0)[0],
        ),
        (
            "roof_azimuth_tilt_heatmap.png",
            plot_roof_azimuth_tilt_heatmap("london", system_kwp=4.0)[0],
        ),
        (
            "regional_yield_comparison.png",
            plot_regional_yield_comparison(system_kwp=4.0, orientation="south", pitch_deg=35.0)[0],
        ),
        (
            "battery_soc_and_payback.png",
            plot_battery_soc_and_payback(annual_bill_gbp=1400.0, solar_size_kwp=4.0, peak_rate_gbp_per_kwh=0.30, off_peak_rate_gbp_per_kwh=0.08)[0],
        ),
    ]

    for filename, fig in charts:
        dest = out_dir / filename
        fig.savefig(dest, dpi=180)
        plt.close(fig)
        print(f"Wrote {dest} ({dest.stat().st_size:,} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
