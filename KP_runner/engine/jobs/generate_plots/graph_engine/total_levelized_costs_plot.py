import pandas as pd
from matplotlib import pyplot as plt

from KP_runner.engine.jobs.generate_plots.graph_engine.cost_plot import CostPlot



class TotalLevelizedCostsPlot(CostPlot):
    def generate_plots(self):
        gen_data = self._get_data(
            "get_generation_sum", drop_types=self.substation_types
        ).drop(columns=["Network element type"])
        gen_data = gen_data.groupby("Year").sum()

        gen_dump = self._get_data(
            "get_dump_energy_sum", drop_types=self.substation_types
        ).drop(columns=["Network element type"])
        gen_dump = gen_dump.groupby("Year").sum()

        total_levelized_costs = {}

        discount_rate_factor = [1]
        for rate in self.engine._discount_rate:
            discount_rate_factor.append(discount_rate_factor[-1] * (1 - rate))
        discount_rate_factor = discount_rate_factor[1:]

        cost_data = self.get_cost_data()

        for e_type, data in cost_data.items():
            data["dump_cost"] = 0
            if "dump_energy_price" in self.config[self.__class__.__name__]:
                data["dump_cost"] = (
                    gen_dump[e_type]
                    * self.config[self.__class__.__name__]["dump_energy_price"]
                )

            new_data = data.sum(axis=1)
            new_data = pd.DataFrame(
                index=new_data.index, data=new_data.values, columns=[f"LCO{e_type[0]}"]
            )

            total_levelized_costs[e_type] = new_data[f"LCO{e_type[0]}"].sum() / (gen_data[e_type] * discount_rate_factor).sum()

            new_data[f"LCO{e_type[0]}"] /= gen_data[e_type] * discount_rate_factor

            self.generate_box_plot(
                new_data,
                {f"LCO{e_type[0]}": "tab:blue"},
                plot_name=f"Levelized cost of {e_type}",
                y_label=f"LCO{e_type[0]}, {self.money_unit}/{self.power_unit}h",
            )

            new_data.to_excel(self.path / f"Levelized cost of {e_type}.xlsx")

        total_levelized_costs['total'] = sum([data.sum() for data in cost_data.values()]).sum() / (gen_data.sum(axis=1) * discount_rate_factor).sum()

        fig, ax = plt.subplots(
            figsize=(
                self.config["default_plot_size"][0],
                self.config["default_plot_size"][1],
            )
        )
        ax.bar(
            total_levelized_costs.keys(),
            total_levelized_costs.values(),
            color="tab:blue",
        )
        ax.set_ylabel(f"Total levelized costs, {self.money_unit}/{self.power_unit}h")
        ax.set_title("Total levelized costs")

        fig.tight_layout()
        fig.savefig(self.path / "Total levelized costs.png", dpi=self.config["dpi"])

        pd.Series(
            total_levelized_costs,
            name="Total levelized costs",
        ).to_excel(self.path / "Total levelized costs.xlsx")