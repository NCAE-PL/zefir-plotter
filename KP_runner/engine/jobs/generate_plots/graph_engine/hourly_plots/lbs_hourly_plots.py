import os

import pandas as pd
from KP_runner.engine.jobs.generate_plots.graph_engine.hourly_plots.total_plots import (
    TotalPlots,
)


class LbsHourlyPlots(TotalPlots):
    def _get_lbs_ens_data(self, lbs: str) -> pd.DataFrame:
        buses = [bus for bus in self.engine.network.buses.values() if lbs in bus.name]

        ens_data = self.engine.source_params.get_ens(
            filter_type="bus",
            filter_names=[bus.name for bus in buses],
            is_hours_resolution=True,
        ).reset_index()

        ens_data = ens_data.groupby(["Year", "Hour"]).sum().reset_index()
        ens_data["Network element type"] = "ENS"
        ens_data.drop(columns="Network element name", inplace=True)

        return ens_data

    def generate_plots(self) -> None:
        base_path = self.path

        for aggregate in self.engine.network.aggregated_consumers.keys():
            for lbs in self.engine.network.aggregated_consumers[
                aggregate
            ].stack_base_fraction.keys():
                gen_data = self._get_hourly_data(
                    "get_generation_sum", level="element", filter_names=tuple([lbs])
                )
                ens_data = self._get_lbs_ens_data(lbs)
                dump_data = self._get_hourly_data(
                    "get_dump_energy_sum", level="element", filter_names=tuple([lbs])
                )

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
                    filter_names=tuple([lbs]),
                )
                gen_demand_data = self._get_hourly_data(
                    "get_generation_demand",
                    drop_types=self.substation_types,
                    level="element",
                    filter_names=tuple([lbs]),
                )

                gen_data.rename(
                    columns={"Network element name": "Network element type"},
                    inplace=True,
                )
                load_data.rename(
                    columns={"Network element name": "Network element type"},
                    inplace=True,
                )
                gen_demand_data.rename(
                    columns={"Network element name": "Network element type"},
                    inplace=True,
                )

                gen_data["Network element type"] = gen_data[
                    "Network element type"
                ].apply(lambda x: x.split("__")[-1])
                load_data["Network element type"] = load_data[
                    "Network element type"
                ].apply(lambda x: x.split("__")[-1])
                gen_demand_data["Network element type"] = gen_demand_data[
                    "Network element type"
                ].apply(lambda x: x.split("__")[-1])

                load_data = self.preprocess_to_negative_data(
                    load_data, names_addon="_load"
                )
                gen_demand_data = self.preprocess_to_negative_data(
                    gen_demand_data, names_addon="_demand"
                )

                gen_data = pd.concat([gen_data, ens_data])

                self.path = base_path / aggregate / lbs

                os.makedirs(self.path, exist_ok=True)

                color_map = (
                    self.types_colormap.copy()
                    | {
                        f"{name}_load": color
                        for name, color in self.types_colormap.items()
                    }
                    | {
                        f"{name}_demand": color
                        for name, color in self.types_colormap.items()
                    }
                    | {"ENS": "grey"}
                )

                self.generate_output(
                    gen_data=gen_data,
                    load_data=load_data,
                    gen_demand_data=gen_demand_data,
                    color_map=color_map,
                    calculate_true_demand=True,
                    name=lbs,
                )
