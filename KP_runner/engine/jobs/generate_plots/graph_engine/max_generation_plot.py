import seaborn as sns
from KP_runner.engine.jobs.generate_plots.graph_engine.hourly_plots.hourly_plots_interface import HourlyPlots
from matplotlib import pyplot as plt


class MaxGenerationPlot(HourlyPlots):

    def get_consumer_data(self):
        fraction = self.engine.aggregated_consumer_params.get_fractions()

        n_consumers = (
            self.engine.aggregated_consumer_params.get_n_consumers()
        )

        res = {}

        for consumer in fraction.keys():
            for lbs in fraction[consumer].keys():
                if (fraction[consumer][lbs] > 0).any():
                    scale = n_consumers[consumer] * fraction[consumer][lbs]
                    res[lbs] = scale

        return res

    def generate_plots(self):
        if (
            "calculate_per_consumer" in self.config[self.__class__.__name__]
            and self.config[self.__class__.__name__]["calculate_per_consumer"]
        ):
            consumer_data = self.get_consumer_data()
        else:
            consumer_data = None

        energy_type = self.config[self.__class__.__name__]["energy_type"]
        gen_data = self._get_hourly_data(
            "get_generation_sum",
            level="element",
        )

        gen_data = gen_data[
            gen_data["Network element name"].apply(
                lambda x: any(x.startswith(name) for name in self.config[self.__class__.__name__]["units_list"])
            )
        ]

        max_gen_data = gen_data[["Network element name", "Year", "Hour", energy_type]].groupby(
            ["Network element name", "Year"]
        ).max().pivot_table(
            index="Year", columns="Network element name", values=energy_type
        )

        max_gen_data[max_gen_data < self.tol] = 0

        max_gen_data = max_gen_data.transpose()

        if consumer_data is not None:
            for index in max_gen_data.index:
                for lbs in consumer_data.keys():
                    if index.startswith(lbs):
                        max_gen_data.loc[index] = (max_gen_data.loc[index] / consumer_data[lbs]).fillna(0)
                        break

        max_gen_data.columns = [col + self.base_year for col in max_gen_data.columns]
        fig, ax = plt.subplots(figsize=self.default_plot_size)

        sns.heatmap(max_gen_data, annot=True, fmt=".2f", ax=ax, cmap="coolwarm")

        ax.set_title(f"Max generation of {energy_type} per year, {self.power_unit}")
        ax.set_xlabel("Year")
        ax.set_ylabel("Network element name")
        fig.tight_layout()

        fig.savefig(
            self.path / f"max_generation_{energy_type}.png",
            dpi=self.dpi,
        )

        plt.close(fig)

        max_gen_data.to_excel(self.path / f"max_generation_{energy_type}.xlsx")
