from functools import lru_cache

import matplotlib
import numpy as np
import pandas as pd
from matplotlib import pyplot as plt

from KP_runner.engine.jobs.generate_plots.graph_engine.installed_capacity_plot import (
    InstalledCapacityPlot,
)
from KP_runner.engine.jobs.generate_plots.graph_engine.single_graph_job_interface import (
    SingleGraphJobInterface,
)


class AggregatedInstalledCapacityPlot(InstalledCapacityPlot):
    def generate_plots(self):
        cap_data = self._get_data(
            "get_installed_capacity", drop_types=self.substation_types
        )

        ee_type_to_unit_type = self.get_types_by_energy_type()

        for ee_type, unit_types in ee_type_to_unit_type.items():
            ee_cap_data = cap_data[
                cap_data["Network element type"].isin(unit_types)
            ].copy()
            ee_cap_data = self._capacity_brutto_to_netto(ee_cap_data, ee_type)

            agg_ee_cap_data, color_map = self._aggregate_types_by_tag_prefix(
                ee_cap_data, self.aggregate_prefix
            )

            self.generate_output(
                agg_ee_cap_data, color_map, f"agg_{ee_type}_installed_capacity"
            )
