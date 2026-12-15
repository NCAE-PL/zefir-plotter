import os
from pathlib import Path
from sys import argv

import numpy as np
import pandas as pd
from pyzefir.utils.config_parser import ConfigLoader, ConfigParams
from zefir_analytics import ZefirEngine

capex_data: dict = {
    'KE_POW_50': pd.Series(data=[1076079.35, 925428.24, 925428.24, 925428.24, 925428.24, 888411.11, 888411.11, 888411.11], index=[0, 1, 2, 3, 4, 5, 6, 7]),
    'CHP_RDF': pd.Series(data=[18163497, 18163497, 18163497, 18163497, 18163497, 18163497, 18163497, 18163497], index=[0, 1, 2, 3, 4, 5, 6, 7]),
    'CHP_CCGT': pd.Series(data=[6000000, 6000000, 6000000, 6000000, 6000000, 6000000, 6000000, 6000000], index=[0, 1, 2, 3, 4, 5, 6, 7]),
    'HP_G': pd.Series(data=[930000, 930000, 930000, 930000, 930000, 930000, 930000, 930000], index=[0, 1, 2, 3, 4, 5, 6, 7]),
    'PTES_POW_8500': pd.Series(data=[1954.28, 1837.03, 1837.03, 1837.03, 1622.06, 1582.97, 1582.97, 1582.97], index=[0, 1, 2, 3, 4, 5, 6, 7]),
    'PC_LARGE_R_L_DH': pd.Series(data=[6084287.46, 5901758.84, 5901758.84, 5901758.84, 5597544.46, 5475858.71, 5475858.71, 5475858.71], index=[0, 1, 2, 3, 4, 5, 6, 7]),
    'PC_LARGE_DC_L_DH': pd.Series(data=[6502291.94, 6307223.18, 6307223.18, 6307223.18, 5982108.59, 5852062.75, 5852062.75, 5852062.75], index=[0, 1, 2, 3, 4, 5, 6, 7]),
    'PC_LARGE_SW_L_DH': pd.Series(data=[5759172.86326497, 5586397.67736702, 5586397.67736702, 5586397.67736702, 5298439.03420378, 5183255.57693848, 5183255.57693848, 5183255.57693848], index=[0, 1, 2, 3, 4, 5, 6, 7]),
    'PC_LARGE_A_M_DH': pd.Series(data=[6780961.59, 6577532.74, 6577532.74, 6577532.74, 6238484.6, 6102865.43, 6102865.43, 6102865.43], index=[0, 1, 2, 3, 4, 5, 6, 7]),
    'TTES': pd.Series(data=[37500, 37500, 37500, 37500, 37500, 37500, 37500, 37500], index=[0, 1, 2, 3, 4, 5, 6, 7]),
}


def global_capex_per_unit_per_year(
    capex: float,
    cap_plus: float,
    disc_rate: np.ndarray,
    lt: int,
    s_idx: int,
    y_idxs: np.array,
) -> np.array:
    am_indicator = _amortization_matrix_indicator(lt=lt, yy=y_idxs)
    disc_rate = discount_rate(disc_rate)
    return np.array([
        am_indicator[s_idx, y_idx]
        * capex
        * cap_plus
        * disc_rate[y_idx]
        / lt
        for y_idx in y_idxs
    ])


def discount_rate(yearly_rate: np.ndarray) -> np.ndarray:
    """Vector of discount rates for each year.

    Returns:
        np.ndarray: discount rate
    """
    return np.cumprod((1 + yearly_rate) ** (-1))


def _amortization_matrix_indicator(
    lt: int,
    yy: np.array,
) -> np.ndarray:
    """
    Indicator matrix for y-index range in capex expression.

    :param lt: unit lifetime
    :param bt: unit build time
    :param yy: year indices
    :return: np.ndarray
    """

    return np.array(
        [
            ((yy >= y) & (yy <= min(y + lt - 1, len(yy)))).astype(int)
            for y in yy
        ]
    )

def update_capex_csv(unit: str, capex: pd.Series, config: ConfigParams, engine: ZefirEngine):
    if unit in engine.network.storage_types:
        unit_example = [
            name for name in engine.network.storages.keys()
            if engine.network.storages[name].energy_source_type == unit
        ][0]
        data_path = config.output_path / 'csv' / 'storages_results'
    else:
        unit_example = [
            name for name in engine.network.generators.keys()
            if engine.network.generators[name].energy_source_type == unit
        ][0]
        data_path = config.output_path / 'csv' / 'generators_results'

    data = pd.read_csv(data_path / 'global_capex/global_capex.csv')

    print(f"old_cap for {unit}: {data[unit_example]}")
    print(f"new_cap for {unit}: {capex}")
    data[unit_example] = capex
    data.to_csv(data_path / 'global_capex/global_capex.csv', index=False)








config_path = Path(argv[1]) if len(argv) > 1 else Path('config.ini')

os.chdir(config_path.parent)

config = ConfigLoader(config_path).load()

ZE = ZefirEngine.create_from_config(config_path)
cap_data = ZE.source_params.get_installed_capacity(level='type').reset_index()

aggregation = ZE._years_binding
aggregation.index = ZE._years_binding
aggregation = aggregation.reindex(range(0, aggregation.max() + 1)).bfill()

disc_rate = pd.Series(ZE._discount_rate).groupby(aggregation).mean().to_numpy()


def calculate_cap_decrease(unit_cap_plus: pd.Series, unit_lt: int):
    cap_decrease = unit_cap_plus.copy().where(unit_cap_plus > 0, 0).shift(unit_lt).fillna(0)

    for year, cap_inc in unit_cap_plus.items():
        if -cap_inc > cap_decrease[year]:
            cap_to_reduce = -cap_inc - cap_decrease[year]

            year_of_not_reducing = year + 1
            while cap_to_reduce > 0 and year_of_not_reducing <= cap_decrease.index.max():
                if cap_decrease[year_of_not_reducing] > 0:
                    if cap_decrease[year_of_not_reducing] >= cap_to_reduce:
                        cap_decrease[year_of_not_reducing] -= cap_to_reduce
                        cap_to_reduce = 0
                    else:
                        cap_to_reduce -= cap_decrease[year_of_not_reducing]
                        cap_decrease[year_of_not_reducing] = 0
                year_of_not_reducing += 1

    return cap_decrease




print("start")
for unit, unit_cap in capex_data.items():
    unit_cap_plus = cap_data.loc[cap_data['Network element type'] == unit].set_index('Year')[0].diff().fillna(0)
    unit_cap_plus.index = range(len(unit_cap_plus))

    unit_cap_plus.loc[unit_cap_plus < 0] = 0

    if unit in ZE.network.storage_types:
        unit_lt = ZE.network.storage_types[unit].life_time
    elif unit in ZE.network.generator_types:
        unit_lt = ZE.network.generator_types[unit].life_time
    else:
        continue

    cap_decrease = calculate_cap_decrease(unit_cap_plus, unit_lt)
    unit_cap_plus += cap_decrease

    capex = pd.Series(index=unit_cap_plus.index, data=0)

    for year in unit_cap_plus.index:
        capex += global_capex_per_unit_per_year(
            capex=unit_cap[year],
            cap_plus=unit_cap_plus[year],
            disc_rate=disc_rate,
            lt=unit_lt,
            s_idx=year,
            y_idxs=unit_cap_plus.index,
        )

    if unit in ZE.network.generator_types:
        capex *= ZE.network.generator_types[unit].efficiency.mean().iloc[0]

    update_capex_csv(
        unit=unit,
        capex=capex,
        config=config,
        engine=ZE,
    )


