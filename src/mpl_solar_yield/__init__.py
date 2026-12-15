"""mpl-solar-yield: Institutional Matplotlib visualisations for UK solar PV & home batteries."""

from .model import (
    CO2_KG_PER_KWH,
    DATA_AS_OF,
    ESTIMATE_DISCLAIMER,
    INSTALLED_BATTERIES,
    STANDARD_BATTERY_CAPACITIES_KWH,
    UK_SOLAR_REGIONS,
    YIELD_SOURCE_LABEL,
    estimate_battery_sizing_options,
    estimate_solar_yield,
)
from .plots import (
    plot_battery_soc_and_payback,
    plot_monthly_generation_curve,
    plot_regional_yield_comparison,
    plot_roof_azimuth_tilt_heatmap,
)
from .style import PALETTE, solar_yield_colormap

__version__ = "1.0.0"

__all__ = [
    "__version__",
    "CO2_KG_PER_KWH",
    "DATA_AS_OF",
    "ESTIMATE_DISCLAIMER",
    "INSTALLED_BATTERIES",
    "PALETTE",
    "STANDARD_BATTERY_CAPACITIES_KWH",
    "UK_SOLAR_REGIONS",
    "YIELD_SOURCE_LABEL",
    "estimate_battery_sizing_options",
    "estimate_solar_yield",
    "plot_battery_soc_and_payback",
    "plot_monthly_generation_curve",
    "plot_regional_yield_comparison",
    "plot_roof_azimuth_tilt_heatmap",
    "solar_yield_colormap",
]
