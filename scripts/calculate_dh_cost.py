import os
from pathlib import Path
from sys import argv

import numpy as np
import pandas as pd
from pyzefir.utils.config_parser import ConfigLoader, ConfigParams
from zefir_analytics import ZefirEngine


DH_EE_TYPE = 'HEAT_OUTER'
KSE_EE_TYPE = 'EE_OUTER'
KSE_PRICE = 'ncbr_dynamic_price'
LOCAL_EE_TYPE = 'EE_INNER'
EE_TRANSMISSION_LOSS = 0


if __name__ == '__main__':
    config_path = Path(argv[1]) if len(argv) > 1 else Path('config.ini')

    os.chdir(config_path.parent)

    config = ConfigLoader(config_path).load()

    ZE = ZefirEngine.create_from_config(config_path)

    dh_electric_converters = [gen_name for gen_name, gen in ZE.network.generator_types.items() if
                              DH_EE_TYPE in gen.energy_types and KSE_EE_TYPE in gen.inbound_energy_type]

    local_electric_converters = [gen_name for gen_name, gen in ZE.network.generator_types.items() if
                                DH_EE_TYPE in gen.energy_types and LOCAL_EE_TYPE in gen.inbound_energy_type]

    dh_units = [gen_name for gen_name, gen in ZE.network.generator_types.items() if
                              DH_EE_TYPE in gen.energy_types]

    kse_price = ZE.network.transmission_fees[KSE_PRICE].fee

    gen = ZE.source_params.get_generation_sum(
        level='type',
    ).reset_index().groupby(['Year'])[DH_EE_TYPE].sum()

    st_load = ZE.source_params.get_load_sum(
        level='type',
    ).reset_index().groupby(['Year'])[DH_EE_TYPE].sum()

    fuel_cost = ZE.source_params.get_fuel_cost(
        level='type'
    ).reset_index().where(
        lambda x: x['Network element type'].isin(dh_units)
    ).drop(columns=['Network element type']).groupby(['Year']).sum().sum(axis=1)
    fuel_cost.name = 'cost'

    em_cost = ZE.source_params.get_emission_fee_total_cost(
        level='type'
    ).reset_index().where(
        lambda x: x['Network element type'].isin(dh_units)
    ).drop(columns=['Network element type']).groupby(['Year']).sum().sum(axis=1)

    pump_cost = ZE.source_params.get_generation_demand(level='type', is_hours_resolution=True).reset_index().where(
        lambda x: x['Network element type'].isin(dh_electric_converters)
    ).drop(columns=['Network element type']).groupby(['Year', 'Hour']).sum()[DH_EE_TYPE]

    pump_cost = pd.merge(pump_cost, kse_price, left_on="Hour", right_index=True, how='left')

    pump_cost = (
            pump_cost[DH_EE_TYPE] * pump_cost[KSE_PRICE]
    ).reset_index().drop(columns="Hour").groupby(['Year']).sum().sum(axis=1) * ZE._opt_config.hourly_scale

    total_cost = (fuel_cost + em_cost + pump_cost) / (gen - st_load)
    total_cost.to_excel('total_dh_cost.xlsx')

    em = ZE.source_params.get_emission(
        level='type'
    ).reset_index().where(
        lambda x: x['Network element type'].isin(dh_units)
    ).drop(columns=['Network element type']).groupby(['Year']).sum()

    for em_name in em.columns:
        em[em_name] = em[em_name] / (gen - st_load)

    em.to_excel('total_dh_emission.xlsx')

