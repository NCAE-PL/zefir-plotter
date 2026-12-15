from functools import lru_cache

import matplotlib
import numpy as np
import pandas as pd
from matplotlib import pyplot as plt

from KP_runner.engine.jobs.generate_plots.graph_engine.cost_plot import CostPlot
from KP_runner.engine.jobs.generate_plots.graph_engine.single_graph_job_interface import (
    SingleGraphJobInterface,
)


class TechCostPlot(CostPlot):
    def generate_plots(self):
        global_data = self.engine.source_params.get_global_capex_opex(
            level="type"
        ).reset_index()

        local_data = (
            self.engine.source_params.get_local_capex_opex()
            .fillna(0)
            .reset_index()
            .rename(columns={"Network element name": "Network element type"})
        )

        fuel_data = self.engine.source_params.get_fuel_cost(level="type")

        fuel_data["total"] = fuel_data.sum(axis=1)
        fuel_data = fuel_data["total"].reset_index()

        emission_fee_data = self.engine.source_params.get_emission_fee_total_cost(
            level="type"
        )
        emission_fee_data["total"] = emission_fee_data.sum(axis=1)
        emission_fee_data = emission_fee_data["total"].reset_index()

        data = pd.concat([global_data, local_data])

        data = pd.merge(
            data, fuel_data, on=["Year", "Network element type"], how="outer"
        )
        data.rename(columns={"total": "fuel"}, inplace=True)
        data = pd.merge(
            data, emission_fee_data, on=["Year", "Network element type"], how="outer"
        )
        data.rename(columns={"total": "emissions"}, inplace=True)

        data.fillna(0, inplace=True)

        data[
            [col for col in data.columns if col not in ["Year", "Network element type"]]
        ] *= self.money_scale

        if self.aggregate_prefix:
            data, _ = self._aggregate_types_by_tag_prefix(data, self.aggregate_prefix)

        for unit_type in data["Network element type"].unique():
            self.generate_box_plot(
                data.loc[data["Network element type"] == unit_type]
                .drop(columns=["Network element type"])
                .groupby("Year")
                .sum(),
                self.COLOR_MAP,
                plot_name=f"{unit_type}_costs",
                y_label=f"{unit_type} costs, {self.money_unit}",
            )

        data.to_excel(self.path / f"costs.xlsx")
