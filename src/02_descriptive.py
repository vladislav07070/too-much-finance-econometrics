import os
import numpy as np
import pandas as pd

def run_descriptive_analysis(data_path='data/processed/clean_sample.csv'):
    if not os.path.exists(data_path):
        raise FileNotFoundError(f"Файл не найден по пути: {data_path}. Сначала запусти src/01_data_prep.py!")
        
    print(f"Загрузка чистой выборки из: {data_path}")
    df = pd.read_csv(data_path)
    n = len(df)
    
    # 1. Описательная статистика для ключевых переменных
    pd.set_option('display.float_format', lambda x: f'{x:,.4f}')
    # Тот же набор переменных, что в Таблице 1 Excel (лист «Описание»)
    target_vars = ['g', 'Credit', 'q', 'q2', 'ln_GDP2009']
    stats_list = []
    
    for var in target_vars:
        series = df[var]
        q25 = series.quantile(0.25)
        q75 = series.quantile(0.75)
        iqr = q75 - q25
        
        stats_list.append({
            'Переменная': var,
            'n': len(series),
            'Среднее (Mean)': series.mean(),
            'Медиана (Median)': series.median(),
            'Минимум (Min)': series.min(),
            'Максимум (Max)': series.max(),
            'Ст. откл. (STDEV.S)': series.std(ddof=1),
            'Q1 (25%)': q25,
            'Q3 (75%)': q75,
            'IQR': iqr
        })
        
    df_stats = pd.DataFrame(stats_list)
    
    print("\n" + "="*70)
    print("П2. ОПИСАТЕЛЬНАЯ СТАТИСТИКА (DESCRIPTIVE STATISTICS)")
    print("="*70)
    print(df_stats.to_string(index=False))
    
    # 2. Группировка стран по уровню кредита (% ВВП)
    # Границы строго как в подписях и в формулах Excel: <30, [30; 100], >100
    labels = [
        'Группа 1: Credit < 30% ВВП',
        'Группа 2: 30% <= Credit <= 100% ВВП',
        'Группа 3: Credit > 100% ВВП'
    ]
    conditions = [df['Credit'] < 30.0, (df['Credit'] >= 30.0) & (df['Credit'] <= 100.0), df['Credit'] > 100.0]
    df['Credit_Group'] = pd.Categorical(np.select(conditions, labels, default=''), categories=labels)
    
    grp_summary = df.groupby('Credit_Group', observed=False).agg(
        n_k=('ISO3', 'count'),
        Med_g=('g', 'median'),
        Mean_g=('g', 'mean'),
        Med_GDP2009=('GDP_2009', 'median'),
        Mean_Credit=('Credit', 'mean')
    ).reset_index()
    
    print("\n" + "="*70)
    print("ГРУППИРОВКА СТРАН ПО УРОВНЮ КРЕДИТА (% ВВП)")
    print("="*70)
    print(grp_summary.to_string(index=False))
    
    # Страны с кредитом > 150% ВВП
    df_high_credit = df[df['Credit'] > 150.0][['ISO3', 'Country', 'Credit', 'g', 'GDP_2009']].sort_values(by='Credit', ascending=False)
    print("\n" + "-"*70)
    print(f"Страны с высоким уровнем закредитованности (Credit > 150% ВВП) [n={len(df_high_credit)}]:")
    print(df_high_credit.to_string(index=False))
    
    # 3. Корреляционная матрица Пирсона
    corr_vars = ['g', 'Credit', 'q', 'q2', 'ln_GDP2009']
    corr_matrix = df[corr_vars].corr(method='pearson')
    
    print("\n" + "="*70)
    print("КОРРЕЛЯЦИОННАЯ МАТРИЦА (ПИРСОН)")
    print("="*70)
    print(corr_matrix.round(4).to_string())
    print("="*70 + "\n")

if __name__ == '__main__':
    run_descriptive_analysis()