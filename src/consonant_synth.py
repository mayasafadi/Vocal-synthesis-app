
import numpy as np
import soundfile as sf
from pathlib import Path

from vocal_synth import SAMPLE_RATE, generate_vowel


# Approximate consonant frequency ranges

FRICATIVES = {
    "s": (4000, 10000),
    "sh": (2000, 6000),
    "f": (1000, 8000),
    "h": (500, 5000),
    "th": (1500, 7500)
}



# Generate filtered noise
def filtered_noise(duration, low, high):

    samples = round(duration * SAMPLE_RATE)

    if samples < 2:
        return np.zeros(samples)

    noise = np.random.normal(0, 1, samples)

    spectrum = np.fft.rfft(noise)

    frequencies = np.fft.rfftfreq(
        samples,
        1 / SAMPLE_RATE
    )

    # Smooth frequency response
    highpass = 1 - np.exp(
        -(frequencies / low) ** 4
    )

    lowpass = np.exp(
        -(frequencies / high) ** 4
    )

    spectrum *= highpass * lowpass

    wave = np.fft.irfft(
        spectrum,
        n=samples
    )

    rms = np.sqrt(np.mean(wave ** 2))

    if rms > 0:
        wave = wave / rms * 0.2

    return wave



# Generate a fricative consonant
def generate_fricative(consonant, duration=0.2):

    low, high = FRICATIVES[consonant]

    wave = filtered_noise(duration, low, high)

    fade_length = min(
        int(0.015 * SAMPLE_RATE),
        len(wave) // 2
    )

    if fade_length > 0:
        wave[:fade_length] *= np.linspace(0, 1, fade_length)
        wave[-fade_length:] *= np.linspace(1, 0, fade_length)

    return wave * 0.15


# Approximate plosive frequency ranges
PLOSIVES = {
    "p": (500, 2000),
    "t": (3000, 8000),
    "k": (1500, 4000),
    "b": (500, 2000),
    "d": (3000, 8000),
    "g": (1500, 4000)
}


def generate_plosive(
    consonant, frequency, duration=0.1
):

    low, high = PLOSIVES[consonant]

    samples = round(duration * SAMPLE_RATE)

    if samples < 2:
        return np.zeros(samples)

    wave = np.zeros(samples)

    burst_samples = min(
        samples,
        round(0.012 * SAMPLE_RATE)
    )

    burst = filtered_noise(
        burst_samples / SAMPLE_RATE,
        low,
        high
    )

    burst *= np.hanning(burst_samples)

    wave[-burst_samples:] = burst * 0.15

    if consonant in ["b", "d", "g"]:

        t = np.arange(samples) / SAMPLE_RATE

        voiced = (
            np.sin(2 * np.pi * frequency * t)
            + 0.25 * np.sin(
                4 * np.pi * frequency * t
            )
        )

        voiced *= np.hanning(samples)

        wave += voiced * 0.025

    return wave


# Generate nasal consonants
def generate_nasal(consonant, frequency, duration=0.15):

    t = np.arange(round(duration * SAMPLE_RATE)) / SAMPLE_RATE

    wave = np.zeros(len(t))

    resonance = 250 if consonant == "m" else 300

    for h in range(1, 21):

        harmonic_frequency = frequency * h

        if harmonic_frequency >= SAMPLE_RATE / 2:
            break

        amplitude = np.exp(
            -0.5 * (
                (harmonic_frequency - resonance) / 180
            ) ** 2
        ) / h

        wave += amplitude * np.sin(
            2 * np.pi * harmonic_frequency * t
        )

    peak = np.max(np.abs(wave))

    if peak > 0:
        wave /= peak

    fade_length = min(441, len(wave) // 2)

    if fade_length > 0:
        wave[:fade_length] *= np.linspace(0, 1, fade_length)
        wave[-fade_length:] *= np.linspace(1, 0, fade_length)

    return wave * 0.12


# Generate voiced fricatives
def generate_voiced_fricative(
    consonant, frequency, duration=0.15
):

    
    equivalents = {
        "z": "s",
        "v": "f",
        "zh": "sh",
        "dh": "th"
    }


    noise = generate_fricative(
        equivalents[consonant],
        duration
    )

    voiced = generate_vowel(
        frequency,
        duration,
        "ah"
    )

    return noise * 0.6 + voiced * 0.3


# Generate the French R sound

def generate_french_r(frequency, duration=0.12):

    t = np.arange(
        round(duration * SAMPLE_RATE)
    ) / SAMPLE_RATE

    # Low-frequency turbulent noise
    noise = filtered_noise(duration, 500, 2500)


    # Voiced component
    voiced = generate_vowel(
        frequency, duration, "uh"
    )

    wave = noise * 0.15 + voiced * 0.12

    fade_length = min(441, len(wave) // 2)

    if fade_length > 0:
        wave[:fade_length] *= np.linspace(
            0, 1, fade_length
        )

        wave[-fade_length:] *= np.linspace(
            1, 0, fade_length
        )

    return wave


APPROXIMANT_FORMANTS = {
    "l": [350, 1300, 2700],
    "y": [250, 2400, 3100],
    "w": [300, 700, 2200],
    "hw": [300, 1700, 2500],
    "r_en": [350, 1300, 1600]
}


def generate_approximant(
    consonant,
    frequency,
    duration=0.1
):

    t = np.arange(
        round(duration * SAMPLE_RATE)
    ) / SAMPLE_RATE

    if len(t) == 0:
        return np.zeros(0)

    wave = np.zeros(len(t))

    formants = APPROXIMANT_FORMANTS[consonant]

    for h in range(1, 41):

        harmonic_frequency = frequency * h

        if harmonic_frequency >= SAMPLE_RATE / 2:
            break

        resonance = 0.02

        for formant, bandwidth, strength in zip(
            formants,
            [120, 180, 250],
            [1.0, 0.7, 0.4]
        ):

            resonance += strength * np.exp(
                -0.5 * (
                    (harmonic_frequency - formant)
                    / bandwidth
                ) ** 2
            )

        amplitude = resonance / h

        wave += amplitude * np.sin(
            2 * np.pi * harmonic_frequency * t
        )

    peak = np.max(np.abs(wave))

    if peak > 0:
        wave /= peak

    fade_length = min(
        round(0.01 * SAMPLE_RATE),
        len(wave) // 2
    )

    if fade_length > 0:

        wave[:fade_length] *= np.linspace(
            0, 1, fade_length
        )

        wave[-fade_length:] *= np.linspace(
            1, 0, fade_length
        )

    return wave * 0.15

# Test consonants with a sustained vowel
if __name__ == "__main__":

    project_path = Path(__file__).resolve().parent.parent
    audio_path = project_path / "audio"

    frequency = 220
    sequence = []

    for consonant in [
        "s", "sh", "f", "h",
        "p", "t", "k",
        "b", "d", "g",
        "m", "n",
        "z", "v", "zh"
    ]:

        if consonant in FRICATIVES:
            wave = generate_fricative(consonant, 0.15)

        elif consonant in PLOSIVES:
            wave = generate_plosive(
                consonant, frequency
            )

        elif consonant in ["m", "n"]:
            wave = generate_nasal(
                consonant, frequency
            )

        else:
            wave = generate_voiced_fricative(
                consonant, frequency
            )

        vowel = generate_vowel(
            frequency, 0.6, "ah"
        )

        syllable = np.concatenate([wave, vowel])

        sequence.append(syllable)
        sequence.append(np.zeros(SAMPLE_RATE // 2))

        print("Generated syllable:", consonant + "ah")

    sf.write(
        audio_path / "syllable_test.wav",
        np.concatenate(sequence),
        SAMPLE_RATE
    )

    print("Syllable synthesis successful!")
