# Matplotlib Third-Party Packages (`matplotlib.org/thirdpartypackages/`, Tranco #21,738) — Submission Spec (`mpl-solar-yield`)

Ready-to-publish Matplotlib visualisation package and exact `matplotlib/mpl-third-party` YAML entry for **SolarGridCheck** (`https://solargridcheck.co.uk/developers`).

---

## 1. Exact Staged YAML (`packages/mpl-solar-yield.yml`)

Validated against `matplotlib/mpl-third-party` schema and `pyyaml`:

```yaml
name: mpl-solar-yield
repo: TaroSchenker/mpl-solar-yield
section: domain specific libraries
description: Matplotlib visualisations for UK solar PV regional yields, roof orientation-by-tilt heatmaps, monthly generation and export curves, and home battery sizing economics.
site: https://solargridcheck.co.uk/developers
keywords: [solar, photovoltaics, renewable energy, battery storage, heatmap, uk]
pypi_name: mpl-solar-yield
```

- **Local YAML path:** `data/staging/ecosystems-2026-12-15-sgc/builds/matplotlib-solargridcheck/packages/mpl-solar-yield.yml`
- **Target GitHub repo:** `https://github.com/TaroSchenker/mpl-solar-yield` (locally git-initialized on `main`, NOT pushed yet)
- **PyPI Account Routing:** Fresh dedicated PyPI account `solargridcheck` (`contact@solargridcheck.co.uk`)
- **Pacing Note:** Wait until any earlier `TaroSchenker` PR to `matplotlib/mpl-third-party` (e.g. `mpl-bullion` or `mpl-face-proportions`) merges, and space >= 2 days between brands. Earliest clean date: `2026-12-21`.

---

## 2. Verification Summary

- **4 Domain Plotting Functions Implemented & Tested (`matplotlib 3.11.2`):**
  1. `plot_monthly_generation_curve()` -> `examples/monthly_generation_curve.png`
  2. `plot_roof_azimuth_tilt_heatmap()` -> `examples/roof_azimuth_tilt_heatmap.png`
  3. `plot_regional_yield_comparison()` -> `examples/regional_yield_comparison.png`
  4. `plot_battery_soc_and_payback()` -> `examples/battery_soc_and_payback.png`
- **Visual Inspection Confirmed:** All 4 high-DPI PNG charts visually inspected via `read_file` — zero overlapping labels, zero clipped footers, legible adaptive heatmap cell typography, crisp GOV.UK institutional palette (`#0b0c0c`, `#ffdd00`, `#1d70b8`, `#00703c`, `#f3f2f1`), explicit `dataAsOf` and indicative-estimate disclaimers.
- **Compliance Audit:** Zero unsupported MCS/PVGIS claims, zero EcoFlow or discontinued GivEnergy references, zero DNO substation datasets, UK English (`£`, `kWp`, `kWh`).
- **Trove Classifier:** Includes `Framework :: Matplotlib` in `pyproject.toml`.

---

## 3. Exact Publication & PR Steps (Execute When Ready — NOT Run Locally)

1. **Create & push public GitHub repo `TaroSchenker/mpl-solar-yield`:**
   ```bash
   cd "/Users/taroschenker/Documents/Web Development/Dev Projects/backlink-lab/data/staging/ecosystems-2026-12-15-sgc/builds/matplotlib-solargridcheck"
   gh repo create TaroSchenker/mpl-solar-yield --public \
     --homepage "https://solargridcheck.co.uk/developers" \
     --description "Matplotlib visualisations for UK solar PV regional yields, roof orientation-by-tilt heatmaps, monthly generation curves, and home battery sizing."
   git remote add origin https://github.com/TaroSchenker/mpl-solar-yield.git
   git push -u origin main
   git tag v1.0.0 && git push origin v1.0.0
   gh release create v1.0.0 dist/mpl_solar_yield-1.0.0.tar.gz dist/mpl_solar_yield-1.0.0-py3-none-any.whl \
     --title "mpl-solar-yield v1.0.0" --notes "Initial release of mpl-solar-yield."
   ```

2. **Publish `mpl-solar-yield` to fresh PyPI account `solargridcheck`:**
   ```bash
   twine upload dist/mpl_solar_yield-1.0.0.tar.gz dist/mpl_solar_yield-1.0.0-py3-none-any.whl
   ```

3. **Open PR to `matplotlib/mpl-third-party`:**
   ```bash
   TMPMPL=$(mktemp -d /tmp/mpl-third-party-sgc-XXXXXX)
   gh repo fork matplotlib/mpl-third-party --clone=false || true
   gh repo sync TaroSchenker/mpl-third-party --branch main || true
   gh repo clone TaroSchenker/mpl-third-party "$TMPMPL" -- --depth=1
   cd "$TMPMPL"
   git checkout -b add-mpl-solar-yield
   cp "/Users/taroschenker/Documents/Web Development/Dev Projects/backlink-lab/data/staging/ecosystems-2026-12-15-sgc/builds/matplotlib-solargridcheck/packages/mpl-solar-yield.yml" \
      packages/mpl-solar-yield.yml
   git add packages/mpl-solar-yield.yml
   git commit -m "Add mpl-solar-yield to domain specific libraries"
   git push -u origin add-mpl-solar-yield

   gh pr create \
     --repo matplotlib/mpl-third-party \
     --head TaroSchenker:add-mpl-solar-yield \
     --base main \
     --title "Add mpl-solar-yield" \
     --body "Adds \`mpl-solar-yield\` (MIT, \`Framework :: Matplotlib\`) to \`domain specific libraries\`.

   - Publication-ready Matplotlib visualisations for UK solar PV monthly self-consumption vs export curves, 2D roof orientation × tilt effective yield heatmaps, 12-region UK benchmark comparisons, and home battery sizing & payback panels.
   - Repository: https://github.com/TaroSchenker/mpl-solar-yield
   - Documentation: https://solargridcheck.co.uk/developers"
   ```
