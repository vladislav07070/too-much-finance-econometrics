import os
import numpy as np
import pandas as pd
from scipy import stats
import statsmodels.api as sm
from statsmodels.stats.outliers_influence import variance_inflation_factor
from statsmodels.stats.diagnostic import het_breuschpagan
from alt_specs import slopes_at, run_alt_specs

def run_regression_and_diagnostics(data_path='data/processed/clean_sample.csv'):
    if not os.path.exists(data_path):
        raise FileNotFoundError(f"Файл не найден по пути: {data_path}. Сначала запусти src/01_data_prep.py!")
        
    print(f"Загрузка чистой выборки из: {data_path}\n")
    df = pd.read_csv(data_path)
    n = len(df)
    
    # Задание зависимой и независимых переменных
    y = df['g'].to_numpy()
    mean_credit = df['Credit'].mean()
    
    # 1. Линейная модель R (без q^2)
    X_lin_df = pd.DataFrame({
        'const': 1.0,
        'q': df['q'],
        'ln_GDP2009': df['ln_GDP2009']
    })
    model_lin = sm.OLS(y, X_lin_df).fit()
    
    # 2. Квадратичная модель U (с q и q^2)
    X_quad_df = pd.DataFrame({
        'const': 1.0,
        'q': df['q'],
        'q2': df['q2'],
        'ln_GDP2009': df['ln_GDP2009']
    })
    model_quad = sm.OLS(y, X_quad_df).fit()
    
    # Робастные оценки HC3
    model_quad_hc3 = model_quad.get_robustcov_results(cov_type='HC3')
    
    # 3. Частный F-тест на включение q^2 (П3)
    sse_r = model_lin.ssr
    sse_u = model_quad.ssr
    p_u = X_quad_df.shape[1] # p = 4 (const, q, q2, ln_GDP2009)
    df_num = 1
    df_denom = n - p_u
    
    f_stat_q2 = ((sse_r - sse_u) / df_num) / (sse_u / df_denom)
    p_val_f_q2 = 1.0 - stats.f.cdf(f_stat_q2, df_num, df_denom)
    
    # 4. Тест Кёнкера на гетероскедастичность (П4)
    bp_lm, bp_lm_pval, _, _ = het_breuschpagan(model_quad.resid, X_quad_df, robust=True)
    
    # 5. Вычисление VIF для каждого фактора (П3)
    vif_data = []
    for i, col in enumerate(X_quad_df.columns):
        if col != 'const':
            vif_val = variance_inflation_factor(X_quad_df.values, i)
            vif_data.append({'Переменная': col, 'VIF': vif_val})
    df_vif = pd.DataFrame(vif_data)
    
    # Сбор результатов регрессии в таблицу
    coef_ols = model_quad.params
    se_ols = model_quad.bse
    pval_ols = model_quad.pvalues
    
    se_hc3 = model_quad_hc3.bse
    t_hc3 = model_quad_hc3.tvalues
    pval_hc3 = model_quad_hc3.pvalues
    
    reg_summary = []
    for var in X_quad_df.columns:
        vif_val = df_vif.loc[df_vif['Переменная'] == var, 'VIF'].values[0] if var != 'const' else np.nan
        reg_summary.append({
            'Переменная': 'Константа (a)' if var == 'const' else var,
            'МНК Коэфф.': coef_ols[var],
            'МНК SE': se_ols[var],
            'МНК p-val': pval_ols[var],
            'HC3 SE': se_hc3[X_quad_df.columns.get_loc(var)],
            'HC3 t-stat': t_hc3[X_quad_df.columns.get_loc(var)],
            'HC3 p-val': pval_hc3[X_quad_df.columns.get_loc(var)],
            'VIF': vif_val
        })
    df_reg_table = pd.DataFrame(reg_summary)
    
    print("="*70)
    print("П3. РЕЗУЛЬТАТЫ OLS РЕГРЕССИИ (ЛИНЕЙНАЯ VS КВАДРАТИЧНАЯ)")
    print("="*70)
    print(df_reg_table.to_string(index=False, float_format=lambda x: f"{x:.5f}"))
    
    print("\n" + "-"*70)
    print(f"Линейная модель (R):      R^2 = {model_lin.rsquared:.4f}, Adj R^2 = {model_lin.rsquared_adj:.4f}, SSE = {sse_r:.4f}")
    print(f"Квадратичная модель (U):  R^2 = {model_quad.rsquared:.4f}, Adj R^2 = {model_quad.rsquared_adj:.4f}, SSE = {sse_u:.4f}, RMSE = {np.sqrt(model_quad.mse_resid):.4f}")
    print(f"Частный F-тест (q^2 = 0): F = {f_stat_q2:.4f}, p-value = {p_val_f_q2:.5f} {'*' if p_val_f_q2 < 0.05 else ''}")
    print(f"Тест Кёнкера (BP):        LM = {bp_lm:.4f}, p-value = {bp_lm_pval:.5f}")
    
    # 6. Расчет Точки поворота (П5)
    b_hat = coef_ols['q']
    c_hat = coef_ols['q2']
    
    q_star = -b_hat / (2.0 * c_hat)
    credit_star = mean_credit + q_star
    
    n_left = len(df[df['Credit'] < credit_star])
    n_right = len(df[df['Credit'] >= credit_star])
    
    # Односторонние тесты предельных наклонов s(q) = b + 2c*q
    cov_matrix = model_quad_hc3.cov_params()
    idx_b = X_quad_df.columns.get_loc('q')
    idx_c = X_quad_df.columns.get_loc('q2')
    
    var_b = cov_matrix[idx_b, idx_b]
    var_c = cov_matrix[idx_c, idx_c]
    cov_bc = cov_matrix[idx_b, idx_c]
    
    def test_slope(q_val, test_type='greater'):
        s_val = b_hat + 2.0 * c_hat * q_val
        var_s = var_b + 4.0 * (q_val**2) * var_c + 4.0 * q_val * cov_bc
        se_s = np.sqrt(var_s)
        t_stat = s_val / se_s
        if test_type == 'greater':
            p_val = 1.0 - stats.t.cdf(t_stat, df=df_denom)
        else:
            p_val = stats.t.cdf(t_stat, df=df_denom)
        return s_val, se_s, t_stat, p_val

    q_min = df['q'].min()
    q_max = df['q'].max()
    
    s_min, se_min, t_min, p_min = test_slope(q_min, 'greater')
    s_max, se_max, t_max, p_max = test_slope(q_max, 'less')
    
    print("\n" + "="*70)
    print("П5. ТОЧКА ПОВОРОТА И ПРЕДЕЛЬНЫЕ НАКЛОНЫ s(q)")
    print("="*70)
    print(f"Средний уровень кредита (Credit_mean): {mean_credit:.2f}% ВВП")
    print(f"Оценка вершины в центрированных единицах (q*): {q_star:.2f}% ВВП")
    print(f"ТОЧКА ПОВОРОТА В ИСХОДНЫХ % ВВП (Credit*):     {credit_star:.2f}% ВВП")
    print(f"Количество стран СЛЕВА от вершины (Credit < Credit*):  {n_left} ({n_left/n*100:.1f}%)")
    print(f"Количество стран СПРАВА от вершины (Credit >= Credit*): {n_right} ({n_right/n*100:.1f}%)")
    print("\nОдносторонние тесты предельных наклонов s(q) = b + 2c*q:")
    print(f"1. На минимуме кредита (q_min = {q_min:.2f}%):  s(q_min) = {s_min:.4f}, SE[s] = {se_min:.4f}, t = {t_min:.3f}, p(H1: s>0) = {p_min:.5f}")
    print(f"2. На максимуме кредита (q_max = {q_max:.2f}%): s(q_max) = {s_max:.4f}, SE[s] = {se_max:.4f}, t = {t_max:.3f}, p(H1: s<0) = {p_max:.5f}")
    
    # 95% доверительный интервал для Credit* (дельта-метод, ковариация HC3)
    grad = np.array([-1.0 / (2.0 * c_hat), b_hat / (2.0 * c_hat**2)])
    v_bc = np.array([[var_b, cov_bc], [cov_bc, var_c]])
    se_star = float(np.sqrt(grad @ v_bc @ grad))
    t_crit = stats.t.ppf(0.975, df_denom)
    print(f"\n95% ДИ для Credit* (дельта-метод, HC3): SE = {se_star:.2f}, "
          f"[{credit_star - t_crit * se_star:.1f}; {credit_star + t_crit * se_star:.1f}]% ВВП")

    # 6а. Таблица оценок: линейная и квадратичная модели на одной выборке (П2)
    model_lin_hc3 = model_lin.get_robustcov_results(cov_type='HC3')
    print("\n" + "=" * 70)
    print("П2. ТАБЛИЦА ОЦЕНОК: ЛИНЕЙНАЯ (R) И КВАДРАТИЧНАЯ (U) МОДЕЛИ, n = %d" % n)
    print("=" * 70)
    for name, m_ols, m_hc3, cols in (("Линейная (R)", model_lin, model_lin_hc3, X_lin_df.columns),
                                     ("Квадратичная (U)", model_quad, model_quad_hc3, X_quad_df.columns)):
        print(f"{name}: Adj R^2 = {m_ols.rsquared_adj:.4f}, RMSE = {np.sqrt(m_ols.mse_resid):.4f}")
        for k, col in enumerate(cols):
            print(f"   {col:12s} b = {m_ols.params[col]:9.5f}  SE_OLS = {m_ols.bse[col]:.5f}  p_OLS = {m_ols.pvalues[col]:.4f}"
                  f"  SE_HC3 = {m_hc3.bse[k]:.5f}  p_HC3 = {m_hc3.pvalues[k]:.4f}")

    # 6б. Робастный Wald для q^2, наклоны на уровнях 30% и 100% ВВП, SLM-тест (П3, П5)
    t_q2 = model_quad_hc3.tvalues[X_quad_df.columns.get_loc('q2')]
    wald_q2 = t_q2 ** 2
    p_wald = 1.0 - stats.f.cdf(wald_q2, 1, df_denom)
    print("\n" + "-" * 70)
    print(f"Робастный Wald (HC3) для q^2: W = t^2 = {wald_q2:.4f}, p = {p_wald:.5f} (обычный F: {f_stat_q2:.4f}, p = {p_val_f_q2:.5f})")
    print("Наклоны s(Credit) на уровнях 30% и 100% ВВП (HC3, двусторонние):")
    print(slopes_at(df).to_string(index=False, float_format=lambda x: f"{x:.4f}"))
    print("\nАльтернативные спецификации (HC3; таблица также в outputs/tables/alt_specs.csv):")
    print(run_alt_specs(df)[['Спецификация', 'n', 'Credit*', 'ДИ_низ', 'ДИ_верх', 'p_HC3 (q2)', 'p SLM (inverted U)']]
          .to_string(index=False, float_format=lambda x: f"{x:.3f}"))

    # 7. Диагностика влиятельных наблюдений (П4)
    influence = model_quad.get_influence()
    h_i = influence.hat_matrix_diag
    cooks_d = influence.cooks_distance[0]
    residuals = model_quad.resid
    
    h_thresh = 2.0 * p_u / n
    cook_thresh = 4.0 / n
    
    df['h_i'] = h_i
    df['Cook_D'] = cooks_d
    df['e_i'] = residuals
    
    high_leverage = df[df['h_i'] > h_thresh]
    high_cook = df[df['Cook_D'] > cook_thresh]
    
    influential = df[(df['h_i'] > h_thresh) | (df['Cook_D'] > cook_thresh)][['ISO3', 'Country', 'Credit', 'g', 'h_i', 'Cook_D', 'e_i']]
    
    print("\n" + "="*70)
    print("П4. ДИАГНОСТИКА ВЛИЯТЕЛЬНЫХ НАБЛЮДЕНИЙ (LEVERAGE & COOK'S D)")
    print("="*70)
    print(f"Ориентир высокое плечо (h_i > 2p/n = {h_thresh:.4f}): {len(high_leverage)} стран")
    print(f"Ориентир высокое расстояние Кука (D_i > 4/n = {cook_thresh:.4f}): {len(high_cook)} стран")
    print("\nВлиятельные наблюдения:")
    print(influential.to_string(index=False, float_format=lambda x: f"{x:.4f}"))

    # 8. Робастность: переоценка без влиятельных наблюдений
    def refit(d):
        q = d['Credit'] - d['Credit'].mean()
        Xr = pd.DataFrame({'const': 1.0, 'q': q, 'q2': q**2, 'ln_GDP2009': d['ln_GDP2009']})
        r = sm.OLS(d['g'].to_numpy(), Xr).fit().get_robustcov_results(cov_type='HC3')
        b, c = r.params[1], r.params[2]
        return d['Credit'].mean() - b / (2.0 * c), r.pvalues[2]

    top_cook = df.nlargest(5, 'Cook_D')['ISO3'].tolist()
    top_lev = df.nlargest(1, 'h_i')['ISO3'].tolist()
    checks = [
        ('Вся выборка', df),
        (f"Без наибольшего плеча ({', '.join(top_lev)})", df[~df['ISO3'].isin(top_lev)]),
        (f"Без 5 наибольших D Кука ({', '.join(top_cook)})", df[~df['ISO3'].isin(top_cook)]),
    ]
    print("\n" + "-"*70)
    print("Робастность точки поворота к влиятельным наблюдениям:")
    for lab, d in checks:
        cs, pq2 = refit(d)
        print(f"  {lab:45s} n = {len(d):3d}  Credit* = {cs:6.1f}% ВВП  p_HC3(q2) = {pq2:.4f}")
    print("="*70 + "\n")

if __name__ == '__main__':
    run_regression_and_diagnostics()