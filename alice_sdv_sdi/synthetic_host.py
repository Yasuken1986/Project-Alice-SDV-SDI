"""Trusted startup for the synthetic host. Operation requests cannot configure it."""
from dataclasses import dataclass
from pathlib import Path

from .synthetic_trust_boundary import SyntheticTrustBoundary


@dataclass(frozen=True, slots=True)
class HostSettings:
    """Deployment inputs. The pin is supplied independently of the snapshot file."""

    snapshot_path: Path
    pinned_sha256: str
    secret_dir: Path


def start_synthetic_host(settings: HostSettings):
    """Load a snapshot once at startup and return only the operation handler.

    The service owner supplies settings from trusted deployment configuration.
    Never construct settings from a request. H6 verifies the pin and key files.
    An unreadable snapshot prevents startup; restart to reload configuration.
    """
    if type(settings) is not HostSettings:
        raise TypeError("expected trusted HostSettings at startup")
    boundary = SyntheticTrustBoundary(snapshot=settings.snapshot_path.read_bytes(),
                                      pinned_sha256=settings.pinned_sha256,
                                      secret_dir=settings.secret_dir)
    return boundary.check
