"""Rational enclosures of the normalized problem. No BLAS or float norms."""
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


def reference(p, d, candidate, certificate, precisions=(24, 48, 96)):
    """Decimal fixed point from centroid; certify independently of iteration error."""
    from decimal import Decimal as D, localcontext

    points, delta = exact(p), Q(float(d))
    target = exact([candidate])[0]
    for digits in precisions:
        with localcontext() as ctx:
            ctx.prec = digits
            rows = [list(map(D.from_float, map(float, row))) for row in p]
            threshold = D.from_float(float(d))
            z = [sum(col)/5 for col in zip(*rows)]
            for step in range(1, 4097):
                weights = []
                for row in rows:
                    distance = sum((a-b)**2 for a, b in zip(row, z)).sqrt()
                    weights.append(threshold/max(threshold, distance))
                new = [sum(w*x for w, x in zip(weights, col))/sum(weights)
                       for col in zip(*rows)]
                change = max(abs(a-b) for a, b in zip(new, z))
                z = new
                if change <= D(10)**(3-digits):
                    break
            # Any trial point gives a global lower bound via convexity.
            trial = bounds(points, delta, list(map(Q, z)), 4*digits)
            test = bounds(points, delta, target, 4*digits)
            if trial is None or test is None:
                continue
            lower = trial[0] - trial[2]*trial[4]
            error = test[1] - lower
            if 0 <= error <= certificate["gap"] and trial[1]-lower <= Q(1, 1 << 110):
                return digits, step, z, lower, trial[1], error
    raise ArithmeticError("indeterminate reference precision")
