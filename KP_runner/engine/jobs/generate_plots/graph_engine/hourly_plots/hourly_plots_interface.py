from abc import ABC
from functools import lru_cache
from typing import Generator, Any

import pandas as pd
from matplotlib import pyplot as plt

from KP_runner.engine.jobs.generate_plots.graph_engine.single_graph_job_interface import (
    SingleGraphJobInterface,
)


class HourlyPlots(SingleGraphJobInterface, ABC):
    def _filter_hour_range(self, data) -> Generator[pd.DataFrame, None, None]:
        if (
            "hour_range" not in self.config["HourlyPlots"]
            or self.config["HourlyPlots"]["hour_range"] is None
        ):
            yield data
        for hour_start, hour_end in self.config["HourlyPlots"]["hour_range"]:
            yield data[(data["Hour"] >= hour_start) & (data["Hour"] < hour_end)]

    @lru_cache(maxsize=64)
    def _get_hourly_data(
        self,
        func_name: str,
        aggr_prefix: str = None,
        drop_types: tuple[str] = None,
        level: str = "type",
        filter_names: tuple[Any, ...] | None = None,
    ) -> pd.DataFrame:
        if self.ignored_types is not None:
            drop_types = (
                drop_types + self.ignored_types
                if drop_types is not None
                else self.ignored_types
            )

        data = (
            getattr(self.engine.source_params, func_name)(
                **({"level": level} if func_name != "get_ens" else {}),
                is_hours_resolution=True,
            )
            * self.power_scale
        )

        element_col_name = (
            "Network element type"
            if func_name != "get_ens" and level != "element"
            else "Network element name"
        )

        data = data.reset_index().sort_values(by=[element_col_name, "Hour"])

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
            data
            if aggr_prefix is None
            else self._aggregate_types_by_tag_prefix(data, aggr_prefix)
        )

    def _generate_plt_fig(
        self, data, title, ylabel, color_map=None, ax=None, neg=False
    ):
        order = data["Network element type"].unique()

        data_ranges = list(self._filter_hour_range(data))

        new_ax = False
        if ax is None:
            fig, ax = plt.subplots(
                len(data_ranges),
                figsize=(
                    self.config["default_plot_size"][0],
                    self.config["default_plot_size"][1] * len(data_ranges),
                ),
            )
            new_ax = True
        else:
            fig = ax.get_figure() if len(data_ranges) == 1 else ax[0].get_figure()

        for i, data in enumerate(data_ranges):
            if len(data_ranges) > 1:
                local_ax = ax[i]
            else:
                local_ax = ax
            if data.duplicated().any():
                data = (
                    data.groupby(["Hour", "Network element type"]).sum().reset_index()
                )
                data.sort_values(
                    by="Network element type",
                    key=lambda x: x.str.contains(" dump", case=False, na=False),
                    ascending=True,
                    inplace=True,
                )
            data = data.pivot(
                index="Hour",
                columns="Network element type",
                values=data.drop(columns=["Hour", "Network element type"]).columns[0],
            )[order]

            data = data.loc[
                :, (data > self.tol).any(axis=0) | (data < -self.tol).any(axis=0)
            ]
            if len(data) == 0 or ((data[data.columns] == 0).all()).all():
                continue

            if color_map is None:
                cols_colors = None
            else:
                cols_colors = [color_map[col] for col in data.columns]

            local_ax.stackplot(
                data.index, data.values.T, labels=list(data.columns), colors=cols_colors
            )

            if new_ax:
                local_ax.set_title(title)
                local_ax.set_ylabel(ylabel)
                local_ax.set_xlabel("Hour")
                local_ax.grid(True)
                local_ax.legend(
                    reversed(local_ax.legend().legendHandles),
                    reversed(data.columns),
                    loc="upper left",
                    bbox_to_anchor=(1, 1),
                )
            if new_ax is False and local_ax.legend_ is None:
                local_ax.legend(
                    reversed(local_ax.legend().legendHandles),
                    reversed(data.columns),
                    loc="upper left",
                    bbox_to_anchor=(1, 1),
                )
        fig.tight_layout()
        return fig, ax
