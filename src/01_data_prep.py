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
    
    raw_count = df_all['ISO3'].nunique()
    n_dups = int(df_all.duplicated(['ISO3', 'SeriesCode']).sum())

    # 2. Фильтрация региональных агрегатов WDI
    df_filtered = df_all[~df_all['ISO3'].str.upper().isin(WDI_AGGREGATES)].copy()
    noagg_count = df_filtered['ISO3'].nunique()

    # Приведение лет к числовому формату
    credit_years = ['YR2005', 'YR2006', 'YR2007', 'YR2008', 'YR2009']
    year_cols = credit_years + ['YR2019']
    for y in year_cols:
        df_filtered[y] = pd.to_numeric(df_filtered[y].replace('..', np.nan), errors='coerce')

    df_credit = df_filtered[df_filtered['SeriesCode'] == 'FS.AST.PRVT.GD.ZS'].copy()
    df_gdp = df_filtered[df_filtered['SeriesCode'] == 'NY.GDP.PCAP.PP.KD'].copy()

    # 3. Средний кредит за 2005-2009 (по доступным годам) и число лет с данными
    df_credit['Credit'] = df_credit[credit_years].mean(axis=1, skipna=True)
    df_credit['Credit_years'] = df_credit[credit_years].notna().sum(axis=1)
    df_gdp['GDP_2009'] = df_gdp['YR2009']
    df_gdp['GDP_2019'] = df_gdp['YR2019']

    credit_count = df_credit.loc[df_credit['Credit'].notna(), 'ISO3'].nunique()
    gdp_count = df_gdp.loc[df_gdp['GDP_2009'].notna() & df_gdp['GDP_2019'].notna(), 'ISO3'].nunique()

    # Объединение по коду страны
    df_merged = pd.merge(
        df_credit[['ISO3', 'Country', 'Credit', 'Credit_years']],
        df_gdp[['ISO3', 'GDP_2009', 'GDP_2019']],
        on='ISO3', how='inner'
    )

    # 4. Исключение пропусков (Формирование единой выборки n)
    df_clean = df_merged.dropna(subset=['Credit', 'GDP_2009', 'GDP_2019']).copy()
    n_final = len(df_clean)
    n_short = int((df_clean['Credit_years'] < len(credit_years)).sum())
    n_one = int((df_clean['Credit_years'] == 1).sum())

    # 5. Расчет темпа роста g (%/год) и ln(GDP_2009)
    df_clean['g'] = 100.0 * (np.log(df_clean['GDP_2019'] / df_clean['GDP_2009'])) / 10.0
    df_clean['ln_GDP2009'] = np.log(df_clean['GDP_2009'])

    # 6. Центрирование q и q^2
    mean_credit = df_clean['Credit'].mean()
    df_clean['q'] = df_clean['Credit'] - mean_credit
    df_clean['q2'] = df_clean['q'] ** 2

    df_clean = df_clean[['ISO3', 'Country', 'Credit', 'Credit_years', 'q', 'q2', 'GDP_2009', 'GDP_2019', 'ln_GDP2009', 'g']]

    # 7. Сохранение результатов (выборка + журнал отбора для Excel)
    os.makedirs(os.path.dirname(output_file_path), exist_ok=True)
    df_clean.to_csv(output_file_path, index=False, encoding='utf-8-sig')

    n_bad_credit = int((df_clean['Credit'] < 0).sum())
    n_bad_gdp = int(((df_clean['GDP_2009'] <= 0) | (df_clean['GDP_2019'] <= 0)).sum())
    journal = pd.DataFrame([
        ("Всего стран/территорий в выгрузке WDI DataBank", raw_count, "Уникальные коды ISO3 в сыром файле"),
        ("После исключения региональных и доходных агрегатов", noagg_count,
         "Агрегатов в выгрузке не было" if noagg_count == raw_count else f"Исключено агрегатов: {raw_count - noagg_count}"),
        ("Есть кредит частному сектору хотя бы за 1 год 2005–2009", credit_count, "Серия FS.AST.PRVT.GD.ZS"),
        ("Есть ВВП на душу за 2009 и 2019 гг.", gdp_count, "Серия NY.GDP.PCAP.PP.KD"),
        ("Есть все переменные (итоговая выборка n)", n_final, "Пересечение двух предыдущих условий"),
        ("  из них: кредит усреднён менее чем за 5 лет", n_short, f"В т.ч. только 1 год данных: {n_one} стран(ы)"),
        ("Проверка: дубликаты пары ISO3 — серия в выгрузке", n_dups, "Должно быть 0"),
        ("Проверка: отрицательный кредит или неположительный ВВП (логарифм невозможен)", n_bad_credit + n_bad_gdp, "Должно быть 0; нули и отрицательные значения не заменяются"),
    ], columns=['Этап', 'Количество', 'Примечание'])
    journal_path = os.path.join(os.path.dirname(output_file_path), 'selection_journal.csv')
    journal.to_csv(journal_path, index=False, encoding='utf-8-sig')

    print("\n==================================================")
    print("ЖУРНАЛ ОТБОРА СТРАН (SELECTION JOURNAL — П1)")
    print("==================================================")
    print(journal.to_string(index=False))
    print(f"\nСредний кредит по выборке (Credit_mean): {mean_credit:.3f}% ВВП")
    print(f"Файлы сохранены: {output_file_path}, {journal_path}")
    print("==================================================\n")

if __name__ == '__main__':
    clean_wdi_data()