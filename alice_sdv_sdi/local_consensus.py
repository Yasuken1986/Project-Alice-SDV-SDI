"""Experimental stereo estimators for a block of five local contributions."""


def block_estimator(method):
    try:
        import numpy as np
    except ImportError as exc:
        raise ValueError(f"{method} requires NumPy (see mata/requirements.txt)") from exc

    if method not in ("median", "huber"):
        raise ValueError(f"unsupported robust method: {method}")

    def estimate(blocks):
        x = np.asarray(blocks, dtype=np.float64)
        if x.ndim != 3 or x.shape[0] != 5 or x.shape[1] == 0 or x.shape[2] != 2:
            raise ValueError("consensus expects five matching nonempty stereo blocks")
        if not np.isfinite(x).all():
            raise ValueError("non-finite consensus input")
        if method == "median":
            return np.median(x, axis=0)
        return _huber(np, x)

    return estimate


def _huber(np, x):
    # Use bounded coordinates for the solver; restore the input units at the end.
    amplitude = np.max(np.abs(x), axis=(0, 2))
    amplitude = np.where(amplitude == 0, 1.0, amplitude)
    scaled = x / amplitude[None, :, None]
    origin = np.median(scaled, axis=0)
    centered = scaled - origin
    spread = np.max(np.abs(centered), axis=(0, 2))
    active = np.flatnonzero(spread)
    result = x[0].copy()  # Identical estimates, including silence, need no solver.
    if not active.size:
        return result

    points = centered[:, active] / spread[active, None]
    radius = np.hypot(points[..., 0], points[..., 1])
    eps = np.finfo(np.float64).eps
    # Median radial deviation determines the quadratic core. The machine
    # precision floor handles a zero core without dropping any contribution.
    delta = np.maximum(np.median(radius, axis=0), eps)
    center = np.zeros((active.size, 2), dtype=np.float64)
    for _ in range(256):
        residual = points - center
        distance = np.hypot(residual[..., 0], residual[..., 1])
        weights = delta / np.maximum(delta, distance)
        updated = np.sum(weights[..., None] * points, axis=0) / np.sum(weights, axis=0)[:, None]
        done = np.max(np.abs(updated - center), axis=1) <= 64 * eps
        if done.any():
            solved = active[done]
            result[solved] = (origin[solved] + updated[done] * spread[solved, None]) * amplitude[solved, None]
        if done.all():
            return result
        pending = ~done
        active, center, points, delta = active[pending], updated[pending], points[:, pending], delta[pending]
    from ._huber_recovery import recover

    for j, index in enumerate(active):
        try:
            solution = recover(np, points[:, j], delta[j], center[j], 64 * eps)
            with np.errstate(over="raise", invalid="raise"):
                sample = (origin[index] + solution * spread[index]) * amplitude[index]
            if not np.isfinite(sample).all():
                raise ValueError("nonfinite restored sample")
        except (ValueError, FloatingPointError) as exc:
            raise ValueError(
                f"Huber consensus did not converge at frame {index} within block: {exc}"
            ) from exc
        result[index] = sample
    return result
