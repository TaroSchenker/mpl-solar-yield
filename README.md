# mpl-solar-yield

Institutional Matplotlib visualisations for UK solar PV regional yields, roof azimuth × tilt heatmaps, monthly self-consumption vs export curves, and home battery sizing economics — styled with [SolarGridCheck](https://solargridcheck.co.uk/developers)'s GOV.UK technical palette (`#0b0c0c`, `#ffdd00`, `#1d70b8`, `#00703c`, `#f3f2f1`).

## Installation

```bash
pip install mpl-solar-yield
```

## Plotting Functions

1. **`plot_monthly_generation_curve()`** — Estimated UK monthly solar PV generation split into self-consumed vs exported kWh across any of the 12 UK regions, with optional home battery sizing.
2. **`plot_roof_azimuth_tilt_heatmap()`** — 2D heatmap of effective UK solar yield (`kWh/kWp/yr` and `%` of South 35° peak) across 5 roof orientations (`East` to `West`) and roof tilts (`0°–90°`).
3. **`plot_regional_yield_comparison()`** — Horizontal bar comparison of all 12 UK regions' conservative benchmark yields (`790–985 kWh/kWp/yr`), annual output, benefit (`£/yr`), and indicative payback ranges.
4. **`plot_battery_soc_and_payback()`** — Two-panel home battery comparison across active installed UK residential capacities (`5.0, 8.76, 10.37, 13.5 kWh`, capped `≤15 kWh`), charting solar self-consumption lift alongside indicative annual savings and payback.

## Quick Start

```python
from mpl_solar_yield import (
    plot_battery_soc_and_payback,
    plot_monthly_generation_curve,
    plot_regional_yield_comparison,
    plot_roof_azimuth_tilt_heatmap,
)

fig1, ax1 = plot_monthly_generation_curve("south-west", system_kwp=4.0)
fig2, ax2 = plot_roof_azimuth_tilt_heatmap("london", system_kwp=4.0)
fig3, ax3 = plot_regional_yield_comparison(system_kwp=4.0)
fig4, (ax_l, ax_r) = plot_battery_soc_and_payback(annual_bill_gbp=1400, solar_size_kwp=4.0)
```

Generate all 4 high-DPI PNG examples locally:

```bash
python examples/generate_charts.py examples/
```

## Methodology & `dataAsOf`

- **Yields:** SolarGridCheck conservative UK regional benchmark yields (approx. 6–10% below PVGIS 5.3 city values), compared with PVGIS 5.3 on 11 December 2026.
- **Import tariff:** Ofgem price cap Oct–Dec 2026 (`26.32p/kWh`, 0% VAT, valid to 31 December 2026). Smart EV tariff benchmark `28p` day / `8p` night (June 2026).
- **Export tariff:** Typical SEG export `12p/kWh` (March 2026).
- **Carbon factor:** DESNZ GHG conversion factors 2026 (`0.131 kgCO2e/kWh`, published June 2026).
- **Battery prices checked:** 23 September 2026 (active installed UK residential units only; 0% VAT to March 2027).

## Disclaimer

Indicative estimate only, not a formal quote, live grid capacity check, connection offer, valuation, or financial/tax/legal advice. Battery savings are indicative and do not model seasonal summer surplus curtailment (in summer a battery fills early and the rest is still exported). SolarGridCheck provides an independent online preliminary screen and reference tools — it is not a solar developer, installer, land agent, or financial adviser.

## Licence

MIT License — see `LICENSE`.
