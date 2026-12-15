from functools import lru_cache

import matplotlib
import numpy as np
import pandas as pd
from matplotlib import pyplot as plt

from KP_runner.engine.jobs.generate_plots.graph_engine.generation_plot import (
    GenerationPlot,
)
from KP_runner.engine.jobs.generate_plots.graph_engine.single_graph_job_interface import (
    SingleGraphJobInterface,
)


class AggregatedGenerationPlot(GenerationPlot):
    def generate_plots(self):
        gen_data, color_map = self._get_data(
            "get_generation_sum", aggr_prefix=self.aggregate_prefix
        )
        ens_data = self._get_data("get_ens")
        dump_data, _ = self._get_data(
            "get_dump_energy_sum", aggr_prefix=self.aggregate_prefix
        )

        ens_data = ens_data.groupby(["Year"]).sum().reset_index()
        ens_data["Network element type"] = "ENS"
        ens_data.drop(columns="Network element name", inplace=True)

        if (
            "separate_dump_plots" in self.config[self.__class__.__name__]
            and self.config[self.__class__.__name__]["separate_dump_plots"]
        ):
            dump_data["Network element type"] = dump_data["Network element type"].apply(lambda x: f"{x}_dump")

        gen_data = pd.concat([gen_data, dump_data])
        gen_data = pd.concat([gen_data, ens_data])

        order = list(gen_data["Network element type"].unique())

        gen_data = (
            gen_data.groupby(["Year", "Network element type"])
            .sum()
            .reset_index()
            .sort_values(by="Network element type")
        )

        gen_data.sort_values(
            by=["Network element type"],
            key=lambda x: x.map(lambda x: order.index(x)),
            inplace=True,
        )

        load_data, load_colormap = self._get_data(
            "get_load_sum",
            drop_types=self.substation_types,
            aggr_prefix=self.aggregate_prefix,
        )

        gen_demand_data, dem_colormap = self._get_data(
            "get_generation_demand",
            drop_types=self.substation_types,
            aggr_prefix=self.aggregate_prefix,
        )

        ee_types = [
            col
            for col in gen_data.columns
            if col not in ["Year", "Network element type"]
        ]

        for ee_type in ee_types:
            self.generate_output(
                gen_data=gen_data,
                load_data=load_data,
                gen_demand_data=gen_demand_data,
                ee_type=ee_type,
                color_map=color_map | load_colormap | dem_colormap | {"ENS": "grey"} | {f"{k}_dump": v for k, v in color_map.items()},
            )
