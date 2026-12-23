"""Read the firm's records and build the sample and the outcomes of Section 3."""
import numpy as np
import pandas as pd

COLUMNS = ['application_id', 'applicant_id', 'received', 'mode', 'arm', 'recruiter_id', 'site_id', 'city', 'posting_id',
           'female', 'source', 'engagement_score', 'repeat_applicant', 'offer', 'accepted', 'start_date', 'end_date',
           'separation']
FIRST, LAST = '2025-03-07', '2025-06-07'
HORIZONS = {'employed_30': 30, 'employed_60': 60, 'employed_90': 90, 'employed_120': 120}
OUTCOMES = ['offer', 'started'] + list(HORIZONS)


def allowed(d, column, values, blank=False):
    bad = ~d[column].isin(values) & ~(d[column].isna() if blank else False)
    if bad.any():
        raise ValueError(f'{column}: {bad.sum()} rows hold a value other than {sorted(values)}')


def load(path, text):
    """A csv file, its columns named in text kept as text. Only a first line that starts with # is a comment."""
    with open(path) as f:
        note = f.readline().startswith('#')
    return pd.read_csv(path, dtype={c: str for c in text}, skiprows=int(note))


def read(path):
    d = load(path, [c for c in COLUMNS if c.endswith('_id')])
    missing = [c for c in COLUMNS if c not in d]
    if missing:
        raise ValueError(f'missing columns: {missing}')
    if d.application_id.isna().any() or d.application_id.duplicated().any():
        raise ValueError('application_id must be filled and appear once')
    allowed(d, 'arm', {'human', 'ai', 'choice'}, blank=True)
    allowed(d, 'mode', {'walk-in', 'remote'})
    for c in ('offer', 'accepted'):
        allowed(d, c, {0, 1})
    for c in ('female', 'repeat_applicant'):
        allowed(d, c, {0, 1}, blank=True)
    allowed(d, 'separation', {'voluntary', 'involuntary'}, blank=True)
    for c in ('received', 'start_date', 'end_date'):
        d[c] = pd.to_datetime(d[c]).dt.normalize()
    if (d.end_date < d.start_date).any() or (d.end_date.notna() & d.start_date.isna()).any():
        raise ValueError('an end date without a start date, or before it')
    if (d.separation.notna() & d.end_date.isna()).any():
        raise ValueError('separation: a reason for leaving without an end date')
    if d.applicant_id.isna().any() and d.loc[d.arm.notna(), 'applicant_id'].isna().any():
        raise ValueError('applicant_id must be filled: the errors are clustered by applicant')
    return d


def build(d, sw, log):
    """Applications received in the experiment and invited to an interview (that is, randomized), with the outcomes."""
    inside = d.received.between(FIRST, LAST)
    log.append(('applications in the file', len(d)))
    d = d[inside].copy()
    log.append((f'received from {FIRST} to {LAST}', len(d)))
    d = d[d.arm.notna()].copy()
    log.append(('invited and randomized', len(d)))
    d['started'] = d.start_date.notna().astype(int)
    days = (d.end_date - d.start_date).dt.days
    for name, h in HORIZONS.items():
        stayed = days >= h if sw['month'] == 'reached' else days > h
        d[name] = (d.started.eq(1) & (d.end_date.isna() | stayed)).astype(int)
    first = pd.Timestamp(FIRST)
    if sw['week'] == 'calendar':
        d['week'] = d.received.dt.to_period('W-SUN').astype(str)
    else:
        d['week'] = (d.received - first).dt.days // 7
    d['walk_in'] = d['mode'].eq('walk-in').astype(int)
    d['no_score'] = (d.walk_in.eq(1) & d.engagement_score.isna()).astype(int)
    d['score'] = d.engagement_score.mask(d.no_score.eq(1), 0.0)
    return d


def too_recent(d, until):
    """Workers still employed whose 120 days were not over when the records were drawn."""
    open_ = d.started.eq(1) & d.end_date.isna()
    return int((open_ & ((pd.Timestamp(until) - d.start_date).dt.days < 120)).sum())
