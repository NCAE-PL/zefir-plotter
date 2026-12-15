from functools import lru_cache

import matplotlib
import numpy as np
import pandas as pd
from matplotlib import pyplot as plt
from pyzefir.model.network_aggregator import NetworkAggregator

from KP_runner.engine.jobs.generate_plots.graph_engine.single_graph_job_interface import (
    SingleGraphJobInterface,
)


class CostPlot(SingleGraphJobInterface):
    COLOR_MAP = {
        "capex": "tab:blue",
        "opex": "tab:orange",
        "emissions": "tab:green",
        "fuel": "tab:red",
        "transmission": "tab:purple",
    }

    def _fix_capex_aggregation(self, data: pd.DataFrame) -> pd.DataFrame:
        for year, n_years in self._years_aggregates.items():
            data.loc[data.Year == year, "capex"] /= n_years

        return data

    def generate_box_plot(
        self, data: pd.DataFrame, color_map: dict, plot_name="cost", y_label="Costs"
    ):
        fig, ax = plt.subplots(
            figsize=(
                self.config["default_plot_size"][0],
                self.config["default_plot_size"][1],
            )
        )

        bottom = np.zeros(len(data))

        for type in data.columns:
            if data[type].max() > self.tol:
                ax.bar(
                    data.index + self.base_year,
                    data[type],
                    color=color_map[type],
                    label=type,
                    bottom=bottom,
                )
                bottom += data[type]

        ax.set_ylabel(y_label)
        ax.set_xlabel("Year")
        ax.set_title(f"Costs by year")
        ax.grid(axis="y")
        ax.set_xticks(data.index + self.base_year)

        ax.legend(loc="upper left", bbox_to_anchor=(1, 1))
        handles, labels = ax.get_legend_handles_labels()
        ax.legend(reversed(handles), reversed(labels), loc="upper left", bbox_to_anchor=(1, 1))

        fig.tight_layout()
        fig.savefig(self.path / f"{plot_name}.png", dpi=self.config["dpi"])
        plt.close(fig)

    def get_cost_data(self) -> dict[str, pd.DataFrame]:
        res = {}
        e_type_to_unit_type = self.get_types_by_energy_type()

        for e_type, unit_types in e_type_to_unit_type.items():
            global_cost_data = self.engine.source_params.get_global_capex_opex(
                level="type"
            ).reset_index()
            global_cost_data = global_cost_data[
                global_cost_data["Network element type"].isin(unit_types)
            ]
            global_cost_data = global_cost_data.drop(columns=["Network element type"])

            local_cost_data = (
                self.engine.source_params.get_local_capex_opex().reset_index()
            )
            local_cost_data = local_cost_data[
                local_cost_data["Network element name"].isin(unit_types)
            ]
            local_cost_data = local_cost_data.drop(columns=["Network element name"])

            data = pd.concat([global_cost_data, local_cost_data])
            data = data.groupby(["Year"]).sum()

            emission_fee = self.engine.source_params.get_emission_fee_total_cost(
                level="type"
            ).reset_index()
            emission_fee = emission_fee[
                emission_fee["Network element type"].isin(unit_types)
            ]
            emission_fee = emission_fee.drop(columns=["Network element type"])
            emission_fee = emission_fee.groupby(["Year"]).sum()
            emission_fee = emission_fee.sum(axis=1)

            data["emissions"] = emission_fee

            fuel_cost = self.engine.source_params.get_fuel_cost(
                level="type"
            ).reset_index()
            fuel_cost = fuel_cost[fuel_cost["Network element type"].isin(unit_types)]
            fuel_cost = fuel_cost.drop(columns=["Network element type"])
            fuel_cost = fuel_cost.groupby(["Year"]).sum()
            fuel_cost = fuel_cost.sum(axis=1)

            data["fuel"] = fuel_cost

            data *= self.money_scale

            res[e_type] = data.fillna(0)

        return res

    def generate_plots(self):
        for e_type, data in self.get_cost_data().items():

            self.generate_box_plot(
                data,
                self.COLOR_MAP,
                plot_name=f"{e_type} costs",
                y_label=f"{e_type} costs, {self.money_unit}",
            )

            data.to_excel(self.path / f"{e_type}_costs.xlsx")
