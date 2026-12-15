from matplotlib import pyplot as plt

from KP_runner.engine.jobs.generate_plots.graph_engine.hourly_plots.hourly_plots_interface import (
    HourlyPlots,
)


class AggregatedDumpPlots(HourlyPlots):
    def generate_plots(self) -> None:
        data, color_map = self._aggregate_types_by_tag_prefix(
            self._get_hourly_data("get_dump_energy_sum"),
            self.config["aggregate_prefix"],
        )

        ee_types = [
            col
            for col in data.columns
            if col not in ["Hour", "Year", "Network element type"]
        ]

        for ee_type in ee_types:
            (self.path / ee_type).mkdir(exist_ok=True)
            for year in data["Year"].unique():
                data_year = data[(data["Year"] == year)][
                    ["Network element type", "Hour", ee_type]
                ]
                fig, ax = self._generate_plt_fig(
                    data_year,
                    f"Dump energy {year + self.base_year} {ee_type}",
                    f"Dump energy, {self.power_unit}h",
                    color_map=color_map,
                )

                fig.savefig(
                    self.path / ee_type / f"{year + self.base_year}.png",
                    dpi=self.config["dpi"],
                )
                plt.close(fig)

                order = data_year["Network element type"].unique()
                data_excel = data_year.pivot(
                    index="Hour",
                    columns="Network element type",
                    values=data_year.drop(
                        columns=["Hour", "Network element type"]
                    ).columns[0],
                )[order]

                data_excel.to_excel(
                    self.path / ee_type / f"{year + self.base_year}.xlsx"
                )
