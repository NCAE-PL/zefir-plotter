import pandas as pd
from matplotlib import pyplot as plt

from KP_runner.engine.jobs.generate_plots.graph_engine.hourly_plots.generation_demand_plots import (
    GenerationDemandPlots,
)
from KP_runner.engine.jobs.generate_plots.graph_engine.hourly_plots.hourly_plots_interface import (
    HourlyPlots,
)
from KP_runner.engine.jobs.generate_plots.graph_engine.hourly_plots.hourly_summary_plots import (
    TotalPlots,
)


class AggregatedTotalPlots(TotalPlots):
    def generate_plots(self) -> None:
        gen_data, gen_color_map = self._aggregate_types_by_tag_prefix(
            self._get_hourly_data("get_generation_sum"), self.config["aggregate_prefix"]
        )
        load_data, load_color_map = self._aggregate_types_by_tag_prefix(
            self.preprocess_to_negative_data(
                data=self._get_hourly_data(
                    "get_load_sum", drop_types=self.substation_types
                ),
            ),
            self.config["aggregate_prefix"],
            sufix="_load",
        )
        gen_demand_data, gen_demand_color_map = self._aggregate_types_by_tag_prefix(
            self.preprocess_to_negative_data(
                data=self._get_hourly_data(
                    "get_generation_demand", drop_types=self.substation_types
                ),
            ),
            self.config["aggregate_prefix"],
            sufix="_demand",
        )
        color_map = {**gen_color_map, **load_color_map, **gen_demand_color_map}
        self.generate_output(
            gen_data=gen_data,
            load_data=load_data,
            gen_demand_data=gen_demand_data,
            color_map=color_map,
        )
