"""Checks of the paper's own numbers, with no private data.

    python3 code/printed_checks.py folder_of_the_arXiv_source out/checks_printed.txt

The two figures of outcomes are vector drawings. The middle of each 95 percent interval is the exact share, so the
number of applicants behind it can be read. From those counts the columns without controls of Tables B.5 and B.6 are
computed with the same functions as run.py. These counts are results of the authors: this tests the code and the
paper's consistency. It is not a calculation from data. The counts do not say who applied twice, so each application is its own
cluster here, where the paper clusters by applicant."""
import os
import sys
import numpy as np
import fitz
import printed_values
import stats as s

P = {}
N = {'Figure 1': (40103, 13557), 'Figure A.3': (3604, 1104)}
FILES = {'Figure 1': ('unconditional', 0.12), 'Figure A.3': ('conditional', 0.8)}
OUT = ['offer', 'started', 'employed_30', 'employed_60', 'employed_90', 'employed_120']
lines, tally = [], [0, 0]


def check(text, value, printed, note=''):
    """Agrees when the value rounds to the printed digits (half a unit, ends included)."""
    digits = len(printed.split('.')[1]) if '.' in printed else 0
    ok = abs(value - float(printed)) <= 0.5 * 10 ** -digits + 1e-9
    tally[0 if ok else 1] += 1
    lines.append(f"{'agrees ' if ok else 'DIFFERS'}  {text}: {value:.{digits + 2}f} against {printed} printed{note}")
    return ok


def read_figure(folder, fig):
    """Applicants with the outcome behind each bar: {outcome: (ai, human)}, and the largest distance to a whole number."""
    name, top = FILES[fig]
    d = fitz.open(os.path.join(folder, 'Figures', f'main_sec_main_outcomes_full_figure_{name}.pdf'))[0].get_drawings()
    bars = [w['rect'] for w in d if w['type'] == 'fs' and max(w['fill']) < 0.99]
    line = [w['rect'] for w in d if w['type'] == 's']
    ticks = [r for r in line if abs(r.width - 2.74) < 0.02 and r.height < 0.01]
    stems = [r for r in line if r.width < 0.01 and r.height > 3]
    got, off = {}, 0
    for o, i in zip(OUT if fig == 'Figure 1' else OUT[1:], range(0, len(bars), 2)):
        ai, human = bars[i], bars[i + 1]
        mine = [t.y0 for t in ticks if 0 < ai.x0 - t.x1 < 40 and 0 <= ai.y1 - t.y0 + 0.1 < 245]
        unit = (ai.y1 - min(mine)) / top
        pair = []
        for bar, n in zip((ai, human), N[fig]):
            stem = [r for r in stems if abs(r.x0 - (bar.x0 + bar.x1) / 2) < 1 and bar.y0 - 30 < r.y0 < bar.y0 + 1 < r.y1 + 31 and r.y1 > bar.y0]
            assert len(stem) == 1
            x = (ai.y1 - (stem[0].y0 + stem[0].y1) / 2) / unit * n
            off = max(off, abs(x - round(x)))
            pair.append(round(x))
        got[o] = tuple(pair)
    return got, off


def rows(x, n):
    return np.r_[np.ones(x), np.zeros(n - x)]


def main(folder, out):
    P.update({(a, b, c): v for a, b, c, v, _ in printed_values.all_printed(folder).values})
    counts = {}
    for fig in N:
        counts[fig], off = read_figure(folder, fig)
        lines.append(f'{fig}: applicants read off the figure, AI and human, of {N[fig]}: {counts[fig]}; '
                     f'the farthest reading is {off:.2f} from a whole number')
    lines.append('')
    for o, a, h in (('offer', '3904', '1179'), ('started', '2691', '766'), ('employed_30', '2363', '675')):
        check(f'{o}, AI, number read off Figure 1', counts['Figure 1'][o][0], a, ' (text, PDF page 16)')
        check(f'{o}, human, number read off Figure 1', counts['Figure 1'][o][1], h, ' (text, PDF page 16)')
    lines.append('')
    for fig, tab in (('Figure 1', 'Table B.5'), ('Figure A.3', 'Table B.6')):
        na, nh = N[fig]
        for o, (a, h) in counts[fig].items():
            for item, v in (('share ai', a / na), ('share human', h / nh), ('gap', a / na - h / nh), ('ratio', a / na / (h / nh))):
                if (fig, o, item) in P:
                    check(f'{fig}, {o}, {item}', v, P[fig, o, item])
            y = np.r_[rows(a, na), rows(h, nh)]
            r = s.ols(y, np.r_[np.ones(na), np.zeros(nh)], [], np.arange(na + nh))
            r['mean'] = h / nh
            for item in ('b', 'se', 'mean', 'r2'):
                check(f'{tab}, {o}, no controls, {item}', r[item], P[tab, o, f'no controls: {item}'])
            same = s.stars(r['p']) == P[tab, o, 'no controls: stars']
            tally[0 if same else 1] += 1
            lines.append(f"{'agrees ' if same else 'DIFFERS'}  {tab}, {o}, no controls, stars")
    lines.append('')
    lines.append('Which form of the test of two proportions gives the printed p-values (tested both ways, not counted below):')
    na, nh = N['Figure A.3']
    for o, (a, h) in counts['Figure A.3'].items():
        v = [s.proportion_test(a, na, h, nh, c) for c in (False, True)]
        lines.append(f"  Figure A.3, {o}: plain {v[0]:.4f}, with continuity correction {v[1]:.4f}, printed {P['Figure A.3', o, 'p']}")
    walk = {'human': (3478, 13557), 'ai': (10421, 40103), 'choice': (3469, 13396)}
    for a, b in (('human', 'ai'), ('human', 'choice'), ('ai', 'choice')):
        v = [s.proportion_test(*walk[a], *walk[b], c) for c in (False, True)]
        lines.append(f"  Table B.4, Mode is Walk-in, {a} and {b}: plain {v[0]:.4f}, with correction {v[1]:.4f}, printed {P['Table B.4', 'full, walk_in', f'p {a} {b}']}")
    # separations: sizes are not printed, so every size that gives the printed shares is tried
    human = [(round(.5825 * n), n) for n in range(20, 767) if round(100 * round(.5825 * n) / n, 2) == 58.25]
    ai = [(round(.5881 * n), n) for n in range(20, 2692) if round(100 * round(.5881 * n) / n, 2) == 58.81]
    for c, name in ((False, 'plain'), (True, 'with correction')):
        k = sum(.945 <= s.proportion_test(*x, *y, c) < .955 for x in human for y in ai)
        lines.append(f'  Separation reasons, {name}: {k} of {len(human) * len(ai)} pairs of sizes that fit the printed shares give the printed 0.95')
    lines.append('')
    un, co = counts['Figure 1'], counts['Figure A.3']
    lines.append('Not a check, found on the way:')
    lines.append('  started in Figure 1 but not among those who accepted an offer in Figure A.3: '
                 f"{un['started'][0] - co['started'][0]} AI and {un['started'][1] - co['started'][1]} human")
    for a, n, r, m, mr in (('human', 13557, 10079, 37.06, 50.48), ('ai', 40103, 29682, 37.12, 50.42), ('choice', 13396, 9927, 37.21, 50.48)):
        lines.append(f'  mean engagement score of walk-in applicants implied by Table B.4, {a}: {(m * n - mr * r) / (n - r):.1f} (no score is calculated for them, PDF page 10)')
    lines.append(f'  applications left out of the columns with controls: {53660 - 52367} of 53660, and {4708 - 4575} of 4708')
    lines.insert(0, f'{tally[0]} agree, {tally[1]} differ\n')
    open(out, 'w').write('\n'.join(lines) + '\n')
    print(lines[0])


if __name__ == '__main__':
    main(*sys.argv[1:])
