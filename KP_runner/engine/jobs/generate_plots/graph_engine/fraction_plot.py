from functools import lru_cache

import matplotlib
import numpy as np
import pandas as pd
from matplotlib import pyplot as plt

from KP_runner.engine.jobs.generate_plots.graph_engine.single_graph_job_interface import (
    SingleGraphJobInterface,
)


class FractionPlot(SingleGraphJobInterface):
    def generate_output(self, data: pd.DataFrame, aggr: str) -> None:

        data_to_plot = data[[col for col in data.columns if data[col].sum() > 0]]

        fig, ax = plt.subplots(
            figsize=(
                self.config["default_plot_size"][0],
                self.config["default_plot_size"][1],
            )
        )

        bottom = np.zeros(len(data_to_plot))

        for type in data_to_plot.columns:
            ax.bar(
                data_to_plot.index + self.base_year,
                data_to_plot[type],
                label=type.replace(aggr, "").replace("_", " "),
                bottom=bottom,
            )
            bottom += data_to_plot[type]

        ax.set_ylabel("Fraction, %")
        ax.set_xlabel("Year")

        ax.set_title(f"{aggr} fraction by year")
        ax.grid(axis="y")
        ax.set_xticks(data_to_plot.index + self.base_year)

        ax.legend(loc="upper left", bbox_to_anchor=(1, 1))
        fig.tight_layout()

        fig.savefig(self.path / f"{aggr}_fraction.png", dpi=self.config["dpi"])
        plt.close(fig)

        data_to_plot.to_excel(self.path / f"{aggr}_fraction.xlsx")

    def generate_plots(self):
        fract_data = self.engine.aggregated_consumer_params.get_fractions()

        for aggr in fract_data.keys():
            self.generate_output(fract_data[aggr], aggr)
