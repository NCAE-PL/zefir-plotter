from functools import lru_cache

import matplotlib
import numpy as np
import pandas as pd
from matplotlib import pyplot as plt

from KP_runner.engine.jobs.generate_plots.graph_engine.single_graph_job_interface import (
    SingleGraphJobInterface,
)


class MeritOrderPlot(SingleGraphJobInterface):

    @lru_cache(maxsize=1)
    def get_merit_order_data(self, energy_type: str, year: int = 0) -> pd.DataFrame:
        hourly_scale = self.engine._opt_config.hourly_scale

        gen = self.engine.source_params.get_generation_sum(
            level="type", is_hours_resolution=True
        )[energy_type].reset_index()

        gen = gen[(gen["Year"] == year)][["Network element type", "Hour", energy_type]]

        dump = self.engine.source_params.get_dump_energy_sum(
            level="type", is_hours_resolution=True
        )[energy_type].reset_index()

        dump = dump[(dump["Year"] == year)][
            ["Network element type", "Hour", energy_type]
        ]

        gen = pd.merge(
            gen, dump, on=["Network element type", "Hour"], how="left"
        ).fillna(0)

        gen[energy_type] = gen[energy_type + "_x"] + gen[energy_type + "_y"]
        gen = gen[["Network element type", "Hour", energy_type]]

        gen[energy_type] = gen[energy_type] * self.power_scale

        gen = gen[(gen[energy_type] > self.tol)]

        types = (gen["Network element type"].unique()).tolist()

        fuel_usage = (
            self.engine.source_params.get_fuel_usage(
                level="type", is_hours_resolution=True
            )
            / hourly_scale
        ).reset_index()

        fuel_usage = fuel_usage[fuel_usage["Year"] == year]
        fuel_usage = fuel_usage[fuel_usage["Network element type"].isin(types)]

        fuels = [
            fuel
            for fuel in fuel_usage.columns
            if fuel not in ["Year", "Network element type", "Hour"]
        ]

        for emission in self.engine.network.emission_types:
            fuel_usage[f"{emission}_emission"] = 0

        for fuel in fuels:
            fuel_usage[f"{fuel}_cost"] = (
                fuel_usage[fuel] * self.engine.network.fuels[fuel].cost[self._years_aggregates.index.get_loc(year)]
            )

            for emission in self.engine.network.fuels[fuel].emission.keys():
                fuel_usage[f"{emission}_emission"] += (
                    fuel_usage[fuel]
                    * self.engine.network.fuels[fuel].emission[emission]
                )

        fuel_usage["emission_cost"] = 0
        for emission in self.engine.network.emission_fees.values():
            em_fee = emission.price[self._years_aggregates.index.get_loc(year)]
            fuel_usage.loc[
                fuel_usage["Network element type"].isin(
                    [
                        gen.energy_source_type
                        for gen in self.engine.network.generators.values()
                        if emission.name in gen.emission_fee
                    ]
                ),
                "emission_cost",
            ] += (
                fuel_usage.loc[
                    fuel_usage["Network element type"].isin(
                        [
                            gen.energy_source_type
                            for gen in self.engine.network.generators.values()
                            if emission.name in gen.emission_fee
                        ]
                    ),
                    f"{emission.emission_type}_emission",
                ]
                * em_fee
            )

        fuel_usage["total"] = (
            fuel_usage[
                [col for col in fuel_usage.columns if col.endswith("_cost")]
            ].sum(axis=1)
            * self.money_scale
        )

        df = pd.merge(gen, fuel_usage, on=["Network element type", "Hour"], how="left")
        df["cost_per_unit"] = df["total"] / df[energy_type]
        df.fillna(0, inplace=True)

        return df[["Network element type", "Hour", "cost_per_unit", energy_type]]

    def get_merit_order_detail_plot(
        self, energy_type: str, year: int = 0, hour: int = 0
    ) -> plt.Figure:
        df = self.get_merit_order_data(energy_type, year)
        df = df[df["Hour"] == hour]
        df = df.sort_values(by="cost_per_unit", ascending=True)
        df["x"] = df[energy_type].shift(1).cumsum().fillna(0)
        df = df[
            df["Network element type"].isin(self.engine.network.generator_types.keys())
        ]

        colors = [self.types_colormap[gen] for gen in df["Network element type"]]

        fig, ax = plt.subplots(figsize=self.default_plot_size)

        ax.bar(
            height=df["cost_per_unit"],
            width=df[energy_type],
            x=df["x"] + df[energy_type] / 2,
            color=colors,
        )

        ax.set_xlabel(f"Load, {self.power_unit}")
        ax.set_ylabel(f"{self.money_unit}/{self.power_unit}h")
        ax.set_title(f"Merit Order for year {year}, hour {hour}")
        ax.grid()
        ax.legend(
            handles=[
                matplotlib.patches.Patch(color=color, label=type)
                for color, type in zip(colors, df["Network element type"])
            ]
        )

        return fig

    def run_merit_order_plots(self, energy_type: str, year: int) -> float:
        """
        Function to generate merit order plots for the given energy type and year
        Args:
            energy_type (str): energy type to generate merit order plot for
            year (int): year to generate merit order plot for

        Returns:
            float: mean cost per unit for the year
        """
        df = self.get_merit_order_data(energy_type, year)

        grouped = df.groupby("Hour").max()

        mean = grouped["cost_per_unit"].mean()

        fig, ax = plt.subplots(
            len(self.config["HourlyPlots"]["hour_range"]),
            figsize=(
                self.default_plot_size[0],
                self.default_plot_size[1]
                * len(self.config["HourlyPlots"]["hour_range"]),
            ),
        )

        for i, hour_range in enumerate(self.config["HourlyPlots"]["hour_range"]):
            hour_start, hour_end = hour_range

            if len(self.config["HourlyPlots"]["hour_range"]) > 1:
                local_ax = ax[i]
            else:
                local_ax = ax

            data_to_plot = grouped[
                (grouped.index >= hour_start) & (grouped.index <= hour_end)
            ]
            data_to_plot.loc[:, "cost_per_unit"] = data_to_plot["cost_per_unit"].apply(
                lambda x: round(x, 2)
            )

            local_ax.plot(data_to_plot.index, data_to_plot["cost_per_unit"])

            local_ax.set_xlabel(f"Hour")
            local_ax.set_ylabel(f"{self.money_unit}/{self.power_unit}h")
            local_ax.set_title(f"Merit Order for year {year + self.base_year}")
            local_ax.grid()

            (self.path / energy_type).mkdir(parents=True, exist_ok=True)
            fig.savefig(
                self.path
                / energy_type
                / f"merit_order_{energy_type}_{year + self.base_year}.png",
                dpi=self.dpi,
            )
            plt.close(fig)

        with pd.ExcelWriter(
            self.path / energy_type / f"merit_order_{energy_type}.xlsx",
            engine="openpyxl",
            mode=(
                "a"
                if (
                    self.path / energy_type / f"merit_order_{energy_type}.xlsx"
                ).exists()
                else "w"
            ),
        ) as writer:
            df.to_excel(writer, sheet_name=f"{year}", index=False)

        (self.path / energy_type / "max_cost").mkdir(parents=True, exist_ok=True)
        max_hour = grouped["cost_per_unit"].idxmax()
        fig = self.get_merit_order_detail_plot(energy_type, year, max_hour)
        fig.savefig(
            self.path
            / energy_type
            / "max_cost"
            / f"merit_order_{energy_type}_{year + self.base_year}_{max_hour}.png",
            dpi=self.dpi,
        )
        plt.close(fig)

        (self.path / energy_type / "max_generation").mkdir(parents=True, exist_ok=True)
        grouped = df.groupby("Hour").sum()
        max_hour = grouped[energy_type].idxmax()
        fig = self.get_merit_order_detail_plot(energy_type, year, max_hour)
        fig.savefig(
            self.path
            / energy_type
            / "max_generation"
            / f"merit_order_{energy_type}_{year + self.base_year}_{max_hour}.png",
            dpi=self.dpi,
        )
        plt.close(fig)

        return mean

    def generate_plots(self):
        for energy_type in self.config["MeritOrderPlot"]["energy_types"]:
            results_dict = {}
            for year in self._years_aggregates.keys():
                results_dict[year] = self.run_merit_order_plots(
                    energy_type=energy_type,
                    year=year,
                )

            pd.Series(results_dict).to_excel(
                self.path / f"{energy_type}_results.xlsx",
                index_label="Year",
                header=["Mean cost per unit"],
                sheet_name="Results",
            )

            fig, ax = plt.subplots(figsize=self.default_plot_size)
            ax.bar(results_dict.keys(), results_dict.values())
            ax.set_xlabel("Year")
            ax.set_ylabel(f"{self.money_unit}/{self.power_unit}h")
            ax.set_title(
                f"Mean {energy_type} cost per {self.power_unit}h for each year"
            )
            ax.set_xticks(list(results_dict.keys()))
            ax.grid()

            for year, mean in results_dict.items():
                ax.text(year, mean, f"{mean:.2f}", ha="center", va="bottom")

            fig.savefig(self.path / f"{energy_type}_results.png", dpi=self.dpi)
            plt.close(fig)
