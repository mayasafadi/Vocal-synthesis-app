
import numpy as np

from vocal_synth import SAMPLE_RATE
from scipy.ndimage import gaussian_filter1d


def build_pitch_performance(
    notes,
    samples,
    phrase_start,
    strength=1.0
):

    rng = np.random.default_rng(42)

    t = np.arange(samples) / SAMPLE_RATE

    pitch_cents = np.zeros(samples)

    previous_frequency = None

    for index, note in enumerate(notes):

        frequency = float(note["frequency_hz"])

        duration = float(note["duration_seconds"])

        start = max(
            0,
            round(
                (
                    float(note["start_seconds"])
                    - phrase_start
                ) * SAMPLE_RATE
            )
        )

        end = min(
            samples,
            start + round(duration * SAMPLE_RATE)
        )

        length = end - start

        if length <= 0:
            continue

        local_t = np.arange(length) / SAMPLE_RATE

        # ==================================
        # NATURAL PITCH APPROACH
        # ==================================

        if previous_frequency is None:

            scoop = rng.uniform(-30, -10)

        else:

            interval = 1200 * np.log2(
                frequency / previous_frequency
            )

            if abs(interval) > 50:

                scoop = np.clip(
                    -interval * 0.08,
                    -35,
                    35
                )

            else:

                scoop = rng.uniform(-15, 10)

        settling_time = min(
            rng.uniform(0.020, 0.040),
            duration * 0.30
        )

        approach = scoop * np.exp(
            -local_t / max(settling_time, 0.001)
        )

        # ==================================
        # PITCH OVERSHOOT AND SETTLING
        # ==================================

        overshoot = (
            -scoop * 0.30
            * np.exp(-local_t / 0.12)
            * np.sin(2 * np.pi * 5 * local_t)
        )

        # ==================================
        # SMALL SUSTAINED PITCH DEVIATION
        # ==================================

        offset = rng.uniform(-4, 4)

        pitch_cents[start:end] += (
            approach
            + overshoot
            + offset
        )

        previous_frequency = frequency

    # ======================================
    # IRREGULAR SLOW PITCH MOVEMENT
    # ======================================

    slow_times = np.arange(
        0,
        t[-1] + 0.25,
        0.18
    )

    slow_values = rng.normal(
        0,
        5,
        len(slow_times)
    )

    slow_drift = np.interp(
        t,
        slow_times,
        slow_values
    )

    # ======================================
    # SMALLER, FASTER PITCH FLUCTUATIONS
    # ======================================

    fast_times = np.arange(
        0,
        t[-1] + 0.1,
        0.045
    )

    fast_values = rng.normal(
        0,
        2,
        len(fast_times)
    )

    fast_drift = np.interp(
        t,
        fast_times,
        fast_values
    )

    pitch_cents += slow_drift
    pitch_cents += fast_drift

    # Prevent abrupt pitch discontinuities

    pitch_cents = gaussian_filter1d(
        pitch_cents,
        sigma=0.006 * SAMPLE_RATE
    )

    return np.clip(
        pitch_cents * strength,
        -220,
        220
    )
