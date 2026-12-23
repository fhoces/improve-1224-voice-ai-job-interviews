"""From the firm's records to Section 3 of "Voice AI in Firms": Figures 1 and A.3, Tables B.4, B.5, B.6 and 1.

    python3 code/run.py applications.csv out_folder until=YYYY-MM-DD [performance=performance.csv] [switch=value ...]

until: the day the employment records were drawn. The layout of the files and the switches are in README.md."""
import os
import sys
import numpy as np
import pandas as pd
import records as rec
import stats as s

HERE = os.path.dirname(os.path.abspath(__file__))
SWITCHES = {'figure_test': ('plain', 'corrected'), 'table_test': ('corrected', 'plain'), 'week': ('calendar', 'seven'),
            'site': ('site', 'city'), 'walkin_score': ('zero', 'flag'), 'month': ('reached', 'passed')}


def arms(d, column):
    """Successes and sizes: AI first, then human."""
    a, h = d.loc[d.arm.eq('ai'), column], d.loc[d.arm.eq('human'), column]
    return int(a.sum()), len(a), int(h.sum()), len(h)


def figure(d, name, outcomes, sw, add):
    for o in outcomes:
        xa, na, xh, nh = arms(d, o)
        add(name, o, 'share ai', xa / na)
        add(name, o, 'share human', xh / nh)
        add(name, o, 'gap', xa / na - xh / nh)
        add(name, o, 'ratio', (xa / na) / (xh / nh) if xh else np.nan)
        add(name, o, 'p', s.proportion_test(xa, na, xh, nh, sw['figure_test'] == 'corrected'))
        add(name, o, 'half interval ai', s.half_interval(xa, na))
        add(name, o, 'half interval human', s.half_interval(xh, nh))


def controls(d, sw):
    place = d.site_id if sw['site'] == 'site' else d.city
    out = [d.female, d.score, d.repeat_applicant] + [s.dummies(x) for x in (d.source, d.week, d.recruiter_id, place, d.posting_id)]
    return out + ([d.no_score] if sw['walkin_score'] == 'flag' else [])


def regressions(d, name, outcomes, sw, add, log):
    need = ['female', 'score', 'repeat_applicant', 'source', 'recruiter_id', 'site_id' if sw['site'] == 'site' else 'city', 'posting_id']
    full = d.dropna(subset=need)
    log.append((f'{name}: applications', len(d)))
    log.append((f'{name}: with every control', len(full)))
    for c in need:
        log.append((f'{name}: {c} missing', int(d[c].isna().sum())))
    z = controls(full, sw)
    for o in outcomes:
        runs = {'no controls': s.ols(d[o], d.arm.eq('ai'), [], d.applicant_id),
                'controls, by applicant': s.ols(full[o], full.arm.eq('ai'), z, full.applicant_id),
                'controls, by recruiter': s.ols(full[o], full.arm.eq('ai'), z, full.recruiter_id)}
        for k, r in runs.items():
            base = d if k == 'no controls' else full
            r['mean'] = base.loc[base.arm.eq('human'), o].mean()
            for item in ('b', 'se', 'mean', 'n', 'r2'):
                add(name, o, f'{k}: {item}', r[item])
            add(name, o, f'{k}: stars', s.stars(r['p']))


def balance(d, sw, add):
    d = d.assign(referral=d.source.eq('referral').astype(float).where(d.source.notna()),
                 digital_ad=d.source.eq('digital ad').astype(float).where(d.source.notna()))
    parts = {'full': d, 'walk-in': d[d.walk_in.eq(1)], 'remote': d[d.walk_in.eq(0)]}
    for part, x in parts.items():
        items = ['female', 'referral', 'digital_ad'] + (['walk_in'] if part == 'full' else []) + (['score'] if part != 'walk-in' else [])
        for v in items:
            g = {a: x.loc[x.arm.eq(a), v].dropna() for a in ('human', 'ai', 'choice')}
            for a in g:
                add('Table B.4', f'{part}, {v}', f'mean {a}', g[a].mean())
            for a, b in (('human', 'ai'), ('human', 'choice'), ('ai', 'choice')):
                p = (s.t_test(g[a], g[b]) if v == 'score' else
                     s.proportion_test(g[a].sum(), len(g[a]), g[b].sum(), len(g[b]), sw['table_test'] == 'corrected'))
                add('Table B.4', f'{part}, {v}', f'p {a} {b}', p)


def separations(d, sw, add, log):
    log.append(('Section 3.2: jobs that ended with no reason on record, left out', int((d.end_date.notna() & d.separation.isna()).sum())))
    left = d[d.end_date.notna() & d.separation.notna()].assign(voluntary=lambda x: x.separation.eq('voluntary').astype(int))
    xa, na, xh, nh = arms(left, 'voluntary')
    if na and nh:
        add('Section 3.2', 'voluntary', 'share ai', xa / na)
        add('Section 3.2', 'voluntary', 'share human', xh / nh)
        add('Section 3.2', 'voluntary', 'p', s.proportion_test(xa, na, xh, nh, sw['table_test'] == 'corrected'))


def performance(path, d, add, log):
    """Table 1: one line per worker and month."""
    m = rec.load(path, ['application_id', 'client_id'])
    if m[['application_id', 'client_id', 'month', 'tenure_month']].isna().any(axis=None):
        raise ValueError('performance: application_id, client_id, month and tenure_month must be filled')
    if m.duplicated(['application_id', 'month', 'client_id']).any():
        raise ValueError('performance: a worker appears twice in a month with the same client')
    log.append(('Table 1: worker-months in the file', len(m)))
    m = m.merge(d[['application_id', 'arm']], on='application_id', how='inner', validate='many_to_one')
    log.append(('Table 1: worker-months of the two groups drawn at random', len(m)))
    for v in ('handle_time', 'quality', 'satisfaction'):
        x = m.dropna(subset=[v])
        client = [s.dummies(x.client_id)]
        for k, z in (('client', client), ('client, month, tenure', client + [s.dummies(x.month), s.dummies(x.tenure_month)])):
            r = s.ols(x[v], x.arm.eq('ai'), z, x.application_id)
            r['mean'] = x[v].mean()
            for item in ('b', 'se', 'mean', 'n', 'r2'):
                add('Table 1', v, f'{k}: {item}', r[item])


def verdict(rows):
    get = {(a, b, c): v for a, b, c, v in rows}
    ai, human = get['Figure 1', 'offer', 'share ai'], get['Figure 1', 'offer', 'share human']
    ok = abs(ai / 0.0973 - 1) <= 0.04 and abs(human / 0.0870 - 1) <= 0.04 and ai > human
    return (f'main output: {100 * ai:.2f} percent with an AI interviewer, {100 * human:.2f} with a human one '
            f'(paper: 9.73 and 8.70); both within 4 percent and the first higher: {"yes" if ok else "no"}')


def main(argv):
    opts = dict(a.split('=', 1) for a in argv if '=' in a)
    apps, out = [a for a in argv if '=' not in a]
    sw = {k: opts.pop(k, v[0]) for k, v in SWITCHES.items()}
    for k, v in sw.items():
        if v not in SWITCHES[k]:
            raise SystemExit(f'{k} takes one of {SWITCHES[k]}')
    until, perf = opts.pop('until', None), opts.pop('performance', None)
    if opts or not until:
        raise SystemExit(f'unknown option {list(opts)}' if opts else 'until=YYYY-MM-DD is needed')
    rows, log = [], []
    add = lambda *a: rows.append(a)
    d = rec.build(rec.read(apps), sw, log)
    log.append(('still employed, 120 days not over when the records were drawn (should be 0)', rec.too_recent(d, until)))
    two = d[d.arm.isin(['human', 'ai'])]
    accepted = two[two.accepted.eq(1)]
    log.append(('started without an accepted offer on record', int((two.started.eq(1) & two.accepted.eq(0)).sum())))
    figure(two, 'Figure 1', rec.OUTCOMES, sw, add)
    figure(two, 'Section 3.1', ['accepted'], sw, add)
    figure(accepted, 'Figure A.3', rec.OUTCOMES[1:], sw, add)
    regressions(two, 'Table B.5', rec.OUTCOMES, sw, add, log)
    regressions(accepted, 'Table B.6', rec.OUTCOMES[1:], sw, add, log)
    balance(d, sw, add)
    separations(two, sw, add, log)
    if perf:
        performance(perf, two, add, log)
    r = pd.DataFrame(rows, columns=['place', 'outcome', 'item', 'value'])
    names = [os.path.join(HERE, '..', 'inputs', f'printed_{k}.csv') for k in ('values', 'text')]
    printed = pd.read_csv(names[0] if os.path.exists(names[0]) else names[1], dtype=str)
    if not os.path.exists(names[0]):
        print('The tables of the paper are not compared: run code/printed_values.py first.')
    r = r.merge(printed, on=['place', 'outcome', 'item'], how='left', validate='one_to_one')
    os.makedirs(out, exist_ok=True)
    r.to_csv(os.path.join(out, 'results.csv'), index=False)
    with open(os.path.join(out, 'run.txt'), 'w') as f:
        f.write(verdict(rows) + '\n\nswitches: ' + ', '.join(f'{k}={v}' for k, v in sw.items()) + '\n\n')
        f.writelines(f'{v}\t{k}\n' for k, v in log)
    print(verdict(rows))
    return r


if __name__ == '__main__':
    main(sys.argv[1:])
