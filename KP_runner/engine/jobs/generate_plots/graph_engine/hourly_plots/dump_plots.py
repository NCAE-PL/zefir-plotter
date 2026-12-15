from matplotlib import pyplot as plt

from KP_runner.engine.jobs.generate_plots.graph_engine.hourly_plots.hourly_plots_interface import (
    HourlyPlots,
)


class HourlyDumpPlots(HourlyPlots):
    def generate_plots(self) -> None:
        data = self._get_hourly_data("get_dump_energy_sum")

        ee_types = [
            col
            for col in data.columns
            if col not in ["Hour", "Year", "Network element type"]
        ]

        for ee_type in ee_types:
            (self.path / ee_type).mkdir(exist_ok=True)
            for year in data["Year"].unique():
                data_year = data[(data["Year"] == year)][
                    ["Hour", ee_type, "Network element type"]
                ]
                fig, ax = self._generate_plt_fig(
                    data_year,
                    f"Dump energy {year + self.base_year} {ee_type}",
                    f"Dump energy, {self.power_unit}h",
                    color_map=self.types_colormap,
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
