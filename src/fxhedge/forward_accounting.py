"""Maturity cash flows for USD per foreign-unit quotes, simple ACT/365 rates.

Independent diagnostic for the existing daily linear carry proxy. No basis,
intermediate mark-to-market, costs, collateral or changing foreign notional.
"""
import numpy as np


def forward_cashflows(spot_start, spot_end, usd_rate, foreign_rate, days, hedge=1.):
    values = np.broadcast_arrays(*[np.asarray(x, dtype=float) for x in
                                 (spot_start, spot_end, usd_rate, foreign_rate, days, hedge)])
    s0, s1, rd, rf, d, h = values
    t = d / 365.
    if not all(np.isfinite(x).all() for x in values) or np.any(s0 <= 0) or np.any(s1 <= 0):
        raise ValueError('finite inputs and positive spot required')
    if np.any(d < 0) or np.any((h < 0) | (h > 1)) or np.any(1 + rf * t <= 0) or np.any(1 + rd * t <= 0):
        raise ValueError('invalid tenor, hedge or discount factor')
    strike = s0 * (1 + rd * t) / (1 + rf * t)
    spot_return = s1 / s0 - 1
    forward_points = strike / s0 - 1
    overlay = h * (strike - s1) / s0
    return dict(strike=strike, spot_return=spot_return, forward_points=forward_points,
                overlay=overlay, hedged=spot_return + overlay)


def synthetic_basis_cashflows(spot_start, spot_end, usd_rate, foreign_rate, days,
                              basis_bps, hedge=1., quote="usd_per_foreign"):
    """Fixed-notional maturity scenario; basis is annualized USD-forward premium.

    F = F_CIP * (1 + basis_bps/10000 * days/365). The inverse quote is
    foreign per USD and is converted before applying this same economic shock.
    This convention is a scenario, not a market basis quote or executable price.
    """
    if quote not in ("usd_per_foreign", "foreign_per_usd"):
        raise ValueError("unknown quote orientation")
    s0, s1 = np.broadcast_arrays(np.asarray(spot_start, dtype=float), np.asarray(spot_end, dtype=float))
    if not np.isfinite(s0).all() or not np.isfinite(s1).all() or np.any(s0 <= 0) or np.any(s1 <= 0):
        raise ValueError("positive finite spot required")
    if quote == "foreign_per_usd":
        s0, s1 = 1 / s0, 1 / s1
    base = forward_cashflows(s0, s1, usd_rate, foreign_rate, days, hedge)
    b = np.asarray(basis_bps, dtype=float)
    factor = 1 + b / 10000 * np.asarray(days, dtype=float) / 365
    if not np.isfinite(factor).all() or np.any(factor <= 0):
        raise ValueError("invalid basis scenario")
    strike = base["strike"] * factor
    overlay = np.asarray(hedge) * (strike - s1) / s0
    return {**base, "cip_strike": base["strike"], "strike": strike,
            "inverse_strike": 1 / strike, "forward_points": strike / s0 - 1,
            "overlay": overlay, "hedged": base["spot_return"] + overlay}
