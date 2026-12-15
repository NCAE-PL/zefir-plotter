from functools import lru_cache

import matplotlib
import numpy as np
import pandas as pd
from matplotlib import pyplot as plt

from KP_runner.engine.jobs.generate_plots.graph_engine.single_graph_job_interface import (
    SingleGraphJobInterface,
)


class FuelPlot(SingleGraphJobInterface):
    def generate_plots(self):
        fuel_data = (
            self._get_data("get_fuel_usage")
            .groupby("Year")
            .sum()
            .drop(columns=["Network element type"])
        )

        fuel_data = fuel_data[
            [col for col in fuel_data.columns if fuel_data[col].max() > self.tol]
        ]

        fig, ax = plt.subplots(
            figsize=(
                self.config["default_plot_size"][0],
                self.config["default_plot_size"][1],
            )
        )

        ax.stackplot(
            fuel_data.index + self.base_year,
            fuel_data.T,
            labels=fuel_data.columns,
        )

        ax.set_title("Fuel usage")
        ax.set_ylabel(f"Fuel usage, {self.power_unit}")
        ax.set_xlabel("Year")
        ax.grid(True)

        ax.legend(loc="upper left", bbox_to_anchor=(1, 1))
        handles, labels = ax.get_legend_handles_labels()
        ax.legend(
            reversed(handles), reversed(labels), loc="upper left", bbox_to_anchor=(1, 1)
        )

        fig.tight_layout()

        fig.savefig(self.path / "fuel_usage.png")
        plt.close(fig)

        fuel_data.to_excel(self.path / "fuel_usage.xlsx")
