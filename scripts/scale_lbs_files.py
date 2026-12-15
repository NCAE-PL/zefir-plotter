from pathlib import Path

import pandas as pd
from openpyxl.reader.excel import load_workbook

base_area = {
    "B2_I": 146.38,
    "B2_II": 146.38,
    "B2_III": 146.38,
    "B2_IV": 146.38,
    "B5_I": 3822.55,
    "B5_II": 3822.55,
    "B5_III": 3822.55,
    "B5_IV": 3822.55,
    "B8_I": 8318.04,
    "B8_II": 8318.04,
    "B8_III": 8318.04,
    "B8_IV": 8318.04,
    "B6_I": 1128.81,
    "B6_II": 1128.81,
    "B6_III": 1128.81,
    "B6_IV": 1128.81
}

if __name__ == '__main__':
    # check if file exists
    file_path = Path('zefir_input/structure_creator_resources/aggregates.xlsx')

    if not file_path.exists():
        raise FileNotFoundError(f"File {file_path} not found")

    # read file
    df = pd.read_excel(file_path, sheet_name="AGGREGATES_PARAMETERS")[['aggregate_id', 'usable_area_per_building']]

    df['area_scale'] = df['aggregate_id'].map(base_area)
    df['area_scale'] = df['usable_area_per_building'] / df['area_scale']

    df.set_index('aggregate_id', inplace=True)

    lbs_files_dir = Path('zefir_input/structure_creator_resources/lbs')

    for file in lbs_files_dir.glob('*.xlsx'):

        with pd.ExcelWriter(file, engine='openpyxl', mode='a', if_sheet_exists='replace') as writer:
            for sheet in ['BASE CAP', 'MIN CAP', 'MAX CAP']:
                lbs_df = pd.read_excel(file, sheet_name=sheet)

                for col in lbs_df.columns:
                    if col in df.index:
                        print(f"Scaling {col} in {file} sheet {sheet}")
                        lbs_df[col] = lbs_df[col] * df.loc[col, 'area_scale']

                lbs_df.to_excel(writer, sheet_name=sheet, index=False)
