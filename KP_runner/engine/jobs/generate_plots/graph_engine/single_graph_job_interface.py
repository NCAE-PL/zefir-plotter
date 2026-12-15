from abc import abstractmethod
from functools import lru_cache
from pathlib import Path
from typing import Any

import pandas as pd
from zefir_analytics import ZefirEngine

from KP_runner.engine.job_interface import JobInterface


class SingleGraphJobInterface(JobInterface):
    def __init__(
        self,
        engine: ZefirEngine,
        config: dict,
        types_colormap: dict,
        path: Path = Path("/"),
    ) -> None:
        super().__init__(f"Graph jon {self.__class__.__name__}")
        self.engine = engine
        self.config = config
        self.types_colormap = types_colormap
        self.path = path
        self.default_plot_size = config["default_plot_size"]
        self.dpi = config["dpi"]
        self.aggregate_prefix = (
            config["aggregate_prefix"] if "aggregate_prefix" in config else None
        )
        self.substation_types = tuple(config["substation_types"])
        self.ignored_types = (
            None if "ignored_types" not in config else tuple(config["ignored_types"])
        )
        self.base_year = config["base_year"]
        self.path = (
            path
            if self.__class__.__name__ not in config
            or "path" not in config[self.__class__.__name__]
            else Path(config["plots_dir"]) / engine._scenario_name / config[self.__class__.__name__]["path"]
        )

        self.money_unit = (
            config["money_unit"]
            if self.__class__.__name__ not in config
            or "money_unit" not in config[self.__class__.__name__]
            else config[self.__class__.__name__]["money_unit"]
        )
        self.power_unit = (
            config["power_unit"]
            if self.__class__.__name__ not in config
            or "power_unit" not in config[self.__class__.__name__]
            else config[self.__class__.__name__]["power_unit"]
        )
        self.power_scale = (
            config["power_scale"]
            if self.__class__.__name__ not in config
            or "power_scale" not in config[self.__class__.__name__]
            else config[self.__class__.__name__]["power_scale"]
        )
        self.money_scale = (
            config["money_scale"]
            if self.__class__.__name__ not in config
            or "money_scale" not in config[self.__class__.__name__]
            else config[self.__class__.__name__]["money_scale"]
        )
        self.tol = (
            config["tol"]
            if self.__class__.__name__ not in config
            or "tol" not in config[self.__class__.__name__]
            else config[self.__class__.__name__]["tol"]
        )
        self.ignored_types = (
            self.ignored_types
            if self.__class__.__name__ not in config
            or "ignored_types" not in config[self.__class__.__name__]
            else tuple(config[self.__class__.__name__]["ignored_types"])
        )
        self.aggregate_prefix = (
            self.aggregate_prefix
            if self.__class__.__name__ not in config
            or "aggregate_prefix" not in config[self.__class__.__name__]
            else config[self.__class__.__name__]["aggregate_prefix"]
        )

        if self.engine._years_binding is None:
            self._years_aggregates = pd.Series(
                index=self.engine._year_sample,
                data=[1] * len(self.engine._year_sample),
            )
        else:
            self._years_aggregates = self.engine._years_binding.diff().fillna(1)
            self._years_aggregates.index = self._years_aggregates.index.map(lambda x: self.engine._years_binding[x])

    def _aggregate_types_by_tag_prefix(
        self, df: pd.DataFrame, tag_prefix: str, sufix: str = ""
    ) -> (pd.DataFrame, dict):
        df = df.copy()
        types = df["Network element type"].unique()
        types_to_agg_dict = {
            type_: (
                [
                    tag
                    for tag in (
                        self.engine.network.generator_types[type_].tags
                        if type_ in self.engine.network.generator_types
                        else self.engine.network.storage_types[type_].tags
                    )
                    if tag.startswith(tag_prefix)
                ]
                + ["unknown"]
            )[0].replace(tag_prefix, "")
            for type_ in types
        }

        for type_, tag in types_to_agg_dict.items():
            df.loc[df["Network element type"] == type_, "Network element type"] = tag

        color_map = {
            tag: self.types_colormap[type_] for type_, tag in types_to_agg_dict.items()
        }

        sorted_base = [
            name for name in self.config["aggregate_order"] if name in color_map.keys()
        ]
        other = [name for name in color_map.keys() if name not in sorted_base]

        if "Hour" in df.columns:
            df = (
                df.groupby(["Hour", "Year", "Network element type"]).sum().reset_index()
            )
        else:
            df = df.groupby(["Year", "Network element type"]).sum().reset_index()

        df.sort_values(
            by="Network element type",
            key=lambda x: x.map(
                {name: i for i, name in enumerate(sorted_base + other)}
            ),
            inplace=True,
        )
        df["Network element type"] = df["Network element type"].apply(
            lambda x: f"{x}{sufix}"
        )
        color_map = {f"{name}{sufix}": color_map[name] for name in sorted_base + other}

        return df, color_map

    @staticmethod
    def preprocess_to_negative_data(
        data: pd.DataFrame, names_addon: str = ""
    ) -> pd.DataFrame:
        data = data.copy()
        data["Network element type"] = data["Network element type"] + names_addon

        for column in data.columns:
            if column in ["Hour", "Year", "Network element type"]:
                continue
            data[column] = -data[column]

        return data

    @lru_cache(maxsize=64)
    def _get_data(
        self,
        func_name: str,
        aggr_prefix: str = None,
        drop_types: tuple[str] = None,
        level: str = "type",
        filter_names: tuple[Any, ...] | None = None,
    ):
        if self.ignored_types is not None:
            drop_types = (
                drop_types + self.ignored_types
                if drop_types is not None
                else self.ignored_types
            )

        data = (
            getattr(self.engine.source_params, func_name)(
                **(
                    {}
                    if func_name == "get_ens"
                    else {"level": "type"} if level == "type" else {"level": "element"}
                )
            )
            * self.power_scale
        )

        element_col_name = (
            "Network element type"
            if func_name != "get_ens" and level != "element"
            else "Network element name"
        )

        data = data.reset_index().sort_values(
            by=[
                (
                    "Network element name"
                    if func_name == "get_ens" or level == "element"
                    else "Network element type"
                ),
                "Year",
            ]
        )

        if (
            func_name == "get_generation_sum" and level == "type"
        ):  # TODO: correct fix for 'element' level
            data = self.fix_storage_generation(data)

        if filter_names is not None:
            data = data[
                data[element_col_name].apply(
                    lambda x: any(x.startswith(name) for name in filter_names)
                )
            ]
        if drop_types is not None:
            data = data[~data[element_col_name].isin(drop_types)]

        return (
            data.copy()
            if aggr_prefix is None
            else self._aggregate_types_by_tag_prefix(data.copy(), aggr_prefix)
        )

    def get_types_by_energy_type(self) -> dict[str, list[str]]:
        res = {}
        for energy_type in self.engine.network.energy_types:
            res[energy_type] = [
                gen_type.name
                for gen_type in self.engine.network.generator_types.values()
                if energy_type in gen_type.efficiency
            ] + [
                stor_type.name
                for stor_type in self.engine.network.storage_types.values()
                if energy_type == stor_type.energy_type
            ]

        return res

    def fix_storage_generation(self, data: pd.DataFrame) -> pd.DataFrame:
        if data.empty:
            return data
        data = data.copy()
        for stor in self.engine.network.storage_types.values():
            if stor.name in data["Network element type"].unique():
                for col in data.columns:
                    if col in ["Hour", "Year", "Network element type"]:
                        continue
                    data.loc[data["Network element type"] == stor.name, col] = (
                        data.loc[data["Network element type"] == stor.name, col]
                        * stor.generation_efficiency
                    )

        return data

    @abstractmethod
    def generate_plots(self) -> None:
        raise NotImplementedError

    def _run_job(self) -> Any:
        try:
            if not self.path.exists():
                self.path.mkdir(parents=True)
            self.generate_plots()
        except Exception as e:
            with open("run_log.txt", "a") as f:
                f.write(f"{self._name}: {str(e)}")
            raise e
