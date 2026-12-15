import pandas as pd
from KP_runner.engine.jobs.generate_plots.graph_engine.hourly_plots.total_plots import (
    TotalPlots,
)


class AggregatedHourlySummaryPlots(TotalPlots):
    def generate_plots(self) -> None:
        gen_data, color_map = self._get_hourly_data(
            "get_generation_sum", aggr_prefix=self.aggregate_prefix
        )
        ens_data = self._get_hourly_data("get_ens")
        dump_data, _ = self._get_hourly_data(
            "get_dump_energy_sum", aggr_prefix=self.aggregate_prefix
        )

        ens_data = ens_data.groupby(["Year", "Hour"]).sum().reset_index()
        ens_data["Network element type"] = "ENS"
        ens_data.drop(columns="Network element name", inplace=True)

        gen_data_order = list(gen_data["Network element type"].unique()) + ["ENS"]

        if (
            "separate_dump_plots" in self.config[self.__class__.__name__]
            and self.config[self.__class__.__name__]["separate_dump_plots"]
        ):
            gen_data = (
                gen_data.groupby(["Year", "Hour", "Network element type"])
                .sum()
                .reset_index()
                .sort_values(by="Network element type")
            )
            dump_data = (
                dump_data.groupby(["Year", "Hour", "Network element type"])
                .sum()
                .reset_index()
                .sort_values(by="Network element type")
            )
            dump_data["Network element type"] = dump_data["Network element type"].apply(
                lambda x: f"{x} dump"
            )

            gen_data.sort_values(
                by=["Network element type"],
                key=lambda x: x.map(lambda x: gen_data_order.index(x)),
                inplace=True,
            )
            dump_data.sort_values(
                by=["Network element type"],
                key=lambda x: x.map(
                    lambda x: gen_data_order.index(x.replace(" dump", ""))
                ),
                inplace=True,
            )

            gen_data = pd.concat([gen_data, ens_data, dump_data])

        else:
            gen_data = pd.concat([gen_data, dump_data])

            gen_data = (
                gen_data.groupby(["Year", "Hour", "Network element type"])
                .sum()
                .reset_index()
                .sort_values(by="Network element type")
            )

            gen_data = pd.concat([gen_data, ens_data])

            gen_data.sort_values(
                by=["Network element type"],
                key=lambda x: x.map(lambda x: gen_data_order.index(x)),
                inplace=True,
            )

        load_data = self.preprocess_to_negative_data(
            data=self._get_hourly_data(
                "get_load_sum",
                drop_types=self.substation_types,
                aggr_prefix=self.aggregate_prefix,
            )[0]
        )
        gen_demand_data = self.preprocess_to_negative_data(
            data=self._get_hourly_data(
                "get_generation_demand",
                drop_types=self.substation_types,
                aggr_prefix=self.aggregate_prefix,
            )[0]
        )

        new_color_map = (
            color_map
            | {"ENS": "grey"}
            | {f"{name} dump": color for name, color in color_map.items()}
        )

        self.generate_output(
            gen_data=gen_data,
            load_data=load_data,
            gen_demand_data=gen_demand_data,
            color_map=new_color_map,
            calculate_true_demand=True,
        )
