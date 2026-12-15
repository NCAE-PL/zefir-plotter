import pandas as pd
from matplotlib import pyplot as plt

from KP_runner.engine.jobs.generate_plots.graph_engine.hourly_plots.generation_demand_plots import (
    GenerationDemandPlots,
)
from KP_runner.engine.jobs.generate_plots.graph_engine.hourly_plots.hourly_plots_interface import (
    HourlyPlots,
)


class AggregatedGenerationDemandPlots(GenerationDemandPlots):
    def generate_plots(self) -> None:
        et_type_to_et_demand = self.config[self.__class__.__name__][
            "et_type_to_et_demand"
        ]

        data, color_map = self._aggregate_types_by_tag_prefix(
            self._get_hourly_data("get_generation_sum"), self.config["aggregate_prefix"]
        )

        demands = self._generate_demands()

        for ee_type, ee_demand in et_type_to_et_demand.items():
            (self.path / ee_type).mkdir(exist_ok=True)
            for year in data["Year"].unique():
                data_year = data[(data["Year"] == year)][
                    ["Hour", ee_type, "Network element type"]
                ]
                fig, ax = self._generate_plt_fig(
                    data_year,
                    f"Generation {year} {ee_type}",
                    f"Generation, {self.power_unit}h",
                    color_map=color_map,
                )

                demand_data = pd.DataFrame(demands[(ee_demand, year)])
                demand_data["Hour"] = demand_data.index
                demand_data_ranges = list(self._filter_hour_range(demand_data))

                for i, demand_data in enumerate(demand_data_ranges):
                    if len(demand_data_ranges) > 1:
                        local_ax = ax[i]
                    else:
                        local_ax = ax

                    local_ax.plot(
                        demand_data["Hour"],
                        demand_data[ee_demand],
                        label=f"Demand {i}",
                        color="black",
                        linestyle="--",
                    )

                    local_ax.plot(
                        demand_data["Hour"],
                        demand_data[ee_demand],
                        label=f"Demand",
                        color="black",
                        linestyle="--",
                    )
                    local_ax.legend(loc="upper left", bbox_to_anchor=(1, 1))

                fig.savefig(self.path / ee_type / f"{year}.png", dpi=self.config["dpi"])
                plt.close(fig)

                data_year.to_excel(self.path / ee_type / f"{year}.xlsx", index=False)
