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


class AggrHourlyStoragePlots(HourlyPlots):

    def generate_plots(self) -> None:
        stor_data = self._get_hourly_data("get_state_of_charge", level="element")
        stor_data["aggr"] = stor_data["Network element name"].apply(
            lambda x: x.split("__")[0]
        )

        for aggr in stor_data["aggr"].unique():
            storage_data = stor_data[stor_data["aggr"] == aggr]

            os.makedirs(self.path / aggr, exist_ok=True)

            for energy_type in storage_data.drop(
                columns=["aggr", "Year", "Hour", "Network element name"]
            ).columns:

                for year in storage_data["Year"].unique():
                    if (
                        storage_data[storage_data["Year"] == year][energy_type] == 0
                    ).all():
                        continue

                    data_year = storage_data[(storage_data["Year"] == year)][
                        ["Hour", energy_type, "Network element name"]
                    ]

                    data_year.rename(
                        columns={"Network element name": "Network element type"},
                        inplace=True,
                    )

                    fig, ax = self._generate_plt_fig(
                        data_year,
                        f"SOC {year + self.base_year} {energy_type}",
                        f"Generation, {self.power_unit}h",
                        color_map=None,
                    )

                    fig.savefig(
                        self.path / aggr / f"{energy_type}_{year + self.base_year}.png",
                        dpi=self.config["dpi"],
                    )
                    plt.close(fig)
