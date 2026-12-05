"""Compute the environmental comparator independently of JOS-3."""
from functools import lru_cache

from pythermalcomfort.models import utci


@lru_cache
def calculate_utci(ta_c, mrt_c, rh_pct, wind_10m_m_s):
    """Use the separately specified 10-m wind speed (not local air speed)."""
    return float(utci(tdb=ta_c, tr=mrt_c, rh=rh_pct, v=wind_10m_m_s,
                      round_output=False).utci)
