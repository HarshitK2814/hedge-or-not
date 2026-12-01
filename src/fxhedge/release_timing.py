"""Align explicitly timestamped releases to decisions; no inferred vendor availability.

All timestamps must be timezone aware. Each row is a published observation or revision;
release time must reflect the actual source used, not its observation date.
"""
import pandas as pd


def available_at_decisions(releases, decisions, extra_delay="0s"):
    """Return latest observation then latest known revision, with provenance.

    releases columns: observation_time, available_time, value, source. A release
    must contain the vintage actually known at available_time. Additional delay is
    a sensitivity assumption, not evidence of publication. Missing history stays missing.
    """
    required = {"observation_time", "available_time", "value", "source"}
    if not required.issubset(releases.columns):
        raise ValueError("release rows require observation_time, available_time, value and source")
    r = releases.copy()
    for name in ("observation_time", "available_time"):
        if not isinstance(r[name].dtype, pd.DatetimeTZDtype) or r[name].isna().any():
            raise ValueError(f"{name} must be timezone-aware and complete")
        r[name] = r[name].dt.tz_convert("UTC")
    d = pd.DatetimeIndex(decisions)
    if d.tz is None or d.hasnans:
        raise ValueError("decisions must be timezone-aware and complete")
    delay = pd.Timedelta(extra_delay)
    if pd.isna(delay) or delay < pd.Timedelta(0):
        raise ValueError("delay must be nonnegative")
    if (r.available_time < r.observation_time).any() or r.source.isna().any():
        raise ValueError("invalid release provenance")
    if r.duplicated(["observation_time", "available_time"]).any():
        raise ValueError("ambiguous release revision")
    r["effective_time"] = r.available_time + delay
    rows = []
    for decision in d.tz_convert("UTC"):
        known = r[(r.effective_time <= decision) & (r.observation_time <= decision)]
        if known.empty:
            rows.append({})
        else:
            rows.append(known.sort_values(["observation_time", "available_time"]).iloc[-1].to_dict())
    return pd.DataFrame(rows, index=d).reindex(columns=["observation_time", "available_time", "effective_time", "value", "source"])


def release_lag_stress(releases, decisions, delays=("0s", "1D", "7D")):
    """Return provenance and values under each assumed extra delay, without filling gaps."""
    frames = {str(delay): available_at_decisions(releases, decisions, delay) for delay in delays}
    if len(frames) != len(delays):
        raise ValueError("duplicate delay labels")
    return pd.concat(frames, names=["extra_delay", "decision_time"])
