import json
import logging
import os.path
from concurrent.futures import wait
from pathlib import Path
from sys import argv

from matplotlib import pyplot as plt
from zefir_analytics import ZefirEngine

from KP_runner.engine.job_interface import JobInterface
from KP_runner.engine.jobs.generate_plots.graph_engine.demand_plot import DemandPlot
from KP_runner.engine.jobs.generate_plots.graph_engine.emissions_plot import (
    EmissionsPlot,
)
from KP_runner.engine.jobs.generate_plots.graph_engine.ens_plot import EnsPlot
from KP_runner.engine.jobs.generate_plots.graph_engine.fuel_plot import FuelPlot
from KP_runner.engine.jobs.generate_plots.graph_engine.hourly_plots.aggr_hourly_gen_demand_plots import (
    AggrHourlyGenerationDemandPlots,
)
from KP_runner.engine.jobs.generate_plots.graph_engine.aggregated_generation_plot import (
    AggregatedGenerationPlot,
)
from KP_runner.engine.jobs.generate_plots.graph_engine.aggregated_installed_capacity_plot import (
    AggregatedInstalledCapacityPlot,
)
from KP_runner.engine.jobs.generate_plots.graph_engine.cost_plot import CostPlot
from KP_runner.engine.jobs.generate_plots.graph_engine.flow_plot import FlowPlot
from KP_runner.engine.jobs.generate_plots.graph_engine.fraction_plot import FractionPlot
from KP_runner.engine.jobs.generate_plots.graph_engine.generation_plot import (
    GenerationPlot,
)
from KP_runner.engine.jobs.generate_plots.graph_engine.hourly_plots.aggr_hourly_storage_plots import (
    AggrHourlyStoragePlots,
)
from KP_runner.engine.jobs.generate_plots.graph_engine.hourly_plots.lbs_hourly_storage_plots import (
    LbsHourlyStoragePlots,
)
from KP_runner.engine.jobs.generate_plots.graph_engine.hourly_plots.aggregated_dump_plots import (
    AggregatedDumpPlots,
)
from KP_runner.engine.jobs.generate_plots.graph_engine.hourly_plots.aggregated_generation_demand_plots import (
    AggregatedGenerationDemandPlots,
)
from KP_runner.engine.jobs.generate_plots.graph_engine.hourly_plots.aggregated_generation_plots import (
    AggregatedGenerationPlots,
)
from KP_runner.engine.jobs.generate_plots.graph_engine.hourly_plots.aggregated_hourly_summary_plots import (
    AggregatedHourlySummaryPlots,
)
from KP_runner.engine.jobs.generate_plots.graph_engine.hourly_plots.aggregated_total_plots import (
    AggregatedTotalPlots,
)
from KP_runner.engine.jobs.generate_plots.graph_engine.hourly_plots.dump_plots import (
    HourlyDumpPlots,
)
from KP_runner.engine.jobs.generate_plots.graph_engine.hourly_plots.generation_demand_plots import (
    GenerationDemandPlots,
)
from KP_runner.engine.jobs.generate_plots.graph_engine.hourly_plots.generation_plots import (
    HourlyGenerationPlots,
)
from KP_runner.engine.jobs.generate_plots.graph_engine.hourly_plots.hourly_summary_plots import (
    TotalPlots,
    HourlySummaryPlots,
)
from KP_runner.engine.jobs.generate_plots.graph_engine.hourly_plots.lbs_hourly_plots import (
    LbsHourlyPlots,
)
from KP_runner.engine.jobs.generate_plots.graph_engine.installed_capacity_plot import (
    InstalledCapacityPlot,
)
from KP_runner.engine.jobs.generate_plots.graph_engine.lbs_generation_plot import (
    LbsGenerationPlot,
)
from KP_runner.engine.jobs.generate_plots.graph_engine.lbs_installed_capacity_plot import (
    LbsInstalledCapacityPlot,
)
from KP_runner.engine.jobs.generate_plots.graph_engine.levelized_costs_plot import (
    LevelizedCostsPlot,
)
from KP_runner.engine.jobs.generate_plots.graph_engine.max_generation_plot import MaxGenerationPlot
from KP_runner.engine.jobs.generate_plots.graph_engine.merit_order_plot import (
    MeritOrderPlot,
)
from KP_runner.engine.jobs.generate_plots.graph_engine.single_graph_job_interface import (
    SingleGraphJobInterface,
)
from KP_runner.engine.jobs.generate_plots.graph_engine.tech_cost_plot import (
    TechCostPlot,
)
from KP_runner.engine.jobs.generate_plots.graph_engine.total_cost_plot import TotalCostPlot
from KP_runner.engine.jobs.generate_plots.graph_engine.total_levelized_costs_plot import TotalLevelizedCostsPlot

# from KP_runner.engine.jobs.generate_plots.fuel_usage import plot_fuel_usage


_logger = logging.getLogger(__name__)


class GraphEngine(JobInterface):
    GRAPH_JOBS: list[tuple[type(SingleGraphJobInterface), str]] = [
        # _____________________old (not maintained)________________________
        # (SlawekPlots, '/slawek_plots'),
        (HourlyGenerationPlots, "/hourly_plots/generation_plots"),
        (AggregatedGenerationPlots, "/hourly_plots/aggregated_generation_plots"),
        (GenerationDemandPlots, "/hourly_plots/generation_demand_plots"),
        (
            AggregatedGenerationDemandPlots,
            "/hourly_plots/aggregated_generation_demand_plots",
        ),
        (TotalPlots, "/hourly_plots/total_plots"),
        (AggregatedTotalPlots, "/hourly_plots/aggregated_total_plots"),
        # _____________________new (maintained)________________________
        (GenerationPlot, "/generation/generation"),
        (AggregatedGenerationPlot, "/generation/aggregated_generation"),
        (InstalledCapacityPlot, "/installed_capacity"),
        (AggregatedInstalledCapacityPlot, "/installed_capacity"),
        (CostPlot, "/costs"),
        (FuelPlot, "/fuel"),
        (EmissionsPlot, "/emissions"),
        (LevelizedCostsPlot, "/levelized_costs"),
        (TotalLevelizedCostsPlot, "/total_levelized_costs"),
        (HourlySummaryPlots, "/hourly_plots/hourly_summary_plots"),
        (AggregatedHourlySummaryPlots, "/hourly_plots/aggregated_hourly_summary_plots"),
        (AggregatedDumpPlots, "/hourly_plots/aggregated_dump_plots"),
        (HourlyDumpPlots, "/hourly_plots/dump_plots"),
        (FractionPlot, "/fraction"),
        (MeritOrderPlot, "/merit_order"),
        (FlowPlot, "/flow_plot"),
        (LbsGenerationPlot, "/generation/lbs_generation"),
        (LbsInstalledCapacityPlot, "/installed_capacity/lbs_installed_capacity"),
        (LbsHourlyPlots, "/hourly_plots/lbs_hourly_plots"),
        (
            AggrHourlyGenerationDemandPlots,
            "/hourly_plots/aggr_hourly_plots",
        ),
        (LbsHourlyStoragePlots, "/hourly_plots/lbs_hourly_storage_plots"),
        (AggrHourlyStoragePlots, "/hourly_plots/aggr_hourly_storage_plots"),
        (TechCostPlot, "/tech_cost"),
        (TotalCostPlot, "/total_cost"),
        (MaxGenerationPlot, "/max_generation"),
        (EnsPlot, "/ens_plot"),
        (DemandPlot, "/demand"),
    ]

    # deprecated (only for reference)
    DEFAULT_CONFIG = {
        "power_unit": "MW",
        "money_unit": "PLN",
        "money_scale": 1e6,
        "power_scale": 1e3,
        "dpi": 300,
        "tol": 1e2,
        "plots_dir": "plots",
        "base_year": 2024,
        "default_plot_size": (15, 10),
        "color_prefix": "color_",
        "aggregate_prefix": "TAG__AGGREGATE__",
        "aggregate_order": [
            "DISTRICT_HEATING",
            "KSE",
            "NUCLEAR",
            "COAL",
            "LIGNITE",
            "GAS",
            "OIL",
            "BIOMASS",
            "BIOGAS",
            "HYDRO",
            "HYDRO_ESP",
            "EENERGY",
            "WIND_ONSHORE",
            "WIND_OFFSHORE",
            "SUN_SMALL_SCALE",
            "SUN",
            "LOCAL_RES_TO_KSE",
        ],
        "substation_types": [
            "EE_SUBSTATION",
            "HEAT_SUBSTATION",
            "EE_SUBSTATION_REV",
            "HEAT_SUBSTATION_REV",
        ],
        "HourlyPlots": {
            "hour_range": [(0, 8760)],
        },
        "MeritOrderPlot": {
            "energy_types": ["HEAT_END", "ELECTRICITY_END"],
            "color_tag_prefix": None,
        },
        "AggregatedGenerationPlots": {
            "color_tag_prefix": "TAG__COLOR__",
        },
        "GenerationDemandPlots": {
            "et_type_to_et_demand": {
                "ELECTRICITY_END": "ELECTRICITY_USABLE",
                "HEAT_END": "HEAT_USABLE",
                "ELECTRICITY_USABLE": "ELECTRICITY_USABLE",
                "HEAT_USABLE": "HEAT_USABLE",
            },
        },
        "AggregatedGenerationDemandPlots": {
            "color_tag_prefix": "TAG__COLOR__",
        },
        "AggregatedTotalPlots": {
            "color_tag_prefix": "TAG__COLOR__",
        },
        "AggregatedHourlySummaryPlots": {
            "color_tag_prefix": "TAG__COLOR__",
        },
        "AggregatedGenerationPlot": {
            "color_tag_prefix": "TAG__COLOR__",
        },
        "AggregatedInstalledCapacityPlot": {
            "color_tag_prefix": "TAG__COLOR__",
        },
        "CostPlot": {
            "money_unit": "mld PLN",
            "money_scale": 1e-3,
        },
        "AggregatedDumpPlots": {
            "color_tag_prefix": "TAG__COLOR__",
        },
    }

    def __init__(
        self,
        config_path: Path = Path("config.ini"),
        graph_config_path: Path = Path("graph_config.json"),
        dependencies: "list[JobInterface]" = None,
    ):
        self.config_path = config_path
        self.graph_config_path = graph_config_path
        super().__init__(f"Graph engine", dependencies=dependencies)

    def get_config(self) -> dict:
        # res_config = GraphEngine.DEFAULT_CONFIG.copy()
        # if os.path.exists('graph_config.json'):
        #     with open('graph_config.json', 'r') as f:
        #         res_config = GraphEngine.DEFAULT_CONFIG.copy()
        #         for key, value in json.load(f).items():
        #             if key in res_config:
        #                 if isinstance(value, dict):
        #                     res_config[key].update(value)
        #                 else:
        #                     res_config[key] = value
        #             else:
        #                 res_config[key] = value
        # return res_config

        if os.path.exists(self.graph_config_path):
            with open(self.graph_config_path, "r") as f:
                return json.load(f)
        raise FileNotFoundError(f"{self.graph_config_path} not found")

    @staticmethod
    def generate_type_colors(
        engine: ZefirEngine, tag_prefix: str | None = None
    ) -> dict:
        types_list = sorted(
            list(engine.network.generator_types.keys())
            + list(engine.network.storage_types.keys())
        )

        c_map = plt.get_cmap("gist_ncar").resampled(len(types_list))

        types_colormap = {name: c_map(i) for i, name in enumerate(types_list)}

        if tag_prefix:
            for name, type in engine.network.generator_types.items():
                if any(tag.startswith(tag_prefix) for tag in type.tags):
                    types_colormap[name] = [
                        tag.replace(tag_prefix, "")
                        for tag in type.tags
                        if tag.startswith(tag_prefix)
                    ][0]
            for name, type in engine.network.storage_types.items():
                if any(tag.startswith(tag_prefix) for tag in type.tags):
                    types_colormap[name] = [
                        tag.replace(tag_prefix, "")
                        for tag in type.tags
                        if tag.startswith(tag_prefix)
                    ][0]

        return types_colormap

    def _run_job(self) -> None:
        config = self.get_config()
        engine = ZefirEngine.create_from_config(self.config_path)

        scenario_name = engine._scenario_name

        types_colors = self.generate_type_colors(engine)

        jobs = [
            job(
                engine=engine,
                config=config,
                types_colormap=(
                    self.generate_type_colors(
                        engine, config[job.__name__]["color_tag_prefix"]
                    )
                    if job.__name__ in config
                    and "color_tag_prefix" in config[job.__name__]
                    and config[job.__name__]["color_tag_prefix"]
                    else types_colors
                ),
                path=Path(config["plots_dir"]) / (scenario_name + path),
            )
            for job, path in self.GRAPH_JOBS
            if job.__name__ in config and isinstance(config[job.__name__], dict)
        ]

        for job_class, job_path in self.GRAPH_JOBS:
            job_name = job_class.__name__
            if job_name in config and isinstance(config[job_name], list):
                for job in config[job_name]:
                    new_config = config.copy()
                    new_config[job_name] = job
                    jobs.append(
                        job_class(
                            engine=engine,
                            config=new_config,
                            types_colormap=(
                                self.generate_type_colors(
                                    engine, new_config[job_name]["color_tag_prefix"]
                                )
                                if job_name in new_config
                                and "color_tag_prefix" in new_config[job_name]
                                and new_config[job_name]["color_tag_prefix"]
                                else types_colors
                            ),
                            path=Path(config["plots_dir"]) / (scenario_name + job_path),
                        )
                    )

        if self.executor and self.executor.max_workers > 1:
            for job in jobs:
                self.executor.submit(job)

            wait([job.feature for job in jobs])
        else:
            for job in jobs:
                _logger.info(f"Running {job}")
                job._run_job()


def main():
    config_path = Path(argv[1])

    if len(argv) > 2:
        config = Path(argv[2])
        job = GraphEngine(config_path=config_path, graph_config_path=config)
    else:
        job = GraphEngine()

    # os.chdir(data_dir)

    job._run_job()

    # with open('graph_config.json', 'w') as f:
    #     json.dump(GraphEngine.DEFAULT_CONFIG, f, indent=4)

    # engine = Engine(max_workers=20)
    # graph_engine = GraphEngine()
    # engine.run([graph_engine])

    # plot_fuel_usage()


if __name__ == "__main__":
    main()
