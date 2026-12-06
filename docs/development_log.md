
## 22.6 — Automatic respiratory planning
Date: 2026-12-04

Problem:
Manual breath placement prevented generalisation
to other scores and vocal parts.

Implementation:
- Created breath_planner.py.
- Introduced musical boundary scoring.
- Evaluated rests, note durations, punctuation,
  melodic direction, ties and melisma positions.
- Introduced configurable respiratory profiles:
  intimate, natural, legato and choral.

Experiment 1 — Natural profile:
- 14 notes.
- 2 phrases.
- 2 inhalations including initial breath.
- Matched 1 of 3 manually selected internal boundaries.
- Output: automatic_breath_test_v1.wav.

Experiment 2 — Intimate profile:
- 14 notes.
- 4 phrases.
- 4 inhalations including initial breath.
- Matched all 3 manually selected internal boundaries.
- Automatically selected boundaries after erai, mer, de.
- Planned internal breath gaps: approximately 288 ms.
- Inserted internal breath samples: approximately 250 ms.
- Total audio duration: 16.13 seconds.
- Output: automatic_breath_test_v2.wav.

Conclusion:
Configurable respiratory parameters can produce
different expressive interpretations without
hardcoded breath positions.

Limitations:
- Evaluated on one familiar musical passage.
- Musical listening validation still required.
- No trained prediction model.
- Incomplete linguistic boundary analysis.
- Parameters were manually designed with AI assistance.


## 22.8 — Reference-driven recording noise

Failed experiment:
Amplitude-dependent bandpass noise produced
an excessively audible airplane-like sound.
Rejected by listener.

Second experiment:
Harmonic residual extraction from human singing.
Rejected because the extracted sound did not
represent the desired recording texture.

Revised methodology:
User supplied an external static noise reference.
Converted MOV to PCM WAV using FFmpeg.
Created analyze_static.py.

Measured reference properties:
Sample rate: 48000 Hz
Channels: 2
Duration: 138.708 seconds
RMS: -20.682364 dBFS
Peak: -8.5938 dBFS
Crest factor: 12.088565 dB
RMS standard deviation: 0.159759 dB
Approximate spectral cutoff: 16-17 kHz

Analysis:
Welch PSD, 8192-sample windows, 50% overlap.
Temporal RMS measured in 100 ms windows.
Noise approximately stationary and broadband.

Implementation:
Created reference_noise.py.
FFT-based spectral shaping using measured PSD.
Inverse FFT reconstruction.
RMS calibration to -55 dBFS.
Noise added once at final mixing stage.
Vocal synthesis engine unchanged.

Reference source:
https://www.youtube.com/watch?v=Co-g_JeTiF8

Limitations:
Source audio underwent lossy encoding.
Mono spectral analysis.
Stereo spatial characteristics not modelled.
Mixing level provisionally selected.
AI-assisted implementation.
Listening validation pending.


## 22.8.7 — Static noise listening validation

- Reference-driven spectral synthesis approved.
- Listener feedback: "amazing".
- Requested a further 5 dB reduction.
- Noise RMS adjusted from -55 to -60 dBFS.
- Spectral characteristics unchanged.
- Final mixing level selected through listening.
- Revised level awaiting confirmation.


## 22.8.7 — Static noise listening validation

- Reference-driven spectral synthesis approved.
- Listener feedback: "amazing".
- Requested a further 5 dB reduction.
- Noise RMS adjusted from -55 to -60 dBFS.
- Spectral characteristics unchanged.
- Final mixing level selected through listening.
- Revised level awaiting confirmation.


## 22.9 — Articulation investigation

Audited:
- phoneme_timeline.py
- phoneme_map.py
- coarticulation_synth.py

Identified limitations:
- Fixed consonant durations.
- Consonants restricted to note boundaries.
- Uniform formant transition smoothing.
- Phrase-wide consonant intensity reference.
- Manually constructed pronunciation dictionary.
- Overlapping articulation processing stages.

Experiment 22.9.6:
Created diagnostic copies of synthesis modules.
Introduced independent articulation switches.
Designed controlled ablation listening tests.
Preserved approved dynamics, breathing and static.

Purpose:
Identify the source of unwanted electronic sounds
before modifying articulation parameters.

Results pending.
AI-assisted code implementation.


## 23.11 — MIDI playback investigation

Input: Clair de lune 05.12.2026.mid
Timing resolution: 480 PPQ
Playback duration: 272.408 seconds
Eight populated vocal tracks.
One additional empty Alto 1b track.

Tempo events:
- Beat 0: 71 BPM
- Beat 117: 71 BPM
- Beat 292.5: 71 BPM

Finding:
MIDI does not contain gradual rallentando
tempo automation.

Grace note investigation:
- Solo, measure 18, Eb4
- MusicXML duration: zero
- MIDI onset: beat 78.50
- Following principal note: beat 78.75
- Allocated ornament duration: 0.25 beats
- Approximately 211 ms at 71 BPM

Design decisions:
- Combine MusicXML notation and MIDI timing.
- Interpret textual tempo changes algorithmically.
- Preserve legato vocal timing rather than
  copying piano note-release gaps.
- Generate vocal glissandi independently.

No synthesis changes implemented yet.
AI-assisted analysis and development.


## 23.12 — Variable tempo interpretation

Created score_interpretation.py.

Implementation:
- Extract explicit metronome markings.
- Detect textual tempo instructions.
- Deduplicate instructions across vocal parts.
- Interpret rallentando and accelerando.
- Restore tempo at a tempo markings.
- Generate smooth tempo transitions.
- Numerically integrate seconds per beat.
- Export tempo map CSV and diagnostic plot.

Initial design parameters:
- Rallentando target: 75% of original BPM.
- Accelerando target: 120% of original BPM.
- Tempo resolution: approximately 0.01 beats.
- Smoothstep interpolation.

Limitations:
- Tempo transition strength is heuristic.
- Text recognition is not exhaustive.
- Grace notes and glissandi not yet implemented.
- Diagnostic validation pending.
- Existing synthesis pipeline unchanged.

AI-assisted implementation.


## 23.13-23.14 — Custom performance timing

User supplied Ableton Live project containing
the intended expressive tempo automation.

User confirmed the same number of beats
in Ableton and MuseScore.

Verified Ableton automation:
- 29 raw tempo events.
- 28 nonnegative automation points.
- Initial tempo: 70 BPM.
- Minimum tempo: 20 BPM.
- Maximum tempo: 80 BPM.
- Final tempo: 64 BPM.
- Multiple instantaneous tempo jumps.

Created ableton_tempo.py:
- Gzip/XML project parsing.
- Master tempo automation target identification.
- Fractional beat position preservation.
- Duplicate beat position preservation.
- Analytical integration of linear tempo ramps.
- CSV and graphical diagnostic exports.

Retained automatic MusicXML tempo interpretation
as an alternative timing mode.

Limitations:
- Assumes linear automation segments.
- Musical alignment still requires validation.
- Local execution pending.
- Synthesis pipeline not yet modified.

AI-assisted implementation.


## 23.15 — Unified score timing interface

Ableton importer diagnostic successful:
- 28 automation points.
- Tempo range: 20–80 BPM.
- Beat 315 reached at 269.289 seconds.
- Instantaneous tempo changes preserved.

Rebuilt score_reader.py with:
- Automatic MusicXML tempo interpretation.
- Optional custom Ableton tempo automation.
- Configurable score input path.
- Configurable CSV output path.
- Shared timing interface.
- Existing event schema preserved.

Architectural principle:
Automatic by default, customisable by choice.

Separate diagnostic CSV outputs preserve
the existing working synthesis dataset.

Limitations:
- Both integrated timing modes require testing.
- Grace notes detected but not yet allocated time.
- Glissandi not yet implemented.
- Ableton playback alignment requires validation.
- Chord objects are not yet supported.
- Linear tempo automation assumed.

AI-assisted implementation.


## 23.15 — Validation results

Both score timing modes executed successfully.
Identical raw note counts: 1726.
Eight populated parts and one empty part.

Automatic duration: 273.609 seconds.
Custom duration: 276.320 seconds.
Difference: 2.711 seconds.

## 23.16 — Grace note interpretation

Created ornament_interpretation.py.

Added explicit grace note metadata.
Implemented automatic time borrowing from
a contiguous preceding note.

Default ornament duration: 0.25 beats.
Maximum borrowing: one third of preceding note.

Preserves principal note onset and global
ensemble synchronization.

Design informed by MIDI playback analysis.
No arrangement-specific note indices used.

Limitations:
- Multiple consecutive grace notes not supported.
- Grace notes following rests require another strategy.
- Duration allocation is heuristic.
- Audible validation pending.

AI-assisted implementation.


## 23.17 — Glissando notation extraction

Created glissando_interpretation.py.

Implementation:
- Detect MusicXML glissando spanners.
- Identify starting and ending notes.
- Assign linked glissando identifiers.
- Extract target pitch frequency.
- Preserve ornament metadata in event CSV.

Application design decision:
- Automatic musical interpretation by default.
- Optional user-adjustable performance parameters.
- Independent synthesis engine and interface.
- Continued engine development after app launch.

Limitations:
- Extraction validation pending.
- Continuous pitch trajectory not implemented yet.
- Chord-based and overlapping glissandi unsupported.
- Ornament controls are proposed interface features.

AI-assisted implementation.


## 23.17 — Ornament extraction validation

Successful extraction:
- Solo measure 26: Ab4 to Ab3 glissando.
- Two linked glissando endpoints.
- Solo measure 18: Eb4 grace note.
- Grace onset: beat 78.500.
- Grace duration: 214.3 ms.
- Raw note count preserved: 1726.
- Total duration preserved: 276.320 seconds.

## 23.18 — Continuous pitch ornaments

Created pitch_ornaments.py.
Created source_filter_ornaments.py.

Implementation:
- Match linked glissando endpoints.
- Generate continuous logarithmic pitch curves.
- Apply smoothstep interpolation.
- Preserve principal note onset.
- Apply only to explicitly notated glissandi.
- Preserve ordinary pitch transition behaviour.

Initial slide duration: 180 ms.
Parameter intended to be user-adjustable.

Limitations:
- Audible validation pending.
- Tie merging must preserve ornament metadata.
- Breath planning must not interrupt slides.
- Continuous vowel articulation requires validation.
- Overlapping glissandi unsupported.

AI-assisted implementation.


## 23.19.1 — Ornament-aware tie merging

Corrected undefined variable reference:
current replaced with existing note variable n.

Rebuilt merge_ties.py with:
- Configurable input and output paths.
- Grace note protection.
- Glissando endpoint protection.
- Backward compatibility with older datasets.
- Ornament preservation diagnostics.

Verified results:
- Original notes: 1726.
- Merged notes: 1534.
- Removed redundant segments: 192.
- Grace notes preserved: 1.
- Glissando endpoints preserved: 2.
- Protected tie boundaries: 0.

Original tie-merging count preserved.
Existing production dataset untouched.

Limitation:
Protection of ornament-bearing ties has not
yet been exercised by this particular score.

AI-assisted implementation.


## 23.19.2 — Ornament-aware breath planning

Verified ornament context in merged dataset:

Grace note:
- Measure 18, Solo.
- C4, lyric "tu", beat 78.00.
- Eb4, blank lyric, beat 78.50.
- Db4, lyric "m'ado", beat 78.75.
- Grace note is a continuation of "tu".

Glissando:
- Measure 26, Solo.
- Ab4, lyric "et", beat 112.50.
- Ab3, lyric "moi", beat 115.50.
- Connects two distinct syllables.

Added is_protected_boundary().

Implemented hard breathing constraints for:
- Grace note transitions.
- Glissando transitions.
- Numerical melisma positions.
- Tied note continuations.

Previous melisma scoring used textual labels
despite numerical metadata in the dataset.

Existing breathing profiles and scoring
algorithm retained.

Limitations:
- Runtime validation pending.
- Maximum phrase duration may be exceeded
  when musical boundaries are protected.
- Existing rests are not removed.
- Ornament articulation requires listening tests.

AI-assisted implementation.


## 23.21 — General ornament performance framework

Previous preview successfully rendered:
- 55 notes.
- 10 phrases.
- 3 planned breaths.
- 3 protected musical boundaries.
- 180 ms descending octave glissando.
- Duration: 44.863 seconds.

Listening feedback:
Grace note timing/performance judged incorrect.
No arrangement-specific correction requested.

Architectural revision:
Separate ornament timing from expressive pitch
processing.

Added protect_ornament_pitch():
- Suppresses ordinary pitch deviations during
  recognised ornamental notes.
- Uses short logarithmic pitch crossfades.
- Preserves ordinary note processing elsewhere.

Generalised grace note allocation:
- Consecutive grace note groups.
- Available silence utilisation.
- Preceding-note time borrowing.
- Principal-note borrowing at score opening.
- Unresolved ornament reporting.

Provisional transition duration: 12 ms.

Limitations:
- Implementation awaiting integration and tests.
- Grace timing remains heuristic.
- Explicit MusicXML steal-time instructions
  not yet extracted.
- MIDI-based ornament realisation not implemented.
- Trills, turns and mordents still require
  notation extraction and note expansion.
- Fermatas and tremolos not yet implemented.
- Grace note lyric inheritance after rests
  requires additional validation.

AI-assisted implementation.


## 23.21.3 — Ornament pitch protection integration

Integrated protect_ornament_pitch() into
source_filter_ornaments.py.

Processing order:
1. Base musical pitch trajectory.
2. Glissando interpretation.
3. Vibrato and expressive pitch variation.
4. Ornament pitch protection.
5. Continuous oscillator phase generation.

Purpose:
Preserve ornamental pitch accuracy without
removing expression from ordinary notes.

Transition parameter: 12 ms.
AI-assisted implementation.
Regression test pending.


## 24.3 — Individual glottal source characteristics

Existing limitation:
All eight vocal identities shared the same
relative glottal opening/closing shape.

Created source_filter_identity.py from
source_filter_ornaments.py.

Extended glottal source model with:
- Adjustable pulse asymmetry.
- Adjustable pulse curvature.
- Cycle-to-cycle amplitude variation (shimmer).
- Reproducible random seed.
- Parameter bounds for numerical stability.

Purpose:
Differentiate vocal identities at the excitation
stage rather than relying exclusively on
formant scaling and brightness.

Implementation pending parameter integration
and comparative listening tests.

AI-assisted implementation.


## 25 — Transition to application development

Decision:
Freeze further acoustic experimentation to
prioritise a functional application prototype.

Existing capabilities retained:
- Score interpretation
- Custom tempo automation
- Phoneme-based vocal synthesis
- Adaptive musical expression
- Automatic breath planning
- Configurable vocal profiles
- Ornament interpretation
- Multitrack rendering and stereo mixing

Outstanding research limitations:
- Naturalness and pronunciation
- Distinct vocal identities
- Complete ornament coverage
- Voice-specific inhalation characteristics
- Advanced production and mastering
- Generalisation testing on unfamiliar scores

Application framework selected: Streamlit.

AI-assisted development.


### Steps 28.14–28.21 — Cross-score generalisation

Test arrangement: Requiescat.mxl.

- Extracted 1178 vocal note segments.
- Excluded three unlabelled organ staves.
- Preserved MusicXML syllabic metadata.
- Merged 128 tied segments into 1050 events.
- Resolved duplicate staff names automatically.
- Introduced whole-word pronunciation using Gruut.
- Identified duplicated spelling and parenthetical
  vowel-extension limitations.
- Discovered internal polyphony through an
  unexpected empty-lyric error.
- Inspected Music21 internal Voice objects.
- Implemented automatic internal voice separation.
- Increased extracted vocal tracks from 9 to 14.
- Verified zero overlapping events across all tracks.
- Preserved original and merged note counts.

Remaining limitations:
- Lyric inheritance for secondary voices.
- Parenthetical vowel allocation.
- Duplicated spelling at syllable boundaries.
- Dedicated tenor synthesis profiles.
- Generalisation beyond the two test arrangements.

AI assistance: architecture, implementation,
diagnostic scripts and interpretation of test results.

