"""Deterministic UK solar PV & home battery reference model for mpl-solar-yield.

Mirrors SolarGridCheck's first-party UK solar and home battery calculations
(https://solargridcheck.co.uk/developers) with exact arithmetic parity.
Active installed UK residential batteries only (zero portable or discontinued units).
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import datetime
from numbers import Real
from typing import Dict, List, Optional, Tuple

from .tariffs import (
    NI_FINANCIALS_UNAVAILABLE,
    SEG_AVERAGE_EXPORT_RATE,
    SEG_EXPORT_LABEL,
    TARIFF_PERIOD_UNAVAILABLE,
    import_cap_at,
    import_tariff_label,
)

YIELD_SOURCE_LABEL: str = (
    "SolarGridCheck conservative UK regional benchmark yields "
    "(approx. 6–10% below PVGIS 5.3 city values)"
)

ESTIMATE_DISCLAIMER: str = (
    "Indicative estimate only, not a formal quote, live grid capacity check, or financial advice."
)

DATA_AS_OF: Dict[str, str] = {
    "segExport": SEG_EXPORT_LABEL,
    "batteryPricesChecked": "23 September 2026",
    "carbonFactor": "DESNZ GHG conversion factors 2026 (published June 2026)",
    "regionalYields": "SolarGridCheck regional benchmark yields, compared with PVGIS 5.3 on 11 December 2026",
}

CO2_KG_PER_KWH: float = 0.131
DOMESTIC_SELF_USE_SHARE: float = 0.35
DOMESTIC_COST_PER_KWP_LOW: int = 1250
DOMESTIC_COST_PER_KWP_HIGH: int = 1650

COMMERCIAL_THRESHOLD_KWP: float = 15.0
COMMERCIAL_IMPORT_RATE: float = 0.25
COMMERCIAL_EXPORT_RATE: float = 0.05
COMMERCIAL_SELF_USE_SHARE: float = 0.75
COMMERCIAL_COST_PER_KWP_LOW: int = 850
COMMERCIAL_COST_PER_KWP_HIGH: int = 1100

ROUND_TRIP_EFFICIENCY: float = 0.9
EFFECTIVE_CYCLES_PER_YEAR: int = 330
TEN_YEAR_DEGRADATION_FACTOR: float = 0.9
MAX_SENSIBLE_PAYBACK_YEARS: float = 15.0
MAX_SIZING_BATTERY_KWH: float = 15.0
GB_CENTRAL_SOLAR_GEN_PER_KW: float = 900.0

# Typical UK northern-latitude (~51-55N) monthly solar generation shares (sum == 1.000)
UK_MONTH_LABELS: Tuple[str, ...] = (
    "Jan", "Feb", "Mar", "Apr", "May", "Jun",
    "Jul", "Aug", "Sep", "Oct", "Nov", "Dec",
)
UK_MONTHLY_GENERATION_WEIGHTS: Tuple[float, ...] = (
    0.028, 0.046, 0.082, 0.109, 0.136, 0.143,
    0.138, 0.120, 0.088, 0.057, 0.032, 0.021,
)

ORIENTATION_ORDER: Tuple[str, ...] = ("east", "southeast", "south", "southwest", "west")
ORIENTATION_LABELS: Dict[str, str] = {
    "east": "East",
    "southeast": "South-East",
    "south": "South",
    "southwest": "South-West",
    "west": "West",
}
ORIENTATION_FACTORS: Dict[str, float] = {
    "south": 1.0,
    "southeast": 0.95,
    "southwest": 0.95,
    "east": 0.81,
    "west": 0.81,
}

PITCH_CURVE: Tuple[Tuple[float, float], ...] = (
    (0.0, 0.86),
    (10.0, 0.92),
    (20.0, 0.97),
    (30.0, 1.0),
    (35.0, 1.0),
    (40.0, 1.0),
    (45.0, 0.99),
    (50.0, 0.97),
    (60.0, 0.93),
    (75.0, 0.82),
    (90.0, 0.68),
)


@dataclass(frozen=True)
class UkSolarRegion:
    slug: str
    name: str
    base_yield_kwh_per_kwp: int


UK_SOLAR_REGIONS: Tuple[UkSolarRegion, ...] = (
    UkSolarRegion("south-west", "South West", 985),
    UkSolarRegion("south-east", "South East", 965),
    UkSolarRegion("london", "London", 950),
    UkSolarRegion("east-of-england", "East of England", 940),
    UkSolarRegion("wales", "Wales", 905),
    UkSolarRegion("west-midlands", "West Midlands", 900),
    UkSolarRegion("east-midlands", "East Midlands", 900),
    UkSolarRegion("yorkshire", "Yorkshire", 865),
    UkSolarRegion("north-west", "North West", 850),
    UkSolarRegion("north-east", "North East", 845),
    UkSolarRegion("northern-ireland", "Northern Ireland", 830),
    UkSolarRegion("scotland", "Scotland", 790),
)

REGION_LOOKUP: Dict[str, UkSolarRegion] = {}
for _r in UK_SOLAR_REGIONS:
    REGION_LOOKUP[_r.slug] = _r
    REGION_LOOKUP[_r.name.lower()] = _r
    REGION_LOOKUP[_r.slug.replace("-", "_")] = _r


TARIFF_KEYS: Tuple[str, ...] = ("smart_ev", "standard_variable", "fixed", "no_direct_debit")


@dataclass(frozen=True)
class TariffProfile:
    label: str
    peak: float
    off_peak: Optional[float]
    note: Optional[str] = None


@dataclass(frozen=True)
class InstalledBattery:
    name: str
    short_label: str
    brand: str
    usable_kwh: float
    cost_low_gbp: int
    cost_high_gbp: int


# Installed active UK residential batteries only
INSTALLED_BATTERIES: Tuple[InstalledBattery, ...] = (
    InstalledBattery("Tesla Powerwall 3", "Tesla\nPowerwall 3\n(13.5 kWh)", "Tesla", 13.5, 7400, 11000),
    InstalledBattery("Myenergi Libbi 5 kWh", "Myenergi\nLibbi\n(5.0 kWh)", "Myenergi", 5.0, 4250, 5550),
    InstalledBattery("Sunsynk 5.12 kWh", "Sunsynk\n5.12\n(5.12 kWh)", "Sunsynk", 5.12, 3700, 4300),
    InstalledBattery("Fox ESS EP12 11.52 kWh", "Fox ESS\nEP12\n(10.37 kWh)", "Fox ESS", 10.37, 4400, 5750),
    InstalledBattery("Sigenergy SigenStor 9 kWh", "Sigenergy\nSigenStor\n(8.76 kWh)", "Sigenergy", 8.76, 5700, 7000),
    InstalledBattery("BYD Battery-Box HVS 5.1", "BYD\nHVS 5.1\n(5.12 kWh)", "BYD", 5.12, 5000, 7500),
)

STANDARD_BATTERY_CAPACITIES_KWH: Tuple[float, ...] = (5.0, 8.76, 10.37, 13.5)


def js_round(value: float) -> int:
    return int(math.floor(value + 0.5))


def js_round_decimals(value: float, decimals: int) -> float:
    scale = 10 ** decimals
    return js_round(value * scale) / scale


def resolve_region(region: str) -> UkSolarRegion:
    key = region.strip().lower()
    if key in REGION_LOOKUP:
        return REGION_LOOKUP[key]
    raise ValueError(
        f"Unknown UK region '{region}'. Supported slugs: {', '.join(r.slug for r in UK_SOLAR_REGIONS)}."
    )


def get_pitch_factor(pitch_deg: float) -> float:
    clamped = max(0.0, min(90.0, float(pitch_deg)))
    for i in range(len(PITCH_CURVE) - 1):
        p0, f0 = PITCH_CURVE[i]
        p1, f1 = PITCH_CURVE[i + 1]
        if p0 <= clamped <= p1:
            t = (clamped - p0) / (p1 - p0)
            return js_round_decimals(f0 + t * (f1 - f0), 3)
    return 1.0


def get_effective_orientation_factor(orientation: str, pitch_deg: float) -> float:
    key = orientation.strip().lower()
    if key not in ORIENTATION_FACTORS:
        raise ValueError(f"Unsupported orientation '{orientation}'. Expected one of {ORIENTATION_ORDER}.")
    base = ORIENTATION_FACTORS[key]
    if pitch_deg >= 35.0:
        return base
    blend = max(0.0, float(pitch_deg)) / 35.0
    return js_round_decimals(1.0 - (1.0 - base) * blend, 3)


def find_nearest_battery(battery_kwh: float) -> InstalledBattery:
    return min(INSTALLED_BATTERIES, key=lambda b: abs(b.usable_kwh - battery_kwh))


def _number(name: str, value: object, low: float, high: float) -> float:
    if isinstance(value, bool) or not isinstance(value, Real) or not low <= value <= high:
        raise ValueError(f"{name} must be between {low:g} and {high:g}.")
    return float(value)


def estimate_solar_yield(
    region: str = "south-west",
    *,
    system_kwp: float = 4.0,
    orientation: str = "south",
    pitch_deg: float = 35.0,
    battery_kwh: float = 0.0,
    now: Optional[datetime] = None,
) -> Dict[str, object]:
    """Compute annual UK solar PV yield, bill savings, SEG export, CO2, and payback.

    Domestic savings use the Ofgem price cap for `now` (default: today). Money fields are None, and
    `financials_unavailable` gives the reason, for Northern Ireland and when no cap rate is bundled.
    """
    system_kwp = math.floor(_number("system_kwp", system_kwp, 0.5, 1000) * 100 + 0.5) / 100
    pitch_deg = _number("pitch_deg", pitch_deg, 0, 90)
    battery_kwh = _number("battery_kwh", battery_kwh, 0, 100)
    if 0.0 < battery_kwh < 1.0:
        raise ValueError("battery_kwh must be 0 or between 1 and 100.")

    reg = resolve_region(region)
    o_fac = get_effective_orientation_factor(orientation, pitch_deg)
    p_fac = get_pitch_factor(pitch_deg)
    spec_yield = js_round(reg.base_yield_kwh_per_kwp * o_fac * p_fac)
    annual_kwh = js_round(system_kwp * reg.base_yield_kwh_per_kwp * o_fac * p_fac)

    is_comm = system_kwp >= COMMERCIAL_THRESHOLD_KWP
    self_share = COMMERCIAL_SELF_USE_SHARE if is_comm else DOMESTIC_SELF_USE_SHARE
    cap = import_cap_at(now)
    unavailable: Optional[str] = None
    tariff_basis: Optional[str] = None
    imp_rate = exp_rate = 0.0
    if reg.slug == "northern-ireland":
        unavailable = NI_FINANCIALS_UNAVAILABLE["message"]
    elif is_comm:
        imp_rate, exp_rate = COMMERCIAL_IMPORT_RATE, COMMERCIAL_EXPORT_RATE
        tariff_basis = "Commercial import 25p/kWh and export 5p/kWh: SolarGridCheck's own assumptions"
    elif cap is None:
        unavailable = TARIFF_PERIOD_UNAVAILABLE["message"]
    else:
        imp_rate, exp_rate = cap.gbp_per_kwh, SEG_AVERAGE_EXPORT_RATE
        tariff_basis = f"{import_tariff_label(cap)}; SEG export 13p/kWh (Ofgem average payment)"
    cost_lo = js_round(system_kwp * (COMMERCIAL_COST_PER_KWP_LOW if is_comm else DOMESTIC_COST_PER_KWP_LOW))
    cost_hi = js_round(system_kwp * (COMMERCIAL_COST_PER_KWP_HIGH if is_comm else DOMESTIC_COST_PER_KWP_HIGH))

    base_self = annual_kwh * self_share
    base_exp = annual_kwh - base_self

    if battery_kwh == 0.0:
        self_kwh = base_self
        exp_kwh = base_exp
        comb_lo, comb_hi = cost_lo, cost_hi
    else:
        charged = min(battery_kwh * EFFECTIVE_CYCLES_PER_YEAR, base_exp)
        delivered = charged * ROUND_TRIP_EFFICIENCY
        self_kwh = base_self + delivered
        exp_kwh = max(0.0, base_exp - charged)
        ref = find_nearest_battery(battery_kwh)
        if battery_kwh <= 15.0:
            bat_lo, bat_hi = ref.cost_low_gbp, ref.cost_high_gbp
        else:
            scale = battery_kwh / ref.usable_kwh
            bat_lo = js_round(ref.cost_low_gbp * scale)
            bat_hi = js_round(ref.cost_high_gbp * scale)
        comb_lo, comb_hi = cost_lo + bat_lo, cost_hi + bat_hi

    bill_gbp = js_round(self_kwh * imp_rate)
    seg_gbp = js_round(exp_kwh * exp_rate)
    total_gbp = js_round(self_kwh * imp_rate + exp_kwh * exp_rate)
    co2_kg = js_round(annual_kwh * CO2_KG_PER_KWH)
    self_pct = min(100, js_round((self_kwh / annual_kwh) * 100.0)) if annual_kwh > 0 else 0
    pb_min = js_round_decimals(comb_lo / total_gbp, 1) if total_gbp > 0 else 0.0
    pb_max = js_round_decimals(comb_hi / total_gbp, 1) if total_gbp > 0 else 0.0

    return {
        "region": reg.name,
        "region_slug": reg.slug,
        "system_kwp": system_kwp,
        "orientation": orientation.strip().lower(),
        "pitch_deg": pitch_deg,
        "battery_kwh": battery_kwh,
        "base_yield_kwh_per_kwp": reg.base_yield_kwh_per_kwp,
        "specific_yield_kwh_per_kwp": spec_yield,
        "estimated_annual_kwh": annual_kwh,
        "self_consumption_percent": self_pct,
        "self_consumed_kwh": js_round(self_kwh),
        "exported_kwh": js_round(exp_kwh),
        "annual_bill_savings_gbp": None if unavailable else bill_gbp,
        "annual_seg_export_gbp": None if unavailable else seg_gbp,
        "total_annual_benefit_gbp": None if unavailable else total_gbp,
        "estimated_co2_saved_kg": co2_kg,
        "payback_min_years": None if unavailable else pb_min,
        "payback_max_years": None if unavailable else pb_max,
        "tariff_basis": tariff_basis,
        "financials_unavailable": unavailable,
    }


def resolve_sizing_tariff(
    tariff_type: Optional[str] = None,
    peak_rate_gbp_per_kwh: Optional[float] = None,
    off_peak_rate_gbp_per_kwh: Optional[float] = None,
    now: Optional[datetime] = None,
) -> TariffProfile:
    """The caller's own rates, or the Ofgem price cap for the date as a flat rate."""
    if tariff_type is not None and tariff_type not in TARIFF_KEYS:
        raise ValueError(f"Unknown tariff_type '{tariff_type}'. Expected one of {TARIFF_KEYS}.")
    peak, off_peak = peak_rate_gbp_per_kwh, off_peak_rate_gbp_per_kwh
    if peak is not None and (isinstance(peak, bool) or not 0.01 <= peak <= 1.0):
        raise ValueError("peak_rate_gbp_per_kwh must be between 0.01 and 1 (GBP per kWh: 30p is 0.3).")
    if off_peak is not None:
        if peak is None:
            raise ValueError("off_peak_rate_gbp_per_kwh needs peak_rate_gbp_per_kwh.")
        if isinstance(off_peak, bool) or not 0.0 <= off_peak < peak:
            raise ValueError("off_peak_rate_gbp_per_kwh must be 0 or more and lower than peak_rate_gbp_per_kwh.")
    if peak is not None:
        label = f"{peak * 100:g}p day / {off_peak * 100:g}p night" if off_peak is not None else f"{peak * 100:g}p flat"
        return TariffProfile(f"Own rates: {label}", peak, off_peak)

    cap = import_cap_at(now)
    if cap is None:
        raise ValueError(f"{TARIFF_PERIOD_UNAVAILABLE['message']} Give peak_rate_gbp_per_kwh to use your own rate.")
    credit = tariff_type == "no_direct_debit"
    rate = cap.standard_credit_gbp_per_kwh if credit else cap.gbp_per_kwh
    note = None
    if tariff_type == "fixed":
        note = "No rate was given for the fixed deal, so the Ofgem price cap is used."
    elif tariff_type in (None, "smart_ev"):
        note = "No off-peak rate was given, so night charging is counted as saving nothing."
    return TariffProfile(
        f"{rate * 100:.2f}p flat (Ofgem price cap {cap.label}, {'standard credit' if credit else 'Direct Debit'})",
        rate,
        None,
        note,
    )


def estimate_battery_sizing_options(
    *,
    annual_bill_gbp: float = 1400.0,
    has_solar: bool = True,
    solar_size_kwp: float = 4.0,
    tariff_type: Optional[str] = None,
    peak_rate_gbp_per_kwh: Optional[float] = None,
    off_peak_rate_gbp_per_kwh: Optional[float] = None,
    capacities_kwh: Tuple[float, ...] = STANDARD_BATTERY_CAPACITIES_KWH,
    now: Optional[datetime] = None,
) -> List[Dict[str, object]]:
    """Mirror SolarGridCheck's ``estimate_home_battery_sizing`` across standard capacities (<=15 kWh).

    Give the home's own rates in GBP per kWh. Without them the Ofgem price cap is used as a flat rate.
    """
    annual_bill_gbp = _number("annual_bill_gbp", annual_bill_gbp, 100, 25000)
    solar_size_kwp = _number("solar_size_kwp", solar_size_kwp, 0, 50)
    tariff = resolve_sizing_tariff(tariff_type, peak_rate_gbp_per_kwh, off_peak_rate_gbp_per_kwh, now)

    results: List[Dict[str, object]] = []
    for cap in capacities_kwh:
        if cap < 1.0 or cap > MAX_SIZING_BATTERY_KWH:
            raise ValueError(f"Battery capacity {cap} kWh outside single-unit sizing range [1, 15].")

        charge_cap = cap * EFFECTIVE_CYCLES_PER_YEAR
        solar_capture_val = 0.0
        delivered_solar = 0.0
        solar_charged = 0.0
        annual_gen = 0.0

        if has_solar and solar_size_kwp > 0:
            annual_gen = solar_size_kwp * GB_CENTRAL_SOLAR_GEN_PER_KW
            base_self = annual_gen * DOMESTIC_SELF_USE_SHARE
            exportable = annual_gen - base_self
            solar_charged = min(charge_cap, exportable)
            delivered_solar = solar_charged * ROUND_TRIP_EFFICIENCY
            solar_capture_val = max(0.0, delivered_solar * tariff.peak - solar_charged * SEG_AVERAGE_EXPORT_RATE)

        spare = max(0.0, charge_cap - solar_charged)
        arb_val = (
            max(0.0, spare * ROUND_TRIP_EFFICIENCY * tariff.peak - spare * tariff.off_peak)
            if tariff.off_peak is not None
            else 0.0
        )

        raw_savings = solar_capture_val + arb_val
        annual_savings = max(0, js_round(min(raw_savings, annual_bill_gbp)))

        ref = find_nearest_battery(cap)
        avg_cost = (ref.cost_low_gbp + ref.cost_high_gbp) / 2.0
        raw_pb = avg_cost / annual_savings if annual_savings > 0 else float("inf")
        payback = js_round_decimals(raw_pb, 1) if raw_pb <= MAX_SENSIBLE_PAYBACK_YEARS else None
        ten_yr = js_round(annual_savings * 10.0 * TEN_YEAR_DEGRADATION_FACTOR - avg_cost)

        self_pct = (
            min(100, js_round(((annual_gen * DOMESTIC_SELF_USE_SHARE + delivered_solar) / annual_gen) * 100.0))
            if has_solar and annual_gen > 0
            else 0
        )

        results.append(
            {
                "battery_kwh": cap,
                "recommended_model": ref.name,
                "short_label": ref.short_label,
                "cost_low_gbp": ref.cost_low_gbp,
                "cost_high_gbp": ref.cost_high_gbp,
                "avg_cost_gbp": avg_cost,
                "annual_savings_gbp": annual_savings,
                "monthly_savings_gbp": js_round(annual_savings / 12.0),
                "payback_years": payback,
                "ten_year_net_savings_gbp": ten_yr,
                "self_consumption_percent": self_pct,
            }
        )
    return results
