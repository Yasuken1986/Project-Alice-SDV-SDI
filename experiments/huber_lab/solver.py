"""Synthetic stereo Huber laboratory; no audio I/O."""
import numpy as np
from bounds import Q, bounds, certify, exact

EPS = np.finfo(np.float64).eps
TAU = 64 * EPS
MODES = ("original", "continue", "newton", "gradient")


def update(p, d, z):
    r = p - z
    w = d / np.maximum(d, np.hypot(r[..., 0], r[..., 1]))
    return np.sum(w[..., None]*p, axis=0) / np.sum(w, axis=0)[:, None]


def derivatives(p, d, z):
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


def direction(g, h):
    scale = np.max(abs(h))
    if not scale:
        return None
    a = h/scale
    eig = np.linalg.eigvalsh(a)
    if eig[0] <= np.sqrt(EPS/2)*eig[1]:
        return None
    try:
        l = np.linalg.cholesky(a)
        q = np.linalg.solve(l.T, np.linalg.solve(l, -g/scale))
    except np.linalg.LinAlgError:
        return None
    error = np.max(abs(h@q+g))
    if (np.isfinite(q).all() and g@q < 0 and
            error <= np.sqrt(EPS/2)*(np.max(abs(h)@abs(q))+np.max(abs(g)))):
        return q
    return None


def rescue(p, d, base, mode, stats, steps, evaluations):
    z = base.copy()
    points, delta = exact(p), Q(float(d))

    def count():
        if stats["evals"] >= evaluations:
            raise ArithmeticError("evaluation budget")
        stats["evals"] += 1

    for k in range(steps+1):
        stats["steps"] = k
        count()
        nxt = update(p[:, None], d, z)[0]
        residual = np.max(abs(nxt-z))
        if residual <= TAU:
            proof = certify(p, d, base, z, TAU)
            if proof:
                stats.update(residual=float(residual), proof=proof, center=z)
                return z
        if k == steps:
            raise ArithmeticError("step budget")
        if mode == "continue":
            z = nxt
            continue
        g, h = derivatives(p, d, z)
        if not np.isfinite(g).all() or not np.isfinite(h).all():
            raise ArithmeticError("nonfinite derivatives")
        q = direction(g, h) if mode == "newton" else None
        anchor = bounds(points, delta, exact([z])[0], 160)[0]
        accepted = False
        for step in (q, -g/5):
            if step is None or not g@step < 0:
                continue
            if step is not q:
                stats["gradient"] += 1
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


def solve(data, mode="newton", steps=512, evaluations=1024, records=None):
    x = np.asarray(data, dtype=np.float64)
    if (mode not in MODES or x.ndim != 3 or x.shape[::2] != (5, 2)
            or not x.shape[1] or not np.isfinite(x).all()
            or steps < 0 or evaluations < 0):
        raise ValueError("invalid laboratory input")
    a = np.max(abs(x), axis=(0, 2))
    a[a == 0] = 1
    y = x / a[None, :, None]
    origin = np.median(y, axis=0)
    centered = y-origin
    s = np.max(abs(centered), axis=(0, 2))
    ids = np.flatnonzero(s)
    out = x[0].copy()
    if not ids.size:
        return out
    p = centered[:, ids]/s[ids, None]
    d = np.maximum(np.median(np.hypot(p[..., 0], p[..., 1]), axis=0), EPS)
    z = np.zeros((len(ids), 2))
    work = 0
    for _ in range(256):
        work += len(ids)
        new = update(p, d, z)
        changes = np.max(abs(new-z), axis=1)
        done = changes <= TAU
        i = ids[done]
        out[i] = (origin[i]+new[done]*s[i, None])*a[i, None]
        keep = ~done
        ids, p, d, z = ids[keep], p[:, keep], d[keep], new[keep]
        if not ids.size:
            break
    if records is not None:
        records.update(work=work, pending={})
    last = changes[keep]
    failures = []
    for j, i in enumerate(ids):
        stats = dict(steps=0, evals=0, gradient=0, last=float(last[j]))
        if records is not None:
            records["pending"][int(i)] = stats
        try:
            if mode == "original":
                raise ArithmeticError("256 iterations exhausted")
            center = rescue(p[:, j], d[j], z[j], mode, stats, steps, evaluations)
            stats.update(points=p[:, j].copy(), delta=d[j])
            out[i] = (origin[i]+center*s[i])*a[i]
        except ArithmeticError as exc:
            stats["error"] = str(exc)
            failures.append((int(i), str(exc)))
    if failures:
        raise ArithmeticError(failures)
    if not np.isfinite(out).all():
        raise ArithmeticError("nonfinite restoration")
    return out
