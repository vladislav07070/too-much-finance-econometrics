import os
import re
import numpy as np
import pandas as pd

# Коды региональных и агрегированных групп Всемирного банка для фильтрации
WDI_AGGREGATES = {
    'AFE', 'AFW', 'ARB', 'CEB', 'CSS', 'EAP', 'EAR', 'EAS', 'ECA', 'ECS',
    'EMU', 'EUU', 'FCA', 'HIC', 'HPC', 'IBD', 'IBT', 'IDA', 'IDB', 'IDX',
    'LAC', 'LCN', 'LDC', 'LIC', 'LMC', 'LMY', 'LTE', 'MEA', 'MIC', 'MNA',
    'NAC', 'OED', 'OSS', 'PRE', 'PSS', 'PST', 'SAS', 'SSA', 'SST', 'SXZ',
    'TEA', 'TEC', 'TLA', 'TMN', 'TSA', 'TSS', 'UMC', 'WLD'
}

def parse_wdi_raw(raw_file_path):
    """Снайперский парсер CSV файлов Всемирного банка с нерегулярными кавычками и запятыми."""
    rows = []
    with open(raw_file_path, 'r', encoding='latin1') as f:
        for line in f:
            line = line.strip().rstrip(';')
            if not line:
                continue
            if line.startswith('"') and line.endswith('"'):
                line = line[1:-1].replace('""', '"')
            
            # Регулярка: Страна, ISO3(3 символа), Показатель, Код_показателя, 6_значений
            m = re.search(r'^(.*?),([A-Z0-9]{3}),(.*?),([A-Z0-9\.]+),(.*)$', line)
            if m:
                c_name, c_code, s_name, s_code, rest = m.groups()
                vals = rest.split(',')
                if len(vals) == 6:
                    rows.append([c_name.strip('"'), c_code, s_name.strip('"'), s_code] + [v.strip() for v in vals])
                    
    header = ['Country', 'ISO3', 'SeriesName', 'SeriesCode', 'YR2005', 'YR2006', 'YR2007', 'YR2008', 'YR2009', 'YR2019']
    return pd.DataFrame(rows, columns=header)

def clean_wdi_data(raw_file_path='data/raw/wdi_raw.csv', output_file_path='data/processed/clean_sample.csv'):
    print(f"1. Чтение и парсинг сырого файла из: {raw_file_path}")
    df_all = parse_wdi_raw(raw_file_path)
    
    # 2. Фильтрация региональных агрегатов WDI
    df_filtered = df_all[~df_all['ISO3'].str.upper().isin(WDI_AGGREGATES)].copy()
    initial_count = df_filtered['ISO3'].nunique()
    
    # Приведение лет к числовому формату
    year_cols = ['YR2005', 'YR2006', 'YR2007', 'YR2008', 'YR2009', 'YR2019']
    for y in year_cols:
        df_filtered[y] = pd.to_numeric(df_filtered[y].replace('..', np.nan), errors='coerce')
        
    df_credit = df_filtered[df_filtered['SeriesCode'] == 'FS.AST.PRVT.GD.ZS'].copy()
    df_gdp = df_filtered[df_filtered['SeriesCode'] == 'NY.GDP.PCAP.PP.KD'].copy()
    
    # 3. Средний кредит за 5 лет (2005-2009)
    df_credit['Credit'] = df_credit[['YR2005', 'YR2006', 'YR2007', 'YR2008', 'YR2009']].mean(axis=1, skipna=True)
    df_gdp['GDP_2009'] = df_gdp['YR2009']
    df_gdp['GDP_2019'] = df_gdp['YR2019']
    
    # Объединение по коду страны
    df_merged = pd.merge(
        df_credit[['ISO3', 'Country', 'Credit']],
        df_gdp[['ISO3', 'GDP_2009', 'GDP_2019']],
        on='ISO3', how='inner'
    )
    
    # 4. Исключение пропусков (Формирование единой выборки n)
    df_clean = df_merged.dropna(subset=['Credit', 'GDP_2009', 'GDP_2019']).copy()
    n_final = len(df_clean)
    
    # 5. Расчет темпа роста g (%/год) и ln(GDP_2009)
    df_clean['g'] = 100.0 * (np.log(df_clean['GDP_2019'] / df_clean['GDP_2009'])) / 10.0
    df_clean['ln_GDP2009'] = np.log(df_clean['GDP_2009'])
    
    # 6. Центрирование q и q^2
    mean_credit = df_clean['Credit'].mean()
    df_clean['q'] = df_clean['Credit'] - mean_credit
    df_clean['q2'] = df_clean['q'] ** 2
    
    df_clean = df_clean[['ISO3', 'Country', 'Credit', 'q', 'q2', 'GDP_2009', 'GDP_2019', 'ln_GDP2009', 'g']]
    
    # 7. Сохранение результатов
    os.makedirs(os.path.dirname(output_file_path), exist_ok=True)
    df_clean.to_csv(output_file_path, index=False, encoding='utf-8-sig')
    
    print("\n==================================================")
    print("ЖУРНАЛ ОТБОРА СТРАН (SELECTION JOURNAL — П1)")
    print("==================================================")
    print(f"1. Исходных страновых профилей WDI: {initial_count}")
    print(f"2. Итоговая чистая выборка без пропусков (n): {n_final}")
    print(f"3. Средний кредит по выборке (Credit_mean): {mean_credit:.3f}% ВВП")
    print(f"Файл успешно сохранен в: {output_file_path}")
    print("==================================================\n")

if __name__ == '__main__':
    clean_wdi_data()