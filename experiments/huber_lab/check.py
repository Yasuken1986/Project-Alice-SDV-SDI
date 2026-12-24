"""Independent regression fixtures. Run as a standalone script."""
import numpy as np
from bounds import reference, certify
from solver import solve, TAU, direction, derivatives, EPS

FRAME = np.array([(0.5, 2.375), (0.25, -2.875), (-0.25, 2.5),
                  (0.25, -2.875), (-128, -0.3125)])[:, None, :] / 128


def reject(fn, *args, **kw):
    try:
        fn(*args, **kw)
    except (ArithmeticError, ValueError) as exc:
        return str(exc)
    raise AssertionError("accepted invalid case")


def published():
    log = {}
    assert "256 iterations" in reject(solve, FRAME, "original", records=log)
    assert log["work"] == 256
    print("original", log)
    print("rescued", solve(FRAME, records=log))
    r = log["pending"][0]
    proof = r["proof"]
    print("steps, evals, residual", r["steps"], r["evals"], r["residual"])
    print("gradient, limit, gap, decrease lower", float(proof["gradient"]),
          float(proof["limit"]), float(proof["gap"]),
          float(proof["before"][0]-proof["after"][1]))
    args = r["points"], r["delta"], r["center"], proof
    digits, steps, center, lo, hi, gap = reference(*args)
    print("reference", digits, steps, center, float(hi-lo), float(gap))
    assert "indeterminate" in reject(reference, *args, precisions=(12,))



def same(a, b):
    assert a.shape == b.shape and a.dtype == b.dtype == np.float64
    assert a.tobytes() == b.tobytes()
    mix = np.array([.25, -.125])
    assert (mix-a).astype("<f4").tobytes() == (mix-b).astype("<f4").tobytes()


def regression():
    x = np.random.default_rng(31).standard_t(2, size=(5, 4099, 2))
    x[:, 0] = 0
    x[:, 1] = [(2, -3)] * 3 + [(10, 12), (-7, 0)]
    control = solve(x, "original")
    log = {}
    same(control, solve(x, records=log))
    assert not log["pending"]
    mixed = np.concatenate([x[:, :13], FRAME, x[:, 13:], FRAME], axis=1)
    out = solve(mixed, records=log)
    assert list(log["pending"]) == [13, 4100]
    same(control, np.delete(out, [13, 4100], axis=0))
    for size in (1, 17, 257, 4096):
        same(out, np.concatenate([solve(mixed[:, j:j+size])
                                  for j in range(0, len(out), size)]))
    same(out, solve(mixed[:, ::-1])[::-1])
    print("binary regression 4099; partitions and reverse 4101")


def geometry():
    for v in (0., 1., 2.**-1074):
        same(solve(np.full((5, 1, 2), v)), np.full((1, 2), v))
    x = np.array([[-1., 0], [-.5, 0], [0, 0], [.5, 0], [1, 0]])[:, None]
    same(solve(x), np.zeros((1, 2)))
    x[-1, 0, 1] = EPS
    assert np.isfinite(solve(x)).all()
    x[:4] = 0
    assert np.max(abs(solve(x))) <= EPS
    same(solve(FRAME[:, :, ::-1])[:, ::-1], solve(FRAME))
    same(solve(FRAME*2.**-900), solve(FRAME)*2.**-900)
    for value in (np.nan, np.inf, -np.inf):
        bad = FRAME.copy()
        bad[1, 0, 0] = value
        reject(solve, bad)
    for key in ("steps", "evaluations"):
        assert "budget" in reject(solve, FRAME, **{key: 0})
    for distance in (0., np.nextafter(1., 0.), 1., np.nextafter(1., 2.)):
        p = np.array([[distance, 0.]]*5)
        g, h = derivatives(p, 1., np.zeros(2))
        assert g[0] == -5*min(distance, 1.)
        assert h[0, 0] == (5 if distance <= 1 else 0)
    for minor in (0., EPS):
        assert direction(np.ones(2), np.diag([minor, 1.])) is None
    assert certify(p, 1., np.zeros(2), np.zeros(2), TAU) is None
    print("geometry, rejection and budgets OK")


def neighbors():
    cases = []
    for i, j in np.ndindex(5, 2):
        for sign in (-np.inf, np.inf):
            x = FRAME.copy()
            x[i, 0, j] = np.nextafter(x[i, 0, j], sign)
            cases.append(x)
    control = FRAME.copy()
    control[-1, 0, 0] = -8/128
    cases.append(control)
    log = {}
    solve(np.concatenate(cases, axis=1), records=log)
    assert 20 not in log["pending"]
    for r in log["pending"].values():
        reference(r["points"], r["delta"], r["center"], r["proof"])
    print("neighbors and control", len(cases), "certified rescues", len(log["pending"]))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    published()
    neighbors()
    geometry()
    regression()
