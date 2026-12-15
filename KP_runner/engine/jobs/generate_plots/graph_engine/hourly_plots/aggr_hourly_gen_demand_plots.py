import os

import pandas as pd

from KP_runner.engine.jobs.generate_plots.graph_engine.hourly_plots.total_plots import (
    TotalPlots,
)
import logging

logger = logging.getLogger(__name__)


class AggrHourlyGenerationDemandPlots(TotalPlots):
    def generate_plots(self) -> None:
        base_path = self.path
        for aggregate in list(self.engine.network.aggregated_consumers.keys()):
            print(f"Start with aggregate {aggregate}")
            data_dict = {
                "gen": [],
                "load": [],
                "gen_demand": [],
            }
            for lbs in self.engine.network.aggregated_consumers[
                aggregate
            ].stack_base_fraction.keys():
                print(f"Entering to lbs {lbs}")
                gen_data = self._get_hourly_data(
                    "get_generation_sum", level="element", filter_names=(lbs,)
                )
                dump_data = self._get_hourly_data(
                    "get_dump_energy_sum", level="element", filter_names=(lbs,)
                )
                if (
                    "separate_dump_plots" in self.config[self.__class__.__name__]
                    and self.config[self.__class__.__name__]["separate_dump_plots"]
                ):
                    gen_data = (
                        gen_data.groupby(["Year", "Hour", "Network element name"])
                        .sum()
                        .reset_index()
                        .sort_values(by="Network element name")
                    )
                    dump_data = (
                        dump_data.groupby(["Year", "Hour", "Network element name"])
                        .sum()
                        .reset_index()
                        .sort_values(by="Network element name")
                    )
                    dump_data["Network element name"] = dump_data[
                        "Network element name"
                    ].apply(lambda x: f"{x} dump")

                    gen_data = pd.concat([gen_data, dump_data])
                else:
                    gen_data = pd.concat([gen_data, dump_data])
                    gen_data = (
                        gen_data.groupby(["Year", "Hour", "Network element name"])
                        .sum()
                        .reset_index()
                        .sort_values(by="Network element name")
                    )
                load_data = self._get_hourly_data(
                    "get_load_sum",
                    drop_types=self.substation_types,
                    level="element",
                    filter_names=(lbs,),
                )
                gen_demand_data = self._get_hourly_data(
                    "get_generation_demand",
                    drop_types=self.substation_types,
                    level="element",
                    filter_names=(lbs,),
                )
                for data in [gen_data, load_data, gen_demand_data]:
                    data.rename(
                        columns={"Network element name": "Network element type"},
                        inplace=True,
                    )
                    data["Network element type"] = data["Network element type"].apply(
                        lambda x: x.split("__")[-1]
                    )

                load_data = self.preprocess_to_negative_data(
                    load_data, names_addon="_load"
                )
                gen_demand_data = self.preprocess_to_negative_data(
                    gen_demand_data, names_addon="_demand"
                )
                data_dict["gen"].append(gen_data)
                data_dict["load"].append(load_data)
                data_dict["gen_demand"].append(gen_demand_data)
            concat_data_dict = {
                name: pd.concat(data_list) for name, data_list in data_dict.items()
            }
            concat_data_dict = {
                name: df.sort_values(
                    by="Network element type",
                    key=lambda x: x.str.contains(" dump", case=False, na=False),
                    ascending=True,
                )
                for name, df in concat_data_dict.items()
            }
            color_map = (
                self.types_colormap.copy()
                | {f"{name}_load": color for name, color in self.types_colormap.items()}
                | {
                    f"{name}_demand": color
                    for name, color in self.types_colormap.items()
                }
                | {f"{name} dump": color for name, color in self.types_colormap.items()}
            )
            self.path = base_path / aggregate
            os.makedirs(self.path, exist_ok=True)
            self.generate_output(
                gen_data=concat_data_dict["gen"],
                load_data=concat_data_dict["load"],
                gen_demand_data=concat_data_dict["gen_demand"],
                color_map=color_map,
                calculate_true_demand=True,
                name=aggregate,
            )
            print(f"Done with aggregate {aggregate}")
