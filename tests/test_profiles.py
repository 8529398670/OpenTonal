"""Profile-builder and clamp tests (no hardware, no simulator needed)."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from opentonal import PER_ARM_CEILING_LB, ProfileError, barbell_to_per_arm, build_profile
from opentonal.profiles import ResistanceMode


def test_basic_profile_encodes_base_weight():
    profile = build_profile(20.0)
    assert profile.base_tenths_lb == 200
    assert profile.peak_tenths_lb == 200
    assert len(profile.encode()) == 24


def test_barbell_halves_to_per_arm():
    assert barbell_to_per_arm(200.0) == 100.0


def test_eccentric_adds_modifier_within_ceiling():
    profile = build_profile(
        40.0, ResistanceMode.ECCENTRIC, intensity_percent=50.0, ceiling_lb=100.0
    )
    assert profile.base_tenths_lb == 400
    assert profile.modifier_02 == 200  # +50% of base
    assert profile.peak_tenths_lb == 600


def test_peak_clamp_rejects_over_ceiling():
    with pytest.raises(ProfileError, match="exceeds ceiling"):
        build_profile(
            90.0, ResistanceMode.CHAINS, intensity_percent=50.0, ceiling_lb=100.0
        )


def test_base_above_ceiling_rejected():
    with pytest.raises(ProfileError):
        build_profile(150.0, ceiling_lb=100.0)


def test_ceiling_never_exceeds_per_arm_cap():
    # Asking for a 500 lb ceiling is silently capped at the per-arm ceiling.
    with pytest.raises(ProfileError):
        build_profile(PER_ARM_CEILING_LB + 1, ceiling_lb=500.0)


def test_spotter_sets_flag():
    profile = build_profile(30.0, ResistanceMode.SPOTTER)
    assert profile.flags == 0x0040
