# Example presets

Radical1 1.0 factory presets that the Sound Radix team likes. None of them uses audio samples.
Before you open a file, run `scripts/r1preset.py summary FILE` to get an outline of it. Each
file passes `validate` with no errors and no warnings.

| Preset | Look here for |
|---|---|
| Space Bells | A one-layer bell. Velocity shortens the attack and brightens the tone. One envelope's length and curve follow velocity. An LFO's rate follows a slow envelope. Two LFOs move the oscillator's balance and sharpness. |
| Expressive eString | A lead played with expression. Vibrato depth on `pitch` is the weight of a weight: an envelope fades it in, and Pressure adds to it. Pressure also speeds the LFO. A second envelope, faster with velocity, shapes the timbre. Glide is on. |
| Talking Frogs | Movement from seven LFOs on level, pan and spectral parameters. A Filter modulator effect smooths one LFO. Uses ShapingOscillator, the Filter block and the Compress block. |
| Reflections | Seven layers, each with its own envelope. Delay modulator effects echo the envelopes. Pressure and ModWheel set vibrato depth through the weight. Two starred macros set the echoes' level and repeats, and the reverb mix is starred too. |
| Drawbars | An organ: one muted sine layer per drawbar, summed by a Mixer layer. Each Mixer channel's level is starred as a drawbar, and Expression is starred on the Mixer layer. A separate percussion envelope, and KeyTrack. |
| Resonant Bells (AT) | Routing. Muted source layers with `Flat` envelopes feed Route and Mixer layers, and a Resonator. Uses Random, a Route modulator that turns Velocity into a velocity curve with a Curve effect (that curve is starred), KeyTrack, and aftertouch. |
| Harmonic Sieve Sync | A Formula generator: its partials are written as expressions (see `reference/help/FormulaHelp.md`). Adds a synced Arpeggiator, a ModWheel-controlled synced vibrato, and Unison. |
| Modulo Magic | A Formula generator with a Formula modulator. A symmetric starred macro works as a Free/Sync switch, and a starred Rate macro has a Curve effect. Shows `releaseSegmentIndex: -1` (an envelope with no release). |
| Harmonic Ladder | A whole oscillator built as a Module block, with its inner parameters starred up to the front panel. Also a long one-segment "global release" envelope, and Flanger, Reverb and Compressor. |
| Underwater | An oscillator through two Module blocks ("Detune", "Resonance"), which contain Route, Transpose and Resonator blocks. Their inner parameters are starred to the front panel. Plus Delay and Reverb. |

Space Bells, Expressive eString, Talking Frogs, Harmonic Sieve Sync, Modulo Magic and Harmonic
Ladder have one layer, so they also load in Radical1 Solo.

Module blocks (Harmonic Ladder, Underwater) and routing between layers (Resonant Bells, Drawbars)
are the hardest structures to write. Copy them whole, then change only parameter values. Don't
build them from scratch.
