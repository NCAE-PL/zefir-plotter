import pandas as pd
from matplotlib import pyplot as plt

from KP_runner.engine.jobs.generate_plots.graph_engine.hourly_plots.hourly_plots_interface import (
    HourlyPlots,
)


class GenerationDemandPlots(HourlyPlots):

    def _generate_demands(self) -> dict:
        demands = {}
        aggregate_demnds = (
            self.engine.aggregated_consumer_params.get_total_yearly_energy_usage()
        )
        fractions = self.engine.aggregated_consumer_params.get_fractions()

        for consumer, demand_data in aggregate_demnds.items():
            for et in demand_data.columns:
                profile_name = self.engine.network.aggregated_consumers[
                    consumer
                ].demand_profile
                profile = self.engine.network.demand_profiles[
                    profile_name
                ].normalized_profile[et][self.engine._opt_config.hour_sample]
                for year in fractions[consumer].index:
                    if (et, year) not in demands:
                        demands[(et, year)] = (
                            demand_data.loc[year, et] * profile * self.power_scale
                        )
                    else:
                        demands[(et, year)] += (
                            demand_data.loc[year, et] * profile * self.power_scale
                        )

                    demands[(f"{et}_{consumer}", year)] = (
                        demand_data[et][year] * profile
                    )
                    for lbs in self.engine.network.aggregated_consumers[
                        consumer
                    ].stack_base_fraction.keys():
                        demand_for_lbs = (
                            demand_data.loc[year, et]
                            * profile
                            * self.power_scale
                            * fractions[consumer][lbs][year]
                        )
                        demands[(f"{et}_{lbs}", year)] = demand_for_lbs
        return demands

    def generate_plots(self) -> None:
        et_type_to_et_demand = self.config[self.__class__.__name__][
            "et_type_to_et_demand"
        ]
        data = self._get_hourly_data("get_generation_sum")

        demands = self._generate_demands()

        for ee_type, ee_demand in et_type_to_et_demand.items():
            (self.path / ee_type).mkdir(exist_ok=True)
            for year in data["Year"].unique():
                data_year = data[(data["Year"] == year)][
                    ["Hour", ee_type, "Network element type"]
                ]
                fig, ax = self._generate_plt_fig(
                    data_year,
                    f"Generation {year + self.base_year} {ee_type}",
                    f"Generation, {self.power_unit}h",
                    color_map=self.types_colormap,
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

                fig.savefig(
                    self.path / ee_type / f"{year + self.base_year}.png",
                    dpi=self.config["dpi"],
                )
                plt.close(fig)

                data_year.to_excel(
                    self.path / ee_type / f"{year + self.base_year}.xlsx", index=False
                )
