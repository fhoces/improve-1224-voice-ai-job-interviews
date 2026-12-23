"""The paper's statistics: the test of two proportions, Welch's t-test, least squares with clustered errors."""
import math
import numpy as np
from scipy import stats as st


def proportion_test(x1, n1, x2, n2, correction=False):
    """Two-sided p-value of the test of two proportions (pooled variance). correction: Yates, at most the difference."""
    p1, p2, p = x1 / n1, x2 / n2, (x1 + x2) / (n1 + n2)
    half = 0.5 * (1 / n1 + 1 / n2)
    gap = abs(p1 - p2)
    if correction:
        gap -= min(half, gap)
    se = math.sqrt(p * (1 - p) * (1 / n1 + 1 / n2))
    return float('nan') if se == 0 else 2 * st.norm.sf(gap / se)


def half_interval(x, n):
    """Half width of the 95 percent interval drawn in the figures."""
    p = x / n
    return st.norm.ppf(0.975) * math.sqrt(p * (1 - p) / n)


def t_test(a, b):
    return st.ttest_ind(a, b, equal_var=False).pvalue


def dummies(labels):
    """One column per label but the first."""
    codes = np.unique(np.asarray(labels).astype(str), return_inverse=True)[1]
    return np.eye(codes.max() + 1)[codes][:, 1:]


def ols(y, treated, controls, cluster):
    """Least squares of y on treated, a constant and controls. Error clustered, factor G/(G-1) x (N-1)/(N-K).

    K counts every coefficient that is identified. Returns estimate, error, p-value, R2, N."""
    y, treated = np.asarray(y, float), np.asarray(treated, float)
    n = len(y)
    z = np.column_stack([np.ones(n)] + list(controls))
    scale = np.abs(z).max(axis=0)
    z = z[:, scale > 0] / scale[scale > 0]
    both = np.column_stack([treated, y])
    beta, _, rank, _ = np.linalg.lstsq(z, both, rcond=1e-10)
    rest = both - z @ beta
    t, r = rest[:, 0], rest[:, 1]
    if t @ t < 1e-8 * n:
        raise ValueError('the treatment is not identified: it is a combination of the controls')
    b = (t @ r) / (t @ t)
    e = r - b * t
    groups = np.unique(np.asarray(cluster).astype(str), return_inverse=True)[1]
    g = groups.max() + 1
    score = np.bincount(groups, weights=t * e)
    k = rank + 1
    var = (score @ score) / (t @ t) ** 2 * g / (g - 1) * (n - 1) / (n - k)
    se = math.sqrt(var)
    r2 = 1 - (e @ e) / ((y - y.mean()) @ (y - y.mean()))
    return dict(b=b, se=se, p=2 * st.t.sf(abs(b / se), g - 1), r2=r2, n=n)


def stars(p):
    return '***' if p < 0.01 else '**' if p < 0.05 else '*' if p < 0.1 else ''
