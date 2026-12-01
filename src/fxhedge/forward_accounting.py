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
