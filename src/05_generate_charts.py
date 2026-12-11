import os
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import statsmodels.api as sm

# Настройка единого академического стиля
plt.rcParams['font.family'] = 'DejaVu Sans'
plt.rcParams['axes.edgecolor'] = '#cccccc'
plt.rcParams['axes.linewidth'] = 0.8
plt.rcParams['grid.color'] = '#e6e6e6'
plt.rcParams['grid.linestyle'] = '--'

def generate_all_figures(data_path='data/processed/clean_sample.csv', output_dir='outputs/figures'):
    if not os.path.exists(data_path):
        raise FileNotFoundError(f"Файл не найден: {data_path}. Сначала запусти src/01_data_prep.py!")
        
    df = pd.read_csv(data_path)
    n = len(df)
    os.makedirs(output_dir, exist_ok=True)
    
    # -------------------------------------------------------------------------
    # 1. Оценка модели для параболы
    # -------------------------------------------------------------------------
    mean_credit = df['Credit'].mean()
    X = pd.DataFrame({
        'const': 1.0,
        'q': df['q'],
        'q2': df['q2'],
        'ln_GDP2009': df['ln_GDP2009']
    })
    y = df['g']
    model = sm.OLS(y, X).fit()
    
    b_hat = model.params['q']
    c_hat = model.params['q2']
    q_star = -b_hat / (2.0 * c_hat)
    credit_star = mean_credit + q_star
    
    # =========================================================================
    # ГРАФИК 1: Зависимость роста от кредита с кривой и отметками 30% и 100% ВВП
    # =========================================================================
    fig, ax = plt.subplots(figsize=(10, 6.5), dpi=300)
    
    # Сетка значений для отрисовки гладкой параболы
    credit_grid = np.linspace(df['Credit'].min(), df['Credit'].max(), 300)
    q_grid = credit_grid - mean_credit
    mean_lngdp = df['ln_GDP2009'].mean()
    
    g_pred = (model.params['const'] + 
              b_hat * q_grid + 
              c_hat * (q_grid**2) + 
              model.params['ln_GDP2009'] * mean_lngdp)
    
    # Точки стран
    ax.scatter(df['Credit'], df['g'], color='#2b5c8f', alpha=0.55, s=40, zorder=3, label=f'Страны выборки (N = {n})')
    
    # Линия регрессии
    ax.plot(credit_grid, g_pred, color='#d32f2f', linewidth=2.5, zorder=4, label='Оценённая квадратичная кривая')
    
    # Отметки порогов: 30%, 100% и оценённый пик Credit*
    ax.axvline(30.0, color='#2e7d32', linestyle='--', linewidth=1.5, zorder=4, label='Порог 30% ВВП (Низкая закредитованность)')
    ax.axvline(100.0, color='#e65100', linestyle='--', linewidth=1.5, zorder=4, label='Порог 100% ВВП (Высокая закредитованность)')
    ax.axvline(credit_star, color='#d32f2f', linestyle=':', linewidth=2.0, zorder=5, label=f'Оценённый пик Credit* = {credit_star:.1f}% ВВП')
    
    # Точка вершины
    g_star_val = b_hat * q_star + c_hat * (q_star**2) + model.params['const'] + model.params['ln_GDP2009'] * mean_lngdp
    ax.scatter([credit_star], [g_star_val], color='#d32f2f', s=80, zorder=6)
    
    # Подписи ключевых закредитованных стран
    highlight_countries = ['USA', 'ISL', 'GBR', 'JPN', 'CYP', 'ESP', 'DNK', 'IRL', 'CHN', 'ETH']
    for _, row in df[df['ISO3'].isin(highlight_countries)].iterrows():
        ax.annotate(row['ISO3'], (row['Credit'], row['g']),
                    xytext=(4, 4), textcoords='offset points',
                    fontsize=8, fontweight='bold', color='#333333')
        
    ax.set_title('Зависимость темпов роста ВВП (g) от уровня закредитованности (Credit)', fontsize=12, fontweight='bold', pad=12)
    ax.set_xlabel('Кредит частному сектору (% ВВП)', fontsize=10)
    ax.set_ylabel('Среднегодовой темп роста ВВП на душу населения, g (% в год)', fontsize=10)
    ax.grid(True, axis='y')
    ax.legend(loc='upper right', fontsize=8.5, framealpha=0.95)
    
    # Подвал с обязательными метаданными
    fig.text(0.12, 0.01, f'Период: 2009–2019 гг. | Число наблюдений: N = {n} | Источник: Всемирный банк (WDI)', 
             fontsize=8.5, color='#555555', style='italic')
    
    plt.tight_layout(rect=[0, 0.03, 1, 1])
    fig1_path = os.path.join(output_dir, 'fig1_quadratic_regression.png')
    plt.savefig(fig1_path)
    plt.close()
    print(f"Сохранён График 1: {fig1_path}")

    # =========================================================================
    # ГРАФИК 2: Число стран по диапазонам кредита и точки порогов
    # =========================================================================
    fig, ax = plt.subplots(figsize=(10, 6.0), dpi=300)
    
    # Распределение стран по диапазонам; граница Credit* берётся из модели
    edges = sorted({0.0, 30.0, 60.0, 90.0, 100.0, 150.0, round(credit_star, 1)})
    bins = edges + [np.inf]
    def fmt(v):
        return f"{v:g}"
    labels = [f"< {fmt(edges[1])}%"] + [f"{fmt(lo)}–{fmt(hi)}%" for lo, hi in zip(edges[1:-1], edges[2:])] + [f"> {fmt(edges[-1])}%"]
    df['Range'] = pd.cut(df['Credit'], bins=bins, labels=labels, right=False)
    range_counts = df['Range'].value_counts().reindex(labels)
    # индекс столбца, левой границей которого является Credit*
    star_pos = edges.index(round(credit_star, 1)) - 0.5

    palette = ['#2e7d32', '#43a047', '#1976d2', '#0288d1', '#f57c00', '#d32f2f', '#c62828', '#8e0000']
    colors = palette[:len(labels)]
    bars = ax.bar(labels, range_counts.values, color=colors, alpha=0.85, edgecolor='#333333', linewidth=0.8)
    
    # Подписи количества над каждого баром
    for bar in bars:
        height = bar.get_height()
        ax.annotate(f'{height}',
                    xy=(bar.get_x() + bar.get_width() / 2, height),
                    xytext=(0, 3), textcoords="offset points",
                    ha='center', va='bottom', fontsize=9.5, fontweight='bold')
        
    ax.set_title('Число стран по диапазонам уровня закредитованности (% ВВП)', fontsize=12, fontweight='bold', pad=12)
    ax.set_xlabel('Диапазоны уровня кредита частному сектору (% ВВП)', fontsize=10)
    ax.set_ylabel('Количество стран (число наблюдений)', fontsize=10)
    ax.grid(True, axis='y')
    
    # Отметки порогов
    ax.axvline(edges.index(30.0) - 0.5, color='#2e7d32', linestyle='--', linewidth=1.5, label='Порог 30% ВВП')
    ax.axvline(edges.index(100.0) - 0.5, color='#e65100', linestyle='--', linewidth=1.5, label='Порог 100% ВВП')
    ax.axvline(star_pos, color='#d32f2f', linestyle=':', linewidth=2.0, label=f'Оценённый пик Credit* = {credit_star:.1f}% ВВП')
    ax.legend(loc='upper center', fontsize=9)
    
    # Подвал с обязательными метаданными
    fig.text(0.12, 0.01, f'Период: 2009–2019 гг. | Число наблюдений: N = {n} | Источник: Всемирный банк (WDI)', 
             fontsize=8.5, color='#555555', style='italic')
    
    plt.tight_layout(rect=[0, 0.03, 1, 1])
    fig2_path = os.path.join(output_dir, 'fig2_credit_distribution.png')
    plt.savefig(fig2_path)
    plt.close()
    print(f"Сохранён График 2: {fig2_path}")

if __name__ == '__main__':
    generate_all_figures()