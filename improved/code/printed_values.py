"""Read Tables B.4, B.5, B.6 and 1 from the arXiv source of the paper, and add the numbers of the text and of the figures.

    python3 code/printed_values.py arxiv_source        writes inputs/printed_values.csv

The tables are the authors' and are not copied in this repository. arxiv_source is the unpacked source (inputs/SOURCES.tsv)."""
import os
import re
import sys
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
INPUTS = os.path.join(HERE, '..', 'inputs')
COLUMNS = ['place', 'outcome', 'item', 'printed', 'pdf_page']
OUT = ['offer', 'started', 'employed_30', 'employed_60', 'employed_90', 'employed_120']
RUNS = ['no controls', 'controls, by applicant', 'controls, by recruiter']
ITEMS = ['b', 'se', 'mean', 'n', 'r2', 'stars']
FILES = {'Table B.5': 'Tables/tab_main_sec_job_offers_treatment_main_outcomes_uncond.tex',
         'Table B.6': 'Tables/tab_main_sec_job_offers_treatment_main_outcomes_cond.tex',
         'Table 1': 'Sections_paper/4_results.tex', 'Table B.4': 'Tables/tab_balance_check_main_treatment.tex'}
PAGE = {'Table B.5': 57, 'Table B.6': 58, 'Table 1': 20, 'Table B.4': 56}
BALANCE = ['mean human', 'mean ai', 'mean choice', 'p human ai', 'p human choice', 'p ai choice']


def table_columns():
    """The columns of the three tables of regressions, in the order of the paper."""
    return {'Table B.5': [(o, k) for o in OUT for k in RUNS], 'Table B.6': [(o, k) for o in OUT[1:] for k in RUNS],
            'Table 1': [(o, k) for o in ('handle_time', 'quality', 'satisfaction') for k in ('client', 'client, month, tenure')]}


def table_rows():
    """The rows of Table B.4, in the order of the paper."""
    v = ['female', 'referral', 'digital_ad', 'walk_in', 'score']
    return [('full', x) for x in v] + [('walk-in', x) for x in v[:3]] + [('remote', x) for x in v if x != 'walk_in']


def labels():
    """Every place in the four tables that has a printed number, without the number."""
    out = [(t, o, f'{k}: {i}') for t, c in table_columns().items() for o, k in c for i in ITEMS if (t, i) != ('Table 1', 'stars')]
    return out + [('Table B.4', f'{p}, {v}', i) for p, v in table_rows() for i in BALANCE]


def cells(line):
    """The numbers of one line of a table, with their stars."""
    line = re.sub(r'\\\\.*$', '', line)
    got = [re.match(r'\s*\(?(-?[\d,]*\.?\d+)\)?(?:\$\^\{(\*+)\}\$)?\s*$', c) for c in line.split('&')[1:]]
    return [(m[1].replace(',', ''), m[2] or '') for m in got if m]


def read_tables(folder):
    got = {}
    for table, columns in table_columns().items():
        lines = open(os.path.join(folder, FILES[table]), encoding='utf-8').read().split('\n')
        if table == 'Table 1':
            a = next(i for i, l in enumerate(lines) if 'label{tab_main_results_productivity}' in l)
            lines = lines[a:next(i for i in range(a, len(lines)) if 'end{tabular}' in lines[i])]
        found = {i: [] for i in ITEMS[:5]}
        for i, line in enumerate(lines):
            head = line.split('&')[0].strip()
            if head == r'\textit{AI Interviewer}':
                found['b'] += cells(line)
                found['se'] += cells(lines[i + 1])
            for item, start in (('mean', ('Mean DV', 'Dependent variable mean')), ('n', ('Observations',)), ('r2', ('R$',))):
                if head.startswith(start):
                    found[item] += cells(line)
        for item, v in found.items():
            if len(v) != len(columns):
                raise SystemExit(f'{table}, {item}: {len(v)} numbers read, {len(columns)} expected. Is this the source of version 2?')
            for (o, k), (number, star) in zip(columns, v):
                got[table, o, f'{k}: {item}'] = number
                if item == 'b' and table != 'Table 1':
                    got[table, o, f'{k}: stars'] = star
    lines = open(os.path.join(folder, FILES['Table B.4']), encoding='utf-8').read().split('\n')
    lines = [cells(l) for l in lines if l.strip().startswith(('Gender', 'Source is', 'Mode is', 'Initial'))]
    if [len(l) for l in lines] != [6] * len(table_rows()):
        raise SystemExit('Table B.4: other lines than expected. Is this the source of version 2?')
    for (part, v), line in zip(table_rows(), lines):
        for item, (number, _) in zip(BALANCE, line):
            got['Table B.4', f'{part}, {v}', item] = number
    return got


def all_printed(folder):
    got = read_tables(folder)
    tables = pd.DataFrame([(*k, got[k], str(PAGE[k[0]])) for k in labels()], columns=COLUMNS)
    text = pd.read_csv(os.path.join(INPUTS, 'printed_text.csv'), dtype=str, keep_default_na=False)
    return pd.concat([tables, text], ignore_index=True)


if __name__ == '__main__':
    p = all_printed(*sys.argv[1:])
    p.to_csv(os.path.join(INPUTS, 'printed_values.csv'), index=False)
    print(f'{len(p)} printed values in inputs/printed_values.csv')
