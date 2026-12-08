"""Generate six controlled radiation histories and four reference profiles."""

PROFILES = tuple((age, par) for age in (25, 70) for par in (1.2, 2.0))


def schedules(duration=60):
    """Return the minute-by-minute radiant state; exact balance needs a 30-min multiple."""
    if duration <= 0 or duration % 30:
        raise ValueError("Exposure duration must be a positive multiple of 30 minutes.")

    def alternating(block):
        return tuple(
            "sun" if minute // block % 2 == 0 else "shade" for minute in range(duration)
        )

    forward = alternating(duration // 2)
    return {
        "sun_then_shade": forward,
        "shade_then_sun": forward[::-1],
        "alternate_15": alternating(15),
        "alternate_5": alternating(5),
        "all_sun": ("sun",) * duration,
        "all_shade": ("shade",) * duration,
    }


def input_rows():
    """Yield the reference minute-by-minute exposure inputs."""
    for scenario, states in schedules().items():
        for minute, state in enumerate(states, start=1):
            yield {
                "scenario": scenario,
                "minute": minute,
                "state": state,
                "ta_c": 35,
                "mrt_c": 60 if state == "sun" else 40,
                "rh_pct": 50,
                "air_speed_m_s": 1.0,
                "wind_10m_m_s": 1.0,
                "clothing_clo": 0.5,
            }


def profile_rows():
    """Yield the fixed physiological and activity profiles."""
    for age, par in PROFILES:
        yield {
            "age_years": age,
            "par": par,
            "height_m": 1.7,
            "mass_kg": 70,
            "body_fat_pct": 22,
            "sex": "male",
            "clothing_clo": 0.5,
            "posture": "sitting" if par == 1.2 else "standing_proxy",
        }
