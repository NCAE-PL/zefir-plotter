from functools import lru_cache

import matplotlib
import numpy as np
import pandas as pd
from matplotlib import pyplot as plt

from KP_runner.engine.jobs.generate_plots.graph_engine.single_graph_job_interface import (
    SingleGraphJobInterface,
)


class EmissionsPlot(SingleGraphJobInterface):
    def generate_plots(self):
        emissions_data = (
            self._get_data("get_emission")
            .groupby("Year")
            .sum()
            .drop(columns=["Network element type"])
        )

        emissions_data = emissions_data[
            [
                col
                for col in emissions_data.columns
                if emissions_data[col].max() > self.tol
            ]
        ]

        fig, ax = plt.subplots(
            figsize=(
                self.config["default_plot_size"][0],
                self.config["default_plot_size"][1],
            )
        )

        ax.stackplot(
            emissions_data.index + self.base_year,
            emissions_data.T,
            labels=emissions_data.columns,
        )

        ax.set_title("Emissions")
        ax.set_ylabel(f"Emissions, {self.power_unit}")
        ax.set_xlabel("Year")
        ax.grid(True)

        ax.legend(loc="upper left", bbox_to_anchor=(1, 1))
        handles, labels = ax.get_legend_handles_labels()
        ax.legend(
            reversed(handles), reversed(labels), loc="upper left", bbox_to_anchor=(1, 1)
        )

        fig.tight_layout()

        fig.savefig(self.path / "emissions.png")
        plt.close(fig)

        emissions_data.to_excel(self.path / "emissions.xlsx")
