import os
import openpyxl
import pandas as pd
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.formula import ArrayFormula
from openpyxl.drawing.image import Image as XLImage
import statsmodels.api as sm
from alt_specs import run_alt_specs, slopes_at

def export_to_excel(data_path='data/processed/clean_sample.csv', output_path='outputs/Too_Much_Finance_Final.xlsx'):
    possible_paths = [data_path, 'clean_sample.csv', 'data/processed/clean_sample.csv', '/workspace/knowledge/clean_sample.csv']
    actual_path = None
    for p in possible_paths:
        if os.path.exists(p):
            actual_path = p
            break
            
    if not actual_path:
        raise FileNotFoundError("Файл clean_sample.csv не найден! Сначала запусти src/01_data_prep.py")
        
    print(f"Загрузка чистой выборки из: {actual_path}")
    df = pd.read_csv(actual_path)
    n = len(df)

    # Данные для текстов и листа «Альт_спецификации» (считаются в Python, HC3)
    alt_df = run_alt_specs(df)
    slp = slopes_at(df)
    ALT_NOGDP = float(alt_df.loc[alt_df['Спецификация'].str.startswith('Без контроля'), 'Credit*'].iloc[0])
    sig = alt_df[alt_df['p_HC3 (q2)'] < 0.10]
    p5 = alt_df.iloc[-1]
    ROBUST_TEXT = (
        f"Credit* в спецификациях, где q² значим на 10%, лежит в диапазоне {sig['Credit*'].min():.0f}–{sig['Credit*'].max():.0f}% ВВП (базовая {alt_df['Credit*'].iloc[0]:.0f}%). "
        f"Без 5 стран с наибольшим D Кука q² незначим (p = {p5['p_HC3 (q2)']:.3f}), без контроля ln GDP 2009 тоже (p = {alt_df['p_HC3 (q2)'].iloc[1]:.3f}, Credit* = {ALT_NOGDP:.0f}%). "
        f"Наклон при 30% ВВП положителен и значим (s = {slp['Наклон s'].iloc[0]:.4f}, p = {slp['p (двусторонний)'].iloc[0]:.3f}); при 100% ВВП он положителен, но незначим "
        f"(s = {slp['Наклон s'].iloc[1]:.4f}, p = {slp['p (двусторонний)'].iloc[1]:.3f}). Отрицательная связь выявляется лишь у верхней границы выборки, "
        "поэтому вывод о «лишнем» финансировании нужно формулировать осторожно, как условную корреляцию.")
    
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    os.makedirs('data/processed', exist_ok=True)
    
    wb = openpyxl.Workbook()
    wb.remove(wb.active)
    
    font_family = "Calibri"
    header_fill = PatternFill(start_color="2F5496", end_color="2F5496", fill_type="solid")
    header_font = Font(name=font_family, size=11, bold=True, color="FFFFFF")
    
    thin_border = Border(
        left=Side(style='thin', color='D9D9D9'),
        right=Side(style='thin', color='D9D9D9'),
        top=Side(style='thin', color='D9D9D9'),
        bottom=Side(style='thin', color='D9D9D9')
    )
    
    header_border = Border(
        left=Side(style='thin', color='FFFFFF'),
        right=Side(style='thin', color='FFFFFF'),
        top=Side(style='medium', color='2F5496'),
        bottom=Side(style='medium', color='2F5496')
    )

    def style_table(ws, min_row, min_col, max_row, max_col, is_header=True):
        for r in range(min_row, max_row + 1):
            for c in range(min_col, max_col + 1):
                cell = ws.cell(row=r, column=c)
                if r == min_row and is_header:
                    cell.fill = header_fill
                    cell.font = header_font
                    cell.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)
                    cell.border = header_border
                else:
                    cell.border = thin_border
                    if r % 2 == 0 and not (cell.fill and cell.fill.fill_type):
                        cell.fill = PatternFill(start_color="F9FAFB", end_color="F9FAFB", fill_type="solid")

    def autofit_columns(ws):
        ws.sheet_view.showGridLines = True
        for col in ws.columns:
            max_len = 0
            first_cell = col[0]  # <-- Берем объект Cell с помощью индекса [0]
            col_letter = get_column_letter(first_cell.column)
            for cell in col:
                val_str = str(cell.value or '')
                if '\n' in val_str:
                    lines = val_str.split('\n')
                    max_len = max(max_len, max(len(l) for l in lines))
                else:
                    max_len = max(max_len, len(val_str))
            ws.column_dimensions[col_letter].width = max(max_len + 3, 12)

    # 1. СВОДКА
    ws1 = wb.create_sheet(title="Сводка")
    ws1.cell(row=1, column=1, value="ЭКОНОМЕТРИЧЕСКИЙ ПРОЕКТ: TOO MUCH FINANCE?").font = Font(name=font_family, size=16, bold=True, color="2F5496")
    ws1.cell(row=2, column=1, value="Анализ нелинейного влияния финансовой глубины на экономический рост стран мира (2009–2019 гг.)").font = Font(name=font_family, size=11, italic=True, color="555555")
    ws1.cell(row=4, column=1, value="ОСНОВНЫЕ РЕЗУЛЬТАТЫ ИССЛЕДОВАНИЯ").font = Font(name=font_family, size=12, bold=True, color="1F4E78")
    ws1.cell(row=5, column=1, value="Показатель").fill = header_fill; ws1.cell(row=5, column=1).font = header_font
    ws1.cell(row=5, column=2, value="Значение (Формула)").fill = header_fill; ws1.cell(row=5, column=2).font = header_font
    ws1.cell(row=5, column=3, value="Интерпретация / Источник").fill = header_fill; ws1.cell(row=5, column=3).font = header_font
    
    kpis = [
        ("Объем выборки (n)", f"=COUNT(Исходные!C2:C{n+1})", "Страны мира без единого пропуска (WDI)"),
        ("Средний кредит по выборке", f"=AVERAGE(Исходные!F2:F{n+1})", "Показатель финансовой глубины (% ВВП)"),
        ("Медианный кредит по выборке", f"=MEDIAN(Исходные!F2:F{n+1})", "Медианное значение кредита частному сектору"),
        ("Средний темп роста ВВП g (%/год)", f"=AVERAGE(Исходные!E2:E{n+1})", "Среднегодовой темп роста на душу населения (2009-2019)"),
        ("Оцененный порог Credit*", "=Диагностика!B13", "Точка перегиба параболы (% ВВП)"),
        ("Страны в зоне стимулирования (< Credit*)", f'=COUNTIF(Исходные!F2:F{n+1}, "<"&Диагностика!B13)', "Число стран до порога эффективности"),
        ("Страны в зоне передозировки (>= Credit*)", f'=COUNTIF(Исходные!F2:F{n+1}, ">="&Диагностика!B13)', "Число закредитованных стран (Too Much Finance)"),
        ("Частный F-тест на квадрат q2", "=Диагностика!B6", "Проверка необходимости квадратичной модели"),
        ("p-value частного F-теста", "=Диагностика!B7", "Если p < 0.05, квадрат q2 нужен в модели"),
        ("p-value теста Кёнкера", "=Диагностика!B44", "Если p > 0.05, гетероскедастичность на 5%-м уровне не обнаружена"),
        ("95% ДИ для Credit*: нижняя граница", "=Диагностика!B63", "Дельта-метод, ковариация HC3 (% ВВП)"),
        ("95% ДИ для Credit*: верхняя граница", "=Диагностика!B64", "Дельта-метод, ковариация HC3 (% ВВП)")
    ]
    for idx, (k, f, desc) in enumerate(kpis, start=6):
        ws1.cell(row=idx, column=1, value=k)
        c2 = ws1.cell(row=idx, column=2, value=f)
        c3 = ws1.cell(row=idx, column=3, value=desc)
        c1 = ws1.cell(row=idx, column=1)
        c1.border = thin_border; c2.border = thin_border; c3.border = thin_border
        c2.alignment = Alignment(horizontal='right')
        c2.number_format = '#,##0.00'
    autofit_columns(ws1)

    # 2. ИСТОЧНИКИ
    ws_src = wb.create_sheet(title="Источники")
    ws_src.cell(row=1, column=1, value="ПАСПОРТ ИСТОЧНИКОВ ДАННЫХ И МЕТОДОЛОГИЯ").font = Font(name=font_family, size=14, bold=True, color="2F5496")
    src_table = [
        ("Параметр", "Значение / Ссылка"),
        ("Официальный источник", "World Development Indicators (WDI), World Bank; база DataBank"),
        ("URL портала", "https://databank.worldbank.org/source/world-development-indicators"),
        ("Дата обновления WDI", "11.11.2026"),
        ("Дата выгрузки", "10.12.2026"),
        ("Серия кредита (Credit)", "FS.AST.PRVT.GD.ZS — Внутренний кредит частному сектору (% ВВП), среднее за 2005–2009 гг."),
        ("Серия дохода (GDP)", "NY.GDP.PCAP.PP.KD — ВВП на душу населения по ППС (постоянные международные доллары 2021 г.) за 2009 и 2019 гг."),
        ("Рост экономики (g)", "Формула g = 100 * LN(GDP2019 / GDP2009) / 10 (% в год)"),
        ("Центрированный кредит (q)", "Формула q = Credit - Mean(Credit)"),
        ("Квадрат кредита (q2)", "Формула q2 = q^2"),
        ("Базовое богатство (ln_GDP2009)", "Формула ln_GDP2009 = LN(GDP2009)"),
        ("Правила отбора выборки", f"Агрегаты WDI отфильтрованы по коду; отобраны страны с полными данными по всем переменным (n = {n}). Кредит усреднён по доступным годам 2005–2009 — см. лист «Подготовка»")
    ]
    for r_i, (k, v) in enumerate(src_table, start=3):
        c1 = ws_src.cell(row=r_i, column=1, value=k); c2 = ws_src.cell(row=r_i, column=2, value=v)
        c1.border = thin_border; c2.border = thin_border
        if r_i == 3: c1.fill = header_fill; c1.font = header_font; c2.fill = header_fill; c2.font = header_font
    autofit_columns(ws_src)

    # 3. ИСХОДНЫЕ
    ws2 = wb.create_sheet(title="Исходные")
    headers_raw = ["ISO3", "Country", "GDP_2009", "GDP_2019", "g", "Credit", "q", "q2", "ln_GDP2009"]
    for c_idx, h in enumerate(headers_raw, start=1):
        ws2.cell(row=1, column=c_idx, value=h)
    for r_idx, row in df.iterrows():
        er = r_idx + 2
        ws2.cell(row=er, column=1, value=row['ISO3'])
        ws2.cell(row=er, column=2, value=row['Country'])
        ws2.cell(row=er, column=3, value=row['GDP_2009']).number_format = '$#,##0.00'
        ws2.cell(row=er, column=4, value=row['GDP_2019']).number_format = '$#,##0.00'
        ws2.cell(row=er, column=5, value=f"=100*LN(D{er}/C{er})/10").number_format = '0.0000'
        ws2.cell(row=er, column=6, value=row['Credit']).number_format = '0.0000'
        ws2.cell(row=er, column=7, value=f"=F{er}-AVERAGE($F$2:$F${n+1})").number_format = '0.0000'
        ws2.cell(row=er, column=8, value=f"=G{er}^2").number_format = '0.0000'
        ws2.cell(row=er, column=9, value=f"=LN(C{er})").number_format = '0.0000'
    style_table(ws2, 1, 1, n + 1, len(headers_raw))
    autofit_columns(ws2)

    # 4. ПОДГОТОВКА
    ws_prep = wb.create_sheet(title="Подготовка")
    ws_prep.cell(row=1, column=1, value="ЖУРНАЛ ОТБОРА ВЫБОРКИ (П1)").font = Font(name=font_family, size=12, bold=True, color="1F4E78")
    journal_path = os.path.join(os.path.dirname(actual_path) or '.', 'selection_journal.csv')
    if not os.path.exists(journal_path):
        raise FileNotFoundError(f"Не найден {journal_path}. Сначала запусти src/01_data_prep.py")
    jdf = pd.read_csv(journal_path)
    journal = [("Этап отбора экономик", "Количество стран", "Примечание")]
    journal += [(r['Этап'], int(r['Количество']), r['Примечание']) for _, r in jdf.iterrows()]
    journal.append(("Проверка: n в листе «Исходные»", f"=COUNT(Исходные!C2:C{n+1})", "Должно совпасть с итоговой выборкой выше"))
    for r_i, (t, cnt, note) in enumerate(journal, start=3):
        c1 = ws_prep.cell(row=r_i, column=1, value=t); c2 = ws_prep.cell(row=r_i, column=2, value=cnt); c3 = ws_prep.cell(row=r_i, column=3, value=note)
        c1.border = thin_border; c2.border = thin_border; c3.border = thin_border
        if r_i == 3: c1.fill = header_fill; c1.font = header_font; c2.fill = header_fill; c2.font = header_font; c3.fill = header_fill; c3.font = header_font
    autofit_columns(ws_prep)

    L = n + 1  # последняя строка данных

    # 5. ОПИСАНИЕ
    ws3 = wb.create_sheet(title="Описание")
    ws3.cell(row=1, column=1, value="ТАБЛИЦА 1. ОПИСАТЕЛЬНАЯ СТАТИСТИКА ПЕРЕМЕННЫХ (П2)").font = Font(name=font_family, size=12, bold=True, color="1F4E78")
    desc_headers = ["Переменная", "Описание", "n", "Среднее", "Медиана", "Мин", "Макс", "Ст. откл.", "Q1 (25%)", "Q3 (75%)", "IQR"]
    for c_idx, h in enumerate(desc_headers, start=1):
        ws3.cell(row=3, column=c_idx, value=h)
    vars_info = [("g", "Темп роста ВВП (%/год)", "E"), ("Credit", "Кредит частному сектору (% ВВП)", "F"), ("q", "Центрированный кредит", "G"), ("q2", "Квадрат кредита", "H"), ("ln_GDP2009", "Логарифм начального ВВП 2009", "I")]
    for idx, (v_name, v_desc, col_let) in enumerate(vars_info, start=4):
        rng = f"Исходные!{col_let}2:{col_let}{L}"
        ws3.cell(row=idx, column=1, value=v_name)
        ws3.cell(row=idx, column=2, value=v_desc)
        ws3.cell(row=idx, column=3, value=f"=COUNT({rng})")
        ws3.cell(row=idx, column=4, value=f"=AVERAGE({rng})")
        ws3.cell(row=idx, column=5, value=f"=MEDIAN({rng})")
        ws3.cell(row=idx, column=6, value=f"=MIN({rng})")
        ws3.cell(row=idx, column=7, value=f"=MAX({rng})")
        ws3.cell(row=idx, column=8, value=f"=STDEV({rng})")
        ws3.cell(row=idx, column=9, value=f"=QUARTILE({rng},1)")
        ws3.cell(row=idx, column=10, value=f"=QUARTILE({rng},3)")
        ws3.cell(row=idx, column=11, value=f"=J{idx}-I{idx}")
        for c in range(4, 12): ws3.cell(row=idx, column=c).number_format = '#,##0.0000'
    style_table(ws3, 3, 1, 8, len(desc_headers))

    # Таблица 2: теперь всё считается формулами (медианы по условию — формулы массива {=MEDIAN(IF(...))})
    ws3.cell(row=10, column=1, value="ТАБЛИЦА 2. ГРУППИРОВКА СТРАН ПО УРОВНЮ КРЕДИТА (% ВВП)").font = Font(name=font_family, size=12, bold=True, color="1F4E78")
    grp_headers = ["Группа стран", "Уровень кредита", "Кол-во стран (n_k)", "Медианный темп роста g (%)", "Средний темп роста g (%)", "Медианный ВВП 2009 ($)", "Средний кредит (% ВВП)"]
    for c_idx, h in enumerate(grp_headers, start=1): ws3.cell(row=12, column=c_idx, value=h)
    F_ = f"Исходные!$F$2:$F${L}"; E_ = f"Исходные!$E$2:$E${L}"; C_ = f"Исходные!$C$2:$C${L}"
    grp_data = [
        ("Группа 1", "Credit < 30% ВВП",           f'({F_}<30)',                 f'{F_},"<30"'),
        ("Группа 2", "30% <= Credit <= 100% ВВП",  f'({F_}>=30)*({F_}<=100)',    f'{F_},">=30",{F_},"<=100"'),
        ("Группа 3", "Credit > 100% ВВП",          f'({F_}>100)',                f'{F_},">100"'),
    ]
    for idx, (g_name, g_range, cond, crit) in enumerate(grp_data, start=13):
        ws3.cell(row=idx, column=1, value=g_name); ws3.cell(row=idx, column=2, value=g_range)
        ws3.cell(row=idx, column=3, value=f"=COUNTIFS({crit})")
        ws3[f"D{idx}"] = ArrayFormula(f"D{idx}", f"=MEDIAN(IF({cond},{E_}))")
        ws3.cell(row=idx, column=5, value=f"=AVERAGEIFS({E_},{crit})")
        ws3[f"F{idx}"] = ArrayFormula(f"F{idx}", f"=MEDIAN(IF({cond},{C_}))")
        ws3.cell(row=idx, column=7, value=f"=AVERAGEIFS({F_},{crit})")
        ws3.cell(row=idx, column=4).number_format = '0.0000'
        ws3.cell(row=idx, column=5).number_format = '0.0000'
        ws3.cell(row=idx, column=6).number_format = '$#,##0.00'
        ws3.cell(row=idx, column=7).number_format = '0.00'
    style_table(ws3, 12, 1, 15, len(grp_headers))

    ws3.cell(row=17, column=1, value="КОРРЕЛЯЦИОННАЯ МАТРИЦА (ПИРСОН)").font = Font(name=font_family, size=12, bold=True, color="1F4E78")
    cor_vars = [("g", "E"), ("Credit", "F"), ("q", "G"), ("q2", "H"), ("ln_GDP2009", "I")]
    ws3.cell(row=19, column=1, value="Переменная").fill = header_fill; ws3.cell(row=19, column=1).font = header_font
    for c_i, (v_n, _) in enumerate(cor_vars, start=2):
        cell = ws3.cell(row=19, column=c_i, value=v_n); cell.fill = header_fill; cell.font = header_font
    for r_i, (v1_n, col1) in enumerate(cor_vars, start=20):
        ws3.cell(row=r_i, column=1, value=v1_n).font = Font(name=font_family, size=11, bold=True)
        for c_i, (v2_n, col2) in enumerate(cor_vars, start=2):
            cell = ws3.cell(row=r_i, column=c_i, value=f"=CORREL(Исходные!{col1}2:{col1}{L},Исходные!{col2}2:{col2}{L})")
            cell.number_format = '0.0000'; cell.border = thin_border
    autofit_columns(ws3)

    # 6. МОДЕЛИ (Матричные вычисления)
    ws4 = wb.create_sheet(title="Модели")
    ws4.cell(row=1, column=1, value="МАТРИЧНЫЕ ВЫЧИСЛЕНИЯ И OLS РЕГРЕССИЯ (МОДЕЛЬ U)").font = Font(name=font_family, size=12, bold=True, color="1F4E78")
    headers_mod = ["ISO3", "Country", "y (g)", "const", "q", "q2", "ln_GDP2009", "ŷ (прогноз)", "e (остаток)", "h_i (плечо)", "u_i (поправка)", "Cook_D", "Z_const", "Z_q", "Z_q2", "Z_lngdp", "e^2"]
    for c, h in enumerate(headers_mod, start=1):
        cell = ws4.cell(row=1, column=c, value=h); cell.fill = header_fill; cell.font = header_font

    for r_idx in range(n):
        er = r_idx + 2
        ws4.cell(row=er, column=1, value=f"=Исходные!A{er}")
        ws4.cell(row=er, column=2, value=f"=Исходные!B{er}")
        ws4.cell(row=er, column=3, value=f"=Исходные!E{er}")
        ws4.cell(row=er, column=4, value=1)
        ws4.cell(row=er, column=5, value=f"=Исходные!G{er}")
        ws4.cell(row=er, column=6, value=f"=Исходные!H{er}")
        ws4.cell(row=er, column=7, value=f"=Исходные!I{er}")
        ws4.cell(row=er, column=8, value=f"=D{er}*$AB$3+E{er}*$AB$4+F{er}*$AB$5+G{er}*$AB$6").number_format = '0.0000'
        ws4.cell(row=er, column=9, value=f"=C{er}-H{er}").number_format = '0.0000'
        # h_i = x_i' (X'X)^-1 x_i
        ws4.cell(row=er, column=10, value=f"=D{er}*(D{er}*$S$8+E{er}*$T$8+F{er}*$U$8+G{er}*$V$8)+E{er}*(D{er}*$S$9+E{er}*$T$9+F{er}*$U$9+G{er}*$V$9)+F{er}*(D{er}*$S$10+E{er}*$T$10+F{er}*$U$10+G{er}*$V$10)+G{er}*(D{er}*$S$11+E{er}*$T$11+F{er}*$U$11+G{er}*$V$11)").number_format = '0.0000'
        ws4.cell(row=er, column=11, value=f"=I{er}/(1-J{er})").number_format = '0.0000'
        # D_i = e_i^2 * h_i / (p * s^2 * (1-h_i)^2)
        ws4.cell(row=er, column=12, value=f"=(I{er}^2*J{er})/($Y$15*$Y$19*(1-J{er})^2)").number_format = '0.0000'
        ws4.cell(row=er, column=13, value=f"=D{er}*K{er}")
        ws4.cell(row=er, column=14, value=f"=E{er}*K{er}")
        ws4.cell(row=er, column=15, value=f"=F{er}*K{er}")
        ws4.cell(row=er, column=16, value=f"=G{er}*K{er}")
        ws4.cell(row=er, column=17, value=f"=I{er}^2").number_format = '0.0000'

    X_ = f"$D$2:$G${L}"; Z_ = f"$M$2:$P${L}"

    def put_array(ws, rng, formula, fmt='0.000000'):
        """Формула массива (Ctrl+Shift+Enter) на весь блок — так TRANSPOSE/MMULT/MINVERSE
        работают в любой версии Excel и не дают #ЗНАЧ!."""
        first = rng.split(':')[0]
        ws[first] = ArrayFormula(rng, formula)
        for row in ws[rng]:
            for c in row:
                c.number_format = fmt

    ws4.cell(row=1, column=19, value="Матрица X'X (4x4)").font = Font(name=font_family, bold=True)
    put_array(ws4, "S2:V5", f"=MMULT(TRANSPOSE({X_}),{X_})", '#,##0.0000')

    ws4.cell(row=7, column=19, value="Матрица A = (X'X)⁻¹ (4x4)").font = Font(name=font_family, bold=True)
    put_array(ws4, "S8:V11", "=MINVERSE(S2:V5)", '0.000000000')

    ws4.cell(row=1, column=24, value="Вектор X'y").font = Font(name=font_family, bold=True)
    put_array(ws4, "X2:X5", f"=MMULT(TRANSPOSE({X_}),$C$2:$C${L})", '#,##0.0000')

    ws4.cell(row=7, column=24, value="Вектор β = A·X'y").font = Font(name=font_family, bold=True)
    put_array(ws4, "X8:X11", "=MMULT(S8:V11,X2:X5)", '0.000000')

    ws4.cell(row=13, column=19, value="Матрица Z'Z (4x4)").font = Font(name=font_family, bold=True)
    put_array(ws4, "S14:V17", f"=MMULT(TRANSPOSE({Z_}),{Z_})", '#,##0.0000')

    ws4.cell(row=19, column=19, value="Матрица V(HC3) = A·Z'Z·A (4x4)").font = Font(name=font_family, bold=True)
    put_array(ws4, "S20:V23", "=MMULT(S8:V11,MMULT(S14:V17,S8:V11))", '0.000000000')

    ws4.cell(row=25, column=19, value="Матрица V(OLS) = s²·A (4x4)").font = Font(name=font_family, bold=True)
    for r in range(1, 5):
        for c in range(1, 5):
            cell_ref = get_column_letter(18 + c) + str(25 + r)
            a_ref = get_column_letter(18 + c) + str(7 + r)
            ws4[cell_ref] = f"=$Y$19*{a_ref}"
            ws4[cell_ref].number_format = '0.000000000'

    ws4.cell(row=13, column=24, value="Скаляры модели U").font = Font(name=font_family, bold=True)
    scalars = [("n (наблюдений)", f"=COUNT(C2:C{L})"),
               ("p (коэффициентов)", f"=COLUMNS({X_})"),
               ("df (степени свободы)", "=Y14-Y15"),
               ("SSE", f"=SUMSQ(I2:I{L})"),
               ("SST", f"=DEVSQ(C2:C{L})"),
               ("s^2 (дисперсия ошибок)", "=Y17/Y16"),
               ("RMSE (ст. ошибка регр.)", "=SQRT(Y19)"),
               ("R^2", "=1-Y17/Y18"),
               ("Скорректированный R^2", "=1-(Y17/Y16)/(Y18/(Y14-1))"),
               ("F-статистика", "=((Y18-Y17)/(Y15-1))/(Y17/Y16)"),
               ("p-value F", "=FDIST(Y23,Y15-1,Y16)")]
    for idx, (lbl, val) in enumerate(scalars, start=14):
        ws4.cell(row=idx, column=24, value=lbl)
        ws4.cell(row=idx, column=25, value=val).number_format = '#,##0.0000'

    ws4.cell(row=1, column=27, value="ИТОГОВАЯ ТАБЛИЦА OLS И HC3 ОЦЕНОК (МОДЕЛЬ U)").font = Font(name=font_family, size=12, bold=True, color="1F4E78")
    t_headers = ["Переменная", "МНК Коэфф. (b)", "МНК SE", "МНК t", "HC3 SE", "HC3 t", "VIF", "p (МНК)", "p (HC3)"]
    for c_i, h in enumerate(t_headers, start=27):
        ws4.cell(row=2, column=c_i, value=h)
    var_rows = [("Константа (a)", 8, "S26", "S20", None), ("q (Центрированный кредит)", 9, "T27", "T21", "Диагностика!B28"), ("q2 (Квадрат кредита)", 10, "U28", "U22", "Диагностика!B29"), ("ln_GDP2009 (Начальный ВВП)", 11, "V29", "V23", "Диагностика!B30")]
    for r_idx, (v_n, b_row, ols_var_cell, hc3_var_cell, vif_ref) in enumerate(var_rows, start=3):
        ws4.cell(row=r_idx, column=27, value=v_n).font = Font(name=font_family, bold=True)
        ws4.cell(row=r_idx, column=28, value=f"=X{b_row}").number_format = '0.00000'
        ws4.cell(row=r_idx, column=29, value=f"=SQRT({ols_var_cell})").number_format = '0.00000'
        ws4.cell(row=r_idx, column=30, value=f"=AB{r_idx}/AC{r_idx}").number_format = '0.0000'
        ws4.cell(row=r_idx, column=31, value=f"=SQRT({hc3_var_cell})").number_format = '0.00000'
        ws4.cell(row=r_idx, column=32, value=f"=AB{r_idx}/AE{r_idx}").number_format = '0.0000'
        if vif_ref: ws4.cell(row=r_idx, column=33, value=f"={vif_ref}").number_format = '0.0000'
        else: ws4.cell(row=r_idx, column=33, value="—").alignment = Alignment(horizontal='center')
        ws4.cell(row=r_idx, column=34, value=f"=TDIST(ABS(AD{r_idx}),$Y$16,2)").number_format = '0.00000'
        ws4.cell(row=r_idx, column=35, value=f"=TDIST(ABS(AF{r_idx}),$Y$16,2)").number_format = '0.00000'
    style_table(ws4, 2, 27, 6, 35)
    autofit_columns(ws4)

    # 7. ДИАГНОСТИКА — всё считается формулами, без вставленных чисел
    ws5 = wb.create_sheet(title="Диагностика")
    bold_blue = Font(name=font_family, bold=True, color="1F4E78")
    ws5.cell(row=1, column=1, value="ЭКОНОМЕТРИЧЕСКАЯ ДИАГНОСТИКА И ТОЧКА ПОВОРОТА (П3–П5)").font = Font(name=font_family, size=12, bold=True, color="1F4E78")

    def put(r, label, formula, fmt='0.0000'):
        ws5.cell(row=r, column=1, value=label)
        c = ws5.cell(row=r, column=2, value=formula); c.number_format = fmt
        return c

    ws5.cell(row=3, column=1, value="1. ЧАСТНЫЙ F-ТЕСТ ДЛЯ ВЛОЖЕННЫХ МОДЕЛЕЙ (П3): H0: β(q2) = 0").font = bold_blue
    put(4, "SSE модели U (с q2)", "=Модели!Y17")
    put(5, "SSE модели R (без q2) = SSE_U + b²(q2) / A[q2,q2]", "=B4+Модели!AB5^2/Модели!U10")
    put(6, "Статистика F = ((SSE_R − SSE_U)/1) / (SSE_U/df)", "=((B5-B4)/1)/(B4/Модели!Y16)")
    put(7, "p-value F-теста", "=FDIST(B6,1,Модели!Y16)", '0.00000')
    put(8, "Проверка: t²(q2) по МНК (должно совпасть с F)", "=Модели!AD5^2")

    ws5.cell(row=10, column=1, value="2. ТОЧКА ПОВОРОТА И РАСПРЕДЕЛЕНИЕ СТРАН (П5)").font = bold_blue
    put(11, "Средний кредит (Credit_mean), % ВВП", f"=AVERAGE(Исходные!F2:F{L})", '0.00')
    put(12, "Оценка вершины q* = −b(q) / (2·b(q2))", "=-Модели!AB4/(2*Модели!AB5)", '0.00')
    c = put(13, "ТОЧКА ПОВОРОТА Credit* = Credit_mean + q*, % ВВП", "=B11+B12", '0.00')
    ws5.cell(row=13, column=1).font = Font(name=font_family, bold=True, color="D32F2F"); c.font = Font(name=font_family, bold=True, color="D32F2F")
    put(14, "Страны СЛЕВА от вершины (< Credit*)", f'=COUNTIF(Исходные!F2:F{L},"<"&B13)', '0')
    put(15, "Страны СПРАВА от вершины (>= Credit*)", f'=COUNTIF(Исходные!F2:F{L},">="&B13)', '0')

    ws5.cell(row=17, column=1, value="3. ФАКТОРЫ VIF (П3): VIF_j = диагональ R⁻¹ (R — корреляции регрессоров)").font = bold_blue
    reg = [("q", "G"), ("q2", "H"), ("ln_GDP2009", "I")]
    ws5.cell(row=18, column=1, value="Матрица R")
    for j, (nm, _) in enumerate(reg):
        ws5.cell(row=18, column=2 + j, value=nm).font = Font(name=font_family, bold=True)
        ws5.cell(row=19 + j, column=1, value=nm).font = Font(name=font_family, bold=True)
    for i, (_, ci) in enumerate(reg):
        for j, (_, cj) in enumerate(reg):
            ws5.cell(row=19 + i, column=2 + j, value=f"=CORREL(Исходные!{ci}2:{ci}{L},Исходные!{cj}2:{cj}{L})").number_format = '0.0000'
    ws5.cell(row=23, column=1, value="Матрица R⁻¹")
    put_array(ws5, "B24:D26", "=MINVERSE(B19:D21)", '0.0000')
    put(28, "VIF для q", "=B24")
    put(29, "VIF для q2", "=C25")
    put(30, "VIF для ln_GDP2009", "=D26")

    ws5.cell(row=32, column=1, value="4. ТЕСТ КЁНКЕРА (Breusch–Pagan studentized) (П4): e² на те же регрессоры").font = bold_blue
    ws5.cell(row=33, column=2, value="X'e²").font = Font(name=font_family, bold=True)
    ws5.cell(row=33, column=3, value="γ = A·X'e²").font = Font(name=font_family, bold=True)
    for k, nm in enumerate(["const", "q", "q2", "ln_GDP2009"]):
        ws5.cell(row=34 + k, column=1, value=nm)
    put_array(ws5, "B34:B37", f"=MMULT(TRANSPOSE(Модели!$D$2:$G${L}),Модели!$Q$2:$Q${L})", '#,##0.0000')
    put_array(ws5, "C34:C37", "=MMULT(Модели!S8:V11,B34:B37)", '0.000000')
    put(39, "ESS вспомогательной регрессии = γ'X'e² − n·(mean e²)²", f"=SUMPRODUCT(C34:C37,B34:B37)-Модели!Y14*AVERAGE(Модели!Q2:Q{L})^2")
    put(40, "TSS вспомогательной регрессии", f"=DEVSQ(Модели!Q2:Q{L})")
    put(41, "R² вспомогательной регрессии", "=B39/B40")
    put(42, "Статистика LM = n · R²_aux", "=Модели!Y14*B41")
    put(43, "Степени свободы (p − 1)", "=Модели!Y15-1", '0')
    put(44, "p-value (χ²)", "=CHIDIST(B42,B43)", '0.00000')

    ws5.cell(row=46, column=1, value="5. ОДНОСТОРОННИЕ ТЕСТЫ ПРЕДЕЛЬНЫХ НАКЛОНОВ s(q) = b(q) + 2·b(q2)·q, SE по HC3 (П5)").font = bold_blue
    put(47, "q_min", f"=MIN(Исходные!G2:G{L})")
    put(48, "Наклон на минимуме s(q_min)", "=Модели!AB4+2*Модели!AB5*B47")
    put(49, "SE[s(q_min)] (HC3)", "=SQRT(Модели!T21+4*B47^2*Модели!U22+4*B47*Модели!T22)")
    put(50, "t-статистика (q_min)", "=B48/B49")
    put(51, "p-value (H1: s > 0)", "=IF(B50>0,TDIST(B50,Модели!Y16,1),1-TDIST(-B50,Модели!Y16,1))", '0.00000')
    put(53, "q_max", f"=MAX(Исходные!G2:G{L})")
    put(54, "Наклон на максимуме s(q_max)", "=Модели!AB4+2*Модели!AB5*B53")
    put(55, "SE[s(q_max)] (HC3)", "=SQRT(Модели!T21+4*B53^2*Модели!U22+4*B53*Модели!T22)")
    put(56, "t-статистика (q_max)", "=B54/B55")
    put(57, "p-value (H1: s < 0)", "=IF(B56<0,TDIST(-B56,Модели!Y16,1),1-TDIST(B56,Модели!Y16,1))", '0.00000')
    ws5.cell(row=59, column=1, value="6. 95% ДОВЕРИТЕЛЬНЫЙ ИНТЕРВАЛ ДЛЯ Credit* (дельта-метод, ковариация HC3)").font = bold_blue
    put(60, "∂q*/∂b(q) = −1 / (2·b(q2))", "=-1/(2*Модели!AB5)")
    put(61, "∂q*/∂b(q2) = b(q) / (2·b(q2)²)", "=Модели!AB4/(2*Модели!AB5^2)")
    put(62, "SE(Credit*)", "=SQRT(B60^2*Модели!T21+B61^2*Модели!U22+2*B60*B61*Модели!T22)", '0.00')
    put(63, "Нижняя граница, % ВВП", "=B13-TINV(0.05,Модели!Y16)*B62", '0.00')
    put(64, "Верхняя граница, % ВВП", "=B13+TINV(0.05,Модели!Y16)*B62", '0.00')
    ws5.cell(row=66, column=1, value="7. НАКЛОНЫ НА УРОВНЯХ 30% И 100% ВВП (двусторонние тесты, HC3)").font = bold_blue
    for base_r, lvl in ((67, 30), (73, 100)):
        put(base_r, f"q при Credit = {lvl}% ВВП (q = {lvl} − Credit_mean)", f"={lvl}-B11", '0.00')
        put(base_r + 1, f"Наклон s({lvl}%) = b(q) + 2·b(q2)·q", f"=Модели!AB4+2*Модели!AB5*B{base_r}")
        put(base_r + 2, f"SE[s({lvl}%)] (HC3)", f"=SQRT(Модели!T21+4*B{base_r}^2*Модели!U22+4*B{base_r}*Модели!T22)")
        put(base_r + 3, f"t-статистика ({lvl}%)", f"=B{base_r+1}/B{base_r+2}", '0.000')
        put(base_r + 4, f"p-value (H1: s ≠ 0), {lvl}%", f"=TDIST(ABS(B{base_r+3}),Модели!Y16,2)", '0.00000')
    ws5.cell(row=79, column=1, value="8. РОБАСТНЫЙ WALD ДЛЯ q2 И SLM-ТЕСТ ОБРАЩЁННОЙ U (П3, П5)").font = bold_blue
    put(80, "Робастный Wald W = t²_HC3(q2) (одно ограничение)", "=Модели!AF5^2")
    put(81, "p-value робастного Wald (F(1; n − p))", "=FDIST(B80,1,Модели!Y16)", '0.00000')
    put(82, "p-value SLM-теста = max(p_min; p_max) (Lind–Mehlum)", "=MAX(B51,B57)", '0.00000')
    autofit_columns(ws5)
    ws5.column_dimensions['A'].width = 62

    # 8. ВЫБРОСЫ — поиск строки страны через MATCH (раньше в формулу попадал объект pandas Index)
    ws6 = wb.create_sheet(title="Выбросы")
    ws6.cell(row=1, column=1, value="ДИАГНОСТИКА ВЛИЯТЕЛЬНЫХ НАБЛЮДЕНИЙ (П4)").font = Font(name=font_family, size=12, bold=True, color="1F4E78")
    ws6.cell(row=3, column=1, value="Порог плеча (h_i > 2p/n)"); ws6.cell(row=3, column=2, value="=2*Модели!Y15/Модели!Y14").number_format = '0.0000'
    ws6.cell(row=4, column=1, value="Порог расстояния Кука (D_i > 4/n)"); ws6.cell(row=4, column=2, value="=4/Модели!Y14").number_format = '0.0000'
    inf_headers = ["ISO3", "Country", "Credit (% ВВП)", "g (%/год)", "Плечо h_i", "Расстояние Кука D_i", "Остаток e_i", "Превышен порог?"]
    for c_i, h in enumerate(inf_headers, start=1):
        cell = ws6.cell(row=6, column=c_i, value=h); cell.fill = header_fill; cell.font = header_font
    influential_iso = ['BRN', 'CAF', 'CHN', 'CYP', 'DNK', 'GNQ', 'ETH', 'ISL', 'IRL', 'JPN', 'JOR', 'KWT', 'LBY', 'MMR', 'QAT', 'ESP', 'SYR', 'GBR', 'USA']
    present = set(df['ISO3'].astype(str))
    missing = [i for i in influential_iso if i not in present]
    if missing:
        print(f"Внимание: этих стран нет в выборке, пропускаю: {missing}")
    influential_iso = [i for i in influential_iso if i in present]
    key = f"Исходные!$A$2:$A${L}"
    for idx, iso in enumerate(influential_iso, start=7):
        m = f"MATCH($A{idx},{key},0)"
        ws6.cell(row=idx, column=1, value=iso).font = Font(name=font_family, color="0000FF")
        ws6.cell(row=idx, column=2, value=f"=INDEX(Исходные!$B$2:$B${L},{m})")
        ws6.cell(row=idx, column=3, value=f"=INDEX(Исходные!$F$2:$F${L},{m})").number_format = '0.0000'
        ws6.cell(row=idx, column=4, value=f"=INDEX(Исходные!$E$2:$E${L},{m})").number_format = '0.0000'
        ws6.cell(row=idx, column=5, value=f"=INDEX(Модели!$J$2:$J${L},{m})").number_format = '0.0000'
        ws6.cell(row=idx, column=6, value=f"=INDEX(Модели!$L$2:$L${L},{m})").number_format = '0.0000'
        ws6.cell(row=idx, column=7, value=f"=INDEX(Модели!$I$2:$I${L},{m})").number_format = '0.0000'
        ws6.cell(row=idx, column=8, value=f'=IF(OR(E{idx}>$B$3,F{idx}>$B$4),"Да","Нет")')
    style_table(ws6, 6, 1, 6 + len(influential_iso), len(inf_headers))
    autofit_columns(ws6)

    # 9. СРАВНЕНИЕ С МВФ
    ws7 = wb.create_sheet(title="Сравнение_МВФ")
    ws7.cell(row=1, column=1, value="СОПОСТАВЛЕНИЕ СО СТАТЬЕЙ МВФ (Arcand et al., 2012)").font = Font(name=font_family, size=12, bold=True, color="1F4E78")
    comp_headers = ["Параметр сравнения", "Исследование МВФ (Arcand et al., 2012)", "Настоящая работа (Вариант 11)", "Отличие и эконометрическое объяснение"]
    for c_i, h in enumerate(comp_headers, start=1):
        ws7.cell(row=3, column=c_i, value=h)
    cnt = f'COUNTIF(Исходные!F2:F{L},">="&Диагностика!B13)'
    comp_matrix = [
        ("Гипотеза авторов", "Существует порог финансовой глубины, выше которого связь с ростом перестаёт быть положительной и становится отрицательной (обращённая U)",
         "Та же гипотеза: ослабевает ли положительная связь кредита с последующим ростом при высокой глубине", "Гипотезы совпадают; авторы дополнительно объясняют «исчезающий эффект» finance–growth смещением линейных моделей"),
        ("Выборка и период", "Кросс-секция: 1970–2000/05/10, 1980–2010, 1990–2010 (63–97 стран); панель 5-летних периодов 1960–2010 (107–133 стран, до 917 наблюдений); отдельно отраслевые данные 1990–2000",
         "=\"Один срез: \"&Модели!Y14&\" стран; кредит в среднем за 2005–2009, рост 2009–2019\"", "Короткий и более поздний период без панельной динамики; кредит измерен до периода роста (предопределён), но не инструментирован"),
        ("Определение кредита", "Кредит частному сектору банков и других финансовых институтов, % ВВП (данные Beck et al.); сознательный отказ от показателя «только банки» из-за теневого банкинга",
         "FS.AST.PRVT.GD.ZS (WDI), внутренний кредит частному сектору, % ВВП, среднее 2005–2009 по доступным годам", "Определения не тождественны: охват финансовых институтов в серии WDI нужно сверить с метаданными WDI; для 19 стран усреднение менее чем за 5 лет"),
        ("Определение роста", "Средний за период рост реального ВВП на душу населения",
         "g = 100·LN(GDP2019/GDP2009)/10, ВВП на душу по ППС, постоянные межд. доллары 2021 г.", "Логарифмический среднегодовой рост за 10 лет; у авторов периоды 30–40 лет (кросс-секция) и 5 лет (панель)"),
        ("Контроли", "Ln начального ВВП на душу, образование, госпотребление, открытость, инфляция",
         "Только ln GDP 2009 (по заданию)", f"Без ln GDP 2009 порог падает до {ALT_NOGDP:.0f}% ВВП, а q² теряет значимость (лист «Альт_спецификации»): результат чувствителен к контролям"),
        ("Метод оценивания", "Кросс-секционный МНК с робастными SE; SLM-тест обращённой U; полупараметрическая оценка (сплайн); панель — двухшаговый System GMM (Windmeijer); Rajan–Zingales на отраслях",
         "Кросс-секционный МНК + HC3; односторонние тесты наклонов на min и max (по сути компоненты SLM-теста); альтернативные спецификации", "Сопоставимо только с кросс-секционной частью статьи; сплайн и GMM не воспроизводились"),
        ("Эндогенность", "В кросс-секции признают проблему и используют МНК как прозрачный ориентир; в панели — лаги и все доступные лаги как инструменты, тесты AR(1), AR(2), Hansen; отраслевой подход уменьшает обратную причинность",
         "Не решается: предопределённость кредита (2005–2009 до роста 2009–2019) и HC3 не устраняют эндогенность, пропущенные переменные и кризис 2008–2009", "Результат следует трактовать как условную корреляцию, а не как причинный эффект"),
        ("Форма нелинейности", "Квадратичная (кредит и его квадрат, не центрированные; кредит в долях ВВП) + непараметрический сплайн с максимумом ≈76% ВВП",
         "Квадратичная на центрированном кредите q (в процентах ВВП); линейная модель — на той же выборке", "Центрирование не меняет порог в исходных единицах; коэффициенты b и c напрямую несопоставимы (другие единицы и центр)"),
        ("Порог (рост перестаёт увеличиваться)", "Кросс-секция 82–88% (1970–2010), ≈97–100% (1980–2010, 1990–2010); панель 90–140% в зависимости от периода; в итоге 80–100% ВВП; отрасли ≈120%",
         '=FIXED(Диагностика!B13,1)&"% ВВП (95% ДИ: "&FIXED(Диагностика!B63,1)&"–"&FIXED(Диагностика!B64,1)&")"', "Наш порог выше и ближе к панельным/отраслевым оценкам авторов; возможные причины: другой период (после кризиса 2008–2009), другая серия кредита, нет контролей, ДИ широкий"),
        ("Направление результата", "Положительная связь при низком кредите, отрицательная и значимая выше ≈110% ВВП (кросс-секция); SLM-тест отвергает монотонность (p = 0,01–0,03)",
         '="Наклон на min положителен (p = "&FIXED(Диагностика!B51,3)&"), на max отрицателен (p = "&FIXED(Диагностика!B57,3)&"); при 100% ВВП наклон положителен и незначим (p = "&FIXED(Диагностика!B77,3)&")"', "Качественно совпадает; но отрицательный наклон держится на самых верхних значениях выборки (наибольшее плечо у Исландии)"),
        ("Доля наблюдений выше порога", "≈7% наблюдений выше 110% (кросс-секция 1970–2010); ≈11% выше 90% и ≈6% выше 113% (панель 1960–2010)",
         f'={cnt}&" стран ("&FIXED({cnt}/Модели!Y14*100,1)&"%) выше Credit*"', "Доли сопоставимы по порядку величины; в нашей выборке мало стран выше порога, поэтому правая ветвь параболы оценивается неточно"),
    ]
    for r_i, (p_n, imf_v, my_v, diff_v) in enumerate(comp_matrix, start=4):
        ws7.cell(row=r_i, column=1, value=p_n).font = Font(name=font_family, bold=True)
        ws7.cell(row=r_i, column=2, value=imf_v); ws7.cell(row=r_i, column=3, value=my_v); ws7.cell(row=r_i, column=4, value=diff_v)
    style_table(ws7, 3, 1, 3 + len(comp_matrix), len(comp_headers))
    autofit_columns(ws7)
    for col_letter in 'BCD':
        ws7.column_dimensions[col_letter].width = 58
    for rr in range(4, 4 + len(comp_matrix)):
        ws7.row_dimensions[rr].height = 92
        for cc in range(1, 5):
            ws7.cell(row=rr, column=cc).alignment = Alignment(wrap_text=True, vertical='top')
    ws7.column_dimensions['A'].width = 24
    ws7.cell(row=4 + len(comp_matrix) + 1, column=1, value="Источник: Arcand J.-L., Berkes E., Panizza U. Too Much Finance? IMF Working Paper 12/161, 2012 (таблицы 1–3, 5, 9, 10; разделы II–IV).").font = Font(name=font_family, italic=True, size=9)

    # 10. ВЫВОДЫ
    ws8 = wb.create_sheet(title="Выводы")
    ws8.cell(row=1, column=1, value="ОСНОВНЫЕ ВЫВОДЫ И ОГРАНИЧЕНИЯ МОДЕЛИ").font = Font(name=font_family, size=14, bold=True, color="2F5496")
    def fx(ref, d):  # число с нужным знаком, разделитель — по языку Excel
        return f'IF({ref}>0,"+","")&FIXED({ref},{d})'
    cnt_hi = f'COUNTIF(Исходные!F2:F{n+1},">="&Диагностика!B13)'
    cnt_lo = f'COUNTIF(Исходные!F2:F{n+1},"<"&Диагностика!B13)'
    conc_text = [
        ("1. Проверка гипотезы Too Much Finance",
         '="Оценка МНК на выборке из "&Модели!Y14&" стран за 2009–2019 гг. даёт перевёрнутую U-образную зависимость роста от кредита. '
         'Коэффициент при q равен "&' + fx('Модели!AB4', 5) + '&" (p_HC3 = "&FIXED(Модели!AI4,4)&"), при q2 — "&' + fx('Модели!AB5', 5) +
         '&" (p_HC3 = "&FIXED(Модели!AI5,4)&"). Частный F-тест на q2: F = "&FIXED(Диагностика!B6,4)&", p = "&FIXED(Диагностика!B7,5)&'
         'IF(Диагностика!B7<0.05," — квадратичная спецификация предпочтительнее линейной."," — квадрат на 5%-м уровне не значим.")'),
        ("2. Порог финансовой глубины Credit*",
         '="Точка поворота Credit* = "&FIXED(Диагностика!B13,2)&"% ВВП (95% ДИ по дельта-методу: "&FIXED(Диагностика!B63,1)&"–"&FIXED(Диагностика!B64,1)&'
         '"% ВВП). Левее порога находятся "&' + cnt_lo + '&" стран ("&FIXED(' + cnt_lo + '/Модели!Y14*100,1)&"%), правее — "&' + cnt_hi +
         '&" стран ("&FIXED(' + cnt_hi + '/Модели!Y14*100,1)&"%). Интервал широкий, поэтому порог стоит трактовать как диапазон, а не как точное значение."'),
        ("3. Диагностика (П3–П5)",
         '="Максимальный VIF = "&FIXED(MAX(Диагностика!B28:B30),2)&IF(MAX(Диагностика!B28:B30)<5," (< 5, мультиколлинеарность некритична). "," (≥ 5, есть мультиколлинеарность). ")&'
         '"Тест Кёнкера: LM = "&FIXED(Диагностика!B42,4)&", p = "&FIXED(Диагностика!B44,4)&'
         'IF(Диагностика!B44<0.05," — гетероскедастичность выявлена",IF(Диагностика!B44<0.1," — на 5%-м уровне гетероскедастичность не выявлена, но на 10%-м H0 отвергается"," — гетероскедастичность не выявлена"))&'
         '"; выводы основаны на робастных ошибках HC3. Наклон на q_min: s = "&' + fx('Диагностика!B48', 4) + '&" (p = "&FIXED(Диагностика!B51,4)&"), на q_max: s = "&' + fx('Диагностика!B54', 4) + '&" (p = "&FIXED(Диагностика!B57,4)&")."'),
        ("4. Устойчивость и наклоны при 30% и 100% ВВП", ROBUST_TEXT),
        ("5. Ограничения модели",
         "1) Пространственный срез (cross-sectional OLS) не учитывает временную динамику, в отличие от панельного GMM; "
         "2) риск эндогенности (обратной причинности) между ростом и кредитованием; "
         "3) оценка порога чувствительна к влиятельным наблюдениям (лист «Выбросы»): при исключении 5 стран с наибольшим D Кука квадрат q2 теряет значимость (см. лист «Альт_спецификации»); "
         "4) для части стран кредит усреднён менее чем за 5 лет (лист «Подготовка»); "
         "5) влияние офшорных финансовых центров и транзитных потоков капитала."),
    ]
    for r_i, (title_c, body_c) in enumerate(conc_text, start=3):
        row_pos = 3 + (r_i - 3) * 3
        ws8.cell(row=row_pos, column=1, value=title_c).font = Font(name=font_family, size=11, bold=True, color="1F4E78")
        c_body = ws8.cell(row=row_pos + 1, column=1, value=body_c); c_body.font = Font(name=font_family, size=10.5); c_body.alignment = Alignment(wrap_text=True)
        ws8.merge_cells(start_row=row_pos + 1, start_column=1, end_row=row_pos + 1, end_column=4)
        ws8.row_dimensions[row_pos + 1].height = 95  # объединённые ячейки не подстраивают высоту сами
    autofit_columns(ws8)
    ws8.column_dimensions['A'].width = 110


    # ===== ДОПОЛНИТЕЛЬНЫЕ ЛИСТЫ =====
    bold = Font(name=font_family, bold=True)
    title_font = Font(name=font_family, size=12, bold=True, color="1F4E78")

    # --- Модели_сравнение: линейная (R) и квадратичная (U) на одной выборке (П2, П3)
    wsc = wb.create_sheet(title="Модели_сравнение")
    wsc.cell(row=1, column=1, value="ТАБЛИЦА ОЦЕНОК: ЛИНЕЙНАЯ (R) И КВАДРАТИЧНАЯ (U) МОДЕЛИ НА ОДНОЙ ВЫБОРКЕ (П2, П3)").font = title_font
    hdr = ["Переменная", "R: коэфф.", "R: SE (МНК)", "R: p (МНК)", "R: SE (HC3)*", "R: p (HC3)*", "U: коэфф.", "U: SE (МНК)", "U: p (МНК)", "U: SE (HC3)", "U: p (HC3)"]
    for j, h in enumerate(hdr, start=1):
        wsc.cell(row=3, column=j, value=h)
    # Вспомогательный блок для LINEST (X = q, ln_GDP2009) и его результат
    wsc.cell(row=3, column=14, value="X: q"); wsc.cell(row=3, column=15, value="X: ln_GDP2009")
    for r in range(2, L + 1):
        wsc.cell(row=r + 2, column=14, value=f"=Модели!E{r}"); wsc.cell(row=r + 2, column=15, value=f"=Модели!G{r}")
    ylin = f"Модели!$C$2:$C${L}"
    wsc.cell(row=3, column=17, value="LINEST: ln_GDP2009"); wsc.cell(row=3, column=18, value="LINEST: q"); wsc.cell(row=3, column=19, value="LINEST: const")
    wsc["Q4"] = ArrayFormula("Q4:S8", f"=IFERROR(LINEST({ylin},N4:O{L+2},TRUE,TRUE),\"\")")
    for rr, lab in enumerate(["коэфф.", "SE", "R² | RMSE", "F | df", "SSR | SSE"], start=4):
        wsc.cell(row=rr, column=16, value=lab)
    lin_hc3 = None
    Xl = pd.DataFrame({'const': 1.0, 'q': df['q'], 'ln': df['ln_GDP2009']})
    lin_hc3 = sm.OLS(df['g'].to_numpy(), Xl.to_numpy()).fit().get_robustcov_results(cov_type='HC3')
    rows_tbl = [("Константа (a)", "S", 0, 3, "AB", "AC", "AH", "AE", "AI", 0),
                ("q", "R", 1, 4, "AB", "AC", "AH", "AE", "AI", 1),
                ("q2", None, None, 5, "AB", "AC", "AH", "AE", "AI", None),
                ("ln_GDP2009", "Q", 2, 6, "AB", "AC", "AH", "AE", "AI", 2)]
    for i, (nm, lcol, hc3i, mr, cb, cs, cp, ch, chp, _) in enumerate(rows_tbl):
        r = 4 + i
        wsc.cell(row=r, column=1, value=nm).font = bold
        if lcol:
            wsc.cell(row=r, column=2, value=f"={lcol}4").number_format = '0.00000'
            wsc.cell(row=r, column=3, value=f"={lcol}5").number_format = '0.00000'
            wsc.cell(row=r, column=4, value=f"=TDIST(ABS(B{r}/C{r}),$R$7,2)").number_format = '0.00000'
            wsc.cell(row=r, column=5, value=float(lin_hc3.bse[hc3i])).number_format = '0.00000'
            wsc.cell(row=r, column=6, value=float(lin_hc3.pvalues[hc3i])).number_format = '0.00000'
        else:
            for cc in range(2, 7): wsc.cell(row=r, column=cc, value="—")
        wsc.cell(row=r, column=7, value=f"=Модели!{cb}{mr}").number_format = '0.00000'
        wsc.cell(row=r, column=8, value=f"=Модели!{cs}{mr}").number_format = '0.00000'
        wsc.cell(row=r, column=9, value=f"=Модели!{cp}{mr}").number_format = '0.00000'
        wsc.cell(row=r, column=10, value=f"=Модели!{ch}{mr}").number_format = '0.00000'
        wsc.cell(row=r, column=11, value=f"=Модели!{chp}{mr}").number_format = '0.00000'
    # Т.к. LINEST возвращает столбцы в обратном порядке: Q=ln, R=q, S=const — поправим ссылки выше
    wsc.cell(row=4, column=2, value="=S4"); wsc.cell(row=4, column=3, value="=S5")
    wsc.cell(row=5, column=2, value="=R4"); wsc.cell(row=5, column=3, value="=R5")
    wsc.cell(row=7, column=2, value="=Q4"); wsc.cell(row=7, column=3, value="=Q5")
    for rr in (4, 5, 7):
        wsc.cell(row=rr, column=2).number_format = '0.00000'; wsc.cell(row=rr, column=3).number_format = '0.00000'
    wsc.cell(row=4, column=4, value="=TDIST(ABS(B4/C4),$R$7,2)"); wsc.cell(row=5, column=4, value="=TDIST(ABS(B5/C5),$R$7,2)"); wsc.cell(row=7, column=4, value="=TDIST(ABS(B7/C7),$R$7,2)")
    stats_rows = [("n (наблюдений)", f"=COUNT(Модели!C2:C{L})", "=Модели!Y14", '0'),
                  ("R²", "=Q6", "=Модели!Y21", '0.0000'),
                  ("Скорректированный R²", "=1-(1-B10)*(B9-1)/R7", "=Модели!Y22", '0.0000'),
                  ("RMSE", "=R6", "=Модели!Y20", '0.0000'),
                  ("SSE", "=R8", "=Модели!Y17", '0.0000'),
                  ("Число коэффициентов p", 3, "=Модели!Y15", '0')]
    wsc.cell(row=8, column=1, value="Показатели качества").font = bold
    for k, (lab, fr, fu, fmt) in enumerate(stats_rows):
        r = 9 + k
        wsc.cell(row=r, column=1, value=lab)
        wsc.cell(row=r, column=2, value=fr).number_format = fmt
        wsc.cell(row=r, column=7, value=fu).number_format = fmt
    wsc.cell(row=16, column=1, value="Проверка: SSE(R) здесь = SSE(R) на листе «Диагностика»").font = bold
    wsc.cell(row=16, column=2, value="=B13-Диагностика!B5").number_format = '0.000000'
    wsc.cell(row=17, column=1, value="Частный F-тест (q2 = 0): F; p; робастный Wald p").font = bold
    wsc.cell(row=17, column=2, value="=Диагностика!B6").number_format = '0.0000'
    wsc.cell(row=17, column=3, value="=Диагностика!B7").number_format = '0.00000'
    wsc.cell(row=17, column=4, value="=Диагностика!B81").number_format = '0.00000'
    wsc.cell(row=19, column=1, value="* SE и p по HC3 для линейной модели посчитаны в Python (statsmodels, src/03_regression.py); МНК-оценки R — формулы LINEST; все числа U — ссылки на лист «Модели».").font = Font(name=font_family, italic=True, size=9)
    wsc.cell(row=20, column=1, value="Модели сравниваются на одной полной выборке; по R² модель не выбиралась — решение по частному F/робастному Wald-тесту для q2 и по наклонам.").font = Font(name=font_family, italic=True, size=9)
    style_table(wsc, 3, 1, 7, 11)
    for col_letter, w in zip("ABCDEFGHIJK", [34, 12, 12, 12, 13, 13, 12, 12, 12, 12, 12]):
        wsc.column_dimensions[col_letter].width = w

    # --- Альт_спецификации
    wsa = wb.create_sheet(title="Альт_спецификации")
    wsa.cell(row=1, column=1, value="ТОЧКИ ПОВОРОТА В АЛЬТЕРНАТИВНЫХ СПЕЦИФИКАЦИЯХ (HC3, t-распределение; расчёт в Python: src/alt_specs.py)").font = title_font
    cols_out = ['Спецификация', 'n', 'Credit*', 'ДИ_низ', 'ДИ_верх', 'Стран правее Credit*', 'p_HC3 (q2)', 'Наклон в min', 't (min)', 'Наклон в max', 't (max)', 'p SLM (inverted U)']
    for j, h in enumerate(cols_out, start=1):
        wsa.cell(row=3, column=j, value=h)
    for i, (_, rr) in enumerate(alt_df.iterrows(), start=4):
        for j, h in enumerate(cols_out, start=1):
            v = rr[h]
            v = int(v) if h in ('n', 'Стран правее Credit*') else (float(v) if h != 'Спецификация' else v)
            c = wsa.cell(row=i, column=j, value=v)
            if h not in ('Спецификация', 'n', 'Стран правее Credit*'): c.number_format = '0.000'
    last = 3 + len(alt_df)
    wsa.cell(row=last + 2, column=1, value="Проверка: базовая строка = формула Диагностика!B13").font = bold
    wsa.cell(row=last + 2, column=3, value="=C4-Диагностика!B13").number_format = '0.0000'
    wsa.cell(row=last + 3, column=1, value="Если p_HC3(q2) ≥ 0,10, вогнутость не подтверждена и Credit* не интерпретируется. Все Credit* лежат внутри наблюдаемого диапазона Credit, экстраполяции нет.").font = Font(name=font_family, italic=True, size=9)
    wsa.cell(row=last + 5, column=1, value="НАКЛОНЫ НА УРОВНЯХ 30% И 100% ВВП (базовая модель, HC3)").font = bold
    for j, h in enumerate(['Credit, % ВВП', 'Наклон s', 'SE (HC3)', 't', 'p (двусторонний)'], start=1):
        wsa.cell(row=last + 6, column=j, value=h)
    for i, (_, rr) in enumerate(slp.iterrows(), start=last + 7):
        for j, h in enumerate(['Credit, % ВВП', 'Наклон s', 'SE (HC3)', 't', 'p (двусторонний)'], start=1):
            wsa.cell(row=i, column=j, value=float(rr[h])).number_format = '0.0000'
    style_table(wsa, 3, 1, last, len(cols_out))
    style_table(wsa, last + 6, 1, last + 8, 5)
    wsa.column_dimensions['A'].width = 52
    for col_letter in "BCDEFGHIJKL": wsa.column_dimensions[col_letter].width = 14

    # --- Графики (PNG из outputs/figures)
    wsg = wb.create_sheet(title="Графики")
    wsg.cell(row=1, column=1, value="ГРАФИКИ (PNG, 300 dpi; те же файлы в outputs/figures/)").font = title_font
    figs = [("График 1. Зависимость роста от кредита, оценённая кривая, отметки 30% и 100% ВВП", "fig1_quadratic_regression.png"),
            ("График 2. Число стран по диапазонам кредита и точки порогов для альтернативных спецификаций", "fig2_credit_distribution.png"),
            ("График 3. Диагностика остатков: остатки против прогноза и кредита, гистограмма, Q–Q", "fig3_residual_diagnostics.png")]
    cur = 3
    for cap, fn in figs:
        pth = os.path.join('outputs', 'figures', fn)
        if not os.path.exists(pth):
            wsg.cell(row=cur, column=1, value=f"Нет файла {pth}: сначала запусти src/04_generate_charts.py"); cur += 2; continue
        wsg.cell(row=cur, column=1, value=cap).font = bold
        img = XLImage(pth)
        w0, h0 = img.width, img.height
        img.width = 820; img.height = int(820 * h0 / w0)
        wsg.add_image(img, f"A{cur + 1}")
        cur += int(img.height / 20) + 4

    order = ["Сводка", "Источники", "Исходные", "Подготовка", "Описание", "Модели", "Модели_сравнение", "Диагностика",
             "Альт_спецификации", "Выбросы", "Графики", "Сравнение_МВФ", "Выводы"]
    wb._sheets = [wb[nm] for nm in order]

    # Сохранение
    wb.save(output_path)
    wb.save('data/processed/Too_Much_Finance_Final.xlsx')
    if os.path.exists('/workspace/out'):
        wb.save('/workspace/out/Too_Much_Finance_Final.xlsx')
    print(f"Excel-файл успешно сохранен по всем путям, включая {output_path}!")

if __name__ == '__main__':
    export_to_excel()