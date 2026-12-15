import os

import pandas as pd
from matplotlib import pyplot as plt

from KP_runner.engine.jobs.generate_plots.graph_engine.hourly_plots.hourly_plots_interface import (
    HourlyPlots,
)
from KP_runner.engine.jobs.generate_plots.graph_engine.hourly_plots.total_plots import (
    TotalPlots,
)
import logging

logger = logging.getLogger(__name__)


class LbsHourlyStoragePlots(HourlyPlots):

    def generate_plots(self) -> None:
        stor_data = self._get_hourly_data("get_state_of_charge", level="element")

        stor_cap = self._get_data("get_installed_capacity", level="element")

        for storage in stor_data["Network element name"].unique():
            storage_data = stor_data[stor_data["Network element name"] == storage]

            os.makedirs(self.path / storage, exist_ok=True)

            energy_type = self.engine.network.storage_types[
                self.engine.network.storages[storage].energy_source_type
            ].energy_type

            storage_cap = stor_cap[
                stor_cap["Network element name"] == storage
            ].set_index("Year")[0]

            for year in storage_data["Year"].unique():
                if (
                    storage_cap[year] == 0
                    or storage_data[storage_data["Year"] == year][energy_type].sum()
                    < self.tol
                ):
                    continue

                data_year = storage_data[storage_data["Year"] == year]
                data_year.loc[:, energy_type] = (
                    data_year[energy_type] / storage_cap[year] * 100
                )

                data_ranges = list(self._filter_hour_range(data_year))

                color = self.types_colormap.get(
                    self.engine.network.storages[storage].energy_source_type, "black"
                )

                fig, ax = plt.subplots(
                    len(data_ranges),
                    figsize=(
                        self.config["default_plot_size"][0],
                        self.config["default_plot_size"][1] * len(data_ranges),
                    ),
                )

                for i, data in enumerate(data_ranges):
                    if len(data_ranges) > 1:
                        local_ax = ax[i]
                    else:
                        local_ax = ax

                    local_ax.plot(
                        data["Hour"], data[energy_type], label="SOC", color=color
                    )

                    local_ax.grid()
                    local_ax.set_ylabel(f"State of charge, %")
                    local_ax.set_xlabel("Hour")

                fig.tight_layout()
                fig.savefig(
                    self.path / storage / f"{year + self.base_year}.png", dpi=self.dpi
                )
                plt.close(fig)

                data_year.to_excel(
                    self.path / storage / f"SOC_{year + self.base_year}.xlsx",
                    index=False,
                )
