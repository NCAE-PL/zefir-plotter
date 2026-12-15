from functools import lru_cache

import matplotlib
import numpy as np
import pandas as pd
from matplotlib import pyplot as plt

from KP_runner.engine.jobs.generate_plots.graph_engine.single_graph_job_interface import (
    SingleGraphJobInterface,
)


class InstalledCapacityPlot(SingleGraphJobInterface):
    def generate_output(self, cap_data, color_map, plot_name="installed_capacity"):
        fig, ax = plt.subplots(
            figsize=(
                self.config["default_plot_size"][0],
                self.config["default_plot_size"][1],
            )
        )

        order = cap_data["Network element type"].unique()

        cap_data = cap_data.pivot(
            index="Year", columns="Network element type", values=0
        )
        cap_data_to_plot = cap_data[
            [col for col in order if cap_data[col].sum() > self.tol * 20]
        ]

        bottom = np.zeros(len(cap_data_to_plot))

        for type in cap_data_to_plot.columns:
            ax.bar(
                cap_data_to_plot.index + self.base_year,
                cap_data_to_plot[type],
                color=color_map[type],
                label=type,
                bottom=bottom,
            )
            bottom += cap_data_to_plot[type]

        ax.set_ylabel(f"Installed capacity, {self.power_unit}")
        ax.set_xlabel("Year")
        ax.set_title(f"Installed capacity by year")
        ax.grid()
        ax.legend()

        ax.set_xticks(cap_data_to_plot.index + self.base_year)

        ax.legend(
            reversed(ax.get_legend().legendHandles),
            reversed(cap_data_to_plot.columns),
            loc="upper left",
            bbox_to_anchor=(1, 1),
        )

        fig.tight_layout()
        plt.savefig(self.path / f"{plot_name}.png", dpi=self.config["dpi"])
        plt.close(fig)

        cap_data.to_excel(self.path / f"{plot_name}.xlsx")

    def _capacity_brutto_to_netto(
        self, data, ee_type: str | None = None
    ) -> pd.DataFrame:
        units = data["Network element type"].unique()

        for unit_name in units:
            if unit_name not in self.engine.network.generator_types:
                if (
                    "show_storage_power" in self.config[self.__class__.__name__]
                    and self.config[self.__class__.__name__]["show_storage_power"]
                ):
                    power_to_cap = self.engine.network.storage_types[
                        unit_name
                    ].power_to_capacity

                    data.loc[
                        data["Network element type"] == unit_name, 0
                    ] *= power_to_cap
            else:
                unit = self.engine.network.generator_types[unit_name]

                if ee_type is None:
                    eff = unit.efficiency.sum(axis="columns").mean()
                else:
                    eff = unit.efficiency[ee_type].mean()

                data.loc[data["Network element type"] == unit_name, 0] *= eff

        return data

    def generate_plots(self):
        cap_data = self._get_data(
            "get_installed_capacity", drop_types=self.substation_types
        )
        ee_type_to_unit_type = self.get_types_by_energy_type()

        for ee_type, unit_types in ee_type_to_unit_type.items():
            ee_cap_data = cap_data[
                cap_data["Network element type"].isin(unit_types)
            ].copy()
            ee_cap_data = self._capacity_brutto_to_netto(ee_cap_data, ee_type)

            self.generate_output(
                ee_cap_data, self.types_colormap, f"{ee_type}_installed_capacity"
            )
