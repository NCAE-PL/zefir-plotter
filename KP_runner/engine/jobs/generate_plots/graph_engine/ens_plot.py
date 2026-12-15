import seaborn as sns
from KP_runner.engine.jobs.generate_plots.graph_engine.hourly_plots.hourly_plots_interface import HourlyPlots
from matplotlib import pyplot as plt


class EnsPlot(HourlyPlots):
    def generate_plots(self):
        ens = self.engine.source_params.get_ens().reset_index()

        energy_cols = [col for col in ens.columns if col not in ["Year", "Network element name"]]
        ens['total'] = ens[energy_cols].sum(axis=1)
        ens = ens.pivot_table(index="Network element name", columns="Year", values="total")

        ens = ens.loc[ens.sum(axis=1) > self.tol]
        ens.columns = [col + self.base_year for col in ens.columns]

        fig_height_scale = int(len(ens) / 20) + 1

        fig, ax = plt.subplots(figsize=(
            self.default_plot_size[0],
            self.default_plot_size[1] * fig_height_scale
        ))

        sns.heatmap(ens, annot=True, fmt=".2f", ax=ax, cmap="coolwarm")
        ax.set_title(f"ENS per year, {self.power_unit}h")
        ax.set_xlabel("Year")
        ax.set_ylabel("Network element name")
        fig.tight_layout()
        fig.savefig(self.path / "ens.png")
        plt.close(fig)

        ens.to_excel(self.path / "ens.xlsx")

