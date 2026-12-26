"""High-level resistance-profile builders with OpenTonal clamps.

These delegate to swolectl's ``ResistanceProfile`` (which encodes the verified
24-byte 0x0013 profile) and add two things on top:

1. A hard **peak clamp**: base + modifiers must not exceed a ceiling, defaulting
   to the per-arm ceiling. The ceiling you pass should usually come from the
   SafetyPolicy you intend to run with.
2. **Per-arm / barbell** bookkeeping: weight is per-arm on the hardware; a
   barbell number is twice the per-arm figure.

Only the modes the stock control surface exposes and the community verified are
offered here (basic, eccentric, chains, smart-flex, spotter, drop-set). The
ROM-curve modes 1-3 and 5-8 (see docs/ARCHITECTURE.md) are intentionally *not*
wrapped: their safety bounds are not established. Do not add them without
hardware validation and a confidence note, per swolectl's field-evidence rule.
"""

from __future__ import annotations

import sys
from pathlib import Path

_VENDOR = Path(__file__).resolve().parent.parent / "vendor" / "swolectl" / "src"
if _VENDOR.is_dir() and str(_VENDOR) not in sys.path:
    sys.path.insert(0, str(_VENDOR))

from swolectl.messages import ResistanceMode, ResistanceProfile  # noqa: E402

from .safety import PER_ARM_CEILING_LB

# Modes OpenTonal is willing to build. Mirrors swolectl's verified set.
SUPPORTED_MODES = frozenset(ResistanceMode)


class ProfileError(ValueError):
    """A requested profile is out of bounds or otherwise unsafe to build."""


def barbell_to_per_arm(barbell_lb: float) -> float:
    """Convert a combined/barbell weight to the per-arm weight the hardware wants."""
    if barbell_lb < 0:
        raise ProfileError("barbell weight must be non-negative")
    return barbell_lb / 2.0


def build_profile(
    pounds: float,
    mode: ResistanceMode = ResistanceMode.BASIC,
    *,
    intensity_percent: float = 25.0,
    ceiling_lb: float = PER_ARM_CEILING_LB,
) -> ResistanceProfile:
    """Build a per-arm resistance profile for ``mode`` with a peak clamp.

    ``pounds`` is the **per-arm** base weight. ``intensity_percent`` is the
    modifier size for the modes that take one (eccentric/chains/smart-flex);
    it is ignored for basic/spotter/drop-set. ``ceiling_lb`` caps the peak
    (base + modifiers) and is itself capped at the per-arm ceiling.

    Raises ``ProfileError`` if the resulting peak would exceed the ceiling.
    """
    if mode not in SUPPORTED_MODES:
        raise ProfileError(f"unsupported mode: {mode!r}")
    ceiling = min(float(ceiling_lb), PER_ARM_CEILING_LB)
    if not 0.0 < pounds <= ceiling:
        raise ProfileError(f"base {pounds} lb must be within (0, {ceiling}]")

    try:
        profile = ResistanceProfile.for_mode(
            pounds, mode, intensity_percent=intensity_percent
        )
    except ValueError as exc:  # swolectl's own intensity/range checks
        raise ProfileError(str(exc)) from exc

    peak_lb = profile.peak_tenths_lb / 10.0
    if peak_lb > ceiling:
        raise ProfileError(
            f"peak load {peak_lb:.1f} lb exceeds ceiling {ceiling:.1f} lb "
            f"(base {pounds:.1f} + {intensity_percent:g}% {mode.value})"
        )
    return profile
