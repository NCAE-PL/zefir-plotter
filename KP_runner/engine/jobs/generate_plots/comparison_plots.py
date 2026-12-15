import json
import logging
import os.path
from concurrent.futures import wait
from pathlib import Path
from sys import argv

import pandas as pd
from matplotlib import pyplot as plt
from zefir_analytics import ZefirEngine

from KP_runner.engine.job_interface import JobInterface

_logger = logging.getLogger(__name__)


class ComparisonPlots(JobInterface):
    def __init__(
        self,
        config_path: Path = Path("comparison_plots_config.json"),
        dependencies: "list[JobInterface]" = None,
    ):
        self.config_path = config_path
        super().__init__(f"Graph engine", dependencies=dependencies)

    def get_config(self) -> dict:
        if os.path.exists(self.config_path):
            with open(self.config_path, "r") as f:
                return json.load(f)
        raise FileNotFoundError(f"{self.config_path} not found")

    def _run_plot(self, plot: dict) -> None:
        path = Path(plot["path"])

        os.makedirs(path, exist_ok=True)

        x_label = plot["x_label"]
        y_label = plot["y_label"]
        title = plot["title"]

        data_to_save = pd.DataFrame()

        fig, ax = plt.subplots(figsize=self.default_plot_size)

        for plot_data in plot["data"]:
            data = pd.read_excel(plot_data["input_file"])

            ax.plot(
                data[plot_data["x"]],
                data[plot_data["y"]],
                **plot_data["plot_params"],
            )

            if data_to_save.empty:
                data_to_save = data
            else:
                data_to_save = pd.merge(data_to_save, data, how="outer", on=plot_data["x"])

            data_to_save.rename(
                columns={
                    plot_data["y"]: plot_data["input_file"]
                    if "label" not in plot_data["plot_params"]
                    else plot_data["plot_params"]["label"]
                }, inplace=True
            )

        ax.set_xlabel(x_label)
        ax.set_ylabel(y_label)
        ax.set_title(title)

        ax.grid()
        ax.legend(loc="upper left", bbox_to_anchor=(1, 1))
        fig.tight_layout()

        fig.savefig(path / "plot.png", dpi=self.dpi)
        data_to_save.set_index(plot_data["x"]).to_excel(path / "data.xlsx")

    def _run_job(self) -> None:
        config = self.get_config()

        self.default_plot_size = config["default_plot_size"] if "default_plot_size" in config else (10, 5)
        self.dpi = config["dpi"] if "dpi" in config else 100

        for plot in config["plots"]:
            self._run_plot(plot)


def main():
    data_dir = Path(argv[1])

    if len(argv) > 2:
        config = Path(argv[2]).absolute()
        job = ComparisonPlots(config_path=config)
    else:
        job = ComparisonPlots()

    os.chdir(data_dir)
    job._run_job()


if __name__ == "__main__":
    main()
