# Usage

## 1. Overview

**Zefir utils** generates analytical plots in PNG format and Excel files containing the data used to create those plots. The input data comes from optimization model results produced with **PyZefir**.

For every generated plot, the library creates:

- a PNG image of the plot;
- an Excel file with the data used for that specific plot.

The PNG and Excel files have the same base name. The contents of Excel files are generated automatically and cannot be configured separately.

For consistent results, use versions of `pyzefir` and `zefir-analytics` compatible with the versions used to produce the model results.

## 2. Running the generator

Run the command-line entry point with two input files:

    generate_plots config.ini graph_config.json

The files have different purposes:

- `config.ini` contains the configuration used to locate and read the model results.
- `graph_config.json` contains general plot settings and options for individual plot categories.

The generator produces PNG plots and corresponding Excel files.

## 3. Plot configuration (`graph_config.json`)

The JSON configuration consists of two levels:

1. **General options**, which define defaults used across plots.
2. **Plot-specific options**, which configure individual plot categories.

A plot-specific option can override a general setting for that plot. Options such as `path` allow a plot to use a different result path, which makes it possible to generate multiple versions of a plot using different data or parameters.

### 3.1. General options

| Option | Description |
|---|---|
| `power_unit` | Default unit displayed for power values. |
| `money_unit` | Default unit displayed for monetary values. |
| `money_scale` | Multiplier applied to monetary values. |
| `power_scale` | Multiplier applied to power values. |
| `dpi` | Resolution of generated PNG images, in dots per inch. |
| `tol` | Tolerance used when deciding whether small values should be treated as insignificant in plots. |
| `plots_dir` | Directory used to store generated plots and their corresponding Excel files. |
| `base_year` | Base year used when presenting model results. |
| `default_plot_size` | Default plot dimensions, expressed as `[width, height]` in inches. |
| `aggregate_prefix` | Prefix used to identify aggregate tags in model results. |
| `aggregate_order` | Desired order of aggregates when they are presented in plots. |
| `substation_types` | Generator types representing substations, such as transformers. These types can be excluded from selected plots to avoid displaying transferred energy as additional generation or demand. |

Example:

    {
        "power_unit": "GW",
        "money_unit": "PLN",
        "money_scale": 1,
        "power_scale": 1,
        "dpi": 100,
        "tol": 0.1,
        "plots_dir": "plots",
        "base_year": 2025,
        "default_plot_size": [15, 10],
        "aggregate_prefix": "TAG__AGGREGATE__",
        "aggregate_order": ["DISTRICT_HEATING", "KSE", "COAL", "GAS"],
        "substation_types": []
    }

The values above are illustrative. Use prefixes and aggregate names matching the tags in the model results.

### 3.2. Common plot-specific options

The following options can appear inside individual plot configurations when supported by that plot category.

| Option | Description |
|---|---|
| `path` | Overrides the default result path used by a plot. It can be used to generate another version of a plot based on a different result path. |
| `power_unit` | Overrides the default power unit for the selected plot. |
| `power_scale` | Overrides the default power multiplier for the selected plot. |
| `money_unit` | Overrides the default monetary unit for the selected plot. |
| `money_scale` | Overrides the default monetary multiplier for the selected plot. |
| `tol` | Overrides the default tolerance for the selected plot. |
| `ignored_types` | List of generator or technology types excluded from the plot. |
| `color_tag_prefix` | Prefix used to find color tags associated with model elements. |
| `show_storage_power` | Enables displaying storage power. This is useful because the model's default optimized quantity is power for generators but energy capacity for storage. Enabling this option allows storage power to be shown as well, avoiding a misleading comparison of different quantities. |
| `separate_dump_plots` | Controls whether energy-dump results are presented in separate plots. |
| `fix_storage` | Corrects storage generation and load profiles for charging and discharging efficiencies. Without this option, the plotted values represent power at the storage unit without applying discharging efficiency. |
| `et_type_to_et_demand` | Maps energy-type identifiers to the corresponding demand identifiers used by hourly summary plots. |
| `hour_range` | Defines the hour ranges included in hourly plots. Each range is specified as `[start, end]`. |
| `count_dump_energy` | Controls whether dumped energy is included in the relevant levelized-cost calculation. |
| `dump_energy_price` | Price assigned to dumped energy when it is included in the relevant levelized-cost calculation. |

Only use an option in plot categories that support it. The examples in the following sections show where the options are used.

### 3.3. Repeating a plot with different settings

Some plot categories accept a list of configurations instead of a single object. Each list element defines a separate plot variant. This can be used, for example, to create a standard plot and a second plot that excludes selected types or uses a different result path.

Example:

    "TotalCostPlot": [
        {
            "aggregate_prefix": "TAG__AGGREGATE__",
            "color_tag_prefix": "TAG__COLOR__",
            "money_unit": "mld PLN",
            "money_scale": 1e-3,
            "tol": 0.001
        },
        {
            "path": "total_cost_no_ens",
            "ignored_types": ["COLD_ENS"],
            "aggregate_prefix": "TAG__AGGREGATE__",
            "color_tag_prefix": "TAG__COLOR__",
            "money_unit": "mld PLN",
            "money_scale": 1e-3,
            "tol": 0.001
        }
    ]

The second configuration uses a different result path and excludes `COLD_ENS`. This creates an additional plot variant. The exact output naming and directory behavior depend on the configured result path and the implementation of the plot category.

## 4. Plot categories and options

An empty object, for example `"FractionPlot": {}`, enables a plot category with its default behavior. Add options inside the object to customize that category.

### 4.1. Hourly plots

**Configuration key:** `HourlyPlots`

Hourly plots present time-dependent model results over selected hour ranges.

| Option | Description |
|---|---|
| `hour_range` | List of hour ranges. Each range is `[start, end]`. |

Example:

    "HourlyPlots": {
        "hour_range": [[0, 8760]]
    }

The example selects the full 8760-hour period. Adjust the ranges to generate plots for selected periods.

### 4.2. Generation plots

Generation plots present energy generation results. Aggregated and non-aggregated variants are configured separately.

**Configuration keys:** `GenerationPlot`, `AggregatedGenerationPlot`

Options used in these categories:

| Option | Description |
|---|---|
| `power_unit` | Unit displayed for generation. |
| `power_scale` | Multiplier applied to generation values. |
| `tol` | Tolerance for insignificant values. |
| `ignored_types` | Types excluded from the plot. |
| `color_tag_prefix` | Prefix used to identify colors in aggregated plots. |
| `separate_dump_plots` | Separates energy-dump results into additional plots when supported. |

Example:

    "AggregatedGenerationPlot": {
        "color_tag_prefix": "TAG__COLOR__",
        "power_unit": "TW",
        "power_scale": 1e-3,
        "tol": 0.0001,
        "separate_dump_plots": true,
        "ignored_types": []
    },
    "GenerationPlot": {
        "power_unit": "TW",
        "power_scale": 1e-3,
        "tol": 0.0001,
        "ignored_types": []
    }

### 4.3. Installed capacity plots

Installed capacity plots present installed generation capacity. Aggregated and non-aggregated variants are configured separately.

**Configuration keys:** `InstalledCapacityPlot`, `AggregatedInstalledCapacityPlot`

Options used in these categories:

| Option | Description |
|---|---|
| `show_storage_power` | Also displays storage power, in addition to the storage capacity used by the model's default optimization representation. |
| `ignored_types` | Types excluded from the plot. |
| `color_tag_prefix` | Prefix used to identify colors in aggregated plots. |
| `power_unit` | Unit displayed for power values, where applicable. |
| `power_scale` | Multiplier applied to power values, where applicable. |
| `tol` | Tolerance for insignificant values. |

Example:

    "AggregatedInstalledCapacityPlot": {
        "color_tag_prefix": "TAG__COLOR__",
        "power_unit": "GW",
        "power_scale": 1,
        "tol": 0.01,
        "show_storage_power": true,
        "ignored_types": []
    },
    "InstalledCapacityPlot": {
        "power_unit": "GW",
        "power_scale": 1,
        "tol": 0.01,
        "show_storage_power": true,
        "ignored_types": []
    }

### 4.4. Fraction plots

**Configuration key:** `FractionPlot`

Fraction plots present the shares of individual elements in a total. The category can be enabled with an empty configuration:

    "FractionPlot": {}

### 4.5. Fuel plots

**Configuration key:** `FuelPlot`

Fuel plots present fuel-related results.

| Option | Description |
|---|---|
| `ignored_types` | Types excluded from the plot. |
| `power_unit` | Unit displayed for the plotted values. The example uses `Unit`. |
| `tol` | Tolerance for insignificant values. |

Example:

    "FuelPlot": {
        "ignored_types": ["KSE"],
        "power_unit": "Unit",
        "tol": 0.0001
    }

### 4.6. Emissions plots

**Configuration key:** `EmissionsPlot`

Emissions plots present model emissions results. The configuration can be a single object or a list of objects to generate multiple variants.

| Option | Description |
|---|---|
| `power_unit` | Unit displayed for the values. The examples use `Unit`. |
| `tol` | Tolerance for insignificant values. |
| `ignored_types` | Types excluded from the plot. |
| `path` | Alternative result path for a plot variant. |

Example with two variants:

    "EmissionsPlot": [
        {
            "power_unit": "Unit",
            "tol": 0.0001
        },
        {
            "path": "emissions_no_kse",
            "power_unit": "Unit",
            "tol": 0.0001,
            "ignored_types": []
        }
    ]

### 4.7. Cost plots

Cost-related results can be presented using several plot categories.

**Configuration keys:** `CostPlot`, `TotalCostPlot`, `TechCostPlot`

Common options include:

| Option | Description |
|---|---|
| `money_unit` | Unit displayed for monetary values. |
| `money_scale` | Multiplier applied to monetary values. |
| `aggregate_prefix` | Prefix used to identify aggregate tags. |
| `color_tag_prefix` | Prefix used to identify color tags. |
| `tol` | Tolerance for insignificant values. |
| `ignored_types` | Types excluded from the plot. |
| `path` | Alternative result path for a plot variant. |

Example:

    "CostPlot": {
        "money_unit": "mld PLN",
        "money_scale": 1e-3
    },
    "TotalCostPlot": {
        "aggregate_prefix": "TAG__AGGREGATE__",
        "money_unit": "mld PLN",
        "money_scale": 1e-3,
        "tol": 0.0001
    },
    "TechCostPlot": {
        "aggregate_prefix": "TAG__AGGREGATE__",
        "money_scale": 1e-3,
        "money_unit": "mld PLN",
        "tol": 0.01
    }

`TotalCostPlot` can also be configured as a list to generate multiple variants.

### 4.8. Levelized cost plots

**Configuration keys:** `LevelizedCostsPlot`, `AggLCOETechCostPlot`, `TotalSystemLCOEByYearPlot`

These categories configure levelized cost indicators.

| Option | Description |
|---|---|
| `count_dump_energy` | Controls whether dumped energy is included in the relevant levelized-cost calculation. |
| `dump_energy_price` | Price assigned to dumped energy when it is included in the calculation. |
| `aggregate_prefix` | Prefix used to identify aggregate tags, where applicable. |
| `money_unit` | Unit displayed for monetary values. |
| `money_scale` | Multiplier applied to monetary values. |
| `tol` | Tolerance for insignificant values. |

Example:

    "LevelizedCostsPlot": {
        "count_dump_energy": true,
        "dump_energy_price": 400
    },
    "AggLCOETechCostPlot": {
        "aggregate_prefix": "TAG__AGGREGATE__",
        "money_scale": 1,
        "money_unit": "PLN",
        "tol": 0.01
    },
    "TotalSystemLCOEByYearPlot": {
        "money_unit": "PLN/MWh",
        "money_scale": 1000,
        "tol": 0.0001
    }

### 4.9. Demand plots

**Configuration key:** `DemandPlot`

Demand plots present model demand results. The category can be enabled with an empty configuration:

    "DemandPlot": {}

### 4.10. ENS plots

**Configuration key:** `EnsPlot`

ENS plots present energy-not-served results. The category can be enabled with an empty configuration:

    "EnsPlot": {}

### 4.11. Hourly summary plots

**Configuration key:** `HourlySummaryPlots`

Hourly summary plots use a mapping between energy-type identifiers and demand identifiers.

| Option | Description |
|---|---|
| `et_type_to_et_demand` | Maps each energy type to the corresponding demand identifier used in the summary. |

Example:

    "HourlySummaryPlots": {
        "et_type_to_et_demand": {
            "ELECTRICITY_END": "EE_SUBSTATION",
            "HEAT_END": "HEAT_SUBSTATION",
            "ELECTRICITY_USABLE": "ELECTRICITY_USABLE",
            "HEAT_USABLE": "HEAT_USABLE"
        }
    }

### 4.12. Aggregated hourly summary plots

**Configuration key:** `AggregatedHourlySummaryPlots`

Aggregated hourly summaries combine hourly information using configured mappings and aggregation tags.

| Option | Description |
|---|---|
| `color_tag_prefix` | Prefix used to identify color tags. |
| `separate_dump_plots` | Controls whether energy-dump results are presented separately. |
| `fix_storage` | Corrects storage generation and load profiles for charging and discharging efficiencies. |
| `et_type_to_et_demand` | Maps energy-type identifiers to demand identifiers. |
| `tol` | Tolerance for insignificant values. |
| `ignored_types` | Types excluded from the plot. |

Example:

    "AggregatedHourlySummaryPlots": {
        "color_tag_prefix": "TAG__COLOR__",
        "separate_dump_plots": true,
        "fix_storage": true,
        "et_type_to_et_demand": {
            "ELECTRICITY_END": "EE_SUBSTATION",
            "HEAT_END": "HEAT_SUBSTATION",
            "ELECTRICITY_USABLE": "ELECTRICITY_USABLE",
            "HEAT_USABLE": "HEAT_USABLE"
        },
        "tol": 0.01,
        "ignored_types": []
    }

## 5. Output files

The generator creates PNG plots and Excel files containing the data used for those plots.

For each plot:

- the PNG file contains the rendered visualization;
- the Excel file contains the data used to generate that visualization;
- both files use the same base name.

The output directory is controlled by `plots_dir` in `graph_config.json`.

Excel contents are generated automatically from the data used by each plot. The Excel structure and contents cannot be configured independently.

## 6. Configuration examples

The following examples show typical configuration patterns. They are fragments of `graph_config.json`; combine the required general options and plot categories into one valid JSON object.

### 6.1. Minimal configuration

    {
        "power_unit": "GW",
        "money_unit": "PLN",
        "money_scale": 1,
        "power_scale": 1,
        "dpi": 100,
        "tol": 0.1,
        "plots_dir": "plots",
        "base_year": 2025,
        "default_plot_size": [15, 10],
        "aggregate_prefix": "TAG__AGGREGATE__",
        "aggregate_order": ["KSE", "COAL", "GAS"],
        "substation_types": [],
        "GenerationPlot": {},
        "InstalledCapacityPlot": {},
        "DemandPlot": {},
        "FractionPlot": {}
    }

### 6.2. Plot variants with a different result path

    {
        "power_unit": "GW",
        "money_unit": "PLN",
        "plots_dir": "plots",
        "TotalCostPlot": [
            {
                "money_unit": "mld PLN",
                "money_scale": 1e-3,
                "tol": 0.001
            },
            {
                "path": "total_cost_no_ens",
                "ignored_types": ["COLD_ENS"],
                "money_unit": "mld PLN",
                "money_scale": 1e-3,
                "tol": 0.001
            }
        ]
    }

## 7. Notes

- JSON keys are case-sensitive. Use plot category names exactly as shown in this guide.
- Values in `aggregate_prefix`, `color_tag_prefix`, `aggregate_order`, `ignored_types`, and `et_type_to_et_demand` must correspond to identifiers used by the model results.
- Plot-specific options should be placed inside the corresponding plot category, not at the top level.
- A plot category may accept either one configuration object or a list of objects for multiple variants, as shown for `TotalCostPlot` and `EmissionsPlot`.
- The examples document the options present in the supplied configurations. Options not shown here may exist in the implementation; consult the source code if you need to verify additional behavior.
