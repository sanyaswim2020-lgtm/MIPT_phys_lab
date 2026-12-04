import sympy as sp
from pathlib import Path
import pandas as pd
import numpy as np

# Дефолтный путь к .tex файлу, куда будут аппендиться данные: export/master_output.tex
export_dir = Path('./export') 
master_file = export_dir / 'master_output.tex'

def init_latex_export():
    """
    Функция вызывается в самом начале файла.
    Создает файл в локальной директории export/master_output.tex.
    Если такой файл существует - перезаписывает его.
    """
    export_dir.mkdir(parents=True, exist_ok=True)
    master_file.write_text('% Автоматически сгенерированный файл\n', encoding='utf-8')

def _append_to_latex(text):
    """
    Внутренняя функция, используется внутри других функций
    для импорта данных из .py/.ipynb в .tex.
    """
    with open(master_file, 'a', encoding='utf-8') as f:
        f.write(text + '\n')

def save_formulas(equations):
    """
    Сохраняет формулы из .py/.ipynb в .tex.

    Args:
        Итерируемый объект, содержащий формулы, например, [sympy.Eq], [r'$...$'].

    Returns:
        None    
    """
def save_formulas(equations):
    """
    Сохраняет формулы из .py/.ipynb в .tex с автонумерацией средствами LaTeX.
    """
    text = ''
    for equation in equations:
        display(equation)
        text += r'\begin{equation}' + '\n' + sp.latex(equation) + '\n' + r'\end{equation}\vspace{4mm}' + '\n'
    _append_to_latex(text)


def error_formulas(name, expression, variables):
    # Эта функция не производит запись в файл, оставляем без изменений[cite: 1]
    result = sp.Symbol(name)
    function = sp.Function(name)(*variables)
    equations = [sp.Eq(result, expression)]
    variance = 0
    for variable in variables:
        derivative = sp.diff(expression, variable)
        equations.append(sp.Eq(sp.Derivative(function, variable), derivative))
        uncertainty = sp.Symbol(r'\sigma_{' + sp.latex(variable) + '}', positive=True)
        variance += (derivative * uncertainty)**2
    error = sp.sqrt(variance)
    equations.append(sp.Eq(sp.Symbol(r'\sigma_{' + sp.latex(result) + '}'), error))
    return equations

def save_table(table, column_format='c', max_columns=8, max_rows=25):
    """
    Переводит Pandas.DataFrame в Latex формат.

    Args:
        table: Pandas.DataFrame.
        column_format: расположение данных в столбцах таблицы ('c', 'r', 'l').
        max_columns: максимальное число столбцов в одном блоке.
        max_rows: максимальное число строк в одном блоке.
    
    Returns:
        None.
    """
    # У таблицы без столбцов нет содержимого для экспорта.
    if table.shape[1] == 0:
        return "Нельзя перевести пустую таблицу"

    if max_columns < 1 or max_rows < 1:
        raise ValueError('Размер блока таблицы должен быть положительным')

    # tabular не переносит столбцы автоматически. Поэтому широкую таблицу
    # делим на блоки по столбцам и выводим их друг под другом.
    # Ограничение строк позволяет переносить длинную таблицу между блоками.
    for row_start in range(0, max(len(table), 1), max_rows):
        for column_start in range(0, table.shape[1], max_columns):
            block = table.iloc[
                row_start:row_start + max_rows,
                column_start:column_start + max_columns,
            ]
            latex = block.to_latex(
                index=False,
                escape=False,
                float_format=str,
                column_format=column_format * block.shape[1],
            )

            continuation = ''
            if row_start > 0 or column_start > 0:
                continuation = 'Продолжение таблицы.\\par\n'

            # Измеряем ширину готового блока средствами LaTeX.
            # Если даже блок шире строки, уменьшаем только этот блок.
            # Нужен graphicx, который используется и для рисунков.
            # column_format='c' центрирует текст внутри столбцов.
            # makebox отдельно центрирует весь блок на ширине страницы:
            # один box0 в вертикальном режиме мог оставаться у левого края.
            text = (
                '\\par\n'
                '\\begingroup\n'
                '\\setbox0=\\hbox{%\n'
                + latex
                + '}\n'
                '\\begin{center}\n'
                + continuation
                + '\\noindent\\makebox[\\linewidth][c]{%\n'
                '\\ifdim\\wd0>\\linewidth\n'
                '    \\resizebox{\\linewidth}{!}{\\box0}\n'
                '\\else\n'
                '    \\box0\n'
                '\\fi\n'
                '}\n'
                '\\end{center}\n'
                '\\endgroup\n'
            )
            _append_to_latex(text)


def save_results(lines):
    for line in lines:
        save_text(line)
    
def save_text(text):
    _append_to_latex(r'\par\noindent ' + text + r'\par\vspace{4mm}')

def save_figure(
    filename_pdf,
    fig,
    caption='',
    label='',
    width=r'0.7\textwidth',
    placement='!htbp',
):
    """Сохраняет рисунок и разрешает LaTeX перенести его целиком."""
    img_name = f"{export_dir}/{filename_pdf}.pdf"
    fig.savefig(img_name, format='pdf', bbox_inches='tight')

    # [H] жёстко привязывал рисунок к месту вызова. [!htbp] разрешает
    # поставить его здесь, сверху, снизу или на отдельной странице.
    # Ограничение высоты оставляет место для подписи. Пропорции сохраняются.
    text = (
        '\\par\n'
        f'\\begin{{figure}}[{placement}]\n'
        '    \\centering\n'
        f'    \\includegraphics[width={width},height=0.8\\textheight,keepaspectratio]{{{img_name}}}\n'
        f'    \\caption{{{caption}}}\n'
        f'    \\label{{{label}}}\n'
        '\\end{figure}\n'
    )
    _append_to_latex(text)

def save_mix(ls: list):
    for i in ls:
        if isinstance(i, sp.Basic):  
            save_formulas([i])
        elif isinstance(i, str):
            save_text(i)
        elif isinstance(i, pd.DataFrame):
            save_table(i)
    
