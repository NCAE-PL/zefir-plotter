import pandas as pd
from matplotlib import pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

from KP_runner.engine.jobs.generate_plots.graph_engine.hourly_plots.generation_demand_plots import (
    GenerationDemandPlots,
)
from KP_runner.engine.jobs.generate_plots.graph_engine.hourly_plots.hourly_plots_interface import (
    HourlyPlots,
)


class TotalPlots(GenerationDemandPlots):
    def generate_output(
        self,
        gen_data: pd.DataFrame,
        load_data: pd.DataFrame,
        gen_demand_data: pd.DataFrame,
        color_map: dict = None,
        calculate_true_demand: bool = False,
        name: str = "",
    ) -> None:
        et_type_to_et_demand = self.config[self.__class__.__name__][
            "et_type_to_et_demand"
        ]
        demands: dict = self._generate_demands()

        if color_map is None:
            color_map = self.types_colormap

        for e_type in self.engine.network.energy_types:
            (self.path / e_type).mkdir(exist_ok=True)
            for year in gen_data["Year"].unique():
                data_year = gen_data[(gen_data["Year"] == year)][
                    ["Hour", e_type, "Network element type"]
                ]

                neg_data_year = pd.concat(
                    [
                        (
                            gen_demand_data[(gen_demand_data["Year"] == year)][
                                ["Hour", e_type, "Network element type"]
                            ]
                            if e_type in gen_demand_data.columns
                            else pd.DataFrame()
                        ),
                        (
                            load_data[(load_data["Year"] == year)][
                                ["Hour", e_type, "Network element type"]
                            ]
                            if e_type in load_data.columns
                            else pd.DataFrame()
                        ),
                    ]
                )

                fig, ax = self._generate_plt_fig(
                    data_year,
                    f"Generation {year + self.base_year} {e_type}",
                    f"Generation, {self.power_unit}h",
                    color_map=color_map,
                )

                if not neg_data_year.empty:
                    neg_data_year = (
                        neg_data_year.groupby(["Hour", "Network element type"])
                        .sum()
                        .reset_index()
                    )
                    fig, ax = self._generate_plt_fig(
                        neg_data_year,
                        f"Generation {year + self.base_year} {e_type}",
                        f"Generation, {self.power_unit}h",
                        color_map=color_map,
                        ax=ax,
                    )

                e_demand = None
                custom_demand_legend_handle = []
                if e_type in et_type_to_et_demand:
                    e_demand = et_type_to_et_demand[e_type].replace(
                        "*CUSTOM_NAME*", name
                    )

                    custom_demand_legend_handle = (
                        [
                            Line2D(
                                [0],
                                [0],
                                color="#aaaaaa",
                                linestyle="--",
                                label=f"True {e_demand}",
                            ),
                            Line2D(
                                [0],
                                [0],
                                color="#999999",
                                linestyle="--",
                                label=f"Demand {e_demand}",
                            ),
                        ]
                        if calculate_true_demand
                        else [
                            Line2D(
                                [0],
                                [0],
                                color="#999999",
                                linestyle="--",
                                label=f"Demand {e_demand}",
                            )
                        ]
                    )

                    if (e_demand, year) in demands:
                        demand_data = pd.DataFrame(demands[(e_demand, year)])
                        demand_data["Hour"] = demand_data.index
                    elif e_demand in self.engine.network.generator_types:
                        demand_data = self._get_hourly_data("get_generation_demand")
                        demand_data = demand_data[
                            demand_data["Network element type"] == e_demand
                        ].drop(columns="Network element type")
                        demand_data[e_demand] = demand_data.drop(
                            columns=["Hour", "Year"]
                        ).sum(axis=1)
                        demand_data = demand_data[demand_data["Year"] == year].drop(
                            columns="Year"
                        )
                        demand_data.sort_values(by="Hour", inplace=True)
                        demand_data.drop(
                            columns=[
                                col
                                for col in demand_data.columns
                                if col not in ["Hour", e_demand]
                            ],
                            inplace=True,
                        )
                    else:
                        e_demand = None


                if e_demand is not None:
                    demand_in_ranges = list(self._filter_hour_range(demand_data))
                    if neg_data_year.empty:
                        neg_data_year_in_ranges = [pd.DataFrame()] * len(demand_in_ranges)
                    else:
                        neg_data_year_in_ranges = list(self._filter_hour_range(neg_data_year))

                    for i, data_tuple in enumerate(
                            zip(demand_in_ranges, neg_data_year_in_ranges)
                    ):
                        demand_in_hour_range, neg_data_year_hour_range = data_tuple
                        if len(demand_in_ranges) > 1:
                            local_ax = ax[i]
                        else:
                            local_ax = ax

                        col_name = demand_in_hour_range.drop(columns=["Hour"]).columns[
                            0
                        ]

                        local_ax.plot(
                            demand_in_hour_range["Hour"],
                            demand_in_hour_range[col_name],
                            label=f"Demand {e_demand}",
                            color="#999999",
                            linestyle="--",
                        )

                        if calculate_true_demand:
                            neg_data_year_hour_range = neg_data_year_in_ranges[i]
                            demand_with_neg = (
                                self.preprocess_to_negative_data(
                                    neg_data_year_hour_range
                                )
                                .groupby("Hour")
                                .sum()
                                .reset_index()
                                .drop(columns="Network element type")
                            )
                            demand_with_neg = (
                                pd.concat([demand_in_hour_range, demand_with_neg])
                                .groupby("Hour")
                                .sum()
                                .reset_index()
                            )
                            total = demand_with_neg[demand_with_neg.columns[1:]].sum(
                                axis=1
                            )

                            local_ax.plot(
                                demand_with_neg["Hour"],
                                total,
                                label=f"True {e_demand}",
                                color="#aaaaaa",
                                linestyle="--",
                                linewidth=1,
                            )
                        local_ax.legend()

                custom_tf_legend_handle = []
                if "transmission_fee" in self.config[self.__class__.__name__]:
                    transmission_fee_name = self.config[self.__class__.__name__][
                        "transmission_fee"
                    ]

                    transmission_fee = (
                        self.engine.network.transmission_fees[transmission_fee_name]
                        .fee.iloc[self.engine._opt_config.hour_sample]
                        .reset_index()
                        .rename(columns={"hour_idx": "Hour"})
                    )

                    tf_max = transmission_fee[transmission_fee_name].max()
                    tf_min = transmission_fee[transmission_fee_name].min()
                    diff = tf_max - tf_min
                    tf_max += diff * 0.1
                    tf_min -= diff * 0.1

                    tf_in_ranges = list(self._filter_hour_range(transmission_fee))

                    for i, data in enumerate(tf_in_ranges):
                        if len(tf_in_ranges) > 1:
                            local_ax = ax[i]
                        else:
                            local_ax = ax

                        local_ax = local_ax.twinx()
                        local_ax.plot(
                            data["Hour"],
                            data[transmission_fee_name],
                            label=transmission_fee_name,
                            color="black",
                            linewidth=3,
                        )
                        local_ax.set_ylim(tf_min, tf_max)
                        local_ax.tick_params(axis="x", colors="black")
                        local_ax.set_ylabel(
                            f"{transmission_fee_name}, {self.money_unit}"
                        )

                        custom_tf_legend_handle = [
                            Line2D([0], [0], color="black", label=transmission_fee_name)
                        ]

                gen_data_year_in_ranges = list(self._filter_hour_range(data_year))
                if neg_data_year.empty:
                    neg_data_year_in_ranges = [pd.DataFrame()] * len(gen_data_year_in_ranges)
                else:
                    neg_data_year_in_ranges = list(self._filter_hour_range(neg_data_year))

                for i, gen_data_in_range in enumerate(gen_data_year_in_ranges):
                    neg_data_in_range = neg_data_year_in_ranges[i]
                    if len(gen_data_year_in_ranges) > 1:
                        local_ax = ax[i]
                    else:
                        local_ax = ax
                    custom_gen_legend_handle = [
                        Patch(facecolor=color_map[name], label=name)
                        for name in reversed(
                            gen_data_in_range[
                                (gen_data_in_range[e_type] > self.tol)
                                | (gen_data_in_range[e_type] < -self.tol)
                            ]["Network element type"].unique()
                        )
                    ]
                    custom_load_legend_handle = [
                        Patch(facecolor=color_map[name], label=name)
                        for name in neg_data_in_range[
                            (neg_data_in_range[e_type] > self.tol)
                            | (neg_data_in_range[e_type] < -self.tol)
                        ]["Network element type"].unique()
                    ] if not neg_data_in_range.empty else []
                    local_ax.legend(
                        handles=custom_gen_legend_handle
                        + custom_demand_legend_handle
                        + custom_load_legend_handle
                        + custom_tf_legend_handle,
                        loc="upper left",
                        bbox_to_anchor=(1.05, 1) if custom_tf_legend_handle else (1, 1),
                    )

                fig.tight_layout()
                fig.savefig(
                    self.path / e_type / f"{year + self.base_year}.png",
                    dpi=self.config["dpi"],
                )
                plt.close(fig)

                if any(data_year.duplicated()):
                    data_year = (
                        data_year.groupby(["Hour", "Network element type"])
                        .sum()
                        .reset_index()
                    )
                data_year.pivot(
                    index="Hour", columns="Network element type", values=e_type
                ).reset_index().to_excel(
                    self.path / e_type / f"gen_{year + self.base_year}.xlsx",
                    index=False,
                )

                if not neg_data_year.empty:
                    neg_data_year.pivot(
                        index="Hour", columns="Network element type", values=e_type
                    ).reset_index().to_excel(
                        self.path / e_type / f"load_{year + self.base_year}.xlsx",
                        index=False,
                    )

                if e_demand is not None:
                    demand_data.to_excel(
                        self.path / e_type / f"demand_{year + self.base_year}.xlsx",
                        index=False,
                    )

    def generate_plots(self) -> None:
        gen_data = self._get_hourly_data("get_generation_sum")
        load_data = self.preprocess_to_negative_data(
            data=self._get_hourly_data(
                "get_load_sum", drop_types=self.substation_types
            ),
        )
        gen_demand_data = self.preprocess_to_negative_data(
            data=self._get_hourly_data(
                "get_generation_demand", drop_types=self.substation_types
            ),
        )

        self.generate_output(
            gen_data=gen_data,
            load_data=load_data,
            gen_demand_data=gen_demand_data,
        )
