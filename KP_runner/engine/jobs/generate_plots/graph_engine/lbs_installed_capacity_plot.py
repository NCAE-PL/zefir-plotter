import os
from KP_runner.engine.jobs.generate_plots.graph_engine.installed_capacity_plot import (
    InstalledCapacityPlot,
)


class LbsInstalledCapacityPlot(InstalledCapacityPlot):
    def generate_plots(self):
        cap_data = self._get_data(
            "get_installed_capacity",
            drop_types=self.substation_types,
            level="element",
        ).rename(columns={"Network element name": "Network element type"})
        ee_type_to_unit_type = self.get_types_by_energy_type()

        base_path = self.path

        for aggregate in self.engine.network.aggregated_consumers.keys():
            os.makedirs(base_path / aggregate, exist_ok=True)
            for lbs in self.engine.network.aggregated_consumers[
                aggregate
            ].stack_base_fraction.keys():
                os.makedirs(base_path / aggregate / lbs, exist_ok=True)
                self.path = base_path / aggregate / lbs

                lbs_cap_data = cap_data.loc[
                    cap_data["Network element type"].apply(lambda x: x.startswith(lbs))
                ]
                lbs_cap_data["Network element type"] = lbs_cap_data[
                    "Network element type"
                ].apply(lambda x: x.split("__")[-1])

                lbs_cap_data = lbs_cap_data.loc[
                    lbs_cap_data["Network element type"].apply(
                        lambda x: x not in self.ignored_types
                    )
                ]

                if (
                    "calculate_per_consumer" in self.config[self.__class__.__name__]
                    and self.config[self.__class__.__name__]["calculate_per_consumer"]
                ):
                    fraction = self.engine.aggregated_consumer_params.get_fractions(
                        aggregate
                    )[lbs]

                    n_consumers = (
                        self.engine.aggregated_consumer_params.get_n_consumers(
                            aggregate
                        )
                    )

                    scale = n_consumers * fraction

                    for year in scale.index:
                        if scale[year] > 1e-2:
                            lbs_cap_data.loc[lbs_cap_data["Year"] == year, 0] /= scale[
                                year
                            ]
                        else:
                            lbs_cap_data.loc[lbs_cap_data["Year"] == year, 0] = 0

                for ee_type, unit_types in ee_type_to_unit_type.items():
                    ee_cap_data = lbs_cap_data[
                        lbs_cap_data["Network element type"].isin(unit_types)
                    ]
                    ee_cap_data = self._capacity_brutto_to_netto(ee_cap_data, ee_type)

                    self.generate_output(
                        ee_cap_data,
                        self.types_colormap,
                        f"{ee_type}_installed_capacity",
                    )
