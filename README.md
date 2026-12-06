# Vocal synthesis app

### Score-driven expressive vocal synthesis

**Developed by Maya Safadi | December 2026**

This vocal synthesis app transforms symbolic musical scores into expressive, multi-part vocal performances using acoustic modelling, digital signal processing and rule-based performance generation.

## Motivation

As a vocal arranger and producer, I frequently encounter limitations in conventional notation playback. Although existing tools accurately reproduce pitch and rhythm, they often fail to represent the articulation, phrasing, timbre and expressive interactions essential to vocal music.

This app investigates how these musical characteristics can be computationally modelled directly from a score.

## Test Runs

https://drive.google.com/drive/folders/1YMpVYcgS7iU3Nf-50fLJfpmhXKu5pixo?usp=drive_link

## Core features

- MusicXML score interpretation
- Automatic vocal part identification
- English and French grapheme-to-phoneme conversion
- Custom phonetic dictionaries
- Syllable reconstruction and melisma handling
- Independent polyphonic voice extraction
- Source-filter vocal synthesis
- Time-varying formant modelling and coarticulation
- Expressive pitch variation and vibrato
- Adaptive note-level and phrase-level dynamics
- Automatic breath planning and procedural inhalation synthesis
- Grace note and glissando interpretation
- Automatic and custom tempo mapping
- Multi-voice rendering
- Interactive stereo mixing and reverberation
- WAV and individual stem export

## System architecture

```text
MusicXML score
      |
      v
Symbolic score interpretation
      |
      v
Voice separation and tie merging
      |
      v
Lyric reconstruction and phoneme mapping
      |
      v
Expressive performance modelling
      |
      v
Source-filter vocal synthesis
      |
      v
Multi-track vocal rendering
      |
      v
Stereo mixing and audio export
```

## Experimental methodology

The synthesis engine was developed through iterative experimentation, combining critical listening with quantitative acoustic analysis.

Human and synthetic vocal recordings were compared using:

- Fundamental frequency estimation
- RMS amplitude envelopes
- Spectral centroid and bandwidth
- Frequency-band energy distribution
- Spectrogram analysis
- Harmonic and residual energy analysis
- Temporal dynamics

These comparisons informed successive revisions to pitch behaviour, dynamics, breathing, articulation and vocal texture.

## Musical case studies

### Clair de Lune — Claude Debussy

An original vocal arrangement used as the primary development case study, incorporating layered vocal harmonies, bilingual lyrics, expressive phrasing, grace notes and glissandi.

### Requiescat

A second choral arrangement used to investigate generalisation beyond the original development score, including independent polyphonic voices, fragmented lyrics and staff-text lyric interpretation.

## Installation

```bash
conda env create -f environment.yml
conda activate clairdelune
cd src
python -m streamlit run scorevoice_app.py
```

## Current limitations

This app is a research prototype rather than a production-ready vocal instrument. Its current limitations include naturalness of consonant articulation, phonetic alignment, individual vocal identity and the interpretation of complex musical notation.

Cross-score testing remains preliminary. The synthesis engine is primarily rule-based and does not employ a trained neural singing-voice model.

## Future research

- Data-informed acoustic parameter estimation
- Improved phoneme alignment and coarticulation
- More natural vocal identity modelling
- Context-dependent expressive performance generation
- Perceptual evaluation with musicians and listeners
- Hybrid acoustic and machine-learning synthesis approaches

## Development and AI assistance

This project combines my musical expertise, arrangement practice, experimental design, critical listening and iterative evaluation with AI-assisted programming, debugging and technical exploration.

The development process, experimental results and limitations are documented separately to distinguish implemented functionality from proposed research.

## Project status

Experimental working prototype - December 2026.


