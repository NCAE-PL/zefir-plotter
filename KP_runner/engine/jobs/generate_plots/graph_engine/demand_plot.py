from functools import lru_cache

import matplotlib
import numpy as np
import pandas as pd
from matplotlib import pyplot as plt

from KP_runner.engine.jobs.generate_plots.graph_engine.single_graph_job_interface import (
    SingleGraphJobInterface,
)


class DemandPlot(SingleGraphJobInterface):
    def generate_plots(self):
        data = self.engine.aggregated_consumer_params.get_total_yearly_energy_usage()

        res = {}

        for key, value in data.items():
            for column in value.columns:
                if column not in res:
                    res[column] = pd.DataFrame(index=value.index)
                    res[column].index.name = "Year"

                res[column][key] = value[column] * self.power_scale

        for energy_type, data in res.items():
            fig, ax = plt.subplots(
                figsize=(
                    self.config["default_plot_size"][0],
                    self.config["default_plot_size"][1],
                )
            )

            ax.stackplot(
                data.index + self.base_year,
                data.T,
                labels=data.columns,
            )

            ax.set_title(f"Total energy demand per year")
            ax.set_xlabel("Year")
            ax.set_ylabel("Energy demand, {self.power_unit}h")
            ax.legend(loc="upper left", bbox_to_anchor=(1, 1))
            fig.tight_layout()
            fig.savefig(self.path / f"demand_{energy_type}.png")

            plt.close(fig)

            data.to_excel(self.path / f"demand_{energy_type}.xlsx")


