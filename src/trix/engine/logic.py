"""Strong Kleene logic on arrays: 0 = false, 0.5 = unknown, 1 = true."""
import numpy as np

U = 0.5


def b(x):
    """Binary finding with NaN for 'not obtained' -> Kleene value."""
    x = np.asarray(x, float)
    return np.where(np.isnan(x), U, (x > 0.5).astype(float))


def cmp(x, op, t):
    x = np.asarray(x, float)
    with np.errstate(invalid="ignore"):
        r = {"<": x < t, "<=": x <= t, ">": x > t, ">=": x >= t, "==": x == t}[op]
    return np.where(np.isnan(x), U, r.astype(float))


def AND(*a):
    return np.minimum.reduce(a)


def OR(*a):
    return np.maximum.reduce(a)


def NOT(a):
    return 1.0 - a
