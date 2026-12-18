# FricMaps <img src="fricmaps_plugin/resources/logo_info.png" alt="FricMaps Logo" width="100" align="right">

[![Code: GPL v3](https://img.shields.io/badge/code-GPLv3-blue.svg)](https://www.gnu.org/licenses/gpl-3.0)
[![Docs: CC BY 4.0](https://img.shields.io/badge/docs-CC%20BY%204.0-lightgrey.svg)](https://creativecommons.org/licenses/by/4.0/)
[![QGIS](https://img.shields.io/badge/QGIS-%E2%89%A5%203.28-93b023.svg)](https://qgis.org)
[![Version](https://img.shields.io/badge/version-1.2.1-informational.svg)](CHANGELOG.md)
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25391815.svg)](https://doi.org/10.5281/zenodo.25391815)


> 🎉 **FricMaps is now available on the official QGIS plugin repository!**
> You can install it directly from QGIS (*Plugins → Manage and Install Plugins*) or check out its page here:
> 👉 [plugins.qgis.org/plugins/fricmaps_plugin](https://plugins.qgis.org/plugins/fricmaps_plugin/#plugin-about)

<div align="justify">
  
**FricMaps** is an open-source QGIS plugin that automates the generation of standardised land-cover and **resistance surfaces** for ecological connectivity modelling at 5 m resolution. It turns heterogeneous vector datasets into analysis-ready rasters through a modular vector-preprocessing and rule-based rasterisation workflow, exporting surfaces directly compatible with connectivity-modelling tools such as [Graphab](https://sourcesup.renater.fr/www/graphab/).

</div>

## Description

<div align="justify">
  
Resistance surfaces are the backbone of ecological connectivity modelling, but building them is hard to reproduce: the input data are heterogeneous — different producers, schemas and vintages — and the preprocessing and parameter choices are rarely documented.

FricMaps addresses this by standardising the whole chain. Heterogeneous national and open datasets are harmonised through a modular vector-preprocessing workflow, then converted into land-cover and resistance rasters by a rule-based rasterisation engine. Every thematic decision — land-cover classes, resistance values, compilation order — is defined in a single user-editable classification table, so the mapping from data to surface is explicit and fully documented rather than hidden in code.

Beyond standard land cover, the workflow explicitly integrates underrepresented anthropogenic barriers such as fences, applies attribute-dependent buffering of roads and railways, and locally removes the infrastructure footprint at selected wildlife crossing structures (e.g. BD ORFeH). Contextual weighting by slope and urban influence, together with built-in scenario generation, is intended to support reproducible, scenario-based connectivity assessments over large administrative extents.
</div>

## Features

<div align="justify">

- **Automated preprocessing** — heterogeneous national datasets (OCS GE, RPG, BD TOPO®, RGE ALTI®, BD ORFeH) are queried, clipped and harmonised into consistent thematic layers, ready for rasterisation at 5 m.
- **Attribute-dependent buffering** — roads and railways are turned into polygonal rights-of-way whose width is derived from their attributes, so that their footprint is represented as a surface rather than as a uniform line.
- **Wildlife crossing structures** — at selected wildlife crossing structures (BD ORFeH), the overlapping transport infrastructure is locally erased and the underlying land-cover class is retained; elsewhere, barriers remain continuous. Fences and photovoltaic parks are integrated as underrepresented anthropogenic barriers.
- **Data-driven rasterisation** — a single user-editable classification table (CSV: source, SQL filter, priority, class code, resistance value) drives the output through a hierarchical stacking engine, yielding both a land-cover map and a resistance surface without touching the code.
- **Custom sources & weighting** — register any extra vector dataset from the interface, and modulate the baseline resistance by slope (Sobel, from the DEM) or distance to any class or source, through user-defined bands.
- **Scenario generation** — alternative surfaces (no fences, no linear transport infrastructure, no barriers) are produced by local value replacement, avoiding artificial discontinuities and re-running the vector stage (see [Scenarios](#scenarios)).
- **Built on the QGIS stack** — PyQGIS for vector, GDAL for raster I/O, NumPy for weighting; no external dependency, and fully scriptable through the Processing algorithm `fricmaps:build_surfaces`.
- **Practitioner-oriented** — bilingual GUI (English/French, light/dark themes), dual Shapefile/GeoPackage compatibility, and every parameter recorded in the logs for traceability.

</div>

## Requirements

- QGIS **3.28 LTR** or newer (tested up to 4.2.0)
- No external Python dependency: the plugin relies solely on PyQGIS, GDAL and the native Processing algorithms shipped with QGIS

## Installation

Only the `fricmaps_plugin/` folder is the plugin. It is self-contained, so it installs on its own.

**From a ZIP, inside QGIS.** Build the archive, then use *Plugins → Manage and Install Plugins → Install from ZIP*:

```bash
zip -r fricmaps_plugin.zip fricmaps_plugin -x "*__pycache__*" -x "*.DS_Store"
```

**By hand.** Copy `fricmaps_plugin/` into your QGIS plugins directory:

- **Linux**: `~/.local/share/QGIS/QGIS3/profiles/default/python/plugins/`
- **Windows**: `C:\Users\YourUser\AppData\Roaming\QGIS\QGIS3\profiles\default\python\plugins\`
- **macOS**: `~/Library/Application Support/QGIS/QGIS3/profiles/default/python/plugins/`

Then restart QGIS and enable **FricMaps** in the Plugin Manager.

<blockquote>
<div align="justify">
`fricmaps_plugin/` must sit directly in the plugins directory: QGIS uses the folder name as the Python module name, so an intermediate folder produces an invalid name and the plugin fails to load. Zipping from the macOS Finder also adds a `__MACOSX` folder that QGIS tries to load as a plugin — build the archive from a terminal, as above.
 
</div>
</blockquote>

## Input data
 
<div align="justify">
FricMaps is built around the French national datasets, in either Shapefile or GeoPackage delivery:
 
</div>

| Dataset | Used for | Download |
|---------|----------|----------|
| **OCS GE** | Land-cover base layer | [cartes.gouv.fr - OCS GE](https://cartes.gouv.fr/rechercher-une-donnee/dataset/IGNF_OCS-GE) |
| **BD TOPO®** | Buildings, roads, railways, hydrography, vegetation, hedgerows, built-up areas | [carte.gouv.fr - BD Topo®](https://cartes.gouv.fr/rechercher-une-donnee/dataset/IGNF_BD-TOPO) |
| **RPG** | Agricultural parcels | [carte.gouv.fr - RPG](https://cartes.gouv.fr/rechercher-une-donnee/dataset/IGNF_RPG) |
| **RGE ALTI®** | Digital elevation model, for slope weighting | [cartes.gouv.fr - RGE Alti®](https://cartes.gouv.fr/rechercher-une-donnee/dataset/IGNF_RGE-ALTI) |
| **BD ORFeH** *(optional)* | Wildlife crossing structures | [FRC Occitanie — Via Fauna](https://carto.frcoccitanie.fr/lm/index.php/view/map/?repository=occitanie&project=00020_ORFEH) *(full GIS version on agreement)* |
 
<div align="justify">
  
Point the plugin at the directory holding these datasets: sub-folders are scanned recursively, so the delivery tree does not need to be reorganised. Any other dataset can be added through the custom-sources mechanism.
 
**Data sources and credits.** OCS GE, BD TOPO® and RGE ALTI® are © IGN, available under the *Etalab 2.0* Open Licence. The RPG is © IGN / ASP, under the *Etalab 2.0* Open Licence. The BD ORFeH database is produced by the *Via Fauna* project (FRC Occitanie - 2023), the full GIS version is available under agreement. Fence data can be derived from [OpenStreetMap](https://www.openstreetmap.org) (© OpenStreetMap contributors, ODbL) or from predictive layers.

</div>

## Test dataset
 
<div align="justify">
A ready-to-run example dataset is provided so the workflow can be reproduced end to end without assembling the national data. It covers the Épinal example of the article (Communauté d'Agglomération d'Épinal and its 5 km buffer) and includes the source layers, the study area, the classification table and the expected output rasters, produced with version 1.2.1.
 
</div>


**Download:** [Zenodo — FricMaps test dataset](https://doi.org/10.5281/zenodo.25386978) (DOI: 10.5281/zenodo.25386978)

 
<div align="justify">
  
Unzip the archive: `DATA_TEST_FRICMAPS/` holds the source layers and `REFERENCE_FricMaps_v1.2.1/` the study area, the classification table, the parameters of the reference run and the expected rasters. Point the plugin's **base data directory** to `DATA_TEST_FRICMAPS`, select the study area in `REFERENCE_FricMaps_v1.2.1/zone/`, and run the four stages. Untick *Verify required datasets before processing* (tab 1): the 5 km buffer crosses region 27, whose agricultural parcels (RPG) are not included, as in the runs of the article. The outputs can then be compared with the expected rasters, pixel by pixel:

```bash
python tools/compare_rasters.py <your_output_folder> REFERENCE_FricMaps_v1.2.1/expected_outputs
```
 
</div>

## User guide

<div align="justify">

The plugin can be run from its interface, described below, or, for reproducible workflows, as the Processing algorithm `fricmaps:build_surfaces` (see [`docs/SCRIPTING.md`](docs/SCRIPTING.md)). The interface follows the four stages of the workflow; the numbers in the screenshots refer to the lists below them.

</div>

### 1 — Vector processing

<p align="center">
  <img src="docs/img/guide_tab1_vector_processing.png" alt="Panel 1 — Vector processing" width="800"/>
</p>

<div align="justify">

At this stage, the source layers are queried, clipped to the study area and harmonised, and linear features (roads, railways, hedgerows, streams) are converted into polygonal footprints so that they are represented at the target resolution.

1. **Study area** — a polygon layer (project layer or file, Lambert-93), the attribute identifying your territory and its value.
2. **Base data directory** — the folder holding the input datasets. Sub-folders are scanned recursively; download the data for every département and région crossed by the *buffered* study area.
3. **Custom sources** — declares any additional vector dataset under a key of your choice, with an optional filter and buffer (give a buffer for points and lines).
4. **Buffer and resolution** — the buffer around the study area limits edge effects in the connectivity graph (5 km by default); the resolution sets the pixel size (5 m by default). Choose the coarsest resolution that still keeps thin barriers continuous.
5. **Classification table** — leave empty to use the default table.
6. **Building class code** — the class used as the *Buildings* target of the distance weighting (29, dense built-up areas, in the default table).
7. **Output** — the output directory. Keep *Save intermediate vector layers* ticked, as the next stages reuse these layers; *Verify required datasets* checks that the national datasets are complete before processing.
8. **Run vector processing** — runs this stage only.

</div>

### 2 — Rasterization

<p align="center">
  <img src="docs/img/guide_tab2_rasterization.png" alt="Panel 2 — Rasterization" width="800"/>
</p>

<div align="justify">

The classification and resistance matrix drives the whole thematic content of the output. Each row is a geospatial rule; a hierarchical stacking engine rasterises the rows by priority, so that higher-priority elements (e.g. roads) overwrite lower-priority ones (e.g. land cover). This stage produces two rasters: a land-cover map and the associated baseline resistance surface.

</div>

| No. | Column | Meaning |
|-----|--------|---------|
| — | `CLASS_NAME` | Class name |
| 1 | `COMPILATION_ORDER` | Stacking priority, and integer code of the class in the land-cover raster — higher values are rasterised last and overwrite lower ones |
| — | `DESCRIPTION` | Free-text description |
| 2 | `SOURCE` | Dataset the class is drawn from (built-in key or custom-source key) |
| 3 | `SQL_FILTER` | Optional SQL expression restricting the class to a subset of features; click the cell to open the expression builder |
| 4 | `FRICTION_VALUE` | Resistance value, from 1 (permeable) to 10,000 (maximum cost) |

<div align="justify">

5. **▲ / ▼** — move the selected row, which changes its priority and code.
6. **Load / Save CSV** — the matrix is a semicolon-separated CSV; a default table of 40 classes is provided in `fricmaps_plugin/resources/`. Keep a copy of the table used for each run.
7. **Add / Remove row** — editing the table recalibrates the whole run (new classes, land-use scenarios, resistance profiles) without touching the code.

> Classes 3, 29 and 35–40 of the default table are targeted by their code in the later steps (correction of residual transport areas, *Buildings* weighting, scenarios). Add new classes at the end of the table, or check these codes after reordering it.

</div>

### 3 — Weighting options

<p align="center">
  <img src="docs/img/guide_tab3_weighting.png" alt="Panel 3 — Weighting options" width="800"/>
</p>

<div align="justify">

Weighting modulates the baseline resistance to represent topographic costs or the diffuse deterrence of human presence. A factor of `1.0` is neutral; below 1 makes a zone more permeable.

1. **Add a weighting** — creates a rule; rules are applied in turn, so their factors multiply.
2. **Slope rule** — multiplies the friction by slope bands (degrees, from the DEM). Untick *Active* to disable a rule, or use the bin to delete it.
3. **Distance rule** — multiplies the friction by distance bands (metres) around a target.
4. **Target** — buildings, any class of the table or any custom source.
5. **Run rasterization & weighting** — builds the rasters and the *no fences* / *no linear transport infrastructure* / *no barriers* scenarios, reusing the layers of stage 1 (see [Scenarios](#scenarios)).

</div>

### 4 — Logs

<p align="center">
  <img src="docs/img/guide_tab4_logs.png" alt="Panel 4 — Logs" width="800"/>
</p>

<div align="justify">

Every parameter, threshold and scenario is recorded for traceability and reproducibility.

1. **Study area** — name, projection and extent.
2. **Data check** — départements and régions crossed, and whether each dataset is complete.
3. **Feature counts** — the fastest way to confirm that a dataset was read correctly: a zero or unusually low count points to a missing file or a renamed field.
4. **Progress** — overall progress; the run can be stopped with *Cancel process*.

</div>

## Outputs

The output directory holds only the deliverables, with `<area>` the cleaned study-area name:

| File | Content |
|------|---------|
| `Land_Cover_<area>.tif` | Land-cover raster, one integer code per class |
| `Friction_<area>.tif` | Base friction raster, straight from the classification table |
| `Friction_Weighted_<area>.tif` | Friction surface after weighting and correction of residual transport-area pixels (see *How the pipeline runs*) |
| `Scenario_No_Fences_<area>.tif` | Scenario without fences |
| `Scenario_No_LTI_<area>.tif` | Scenario without linear transport infrastructure |
| `Scenario_No_Barriers_<area>.tif` | Scenario without either |

Everything else — the clipped vector layers, the digital elevation model, the per-step weighting rasters, the scratch folders and `Performance_<area>.json`, the report of timings, memory and environment of the run — is written to an `intermediate/` sub-folder. Nothing is discarded, so a run remains fully auditable, but the deliverables stay easy to find.

Output filenames are in English regardless of the interface language, so that scripts, figures and published protocols remain valid across locales.

## Scenarios

<div align="justify">

Three alternative surfaces are derived from the final weighted resistance raster, without re-running the vector stage: *no fences* (fences and photovoltaic parks, classes 39–40 of the default table), *no linear transport infrastructure* (railways, main roads, motorways and high-speed lines, classes 35–38) and *no barriers* (both). Each pixel of the removed classes takes the most frequent resistance value of its valid neighbours in an 11 × 11-pixel window, ties going to the lowest value. Neighbours belonging to the removed classes, NoData and maximum-resistance (10,000) pixels are ignored, so that the removed obstacle is not rebuilt from its own pixels; a pixel without valid neighbours keeps its value, and edges are mirrored. Replacing values locally, rather than deleting the features, avoids artificial holes in the raster.

</div>

<p align="center">
  <img src="docs/img/scenarios.png" alt="Counterfactual scenarios" width="800"/>
</p>

<p align="center"><i>Study site (A), reference surface with fences and transport infrastructures (B), and scenarios removing fences (C, <code>Scenario_No_Fences</code>), transport infrastructures (D, <code>Scenario_No_LTI</code>) or both (E, <code>Scenario_No_Barriers</code>).</i></p>

<div align="justify">

The window is defined in pixels, so its ground extent grows with the output resolution: 55 m at 5 m, 110 m at 10 m and 330 m at 30 m. The reconstruction remains an approximation of the local landscape, as a modal value cannot restore classes that are in the minority within the window. It was tested by drawing synthetic roads across 30 heterogeneous 1-km tiles of the Épinal example, where the values under the roads are known, and removing them with the scenario procedure ([`tools/demo_scenario_reconstruction.py`](tools/demo_scenario_reconstruction.py)):

</div>

| Resolution | Window extent | Value recovered — road (10 m wide) | Value recovered — motorway (40 m wide) |
|:---:|:---:|:---:|:---:|
| 5 m | 55 m | 91.0 % | 85.2 % |
| 10 m | 110 m | 84.9 % | 82.0 % |
| 30 m | 330 m | 57.5 % | 57.2 % |

<div align="justify">

The exclusion of neighbours belonging to the removed classes was added in version 1.2.1: on the Épinal road network, it reduced the share of infrastructure pixels keeping their original value from 9.7 % to 0.4 %. The scenarios target classes by their codes in the default table (35–40); if these classes are renumbered in a custom table, the scenarios no longer apply to them. Scenarios only produce resistance surfaces: their effect on connectivity must be computed with connectivity software such as Graphab or Circuitscape, and any ecological interpretation requires independent movement data.

</div>

## Performance

<div align="justify">

Indicative figures for the Épinal test area (Communauté d'Agglomération d'Épinal and its 5 km buffer, about 2,170 km²), with the default table and weighting rules. The plugin was run from the command line with `tools/benchmark.py`, three times per resolution, with version 1.2.0 on Ubuntu 26.04 (Intel Core Ultra 7 155H, 16 GB RAM, NVMe SSD).

</div>

| Resolution | Grid (million pixels) | Time, median [min–max] (mm:ss) | Peak memory (GiB) | Six output rasters (MiB) |
|---:|---:|:-:|---:|---:|
| 5 m | 124.1 | 11:37 [11:29–11:43] | 6.89 | 1,420 |
| 10 m | 31.0 | 10:19 [10:14–10:26] | 4.45 | 355 |
| 30 m | 3.4 | 9:49 [9:38–10:09] | 4.13 | 40 |

<div align="justify">

Runtime depends little on the resolution. More than six minutes are spent in the vector preprocessing, mostly on the transport network, which does not depend on the output grid, and the rasterisation time is dominated by the reading and burning of the vector layers. Only the raster stages scale with the number of pixels: the scenario stage takes 76 s at 5 m, 28 s at 10 m and 7 s at 30 m. Peak memory falls from 6.9 to 4.1 GiB, the remaining memory being used by the vector stage. Times vary between sessions: the five-run benchmark reported in the article gives a median of 12:13 at 5 m on the same machine. The effect of the extent of the study area was not measured. The procedure to reproduce these figures is described in [`docs/BENCHMARKING.md`](docs/BENCHMARKING.md).

</div>

## Repository layout

```
fricmaps_plugin/     THE PLUGIN - zip this folder, or drop it into the QGIS
                     plugins directory. It is self-contained.
  __init__.py          classFactory, called by QGIS on load
  metadata.txt         plugin metadata read by QGIS
  icon.png             toolbar icon
  main_plugin.py       menu/toolbar registration, Processing provider
  dialog.py            graphical interface
  processing_*.py      scriptable algorithm and its provider
  core/                data preparation, rasterisation, weighting, helpers
  resources/           default classification table, interface images
docs/                scripting and benchmarking notes, interface screenshots
tests/               unit tests (python -m unittest discover -s tests)
tools/               benchmark.py (repeated runs), compare_rasters.py (output comparison),
                     demo_scenario_reconstruction.py (scenario reconstruction test)
.github/workflows/   continuous integration (linting)
README.md            this file
LICENSE              GPL-3.0-or-later (code) + CC BY 4.0 (documentation, classification table and figures)
CHANGELOG.md         release history
CITATION.cff         citation metadata
pyproject.toml       formatting and linting configuration
```

## Software architecture

FricMaps separates three layers: the entry points (graphical interface or script), a single orchestration function, and the processing modules of `fricmaps_plugin/core/`.

```
 Graphical interface                              Script, batch or Processing model
 dialog.py : FricMapsDialog                       processing.run("fricmaps:build_surfaces")
   └─ FricMapsTask (QgsTask, background run)        └─ processing_algorithm.py : FricMapsAlgorithm
                 │                                                  │
                 └──────────────►  core/full_pipeline.py  ◄─────────┘
                                   run_pipeline(parameters)
                                          │
        ┌─────────────────────────────────┼──────────────────────────────────┐
 core/data_processing.py         core/raster_processing.py              core/perf.py
 core/custom_sources.py          rasterisation, DTM, weighting,         timings, memory,
 vector preprocessing            scenarios                              environment report
```

Both entry points call the same function, `run_pipeline()`, with the same parameters: a run launched from the interface and a scripted run execute identical operations.

| Module | Role |
|--------|------|
| `main_plugin.py` | `FricMapsPlugin`: registers the menu and toolbar entry and the Processing provider |
| `dialog.py` | `FricMapsDialog`: four-tab interface that collects the parameters, edits the classification table and starts the run in a background `FricMapsTask` |
| `processing_algorithm.py`, `processing_provider.py` | `FricMapsAlgorithm` (`fricmaps:build_surfaces`) and `FricMapsProvider`: scriptable entry point exposing the same parameters as the interface |
| `core/full_pipeline.py` | `run_pipeline()`: runs the stages listed below in order and writes the performance report |
| `core/data_processing.py` | one `process_*` function per built-in dataset (land cover, vegetation and hedgerows, agricultural parcels, hydrography, technical infrastructures, wildlife crossings, linear transport infrastructures, fences and solar parks, dense built-up areas) |
| `core/custom_sources.py` | validation and loading of user-declared vector sources |
| `core/raster_processing.py` | loading of the classification table, hierarchical rasterisation, DTM mosaicking, slope and distance weighting, scenario generation |
| `core/table_schema.py` | column names of the classification table and migration of legacy headers |
| `core/utils.py`, `core/utils_check.py` | layer helpers (clip, merge, field harmonisation) and pre-flight check of the required datasets |
| `core/config.py` | default parameters (study-area buffer, resolution, CRS) |
| `core/perf.py` | `PerfRecorder`: per-stage timings, memory use and software/hardware environment |

### How the pipeline runs

`run_pipeline()` executes the following stages; each stage writes its products to `intermediate/` so that any step can be inspected.

1. **Study area.** `extract_area_extent()` selects the area in the study-area layer and applies the buffer.
2. **Pre-flight check** (optional). `check_required_datasets()` verifies that the built-in datasets are present.
3. **Vector preprocessing.** Each `process_*` function of `data_processing.py` clips, filters and harmonises one dataset and returns a polygon layer. Custom sources are loaded by `process_generic_source()`. All layers are collected in a dictionary indexed by a *source key* (`OCS`, `RPG`, `VEGETATION`, `HEDGES`, `HYDRO`, `LTI`, `TECH_INFRA`, `SOLAR_FENCES`, `BUILT_AREA`, plus the keys of the custom sources).
4. **Classification table.** `load_table_from_csv()` reads the CSV and links each row to a layer through its `SOURCE` column, which must match a source key.
5. **Rasterisation.** `rasterize_classes_and_friction()` burns the rows in increasing `COMPILATION_ORDER`, so that later rows overwrite earlier ones, and writes `Land_Cover_<area>.tif` and `Friction_<area>.tif`.
6. **Terrain.** `process_dtm_from_tiles()` mosaics the RGE ALTI® tiles onto the output grid.
7. **Weighting.** The weighting rules are applied one after the other: `apply_slope_weighting()` for slope bands, `apply_class_distance_weighting()` for distance bands to a class or source. Each rule writes an intermediate raster to `intermediate/`.
8. **Correction.** `replace_class3_1000_by_local_mode()` gives the pixels still assigned to the OCS GE transport-area class (`ILT_BIS`, friction 1000), i.e. not covered by the buffered BD TOPO® network, the modal value of the valid pixels in their 11 × 11-pixel window, and writes `Friction_Weighted_<area>.tif`.
9. **Scenarios.** `replace_obstacle_friction_by_local_interp()` replaces the friction of the targeted classes (fences and solar parks, transport infrastructures, or both) by the modal value of the valid pixels in an 11 × 11-pixel window, ignoring neighbours of the targeted classes, NoData and maximum-resistance pixels, and writes the three `Scenario_No_*` rasters (see [Scenarios](#scenarios)).

## Extending FricMaps

Depending on the change, FricMaps can be extended at three levels, from no code to new code.

**Without code: the classification table.** New classes, priorities and friction values are added by editing the CSV (interface tab *Rasterization*, or any spreadsheet). A row can use any existing source key and an SQL filter on that layer's attributes.

**Without code: custom sources.** Any additional vector dataset can be declared in the interface (tab *Vector processing*, *Custom sources*) or passed as JSON through the `CUSTOM_SOURCES` parameter of the Processing algorithm. A definition gives a source key, how to find the data (file name token, explicit path or project layer), an optional attribute filter, an optional buffer and an optional distance weighting:

```json
[{"source_key": "WALLS", "label": "Stone walls", "detection_mode": "path",
  "path": "/data/walls.gpkg", "field_filter": "\"height\" > 1.5",
  "buffer_m": 2.5, "dissolve": false, "required": false}]
```

The layer is clipped to the study area and added to the source dictionary under its key, so it can be referenced in the `SOURCE` column of the classification table exactly like a built-in source.

**With code: a new built-in preprocessing module.** To support a new national dataset permanently:

1. write a function `process_<dataset>(base_dir, output_dir, extent, area_name_clean, crs_ref, save_outputs)` in `core/data_processing.py` that returns a polygon `QgsVectorLayer` clipped to the extent (follow an existing function such as `process_technical_infrastructure()`);
2. call it in stage 3 of `run_pipeline()` and register its result in the `vector_sources` dictionary under a new source key;
3. add the corresponding rows to the default classification table (`resources/Table_Raster.csv`);
4. add a test in `tests/`.

New weighting factors follow the same pattern in `core/raster_processing.py` (one `apply_*` function, called in stage 7).

## Tests

Unit tests are in `tests/`. Tests that need PyQGIS are skipped when QGIS is not available. Run them from the repository root with the Python interpreter of QGIS:

```bash
python -m unittest discover -s tests -v
```

`test_rasterization.py` runs the rasterisation on a small synthetic study area and compares the rasters with a hand-computed result.

`test_verification.py` checks, on synthetic inputs, the attribute-dependent buffering of roads and railways, the removal of transport segments at wildlife crossing structures and the scenario reconstruction. A complete run can be compared with the expected rasters of the test dataset with `tools/compare_rasters.py`.

## Documentation

- [`docs/SCRIPTING.md`](docs/SCRIPTING.md) — running the whole workflow from a script
- [`docs/BENCHMARKING.md`](docs/BENCHMARKING.md) — performance report, repeatable benchmark and output comparison
- [`CHANGELOG.md`](CHANGELOG.md) — release history

## Citation

If you use FricMaps in academic work, please cite it. Version 1.2.1 is archived on Zenodo ([10.5281/zenodo.25391815](https://doi.org/10.5281/zenodo.25391815)) and the test dataset separately ([10.5281/zenodo.25386978](https://doi.org/10.5281/zenodo.25386978)). Citation metadata is provided in [`CITATION.cff`](CITATION.cff), and GitHub can generate a formatted citation from the *Cite this repository* button.

## Contributing

Bug reports and feature requests are welcome through the [issue tracker](https://github.com/a-kumm/FricMaps/issues). When reporting a processing problem, please attach the content of the **Logs** tab: it contains the resolved paths and per-step feature counts needed to reproduce the case.

## License

FricMaps uses a split licence, which is standard practice for scientific software:

| Material | Licence |
|----------|---------|
| **Source code** | [GNU GPL v3.0 or later](LICENSE) |
| **Documentation, classification table, figures** | [CC BY 4.0](LICENSE) (PART 2) |

The code is released under the GPL because FricMaps builds on QGIS, which is itself distributed under the GPL v2 or later; this is also a requirement of the official QGIS plugin repository. The documentation and the default classification table are released under CC BY 4.0 so that they can be freely reused, adapted and cited in scientific work, provided attribution is given.

Partner logos in `fricmaps_plugin/resources/` remain the property of their respective organisations and are not covered by either licence.

---

## Partners

<div align="center">
  <img src="fricmaps_plugin/resources/logo_terroiko.png" alt="Terroiko" height="60"/>
  &nbsp;&nbsp;&nbsp;&nbsp;
  <img src="fricmaps_plugin/resources/logo_live.png" alt="LIVE" height="60"/>
  &nbsp;&nbsp;&nbsp;&nbsp;
  <img src="fricmaps_plugin/resources/logo_unistra.png" alt="Universite de Strasbourg" height="60"/>
  &nbsp;&nbsp;&nbsp;&nbsp;
  <img src="fricmaps_plugin/resources/logo_ademe.png" alt="ADEME" height="60"/>
</div>

<p align="center">
  <i>Developed as part of the Polymor-FENCE project (ADEME, 2024-2026).</i>
</p>
