from matplotlib import pyplot as plt

from KP_runner.engine.jobs.generate_plots.graph_engine.hourly_plots.hourly_plots_interface import (
    HourlyPlots,
)


class HourlyGenerationPlots(HourlyPlots):
    def generate_plots(self) -> None:
        data = self._get_hourly_data("get_generation_sum")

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
                    f"Generation {year + self.base_year} {ee_type}",
                    f"Generation, {self.power_unit}h",
                    color_map=self.types_colormap,
                )

                fig.savefig(
                    self.path / ee_type / f"{year + self.base_year}.png",
                    dpi=self.config["dpi"],
                )
                plt.close(fig)

                data_year.to_excel(
                    self.path / ee_type / f"{year + self.base_year}.xlsx", index=False
                )
