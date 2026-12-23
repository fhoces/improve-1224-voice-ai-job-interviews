"""Tests on made-up files, deleted at the end. Writes test/RESULT.txt with passed or failed only.

    OMP_NUM_THREADS=1 python3 test/run_tests.py"""
import io
import contextlib
import os
import sys
import tempfile
import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from statsmodels.stats.proportion import proportions_ztest
from scipy import stats as st

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.environ.get('CODE', os.path.join(HERE, '..', 'code')), HERE]
import printed_values
import records as rec
import run
import stats as s
from make_files import make, write

results = []


def test(name, ok):
    results.append((name, bool(ok)))


def refused(change, d, m, tmp):
    x = d.copy()
    change(x)
    write(tmp, x, m)
    try:
        rec.read(f'{tmp}/applications.csv')
    except ValueError:
        return True
    return False


def go(tmp, d, m, *extra):
    write(tmp, d, m)
    with contextlib.redirect_stdout(io.StringIO()):
        r = run.main([f'{tmp}/applications.csv', f'{tmp}/out', 'until=2026-01-31', f'performance={tmp}/performance.csv', *extra])
    r.index = pd.MultiIndex.from_frame(r[['place', 'outcome', 'item']])
    return r.value, open(f'{tmp}/out/run.txt').read()


def second_sample(d):
    """The sample and the outcomes, written another way from the paper."""
    out = []
    for r in d.to_dict('records'):
        if not isinstance(r['arm'], str) or not ('2025-03-07' <= str(r['received'])[:10] <= '2025-06-07'):
            continue
        started = not pd.isna(r['start_date'])
        stay = 0 if not started else 10 ** 6 if pd.isna(r['end_date']) else (r['end_date'] - r['start_date']).days
        r['started'] = int(started)
        for h in (30, 60, 90, 120):
            r[f'employed_{h}'] = int(started and stay >= h)
        r['week'] = r['received'].isocalendar()[1]
        r['ai'] = int(r['arm'] == 'ai')
        r['walk'] = int(r['mode'] == 'walk-in')
        r['score'] = 0.0 if r['walk'] and pd.isna(r['engagement_score']) else r['engagement_score']
        out.append(r)
    return pd.DataFrame(out)


def same(a, b, tol=1e-8):
    return abs(a - b) <= tol * max(1, abs(b))


def main():
    with tempfile.TemporaryDirectory() as tmp:
        d, m = make()
        v, log = go(tmp, d, m)
        x = second_sample(d)
        two = x[x.arm != 'choice']
        acc = two[two.accepted == 1]

        # sample and shares
        test('sample: dates and invited applicants', f'{len(x)}\tinvited and randomized' in log)
        for place, z, outs in (('Figure 1', two, rec.OUTCOMES), ('Figure A.3', acc, rec.OUTCOMES[1:])):
            ok = all(same(v[place, o, f'share {a}'], z.loc[z.arm == a, o].mean()) for o in outs for a in ('ai', 'human'))
            test(f'{place}: shares equal a second calculation, 30, 60, 90 and 120 days', ok)
            ok = all(same(v[place, o, 'p'], proportions_ztest([z.loc[z.arm == a, o].sum() for a in ('ai', 'human')],
                                                              [(z.arm == a).sum() for a in ('ai', 'human')])[1]) for o in outs)
            test(f'{place}: p-values equal those of statsmodels', ok)
            test(f'{place}: gap and ratio', all(same(v[place, o, 'gap'], v[place, o, 'share ai'] - v[place, o, 'share human']) and
                 same(v[place, o, 'ratio'], v[place, o, 'share ai'] / v[place, o, 'share human']) for o in outs))
        test('share of applicants who accept', same(v['Section 3.1', 'accepted', 'share ai'], two[two.ai == 1].accepted.mean()))
        q = two[two.ai == 1].offer.mean()
        test('95 percent interval', same(v['Figure 1', 'offer', 'half interval ai'], 1.959963985 * (q * (1 - q) / (two.ai == 1).sum()) ** .5, 1e-7))

        # the correction, against the chi-square test of scipy
        t = np.array([[70, 230], [45, 255]])
        for c in (True, False):
            test(f'proportion test, correction {c}, equals scipy', same(s.proportion_test(70, 300, 45, 300, c), st.chi2_contingency(t, correction=c)[1]))
        test('correction never larger than the difference', same(s.proportion_test(50, 101, 50, 100, True), 1.0))

        # regressions against statsmodels
        def reg(z, o, site='site_id', week='week', extra=''):
            need = ['female', 'score', 'source', 'repeat_applicant', 'recruiter_id', site, 'posting_id']
            f = z.dropna(subset=need)
            out = [smf.ols(f'{o} ~ ai', z).fit(cov_type='cluster', cov_kwds={'groups': pd.factorize(z.applicant_id)[0]}, use_t=True)]
            form = f'{o} ~ ai + female + score + repeat_applicant + C(source) + C({week}) + C(recruiter_id) + C({site}) + C(posting_id){extra}'
            for g in ('applicant_id', 'recruiter_id'):
                out.append(smf.ols(form, f).fit(cov_type='cluster', cov_kwds={'groups': pd.factorize(f[g])[0]}, use_t=True))
            return out, (z, f, f)

        def agree(v, place, z, o, **k):
            fits, data = reg(z, o, **k)
            ok = True
            for name, f, q in zip(('no controls', 'controls, by applicant', 'controls, by recruiter'), fits, data):
                g = lambda i: v[place, o, f'{name}: {i}']
                ok &= (same(g('b'), f.params['ai'], 1e-7) and same(g('se'), f.bse['ai'], 1e-7) and same(g('r2'), f.rsquared, 1e-7)
                       and g('n') == len(q) and same(g('mean'), q.loc[q.ai == 0, o].mean()) and g('stars') == s.stars(f.pvalues['ai']))
            return ok
        for o in rec.OUTCOMES:
            test(f'Table B.5, {o}: estimate, error, stars, mean, R2 and N equal statsmodels', agree(v, 'Table B.5', two, o))
        for o in rec.OUTCOMES[1:]:
            test(f'Table B.6, {o}: the same', agree(v, 'Table B.6', acc, o))
        test('stars at the three levels', [s.stars(p) for p in (.009, .011, .049, .051, .099, .101)] == ['***', '**', '**', '*', '*', ''])

        f = reg(acc, 'started')[0][2]
        z = acc.dropna(subset=['female', 'score'])
        mine = s.ols(z.started, z.ai, run.controls(z, {'site': 'site', 'walkin_score': 'zero'}), z.recruiter_id)
        test('p-value with few clusters equals statsmodels', abs(mine['p'] / f.pvalues['ai'] - 1) < 1e-6)

        # balance
        ok = True
        for part, z in (('full', x), ('walk-in', x[x.walk == 1]), ('remote', x[x.walk == 0])):
            g = {a: z[z.arm == a] for a in ('human', 'ai', 'choice')}
            for a, b in (('human', 'ai'), ('human', 'choice'), ('ai', 'choice')):
                tab = [[(g[q].source == 'referral').sum(), (g[q].source != 'referral').sum()] for q in (a, b)]
                ok &= same(v['Table B.4', f'{part}, referral', f'p {a} {b}'], st.chi2_contingency(tab, correction=True)[1])
                tab = [[(g[q].female == 1).sum(), (g[q].female == 0).sum()] for q in (a, b)]
                ok &= same(v['Table B.4', f'{part}, female', f'p {a} {b}'], st.chi2_contingency(tab, correction=True)[1])
                if part != 'walk-in':
                    w = st.ttest_ind(g[a].score.dropna(), g[b].score.dropna(), equal_var=False).pvalue
                    ok &= same(v['Table B.4', f'{part}, score', f'p {a} {b}'], w)
            ok &= same(v['Table B.4', f'{part}, digital_ad', 'mean choice'], (g['choice'].source == 'digital ad').mean())
        ok &= same(v['Table B.4', 'full, walk_in', 'mean ai'], x[x.arm == 'ai'].walk.mean())
        test('Table B.4: means and p-values equal a second calculation', ok)

        # separations and performance
        left = two[two.end_date.notna()]
        tab = pd.crosstab(left.arm, left.separation)
        test('separation reasons', same(v['Section 3.2', 'voluntary', 'share human'], (left[left.arm == 'human'].separation == 'voluntary').mean())
             and same(v['Section 3.2', 'voluntary', 'p'], st.chi2_contingency(tab, correction=True)[1]))
        w = m.merge(two[['application_id', 'ai']], on='application_id')
        ok = True
        for o in ('handle_time', 'quality', 'satisfaction'):
            z = w.dropna(subset=[o])
            for name, form in (('client', 'ai + C(client_id)'), ('client, month, tenure', 'ai + C(client_id) + C(month) + C(tenure_month)')):
                f = smf.ols(f'{o} ~ {form}', z).fit(cov_type='cluster', cov_kwds={'groups': pd.factorize(z.application_id)[0]}, use_t=True)
                ok &= all(same(v['Table 1', o, f'{name}: {i}'], u, 1e-7) for i, u in
                          (('b', f.params['ai']), ('se', f.bse['ai']), ('r2', f.rsquared), ('n', len(z)), ('mean', z[o].mean())))
        test('Table 1 equals statsmodels, Choice group left out', ok)

        # planted effects
        big, mm = make(60000, 5)
        vb, _ = go(tmp, big, mm)
        test('the planted effect on offers comes back', abs(vb['Table B.5', 'offer', 'controls, by applicant: b'] - 0.10) < 3.5 * vb['Table B.5', 'offer', 'controls, by applicant: se'])
        test('the planted effect on handle time comes back', abs(vb['Table 1', 'handle_time', 'client: b'] - 2) < 3.5 * vb['Table 1', 'handle_time', 'client: se'])
        none, mm = make(60000, 6, effect=0.0)
        vn, _ = go(tmp, none, mm)
        test('no planted effect, none found', abs(vn['Table B.5', 'offer', 'no controls: b']) < 3.5 * vn['Table B.5', 'offer', 'no controls: se'])

        # switches
        vs, _ = go(tmp, d, m, 'figure_test=corrected', 'table_test=plain')
        tab = pd.crosstab(two.arm, two.offer)
        test('switches of the two tests', same(vs['Figure 1', 'offer', 'p'], st.chi2_contingency(tab, correction=True)[1]) and
             same(vs['Table B.4', 'full, walk_in', 'p human ai'], st.chi2_contingency(pd.crosstab(two.arm, two.walk), correction=False)[1]))
        vs, _ = go(tmp, d, m, 'site=city', 'week=seven')
        two = two.assign(week7=(two.received - pd.Timestamp('2025-03-07')).dt.days // 7)
        test('switches of site and week', agree(vs, 'Table B.5', two, 'offer', site='city', week='week7'))
        vs, _ = go(tmp, d, m, 'walkin_score=flag')
        test('switch of the walk-in score', agree(vs, 'Table B.5', two, 'offer', extra=' + walk'))
        vs, _ = go(tmp, d, m, 'month=passed')
        stay = (two.end_date - two.start_date).dt.days
        test('switch of the end of a month', same(vs['Figure 1', 'employed_30', 'share ai'], ((two.started == 1) & ~(stay <= 30))[two.ai == 1].mean()))
        try:
            go(tmp, d, m, 'week=other')
            test('an unknown switch is refused', False)
        except SystemExit:
            test('an unknown switch is refused', True)

        # log and refusals
        test('starts without an accepted offer are counted', f"{((two.started == 1) & (two.accepted == 0)).sum()}\tstarted without" in log)
        write(tmp, d, m)
        b = rec.build(rec.read(f'{tmp}/applications.csv'), {'month': 'reached', 'week': 'calendar'}, [])
        k = ((b.started == 1) & b.end_date.isna() & ((pd.Timestamp('2025-08-01') - b.start_date).dt.days < 120)).sum()
        test('workers not observed for 120 days are counted', k > 0 and rec.too_recent(b, '2025-08-01') == k and rec.too_recent(b, '2026-01-31') == 0)
        test('missing controls are left out and counted', f"{two.female.isna().sum()}\tTable B.5: female missing" in log)
        bad = {'a repeated application': lambda x: x.__setitem__('application_id', 'a1'),
               'an unknown group': lambda x: x.loc.__setitem__((0, 'arm'), 'robot'),
               'an offer of 2': lambda x: x.loc.__setitem__((0, 'offer'), 2),
               'a missing column': lambda x: x.drop(columns='city', inplace=True),
               'an end before the start': lambda x: x.__setitem__('end_date', x.start_date - pd.Timedelta(1, 'D')),
               'a missing applicant': lambda x: x.__setitem__('applicant_id', None),
               'a reason for leaving without an end date': lambda x: x.__setitem__('separation', 'voluntary')}
        for k, f in bad.items():
            test(f'refused: {k}', refused(f, d, m, tmp))

        # nothing is left out in silence
        y = d.copy()
        y.loc[y.index[y.end_date.notna()][:40], 'separation'] = None
        k = y[y.application_id.isin(two.application_id)]
        _, lg = go(tmp, y, m)
        test('jobs that ended with no reason on record are counted',
             f'{(k.end_date.notna() & k.separation.isna()).sum()}\tSection 3.2: jobs that ended' in lg)
        test('performance rows outside the two groups are counted',
             f'{len(m)}\tTable 1: worker-months in the file' in lg and f'{len(w)}\tTable 1: worker-months of the two' in lg)
        vh, _ = go(tmp, d.assign(posting_id='job #' + d.posting_id), m.assign(client_id='#' + m.client_id))
        test('labels that hold a # change nothing', all(same(vh[i], v[i]) for i in
             (('Table B.5', 'offer', 'controls, by applicant: b'), ('Table 1', 'handle_time', 'client: b'), ('Table 1', 'handle_time', 'client: n'))))
        try:
            go(tmp, d, m.assign(client_id=m.client_id.where(m.index > 9)))
            test('refused: a performance row with no client', False)
        except ValueError:
            test('refused: a performance row with no client', True)

        # verdict
        row = lambda a, h: [('Figure 1', 'offer', 'share ai', a), ('Figure 1', 'offer', 'share human', h)]
        test('verdict: the printed shares pass, no effect and a reversed effect fail',
             run.verdict(row(.0973, .0870)).endswith('yes') and run.verdict(row(.0870, .0870)).endswith('no') and
             run.verdict(row(.0870, .0973)).endswith('no') and run.verdict(row(.0973, .0820)).endswith('no') and
             run.verdict(row(.0900, .0870)).endswith('no'))
        text = pd.read_csv(os.path.join(HERE, '..', 'inputs', 'printed_text.csv'))
        test('every printed value has a line in the results',
             set(printed_values.labels()) | set(zip(text.place, text.outcome, text.item)) <= set(v.index))
    bad = sum(not ok for _, ok in results)
    text = f'{len(results) - bad} passed, {bad} failed, on made-up files\n\n' + ''.join(f"{'passed' if ok else 'FAILED'}  {n}\n" for n, ok in results)
    if 'CODE' not in os.environ:
        open(os.path.join(HERE, 'RESULT.txt'), 'w').write(text)
    print(text)
    return bad


if __name__ == '__main__':
    sys.exit(1 if main() else 0)
