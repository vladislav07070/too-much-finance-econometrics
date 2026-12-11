"""Альтернативные спецификации квадратичной модели: пороги Credit*, наклоны, SLM-тест.

Используется в 04_generate_charts.py (график 2) и 05_excel_export.py (лист «Альт_спецификации»).
Во всех спецификациях: HC3, t-распределение с n − p степенями свободы, центрирование Credit внутри подвыборки.
"""
import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy import stats


def fit_spec(d, label, ctrl=True):
    d = d.copy()
    m = d['Credit'].mean()
    q = d['Credit'] - m
    X = pd.DataFrame({'const': 1.0, 'q': q, 'q2': q ** 2})
    if ctrl:
        X['ln_GDP2009'] = d['ln_GDP2009'].values
    ols = sm.OLS(d['g'].to_numpy(), X.to_numpy()).fit()
    r = ols.get_robustcov_results(cov_type='HC3')
    n, p = X.shape
    dfd = n - p
    b, c = r.params[1], r.params[2]
    cov = r.cov_params()
    out = {'Спецификация': label, 'n': n, 'b (q)': b, 'c (q2)': c, 'p_HC3 (q2)': r.pvalues[2]}
    if c < 0:
        star = m - b / (2 * c)
        grad = np.array([-1 / (2 * c), b / (2 * c ** 2)])
        se = float(np.sqrt(grad @ np.array([[cov[1, 1], cov[1, 2]], [cov[1, 2], cov[2, 2]]]) @ grad))
        tc = stats.t.ppf(0.975, dfd)
        out.update({'Credit*': star, 'ДИ_низ': star - tc * se, 'ДИ_верх': star + tc * se,
                    'Стран правее Credit*': int((d['Credit'] >= star).sum())})
    else:
        out.update({'Credit*': np.nan, 'ДИ_низ': np.nan, 'ДИ_верх': np.nan, 'Стран правее Credit*': np.nan})

    def slope(z):
        s = b + 2 * c * z
        se_s = np.sqrt(cov[1, 1] + 4 * z * z * cov[2, 2] + 4 * z * cov[1, 2])
        return s, s / se_s

    s_min, t_min = slope(q.min())
    s_max, t_max = slope(q.max())
    p1 = 1 - stats.t.cdf(t_min, dfd)       # H1: наклон на минимуме > 0
    p2 = stats.t.cdf(t_max, dfd)           # H1: наклон на максимуме < 0
    out.update({'Наклон в min': s_min, 't (min)': t_min, 'Наклон в max': s_max, 't (max)': t_max,
                'p SLM (inverted U)': max(p1, p2)})
    return out


def run_alt_specs(df):
    base = df.copy()
    m = base['Credit'].mean()
    q = base['Credit'] - m
    Xb = pd.DataFrame({'const': 1.0, 'q': q, 'q2': q ** 2, 'ln_GDP2009': base['ln_GDP2009']})
    inf = sm.OLS(base['g'], Xb).fit().get_influence()
    base['cook'] = inf.cooks_distance[0]
    top5 = base.nlargest(5, 'cook')['ISO3'].tolist()
    specs = [
        ('Базовая (вся выборка)', base, True),
        ('Без контроля ln GDP 2009', base, False),
        ('Только страны с кредитом за все 5 лет', base[base['Credit_years'] == 5], True),
        ('Без стран с Credit > 165% ВВП', base[base['Credit'] <= 165], True),
        ('Без USA, ISL, ESP, IRL', base[~base['ISO3'].isin(['USA', 'ISL', 'ESP', 'IRL'])], True),
        ('Без ISL (наибольшее плечо)', base[base['ISO3'] != 'ISL'], True),
        (f"Без 5 наибольших D Кука ({', '.join(top5)})", base[~base['ISO3'].isin(top5)], True),
    ]
    rows = [fit_spec(d, lab, ctrl) for lab, d, ctrl in specs]
    return pd.DataFrame(rows)


def slopes_at(df, levels=(30.0, 100.0)):
    """Наклоны s = b + 2c·(Credit − mean) в заданных уровнях кредита (HC3, t-распределение)."""
    m = df['Credit'].mean()
    q = df['Credit'] - m
    X = pd.DataFrame({'const': 1.0, 'q': q, 'q2': q ** 2, 'ln_GDP2009': df['ln_GDP2009']})
    r = sm.OLS(df['g'].to_numpy(), X.to_numpy()).fit().get_robustcov_results(cov_type='HC3')
    dfd = len(df) - X.shape[1]
    b, c, cov = r.params[1], r.params[2], r.cov_params()
    rows = []
    for lv in levels:
        z = lv - m
        s = b + 2 * c * z
        se = np.sqrt(cov[1, 1] + 4 * z * z * cov[2, 2] + 4 * z * cov[1, 2])
        t = s / se
        rows.append({'Credit, % ВВП': lv, 'Наклон s': s, 'SE (HC3)': se, 't': t,
                     'p (двусторонний)': 2 * (1 - stats.t.cdf(abs(t), dfd))})
    return pd.DataFrame(rows)
