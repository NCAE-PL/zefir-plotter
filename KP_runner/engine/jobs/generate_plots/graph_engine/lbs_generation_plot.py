import os

import matplotlib
import pandas as pd
from matplotlib import pyplot as plt

from KP_runner.engine.jobs.generate_plots.graph_engine.single_graph_job_interface import (
    SingleGraphJobInterface,
)


class LbsGenerationPlot(SingleGraphJobInterface):
    def generate_output(self, gen_data, load_data, gen_demand_data, ee_type, color_map):
        if color_map is None:
            color_map = self.types_colormap

        fig, ax = plt.subplots(
            figsize=(
                self.config["default_plot_size"][0],
                self.config["default_plot_size"][1],
            )
        )

        order = gen_data["Network element type"].unique()

        gen_data = gen_data.pivot(
            index="Year", columns="Network element type", values=ee_type
        )
        gen_data_to_plot = gen_data[
            [col for col in order if gen_data[col].max() > self.tol]
        ]

        if not gen_data_to_plot.empty:
            ax.stackplot(
                gen_data_to_plot.index + self.base_year,
                gen_data_to_plot.T,
                labels=gen_data_to_plot.columns,
                colors=[color_map[gen_type] for gen_type in gen_data_to_plot.columns],
            )

        neg_data = None

        if ee_type in gen_demand_data.columns or ee_type in load_data.columns:
            neg_data = self.preprocess_to_negative_data(
                pd.concat(
                    [
                        (
                            gen_demand_data
                            if ee_type in gen_demand_data.columns
                            else pd.DataFrame()
                        ),
                        load_data if ee_type in load_data.columns else pd.DataFrame(),
                    ]
                )
                .groupby(["Year", "Network element type"])
                .sum()
                .reset_index()
            )

            neg_data = neg_data.pivot(
                index="Year", columns="Network element type", values=ee_type
            )

            neg_data_to_plot = neg_data[
                [col for col in neg_data.columns if neg_data[col].sum() < -self.tol]
            ]
        else:
            neg_data_to_plot = pd.DataFrame()

        if not neg_data_to_plot.empty:
            ax.stackplot(
                neg_data_to_plot.index + self.base_year,
                neg_data_to_plot.T,
                labels=neg_data_to_plot.columns,
                colors=[color_map[gen_type] for gen_type in neg_data_to_plot.columns],
            )

        ax.set_title(f"{ee_type} generation")
        ax.set_ylabel(f"{ee_type} generation, {self.power_unit}h")
        ax.set_xlabel("Year")
        ax.grid(True)

        custom_legend_handles = [
            *reversed(
                [
                    matplotlib.patches.Patch(color=color_map[gen_type], label=gen_type)
                    for gen_type in gen_data_to_plot.columns
                ]
            ),
            *[
                matplotlib.patches.Patch(color=color_map[gen_type], label=gen_type)
                for gen_type in neg_data_to_plot.columns
            ],
        ]

        ax.legend(
            handles=custom_legend_handles, loc="upper left", bbox_to_anchor=(1, 1)
        )

        fig.tight_layout()

        fig.savefig(self.path / f"{ee_type}.png")
        plt.close(fig)

        gen_data.to_excel(self.path / f"gen_{ee_type}.xlsx")
        if neg_data is not None:
            neg_data.to_excel(self.path / f"load_{ee_type}.xlsx")

    @staticmethod
    def scale_data(data, scale):
        if scale is None:
            return data

        for year in scale.index:
            if scale[year] < 1e-2:
                data.loc[data["Year"] == year, data.columns[2:]] = 0
            else:
                data.loc[data["Year"] == year, data.columns[2:]] /= scale[year]

        return data

    def generate_plots(self):
        base_path = self.path

        gen_data = self._get_data(
            "get_generation_sum",
            level="element",
        ).rename(columns={"Network element name": "Network element type"})

        dump_data = self._get_data("get_dump_energy_sum", level="element").rename(
            columns={"Network element name": "Network element type"}
        )

        load_data = self._get_data(
            "get_load_sum", drop_types=self.substation_types, level="element"
        ).rename(columns={"Network element name": "Network element type"})

        gen_demand_data = self._get_data(
            "get_generation_demand", drop_types=self.substation_types, level="element"
        ).rename(columns={"Network element name": "Network element type"})

        for aggregate in self.engine.network.aggregated_consumers.keys():
            os.makedirs(base_path / aggregate, exist_ok=True)
            for lbs in self.engine.network.aggregated_consumers[
                aggregate
            ].stack_base_fraction.keys():
                scale = None

                if (
                    "calculate_per_consumer" in self.config[self.__class__.__name__]
                    and self.config[self.__class__.__name__]["calculate_per_consumer"]
                ):
                    fraction = self.engine.aggregated_consumer_params.get_fractions(
                        aggregate
                    )[lbs]

                    n_consumers = (
                        self.engine.aggregated_consumer_params.get_n_consumers(
                            aggregate
                        )
                    )

                    scale = n_consumers * fraction

                os.makedirs(base_path / aggregate / lbs, exist_ok=True)
                self.path = base_path / aggregate / lbs

                lbs_gen_data = gen_data.loc[
                    gen_data["Network element type"].apply(lambda x: x.startswith(lbs))
                ]
                lbs_dump_data = dump_data.loc[
                    dump_data["Network element type"].apply(lambda x: x.startswith(lbs))
                ]

                lbs_gen_data = (
                    pd.concat([lbs_gen_data, lbs_dump_data])
                    .groupby(["Year", "Network element type"])
                    .sum()
                    .reset_index()
                )

                lbs_gen_data = self.scale_data(lbs_gen_data, scale)

                lbs_load_data = load_data.loc[
                    load_data["Network element type"].apply(lambda x: x.startswith(lbs))
                ]

                lbs_load_data = self.scale_data(lbs_load_data, scale)

                lbs_gen_demand_data = gen_demand_data.loc[
                    gen_demand_data["Network element type"].apply(
                        lambda x: x.startswith(lbs)
                    )
                ]

                lbs_gen_demand_data = self.scale_data(lbs_gen_demand_data, scale)

                ee_types = [
                    col
                    for col in gen_data.columns
                    if col not in ["Year", "Network element type"]
                ]

                lbs_gen_data.loc[:, "Network element type"] = lbs_gen_data[
                    "Network element type"
                ].apply(lambda x: x.split("__")[-1])
                lbs_load_data.loc[:, "Network element type"] = lbs_load_data[
                    "Network element type"
                ].apply(lambda x: x.split("__")[-1])
                lbs_gen_demand_data.loc[:, "Network element type"] = (
                    lbs_gen_demand_data["Network element type"].apply(
                        lambda x: x.split("__")[-1]
                    )
                )

                for ee_type in ee_types:
                    self.generate_output(
                        gen_data=lbs_gen_data,
                        load_data=lbs_load_data,
                        gen_demand_data=lbs_gen_demand_data,
                        ee_type=ee_type,
                        color_map=self.types_colormap,
                    )
