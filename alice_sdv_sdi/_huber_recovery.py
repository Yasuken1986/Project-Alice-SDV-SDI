"""Bounded recovery for local stereo Huber, ported from experiments/huber_lab."""
from fractions import Fraction as Q
from math import isqrt


def exact(points):
    return [tuple(Q(float(v)) for v in row) for row in points]


def bounds(points, delta, z, bits):
    """Outward dyadic sqrt; all remaining operations exact."""
    scale = 1 << bits
    low = high = weight = radius = Q(0)
    lo, hi = [Q(0)] * 2, [Q(0)] * 2
    for point in points:
        r = [a - b for a, b in zip(z, point, strict=True)]
        square = sum(x*x for x in r)
        radius = max(radius, sum(map(abs, r)))
        if square <= delta**2:
            low += square / 2
            high += square / 2
            wl = wh = Q(1)
        else:
            n = isqrt((square.numerator << (2*bits)) // square.denominator)
            if not n:
                return None
            a, b = Q(n, scale), Q(n+1, scale)
            low += delta * (a - delta/2)
            high += delta * (b - delta/2)
            wl, wh = delta/b, delta/a
        weight += wl
        for j, value in enumerate(r):
            left, right = sorted((value*wl, value*wh))
            lo[j] += left
            hi[j] += right
    grad = max(map(abs, lo+hi))
    return low, high, grad, weight, radius


def certify(p, d, base, candidate, tolerance, precisions=(128, 256, 512)):
    points, delta = exact(p), Q(float(d))
    start, end = exact([base, candidate])
    for bits in precisions:
        before = bounds(points, delta, start, bits)
        after = bounds(points, delta, end, bits)
        if before is None or after is None:
            continue
        low, high, grad, weight, radius = after
        limit = Q(float(tolerance)) * min(weight, 5*delta)
        if low > before[1]:
            return None
        if grad <= limit and (high <= before[0] or start == end):
            return dict(bits=bits, before=before[:2], after=(low, high),
                        gradient=grad, limit=limit, gap=grad*radius)
    return None


def update(np, p, d, z):
    r = p - z
    w = d / np.maximum(d, np.hypot(r[..., 0], r[..., 1]))
    return np.sum(w[..., None]*p, axis=0) / np.sum(w, axis=0)[:, None]


def derivatives(np, p, d, z):
    g = np.zeros(2)
    h = np.zeros((2, 2))
    for r in z-p:
        length = np.hypot(*r)
        if length <= d:
            g += r
            h += np.eye(2)
        else:
            u = r/length
            g += d*u
            h += (d/length)*np.outer([-u[1], u[0]], [-u[1], u[0]])
    return g, h


def direction(np, g, h, eps):
    scale = np.max(abs(h))
    if not scale:
        return None
    a = h/scale
    eig = np.linalg.eigvalsh(a)
    if eig[0] <= np.sqrt(eps/2)*eig[1]:
        return None
    try:
        l = np.linalg.cholesky(a)
        q = np.linalg.solve(l.T, np.linalg.solve(l, -g/scale))
    except np.linalg.LinAlgError:
        return None
    error = np.max(abs(h@q+g))
    if (np.isfinite(q).all() and g@q < 0 and
            error <= np.sqrt(eps/2)*(np.max(abs(h)@abs(q))+np.max(abs(g)))):
        return q
    return None


def _attempt(np, p, d, base, *, newton, tolerance, steps, evaluations):
    z = base.copy()
    points, delta = exact(p), Q(float(d))

    used = 0

    def count():
        nonlocal used
        if used >= evaluations:
            raise ArithmeticError("evaluation budget")
        used += 1

    for k in range(steps+1):
        count()
        nxt = update(np, p[:, None], d, z)[0]
        if not np.isfinite(nxt).all():
            raise ArithmeticError("nonfinite fixed-point update")
        residual = np.max(abs(nxt-z))
        if residual <= tolerance:
            proof = certify(p, d, base, z, tolerance)
            if proof:
                return z
        if k == steps:
            raise ArithmeticError("step budget")
        if not newton:
            z = nxt
            continue
        g, h = derivatives(np, p, d, z)
        if not np.isfinite(g).all() or not np.isfinite(h).all():
            raise ArithmeticError("nonfinite derivatives")
        q = direction(np, g, h, tolerance / 64)
        anchor = bounds(points, delta, exact([z])[0], 160)[0]
        accepted = False
        for step in (q, -g/5):
            if step is None or not g@step < 0:
                continue
            t = 1.
            while t:
                trial = z + t*step
                if np.array_equal(trial, z):
                    break
                if not np.isfinite(trial).all():
                    raise ArithmeticError("nonfinite trial")
                count()
                upper = bounds(points, delta, exact([trial])[0], 160)[1]
                if upper <= anchor + Q(float(g@step))*Q(t)/4:
                    accepted = True
                    z = trial
                    break
                t /= 2
            if accepted:
                break
        else:
            raise ArithmeticError("no verifiable descent")


# Each strategy gets its own bounded attempt from the final original center.
_MAX_STEPS = 512
_MAX_EVALUATIONS = 1024


def recover(np, points, delta, center, tolerance):
    failures = []
    for newton in (True, False):
        try:
            return _attempt(np, points, delta, center, newton=newton,
                            tolerance=tolerance, steps=_MAX_STEPS,
                            evaluations=_MAX_EVALUATIONS)
        except (ArithmeticError, np.linalg.LinAlgError) as exc:
            failures.append(str(exc))
    raise ValueError(f"Newton: {failures[0]}; Continue: {failures[1]}")
