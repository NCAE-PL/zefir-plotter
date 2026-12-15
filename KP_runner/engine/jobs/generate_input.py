import logging
import os
from pathlib import Path
from sys import argv
from typing import Any
from zipfile import ZipFile

import pandas as pd

from KP_runner.engine.job_interface import JobInterface


_logger = logging.getLogger(__name__)


class GenerateInput(JobInterface):
    def __init__(self, dependencies: "list[JobInterface]" = None):
        super().__init__("Generate input", dependencies=dependencies)

    @staticmethod
    def _unzip(file: Path, output_dir: str) -> None:
        with ZipFile(file, "r") as zip_ref:
            zip_ref.extractall(output_dir)

    @staticmethod
    def _generate_year_sample(n_years: int) -> pd.Series:
        return pd.Series(list(range(n_years)))

    def _run_job(self) -> Any:
        input_file = list(Path("").rglob("*.zip"))[0]

        n_years = len(pd.read_csv("../../../year_sample.csv", header=None))

        Path("input/structure_creator_resources").mkdir(exist_ok=True, parents=True)
        self._unzip(input_file, "")

        os.system(
            f"python /app/build.py {input_file.stem} input {n_years} demand_side.xlsx pipeline.xlsx"
        )

        os.rename(
            f"{input_file.stem}/configuration__by_hand_to_copy.xlsx",
            "input/structure_creator_resources/configuration.xlsx",
        )

        os.system(
            f"/pyzefir_old/bin/python -m pyzefir.structure_creator -i input/structure_creator_resources -o input -s scenario_0 -y {n_years}"
        )

        os.system("python /app/run_post_structure_creator.py input")

        os.system(f"rm -r {input_file.stem}")

        os.rename("../../../creator_config.ini", "config.ini")


def main():
    data_dir = Path(argv[1])

    os.chdir(data_dir)

    input_file = list(Path("").rglob("*.zip"))[0]

    n_years = len(pd.read_csv("year_sample.csv", header=None))

    Path("input/structure_creator_resources").mkdir(exist_ok=True, parents=True)
    GenerateInput._unzip(input_file, "")

    os.system(
        f"python ../../../build.py {input_file.stem} input {n_years} demand_side.xlsx pipeline.xlsx scenario_0"
    )
    os.rename(
        f"{input_file.stem}/configuration__by_hand_to_copy.xlsx",
        "input/structure_creator_resources/configuration.xlsx",
    )
    os.system(
        f"..\..\..\.venv_old\Scripts\python -m pyzefir.structure_creator -i input/structure_creator_resources -o input -s scenario_0 -y {n_years}"
    )
    os.system("python ../../../run_post_structure_creator.py input scenario_0")


if __name__ == "__main__":
    main()
