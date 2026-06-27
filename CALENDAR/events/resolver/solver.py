"""Root-finding for event boundaries — bracket expansion + bisection only."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Callable

from COSMOLOGY.utils.constants import SECONDS_PER_DAY


class BracketError(RuntimeError):
    """Could not bracket a root in the search direction."""


@dataclass(frozen=True)
class SolveResult:
    mayan_atomic_s: float
    residual: float
    iterations: int


def bisection(
    f: Callable[[float], float],
    a: float,
    b: float,
    *,
    tol: float = 1e-6,
    max_iter: int = 80,
) -> SolveResult:
    fa, fb = f(a), f(b)
    if fa == 0.0:
        return SolveResult(a, fa, 0)
    if fb == 0.0:
        return SolveResult(b, fb, 0)
    if fa * fb > 0.0:
        raise BracketError("Endpoints have same sign — not bracketed")

    lo, hi = a, b
    flo, fhi = fa, fb
    it = 0
    for it in range(1, max_iter + 1):
        mid = 0.5 * (lo + hi)
        fm = f(mid)
        if abs(fm) < tol or (hi - lo) < tol:
            return SolveResult(mid, fm, it)
        if flo * fm <= 0.0:
            hi, fhi = mid, fm
        else:
            lo, flo = mid, fm
    mid = 0.5 * (lo + hi)
    return SolveResult(mid, f(mid), max_iter)


def bracket_root(
    f: Callable[[float], float],
    t_start: float,
    *,
    direction: float = 1.0,
    initial_step_s: float = SECONDS_PER_DAY,
    max_expand: int = 48,
    max_step_s: float = 400.0 * SECONDS_PER_DAY,
) -> tuple[float, float]:
    """
    Expand step geometrically until f changes sign.
    Not a timeline scan — adaptive bracketing for root isolation.
    """
    if direction == 0.0:
        raise ValueError("direction must be non-zero")
    sign = 1.0 if direction > 0 else -1.0
    a = t_start
    fa = f(a)
    step = initial_step_s

    for _ in range(max_expand):
        b = a + sign * step
        fb = f(b)
        if fa == 0.0:
            return a, a
        if fb == 0.0:
            return b, b
        if fa * fb < 0.0:
            return (a, b) if a < b else (b, a)
        a, fa = b, fb
        step = min(step * 1.6, max_step_s)

    raise BracketError(
        f"Failed to bracket root from t={t_start} direction={direction}"
    )


def solve_root(
    f: Callable[[float], float],
    t_start: float,
    *,
    direction: float = 1.0,
    initial_step_s: float = SECONDS_PER_DAY,
) -> SolveResult:
    lo, hi = bracket_root(
        f,
        t_start,
        direction=direction,
        initial_step_s=initial_step_s,
    )
    if math.isclose(lo, hi, abs_tol=1e-9):
        return SolveResult(lo, f(lo), 0)
    return bisection(f, lo, hi)
