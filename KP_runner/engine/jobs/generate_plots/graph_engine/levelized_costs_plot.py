from functools import lru_cache

import matplotlib
import numpy as np
import pandas as pd
from matplotlib import pyplot as plt

from KP_runner.engine.jobs.generate_plots.graph_engine.cost_plot import CostPlot
from KP_runner.engine.jobs.generate_plots.graph_engine.single_graph_job_interface import (
    SingleGraphJobInterface,
)


class LevelizedCostsPlot(CostPlot):
    def generate_plots(self):
        gen_data = self._get_data(
            "get_generation_sum", drop_types=self.substation_types
        ).drop(columns=["Network element type"])
        gen_data = gen_data.groupby("Year").sum()

        gen_dump = self._get_data(
            "get_dump_energy_sum", drop_types=self.substation_types
        ).drop(columns=["Network element type"])
        gen_dump = gen_dump.groupby("Year").sum()

        for e_type, data in self.get_cost_data().items():
            data["dump_cost"] = 0
            if "dump_energy_price" in self.config[self.__class__.__name__]:
                data["dump_cost"] = (
                    gen_dump[e_type]
                    * self.config[self.__class__.__name__]["dump_energy_price"]
                )

            new_data = data.sum(axis=1)
            new_data = pd.DataFrame(
                index=new_data.index, data=new_data.values, columns=[f"LCO{e_type[0]}"]
            )

            if (
                "count_dump_energy" in self.config[self.__class__.__name__]
                and self.config[self.__class__.__name__]["count_dump_energy"]
            ):
                new_data[f"LCO{e_type[0]}"] /= gen_data[e_type] + gen_dump[e_type]
            else:
                new_data[f"LCO{e_type[0]}"] /= gen_data[e_type]

            self.generate_box_plot(
                new_data,
                {f"LCO{e_type[0]}": "tab:blue"},
                plot_name=f"Levelized cost of {e_type}",
                y_label=f"LCO{e_type[0]}, {self.money_unit}/{self.power_unit}h",
            )

            new_data.to_excel(self.path / f"Levelized cost of {e_type}.xlsx")
