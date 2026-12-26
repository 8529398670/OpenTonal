"""OpenTonal: a thin, safety-first control layer built on top of swolectl.

swolectl (vendored under ``vendor/swolectl``, AGPL-3.0) speaks the Tonal 1
motor-controller board's USB CDC ACM protocol directly. OpenTonal does not
re-implement that protocol. It adds:

- `safety`:   conservative, opt-in `SafetyPolicy` presets (low ceilings for
              bench work; an explicit per-arm cap) built on swolectl's own
              fail-closed policy.
- `profiles`: high-level resistance-profile builders (basic, eccentric, chains,
              smart-flex, spotter, drop-set) that delegate to swolectl and add
              an OpenTonal peak clamp plus per-arm / barbell conversion.
- `simulator`: a hardware-free fake controller so the layer can be developed
              and tested with no Tonal attached.

NOTHING here has been validated against physical hardware. Read docs/SAFETY.md
before connecting any of this to a machine. Because OpenTonal imports swolectl,
distributing OpenTonal makes it subject to swolectl's AGPL-3.0 terms.
"""

from __future__ import annotations

from .profiles import (
    PER_ARM_CEILING_LB,
    ProfileError,
    barbell_to_per_arm,
    build_profile,
)
from .safety import DEFAULT_BENCH_CEILING_LB, bench_policy, enabled_policy

__all__ = [
    "DEFAULT_BENCH_CEILING_LB",
    "PER_ARM_CEILING_LB",
    "ProfileError",
    "barbell_to_per_arm",
    "bench_policy",
    "build_profile",
    "enabled_policy",
]
