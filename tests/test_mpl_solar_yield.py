"""Unit tests for mpl-solar-yield (Matplotlib 3.11+ compatible)."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import yaml

from mpl_solar_yield import (
    CO2_KG_PER_KWH,
    DATA_AS_OF,
    INSTALLED_BATTERIES,
    PALETTE,
    UK_SOLAR_REGIONS,
    YIELD_SOURCE_LABEL,
    estimate_battery_sizing_options,
    estimate_solar_yield,
    plot_battery_soc_and_payback,
    plot_monthly_generation_curve,
    plot_regional_yield_comparison,
    plot_roof_azimuth_tilt_heatmap,
)


class TestMplSolarYield(unittest.TestCase):
    def tearDown(self) -> None:
        plt.close("all")

    def test_domain_constants_and_compliance_guardrails(self) -> None:
        self.assertEqual(len(UK_SOLAR_REGIONS), 12)
        self.assertEqual(CO2_KG_PER_KWH, 0.131)
        self.assertIn("26.32p/kWh", DATA_AS_OF["importTariff"])
        self.assertIn("conservative UK regional benchmark yields", YIELD_SOURCE_LABEL)
        self.assertNotIn("verified MCS", YIELD_SOURCE_LABEL)
        self.assertEqual(PALETTE["black"], "#0b0c0c")
        self.assertEqual(PALETTE["yellow"], "#ffdd00")
        self.assertEqual(PALETTE["blue"], "#1d70b8")
        self.assertEqual(PALETTE["green"], "#00703c")
        self.assertEqual(PALETTE["light_grey"], "#f3f2f1")

        # Zero EcoFlow or discontinued GivEnergy models
        for bat in INSTALLED_BATTERIES:
            self.assertNotIn("ecoflow", bat.name.lower())
            self.assertNotIn("givenergy", bat.name.lower())

    def test_golden_yield_and_battery_calculations(self) -> None:
        london = estimate_solar_yield("london", system_kwp=4.0, orientation="south", pitch_deg=35.0, battery_kwh=0.0)
        self.assertEqual(london["specific_yield_kwh_per_kwp"], 950)
        self.assertEqual(london["estimated_annual_kwh"], 3800)
        self.assertEqual(london["annual_bill_savings_gbp"], 350)
        self.assertEqual(london["annual_seg_export_gbp"], 296)
        self.assertEqual(london["total_annual_benefit_gbp"], 646)
        self.assertEqual(london["estimated_co2_saved_kg"], 498)
        self.assertEqual(london["payback_min_years"], 7.7)
        self.assertEqual(london["payback_max_years"], 10.2)

        exeter = estimate_solar_yield("south-west", system_kwp=6.0, orientation="southwest", pitch_deg=30.0, battery_kwh=10.37)
        self.assertEqual(exeter["specific_yield_kwh_per_kwp"], 943)
        self.assertEqual(exeter["estimated_annual_kwh"], 5656)
        self.assertEqual(exeter["total_annual_benefit_gbp"], 1362)
        self.assertEqual(exeter["estimated_co2_saved_kg"], 741)
        self.assertEqual(exeter["payback_min_years"], 8.7)
        self.assertEqual(exeter["payback_max_years"], 11.5)

        bat_opts = estimate_battery_sizing_options(annual_bill_gbp=1400.0, has_solar=True, solar_size_kwp=4.0, tariff_type="smart_ev")
        self.assertEqual(len(bat_opts), 4)
        fox = [o for o in bat_opts if o["battery_kwh"] == 10.37][0]
        self.assertEqual(fox["recommended_model"], "Fox ESS EP12 11.52 kWh")
        self.assertEqual(fox["annual_savings_gbp"], 495)
        self.assertEqual(fox["payback_years"], 10.3)
        self.assertEqual(fox["self_consumption_percent"], 94)

    def test_validation_rejects_out_of_bounds_battery_and_region(self) -> None:
        with self.assertRaises(ValueError):
            estimate_solar_yield("unknown-region")
        with self.assertRaises(ValueError):
            estimate_battery_sizing_options(capacities_kwh=(100.0,))

    def test_all_four_plotting_functions_render_png(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            out = Path(tmpdir)
            fig1, ax1 = plot_monthly_generation_curve("south-west", system_kwp=4.0)
            self.assertEqual(len(ax1.get_xticklabels()), 12)
            p1 = out / "c1.png"
            fig1.savefig(p1, dpi=120)
            self.assertGreater(p1.stat().st_size, 15000)

            fig2, ax2 = plot_roof_azimuth_tilt_heatmap("london", system_kwp=4.0)
            self.assertEqual(len(ax2.get_yticklabels()), 5)
            self.assertEqual(len(ax2.get_xticklabels()), 11)
            p2 = out / "c2.png"
            fig2.savefig(p2, dpi=120)
            self.assertGreater(p2.stat().st_size, 15000)

            fig3, ax3 = plot_regional_yield_comparison(system_kwp=4.0)
            self.assertEqual(len(ax3.get_yticklabels()), 12)
            p3 = out / "c3.png"
            fig3.savefig(p3, dpi=120)
            self.assertGreater(p3.stat().st_size, 15000)

            fig4, (ax_l, ax_r) = plot_battery_soc_and_payback(annual_bill_gbp=1400.0, solar_size_kwp=4.0)
            self.assertEqual(len(ax_l.get_xticklabels()), 5)
            self.assertEqual(len(ax_r.get_xticklabels()), 4)
            p4 = out / "c4.png"
            fig4.savefig(p4, dpi=120)
            self.assertGreater(p4.stat().st_size, 15000)

    def test_custom_axes_injection_supported(self) -> None:
        fig, ax = plt.subplots()
        ret_fig, ret_ax = plot_monthly_generation_curve("london", ax=ax)
        self.assertIs(ret_fig, fig)
        self.assertIs(ret_ax, ax)

        fig2, ax2 = plt.subplots()
        ret_fig2, ret_ax2 = plot_regional_yield_comparison(ax=ax2)
        self.assertIs(ret_fig2, fig2)
        self.assertIs(ret_ax2, ax2)

    def test_mpl_third_party_yaml_schema(self) -> None:
        yml_path = Path(__file__).resolve().parent.parent / "packages" / "mpl-solar-yield.yml"
        data = yaml.safe_load(yml_path.read_text(encoding="utf-8"))
        self.assertEqual(data["name"], "mpl-solar-yield")
        self.assertEqual(data["repo"], "TaroSchenker/mpl-solar-yield")
        self.assertEqual(data["section"], "domain specific libraries")
        self.assertEqual(data["site"], "https://solargridcheck.co.uk/developers")
        self.assertEqual(data["pypi_name"], "mpl-solar-yield")
        self.assertIsInstance(data["keywords"], list)
        self.assertGreaterEqual(len(data["keywords"]), 4)


if __name__ == "__main__":
    unittest.main()
