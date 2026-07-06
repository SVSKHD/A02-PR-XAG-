"""silver-only-boot — the single Config-building choke point for this repo.

This is the standalone SILVER fork: it must ONLY ever boot the XAGUSD silver
configuration. A PROFILE is a plain dict of Config dataclass-field overrides.
Only 'silver' (config_profiles/silver.py) exists; the Config dataclass defaults
stay byte-identical to baseline-master-7e6384d (the XS-1 sync surface for porting
future gold-repo fixes) and silver values load ONLY via this overlay.

Loader rules (validator-grade, fail LOUDLY, BEFORE any MT5 init):
  * Any profile other than 'silver' requested by flag, env (AUREON_PROFILE), or
    code HARD-ABORTS: a plain one-line message to stderr + a non-zero exit. There
    is no gold profile in this repo and no path may load one.
  * Every silver PROFILE key must be a real Config dataclass field — an unknown
    key aborts with the full list of offenders (a typo'd override silently doing
    nothing is exactly the class of bug this exists to prevent).
"""
import dataclasses
import os
import sys

from config import Config

PROFILES = ('silver',)

# Non-zero, distinct exit code for a non-silver profile request (kept clear of the
# feed self-restart code 42 and the live_trader boot-guard code 3).
PROFILE_ABORT_EXIT_CODE = 78


def _abort(msg):
    """HARD-ABORT before any MT5 init: one plain line to stderr, exit non-zero.
    This repo boots the XAGUSD silver configuration ONLY."""
    sys.stderr.write(f"FATAL: {msg}\n")
    raise SystemExit(PROFILE_ABORT_EXIT_CODE)


def load_profile(name=None):
    """Return a COPY of the SILVER PROFILE dict. Any non-silver request — by the
    explicit `name`, by the AUREON_PROFILE env var, or by omission that resolves
    to something other than silver — hard-aborts (exit non-zero) BEFORE MT5 init.
    `name=None` resolves to env AUREON_PROFILE, else the sole default 'silver'."""
    env = os.environ.get('AUREON_PROFILE')
    if name is not None:
        requested = name
    elif env is not None:
        requested = env
    else:
        requested = 'silver'
    # env guard: a non-silver env request aborts even when code asked for silver.
    if env is not None and str(env).strip().lower() != 'silver':
        _abort(f"non-silver profile requested via AUREON_PROFILE={env!r} — "
               f"this repo boots the XAGUSD silver configuration only")
    if str(requested).strip().lower() != 'silver':
        _abort(f"non-silver profile {name!r} requested — "
               f"this repo boots the XAGUSD silver configuration only")
    from config_profiles.silver import PROFILE
    return dict(PROFILE)


def build_config(profile='silver'):
    """cfg = Config(**SILVER_PROFILE). Rejects any non-silver profile (hard-abort,
    via load_profile) and any override key that is not a real Config field
    (ValueError): every override must be a real Config field."""
    overrides = load_profile(profile)
    known = {f.name for f in dataclasses.fields(Config)}
    unknown = sorted(set(overrides) - known)
    if unknown:
        raise ValueError(
            f"profile {profile!r} has {len(unknown)} unknown Config key(s): "
            f"{unknown} — fix the profile (or add the field to config.Config); "
            f"a silently-ignored override is forbidden.")
    return Config(**overrides)
