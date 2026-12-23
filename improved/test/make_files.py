"""Made-up files, for the tests only. No number from them means anything."""
import numpy as np
import pandas as pd

NOTE = '# MADE UP, FOR EXECUTION ONLY\n'


def make(n=6000, seed=1, effect=0.10):
    g = np.random.default_rng(seed)
    d = pd.DataFrame({'application_id': [f'a{i}' for i in range(n)]})
    d['applicant_id'] = [f'p{i}' for i in g.integers(0, int(n * 0.8), n)]
    d['received'] = pd.Timestamp('2025-03-01') + pd.to_timedelta(g.integers(0, 106, n), 'D')
    d['mode'] = np.where(g.random(n) < 0.3, 'walk-in', 'remote')
    d['arm'] = g.choice(['ai', 'human', 'choice'], n, p=[0.5, 0.3, 0.2])
    d.loc[g.random(n) < 0.05, 'arm'] = None
    d['recruiter_id'] = [f'r{i}' for i in g.integers(0, 15, n)]
    site = g.integers(0, 6, n)
    d['site_id'] = [f's{i}' for i in site]
    d['city'] = [f'c{i // 2}' for i in site]
    d['posting_id'] = [f'j{i}' for i in g.integers(0, 8, n)]
    d['female'] = (g.random(n) < 0.6).astype(float)
    d.loc[g.random(n) < 0.01, 'female'] = np.nan
    d['source'] = g.choice(['referral', 'digital ad', 'other'], n, p=[0.2, 0.6, 0.2])
    walk = d['mode'].eq('walk-in')
    d['engagement_score'] = np.where(walk, np.nan, g.normal(50, 10, n).round(1))
    d.loc[~walk & (g.random(n) < 0.02), 'engagement_score'] = np.nan
    d['repeat_applicant'] = d.applicant_id.duplicated(keep=False).astype(int)
    rec = d.recruiter_id.str[1:].astype(int)
    p = 0.2 + effect * d.arm.eq('ai') + 0.15 * walk + 0.01 * rec + 0.04 * (d.female.eq(1)) + 0.02 * site
    d['offer'] = (g.random(n) < p).astype(int)
    d['accepted'] = (d.offer.eq(1) & (g.random(n) < 0.9)).astype(int)
    start = (d.accepted.eq(1) & (g.random(n) < 0.75)) | (d.offer.eq(1) & (g.random(n) < 0.02))
    d['start_date'] = (d.received + pd.to_timedelta(g.integers(5, 40, n), 'D')).where(start)
    spell = pd.Series(pd.to_timedelta(g.choice([0, 10, 29, 30, 31, 59, 60, 61, 90, 91, 119, 120, 121, 150], n), 'D'))
    d['end_date'] = (d.start_date + spell).where(start & (g.random(n) < 0.6))
    d['separation'] = pd.Series(g.choice(['voluntary', 'involuntary'], n)).where(d.end_date.notna())
    w = d[start & d.arm.notna()].sample(frac=0.6, random_state=seed)
    m = w[['application_id', 'arm']].merge(pd.DataFrame({'tenure_month': range(1, 5)}), how='cross')
    m['month'] = [f'2025-{x:02d}' for x in m.tenure_month + np.repeat(g.integers(4, 7, len(w)), 4)]
    m['client_id'] = [f"k{int(a[1:]) % 5}" for a in m.application_id]
    k = m.client_id.str[1:].astype(int)
    m['handle_time'] = 20 + k + 2.0 * m.arm.eq('ai') + g.normal(0, 3, len(m))
    m['quality'] = pd.Series(85 + k + g.normal(0, 5, len(m))).where(g.random(len(m)) < 0.6)
    m['satisfaction'] = pd.Series(65 - k + g.normal(0, 9, len(m))).where(g.random(len(m)) < 0.5)
    return d, m.drop(columns='arm')


def write(folder, d, m):
    for name, x in (('applications.csv', d), ('performance.csv', m)):
        with open(f'{folder}/{name}', 'w') as f:
            f.write(NOTE)
            x.to_csv(f, index=False)
