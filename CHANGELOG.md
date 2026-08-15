# Changelog

## v0.7

- Added the first functional protocol-analysis tool: `tools/fbv_decode.py`.
- Decoder accepts interactive hex input, text captures and repository CSV captures.
- Added frame-length validation using the documented `length + 2` framing rule.
- Added `generic`, `fbv3` and `legacy` physical-control naming profiles.
- Added decoding for buttons, expression pedals, LED state/color, displays and known startup/handshake commands.
- Added explicit `CONFLICT` output for unresolved command `0x80`.
- Added JSON output for later tooling.
- Added automated decoder tests.
- Added `tools/fbv_diff.py` to compare baseline and action captures.
- Added frequency-delta detection for new, missing, increased and decreased frame patterns.
- Added closest-frame byte-change hints to expose likely IDs/state bytes.
- Added automated diff-tool tests and artificial example captures.
- Added standard `captures/template.csv`.
- Expanded capture documentation and metadata requirements.
- Kept the decoder fully passive: it never opens a serial port or transmits protocol data.
- Added `tools/fbv_analyze.py` for command-agnostic structure discovery in unknown captures.
- Added automatic fixed/binary/selector/wide-range/counter-like byte classification.
- Added heuristic detection of candidate physical-ID + press/release field pairs.
- Added CSV action/value correlation to connect experimental annotations to changing bytes.
- Added direction-aware grouping and an `--only-unknown` research filter.
- Added automated analyzer tests and an artificial unknown-protocol example capture.
- Added `tools/fbv_logger.py`, the first live receive-only serial acquisition tool.
- Added simultaneous multi-channel capture for full-duplex sniffing with separate receive taps.
- Added raw `.bin` preservation plus standard timestamped `capture.csv` output.
- Added optional live decoding with existing FBV profiles.
- Added automatic capture duration and serial-port discovery.
- Added incremental frame reassembly/resynchronization tests.
- Added `docs/LIVE_CAPTURE.md` with Linux/Raspberry Pi setup, timestamp limitations and RS-485 hardware safety guidance.
- Added `tools/requirements.txt` (`pyserial`).
- Added live operator action markers to `fbv_logger.py` with optional shorthand aliases.
- Added `markers.csv` alongside live captures.
- Added `tools/fbv_annotate.py` to associate action markers with nearest or time-windowed frames.
- Added configurable marker timing offset to compensate experimentally for human typing delay.
- Added `docs/ANNOTATION.md` with the complete capture -> mark -> annotate -> analyze workflow.
- Added automated annotation and marker-alias tests.

## v0.6

- Added manufacturer-based P87LPC760 electrical analysis.
- Documented direct MCU test points: pin 8 RxD, pin 9 TxD, pin 3 VSS, pin 11 VDD.
- Added conditional 31,250-baud derivation from the nominal 6 MHz internal RC oscillator.
- Added exact 31,250 vs 32,150 bit-time comparison.
- Added a complete FBV2 measurement procedure.
- Added `tools/p87lpc760_baud.py`.
- Changed recommended FBV2 workflow: capture MCU-side UART before attempting to decode the RJ45 electrical layer.
- Kept all FBV2-specific conclusions conditional until the reported MCU is verified on real hardware.

## v0.5

- Corrected a major naming mistake: `wrbi/FBV2MIDI` means FBV-to-MIDI and targets the FBV Longboard, not the two-button FBV2.
- Removed Longboard heartbeat/32150 claims from FBV2.
- Marked FBV2 baud and raw protocol as unknown.
- Added FBV2 hardware teardown cross-report: P87LPC760BN + SN74HC14N.
- Added manufacturer component references from NXP and Texas Instruments.
- Added `ELECTRICAL_FAMILIES.md`.
- Explicitly warned against assuming FBV2 uses the Express MkII full-duplex RS-485 electrical layer.
- Recorded that no publicly indexed raw FBV2 button capture was recovered in this research pass.
- Defined the minimal FBV2 measurement/capture experiment.

## v0.4

- Added pedal-side emulation state-machine research.
- Added legacy/Longboard heartbeat sequence.
- Added FBV3 candidate pedal-side startup sequence.
- Elevated board-type identification to highest-priority unknown.
- Added dedicated FBV2 research page.
- Identified FBV2 as an active MCU-based controller, not a passive switch box.
- Added the key hypothesis that host interpretation may depend on pedal identity.
- Corrected baud documentation: 32,150 is independently used by both FBV3Bridge and wrbi/FBV2MIDI.
- Defined the first safe replay experiment.

## v0.3

- Added exact FBV3 physical button ID map from `FBV_MIDI`.
- Cross-confirmed most FBV3 LED IDs with `FBV3Bridge` Max patch.
- Confirmed FBV3 Function physical ID `0x01`.
- Added host-specific looper mapping instead of a false universal looper command.
- Documented Spider V, Spider IV, Firehawk 1500, POD HD and Spider Jam behavior.
- Identified true Program +/- as a state-tracking problem on bank+A-D hosts.
- Refined the minimal custom-pedal development path.

## v0.2

- Cross-checked core framing across multiple projects.
- Added 31,250 vs 32,150 baud conflict.
- Added startup/handshake documentation.
- Added command cross-reference.
- Added display/tuner documentation.
- Added project matrix.
- Added explicit custom minimal-pedal research path.
- Marked `0x80` semantics as conflicting.
- Marked hardware ID `0x31` naming as device/model dependent.
- Added evidence level `XSC` and `INF`.

## v0.1

- Initial repository structure.
- Initial hardware, protocol, commands, compatibility and source pages.
