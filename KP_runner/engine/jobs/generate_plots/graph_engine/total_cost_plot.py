import os
from functools import lru_cache

import matplotlib
import numpy as np
import pandas as pd
from matplotlib import pyplot as plt

from KP_runner.engine.jobs.generate_plots.graph_engine.cost_plot import CostPlot
from KP_runner.engine.jobs.generate_plots.graph_engine.single_graph_job_interface import (
    SingleGraphJobInterface,
)


class TotalCostPlot(CostPlot):
    def _get_transmission_costs(self) -> pd.DataFrame:
        data = pd.DataFrame()

        for line in self.engine.network.lines.values():
            tf = line.transmission_fee

            if not tf:
                continue

            flow = self.engine.result_dict["lines_results"]["flow"][line.name.replace(">", "")].stack().reset_index().rename(columns={0: "Total energy volume", "level_1": "Year"})
            tf = self.engine.network.transmission_fees[tf].fee

            flow["tf"] = tf[flow.Hour].values
            flow["cost"] = flow["tf"] * flow["Total energy volume"]

            tmp = flow[["Year", "cost"]].groupby("Year").sum().reset_index()
            tmp["Network element type"] = line.name

            if self.engine._years_binding is not None:
                tmp.Year = tmp.Year.astype(int).apply(lambda x: self.engine._years_binding[x])
            else:
                tmp.Year = tmp.Year.astype(int)

            data = pd.concat([data, tmp])

        data["cost"] *= self.engine._opt_config.hourly_scale * self.money_scale
        return data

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

        data = self._fix_capex_aggregation(data)

        if self.ignored_types is not None:
            data = data[~data["Network element type"].isin(self.ignored_types)]

        transmission_costs = self._get_transmission_costs()

        if self.aggregate_prefix:
            data, color_map = self._aggregate_types_by_tag_prefix(data, self.aggregate_prefix)
        else:
            color_map = self.types_colormap

        os.makedirs(self.path / "cumulative", exist_ok=True)
        os.makedirs(self.path / "separate", exist_ok=True)

        base_path = self.path

        # Total system costs

        total_data = data.drop(columns="Network element type").groupby("Year").sum()
        total_data['transmission'] = transmission_costs[["cost", "Year"]].groupby("Year").sum().loc[total_data.index].values

        self.path = base_path / "separate"
        self.generate_box_plot(
            data=total_data,
            color_map=self.COLOR_MAP,
            plot_name="Total system costs",
            y_label=f"Cost, {self.money_unit}",
        )

        total_data.to_excel(self.path / "Total system costs.xlsx")

        total_data_cumulative = total_data.copy()

        for year, n_years in self._years_aggregates.items():
            total_data_cumulative.loc[year] *= n_years

        total_data_cumulative = total_data_cumulative.cumsum()

        self.path = base_path / "cumulative"

        self.generate_box_plot(
            data=total_data_cumulative,
            color_map=self.COLOR_MAP,
            plot_name="Total system costs",
            y_label=f"Cost, {self.money_unit}",
        )
        total_data_cumulative.to_excel(self.path / "Total system costs.xlsx")

        # Separate costs

        self.path = base_path / "separate"

        data['cost'] = data[['capex', 'opex', 'fuel', 'emissions']].sum(axis=1)
        separate_data = pd.concat([data[['Year', 'Network element type', 'cost']], transmission_costs])

        separate_data = separate_data.groupby(
            ['Year', 'Network element type']
        ).sum().reset_index().pivot(index="Year", columns="Network element type", values="cost")

        self.generate_box_plot(
            data=separate_data,
            color_map=color_map | {line: 'black' for line in transmission_costs['Network element type'].unique()},
            plot_name="Separate costs",
            y_label=f"Cost, {self.money_unit}",
        )

        separate_data.to_excel(self.path / "Separate costs.xlsx")

        separate_data_cumulative = separate_data.copy()

        for year, n_years in self._years_aggregates.items():
            separate_data_cumulative.loc[year] *= n_years

        separate_data_cumulative = separate_data_cumulative.cumsum()

        self.path = base_path / "cumulative"

        self.generate_box_plot(
            data=separate_data_cumulative,
            color_map=color_map | {line: 'black' for line in transmission_costs['Network element type'].unique()},
            plot_name="Separate costs",
            y_label=f"Cost, {self.money_unit}",
        )
        separate_data_cumulative.to_excel(self.path / "Separate costs.xlsx")

        # total increasing sum
        self.path = base_path / "separate"

        total_data_sum = total_data.copy().sum(axis=1)

        fig, ax = plt.subplots(
            figsize=(
                self.config["default_plot_size"][0],
                self.config["default_plot_size"][1],
            )
        )

        ax.plot(total_data_sum.index, total_data_sum.values, color="black")

        ax.set_title("Total sum")
        ax.set_xlabel("Year")
        ax.set_ylabel(f"Cost, {self.money_unit}")

        fig.tight_layout()
        fig.savefig(self.path / "Total sum.png", dpi=self.config["dpi"])
        plt.close(fig)

        total_data_sum.to_excel(self.path / "Total sum.xlsx")

        self.path = base_path / "cumulative"

        total_data_sum = total_data.copy().sum(axis=1)

        for year, n_years in self._years_aggregates.items():
            total_data_sum.loc[year] *= n_years

        total_data_sum = total_data_sum.cumsum()

        total_data_sum.name = "cost"

        fig, ax = plt.subplots(
            figsize=(
                self.config["default_plot_size"][0],
                self.config["default_plot_size"][1],
            )
        )

        ax.plot(total_data_sum.index, total_data_sum.values, color="black")
        ax.set_title("Total increasing sum")
        ax.set_xlabel("Year")
        ax.set_ylabel(f"Cost, {self.money_unit}")

        fig.tight_layout()
        fig.savefig(self.path / "Total increasing sum.png", dpi=self.config["dpi"])

        plt.close(fig)

        total_data_sum.to_excel(self.path / "Total increasing sum.xlsx")

        # total plot per cost type

        self.path = base_path / "separate"

        for cost_type in ["capex", "opex", "fuel", "emissions"]:
            cost_data = data[['Year', 'Network element type', cost_type]].groupby(
                ['Year', 'Network element type']
            ).sum().reset_index().pivot(index="Year", columns="Network element type", values=cost_type)

            self.generate_box_plot(
                data=cost_data,
                color_map=color_map,
                plot_name=f"Total {cost_type}",
                y_label=f"Cost, {self.money_unit}",
            )

            cost_data.to_excel(self.path / f"Total {cost_type}.xlsx")

        # total plot per cost type cumulative

        self.path = base_path / "cumulative"

        for cost_type in ["capex", "opex", "fuel", "emissions"]:
            cost_data = data[['Year', 'Network element type', cost_type]].groupby(
                ['Year', 'Network element type']
            ).sum().reset_index().pivot(index="Year", columns="Network element type", values=cost_type)

            cost_data_cumulative = cost_data.copy()

            for year, n_years in self._years_aggregates.items():
                cost_data_cumulative.loc[year] *= n_years

            cost_data_cumulative = cost_data_cumulative.cumsum()

            self.generate_box_plot(
                data=cost_data_cumulative,
                color_map=color_map,
                plot_name=f"Total {cost_type}",
                y_label=f"Cost, {self.money_unit}",
            )

            cost_data_cumulative.to_excel(self.path / f"Total {cost_type}.xlsx")



