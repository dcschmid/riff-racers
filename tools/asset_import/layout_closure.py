"""Pose closure for generated lap layouts.

A lap spec exposes a few free parameters (a straight length, a second straight, a final arc angle). The solver
finds values so the built path ends exactly on node 1 AND with node 1's heading, so the finish line has no
kink (position-only closure leaves a visible corner at the line). Parameters are metres or degrees; the
residual is (dx, dz, heading error) so the Jacobian is 3x3 and solved directly.
"""
import math


def wrap(angle):
    return (angle + math.pi) % (2 * math.pi) - math.pi


def _solve3(a, b):
    """Gaussian elimination with partial pivoting for a 3x3 system."""
    m = [row[:] + [b[i]] for i, row in enumerate(a)]
    for col in range(3):
        pivot = max(range(col, 3), key=lambda r: abs(m[r][col]))
        if abs(m[pivot][col]) < 1e-12:
            raise ValueError('singular closure Jacobian: free parameters are dependent')
        m[col], m[pivot] = m[pivot], m[col]
        for r in range(3):
            if r != col:
                f = m[r][col] / m[col][col]
                for c in range(col, 4):
                    m[r][c] -= f * m[col][c]
    return [m[i][3] / m[i][i] for i in range(3)]


def residual(path, start):
    return [path.x - start[0], path.z - start[1], wrap(path.heading - start[2])]


def solve(build, guess, start, bounds, tolerance=1e-7, iterations=80):
    """build(params) -> Path; start = (x, z, heading radians); bounds = [(lo, hi)] * 3. Returns params."""
    params = list(guess)
    for _ in range(iterations):
        base = residual(build(params), start)
        if max(abs(base[0]), abs(base[1])) < tolerance and abs(base[2]) < tolerance * 1e-2:
            return params
        jacobian = [[0.0] * 3 for _ in range(3)]
        for k in range(3):
            step = 1e-3
            probe = params[:]
            probe[k] += step
            r = residual(build(probe), start)
            for row in range(3):
                jacobian[row][k] = (r[row] - base[row]) / step
        delta = _solve3(jacobian, [-v for v in base])
        scale = 1.0
        for k in range(3):                               # damp so no parameter jumps more than 40 units
            if abs(delta[k]) > 40:
                scale = min(scale, 40 / abs(delta[k]))
        for k in range(3):
            lo, hi = bounds[k]
            params[k] = min(hi, max(lo, params[k] + delta[k] * scale))
    final = residual(build(params), start)
    raise ValueError(f'lap closure did not converge: residual {final} params {params}')
