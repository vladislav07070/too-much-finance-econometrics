import os
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import statsmodels.api as sm
from scipy import stats
from alt_specs import run_alt_specs, slopes_at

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
    fig, ax = plt.subplots(figsize=(10, 7.6), dpi=300)
    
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
    ax.legend(loc='upper center', bbox_to_anchor=(0.5, -0.11), ncol=2, fontsize=8.5, framealpha=0.95)
    
    # Подвал с обязательными метаданными
    fig.text(0.12, 0.01, f'Период: кредит 2005–2009, рост 2009–2019 | N = {n} | Кривая при среднем ln GDP 2009 | Источник: WDI, Всемирный банк', 
             fontsize=8.5, color='#555555', style='italic')
    
    plt.tight_layout(rect=[0, 0.035, 1, 1])
    fig1_path = os.path.join(output_dir, 'fig1_quadratic_regression.png')
    plt.savefig(fig1_path)
    plt.close()
    print(f"Сохранён График 1: {fig1_path}")

    # =========================================================================
    # ГРАФИК 2: число стран по диапазонам кредита (реальная ширина интервалов)
    #           + пороги Credit* для альтернативных спецификаций (общая ось X)
    # =========================================================================
    alt = run_alt_specs(df)
    os.makedirs('outputs/tables', exist_ok=True)
    alt.to_csv('outputs/tables/alt_specs.csv', index=False, encoding='utf-8-sig')
    slopes_at(df).to_csv('outputs/tables/slopes_30_100.csv', index=False, encoding='utf-8-sig')

    xmax = 240.0
    fig, (ax_t, ax_b) = plt.subplots(2, 1, figsize=(10.5, 9), dpi=300, sharex=True,
                                     gridspec_kw={'height_ratios': [1.35, 1.0], 'hspace': 0.06})
    cmin, cmax = df['Credit'].min(), df['Credit'].max()
    ax_t.axvspan(cmin, cmax, color='#eef3f8', zorder=0, label=f'Наблюдаемый диапазон Credit: {cmin:.1f}–{cmax:.1f}%')
    ax_t.axvline(30, color='#2e7d32', ls='--', lw=1.3)
    ax_t.axvline(100, color='#e65100', ls='--', lw=1.3)
    ypos = np.arange(len(alt))[::-1]
    for y, (_, r) in zip(ypos, alt.iterrows()):
        weak = r['p_HC3 (q2)'] >= 0.10
        col = '#9e9e9e' if weak else '#c62828'
        lo, hi = max(r['ДИ_низ'], 0), min(r['ДИ_верх'], xmax)
        ax_t.plot([lo, hi], [y, y], color=col, lw=2, zorder=3)
        if r['ДИ_верх'] > xmax: ax_t.plot(xmax, y, marker='>', color=col, ms=6)
        if r['ДИ_низ'] < 0: ax_t.plot(0, y, marker='<', color=col, ms=6)
        ax_t.plot(r['Credit*'], y, 'o', ms=8, zorder=4, mfc='white' if weak else col, mec=col, mew=2)
        ax_t.annotate(f"{r['Credit*']:.0f}%  (n={int(r['n'])}, p(q²)={r['p_HC3 (q2)']:.2f})",
                      (r['Credit*'], y), xytext=(0, 9), textcoords='offset points', ha='center', fontsize=8)
    ax_t.set_yticks(ypos)
    ax_t.set_yticklabels(alt['Спецификация'], fontsize=8.5)
    ax_t.set_ylim(-0.7, len(alt) + 0.5)
    ax_t.set_title('Точки поворота Credit* (95% ДИ, HC3) в альтернативных спецификациях\nи распределение стран по уровню кредита',
                   fontsize=11, fontweight='bold', pad=10)
    ax_t.text(0.995, 0.02, 'Светлые маркеры: q² незначим на 10% (порог не интерпретируется)',
              transform=ax_t.transAxes, ha='right', fontsize=7.5, color='#555555')
    ax_t.legend(loc='upper left', fontsize=8, framealpha=0.95)
    ax_t.grid(True, axis='x')

    edges = sorted({0.0, 30.0, 60.0, 90.0, 100.0, 150.0, round(credit_star, 1), xmax})
    counts, _ = np.histogram(df['Credit'], bins=edges)
    counts[-1] += int((df['Credit'] > xmax).sum())
    pal = ['#2e7d32', '#43a047', '#1976d2', '#0288d1', '#f57c00', '#d32f2f', '#8e0000']
    for i, (lo, hi, cnt) in enumerate(zip(edges[:-1], edges[1:], counts)):
        ax_b.bar(lo, cnt, width=hi - lo, align='edge', color=pal[i % len(pal)], alpha=0.85, edgecolor='#333333', lw=0.8)
        ax_b.annotate(f'{cnt}', (lo + (hi - lo) / 2, cnt), xytext=(0, 3), textcoords='offset points',
                      ha='center', fontsize=9.5, fontweight='bold')
    ax_b.axvline(30, color='#2e7d32', ls='--', lw=1.3)
    ax_b.axvline(100, color='#e65100', ls='--', lw=1.3)
    ax_b.axvline(credit_star, color='#d32f2f', ls=':', lw=2, label=f'Credit* (базовая) = {credit_star:.1f}%')
    ax_b.set_xlim(0, xmax)
    ax_b.set_xlabel('Кредит частному сектору, % ВВП (среднее 2005–2009)', fontsize=10)
    ax_b.set_ylabel('Число стран (ширина столбца = ширина интервала)', fontsize=9)
    ax_b.legend(loc='upper right', fontsize=8.5)
    ax_b.grid(True, axis='y')
    fig.text(0.1, 0.045, f'Период: кредит 2005–2009, рост 2009–2019 | N = {n} | Пунктир: 30% и 100% ВВП | Источник: WDI, Всемирный банк',
             fontsize=8.5, color='#555555', style='italic')
    plt.subplots_adjust(left=0.36, right=0.97, top=0.93, bottom=0.12)
    fig2_path = os.path.join(output_dir, 'fig2_credit_distribution.png')
    plt.savefig(fig2_path)
    plt.close()
    print(f"Сохранён График 2: {fig2_path}")

    # =========================================================================
    # ГРАФИК 3: диагностика остатков (П4)
    # =========================================================================
    resid = model.resid.to_numpy()
    fitted = model.fittedvalues.to_numpy()
    fig, axs = plt.subplots(2, 2, figsize=(11, 8.2), dpi=300)
    lab = df['ISO3'].to_numpy()
    big = np.argsort(-np.abs(resid))[:5]
    for ax, xv, xl, ttl in ((axs[0, 0], fitted, 'Прогнозное значение g, % в год', 'Остатки против прогноза'),
                            (axs[0, 1], df['Credit'].to_numpy(), 'Кредит частному сектору, % ВВП', 'Остатки против кредита')):
        ax.scatter(xv, resid, s=22, alpha=0.6, color='#2b5c8f')
        ax.axhline(0, color='#d32f2f', lw=1.2)
        for i in big:
            ax.annotate(lab[i], (xv[i], resid[i]), xytext=(3, 3), textcoords='offset points', fontsize=7.5)
        ax.set_xlabel(xl, fontsize=9); ax.set_ylabel('Остаток e, п.п.', fontsize=9)
        ax.set_title(ttl, fontsize=10.5, fontweight='bold'); ax.grid(True, ls='--')
    axs[1, 0].hist(resid, bins=20, color='#2b5c8f', alpha=0.8, edgecolor='white')
    axs[1, 0].set_xlabel('Остаток e, п.п.', fontsize=9); axs[1, 0].set_ylabel('Число стран', fontsize=9)
    axs[1, 0].set_title('Гистограмма остатков', fontsize=10.5, fontweight='bold')
    (osm, osr), (slp, icp, _) = stats.probplot(resid, dist='norm')
    axs[1, 1].scatter(osm, osr, s=18, alpha=0.7, color='#2b5c8f')
    axs[1, 1].plot(osm, slp * np.asarray(osm) + icp, color='#d32f2f', lw=1.5)
    axs[1, 1].set_xlabel('Теоретические квантили N(0,1)', fontsize=9); axs[1, 1].set_ylabel('Квантили остатков', fontsize=9)
    axs[1, 1].set_title('Q–Q график остатков', fontsize=10.5, fontweight='bold'); axs[1, 1].grid(True, ls='--')
    fig.suptitle('Диагностика остатков квадратичной модели (МНК)', fontsize=12.5, fontweight='bold')
    fig.text(0.07, 0.01, f'Период: кредит 2005–2009, рост 2009–2019 | N = {n} | Подписаны 5 наибольших по модулю остатков | Источник: WDI, Всемирный банк',
             fontsize=8.5, color='#555555', style='italic')
    plt.tight_layout(rect=[0, 0.03, 1, 0.96])
    fig3_path = os.path.join(output_dir, 'fig3_residual_diagnostics.png')
    plt.savefig(fig3_path)
    plt.close()
    print(f"Сохранён График 3: {fig3_path}")

if __name__ == '__main__':
    generate_all_figures()
