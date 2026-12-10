---
name: radical1-preset
description: Create, edit, check or explain presets (.r1preset files) for Sound Radix's Radical1 synthesizer and its free edition, Radical1 Solo. Use when asked to design a Radical1 sound, patch or preset, to change one, or to find out why one sounds wrong or doesn't load.
---

# Authoring Radical1 presets

A Radical1 preset is a JSON file that Radical1 1.0 loads only if it matches schema version 166
exactly: every key present, no unknown keys, right types. If it doesn't match, the whole load
fails. If the file loads but holds a value outside its range, Radical1 clamps that value without
telling anyone. A bad modulator reference reads as 0, also without telling anyone. Most bad
presets fail in one of these two silent ways. So **never guess a key, a range or a unit**:
look each one up, then run the validator.

Everything here is under this skill's directory:

- `scripts/r1preset.py`: the tool. It needs only Python 3. Run it, don't read it.
- `reference/modulation.md`: how values and modulation combine, what each source and modulator
  outputs, envelopes and voice lifetime, ids, and stars. **Read it before you write any modulation.**
- `reference/types.md`: every block, effect and modulator. It says what each one does, and gives
  each parameter's JSON path, range, default and unit.
- `reference/help/FormulaHelp.md`: the formula language for Formula blocks and modulators.
- `reference/catalog.json` and `reference/schema/patch_166.json`: the data the tool checks against.
- `examples/`: ten factory presets the Sound Radix team likes. `examples/INDEX.md` says which
  technique each one shows. Look there before you design something unfamiliar.
- `templates/Starter.r1preset`: one oscillator layer with an ADSR envelope. `templates/Blank.r1preset`
  has no layers.

## Workflow

1. **Design in sound terms first.** Decide the layers, the generator and the effect blocks in each
   layer, the modulators, and what each one does. Then state every target value in real units:
   "cutoff 3 octaves above the note, opening 2 more with the envelope", not "cutoff 0.3".
2. **Start from a known-good file.** Copy `templates/Starter.r1preset`, the closest example in
   `examples/`, or an existing preset the user points you to. The factory presets are installed in
   `/Users/Shared/Sound Radix/Radical1/Presets/Factory` (macOS) and
   `C:\Users\Public\Documents\Sound Radix\Radical1\Presets\Factory` (Windows).
   `r1preset.py summary FILE` prints a compact outline of a preset, which is a good way to learn
   from examples.
3. **Get every piece from the tool, not from memory.**
   - `r1preset.py types` lists the types.
   - `r1preset.py params TYPE` gives each parameter's range, default, unit and modulation depth.
     `params Layer` covers the patch's and the layers' own parameters.
   - `r1preset.py snippet TYPE [NAME]` prints the type's default JSON, wrapped as it sits in a
     preset and with fresh ids. Some names exist in several sections, so qualify them:
     `audioFx/Filter`, `blocks/Filter`, `modulatorEffects/Filter`. `snippet Layer` prints the
     Starter's layer; point its `envelope` at your own Envelope modulator.
   - `r1preset.py id NAME` prints a fresh id.
   Paste the snippets in, then change only the values.
4. **Validate until there are no errors:** `r1preset.py validate FILE`. "won't load" means Radical1
   refuses the file. "error" means it loads, but a value is clamped or a reference reads 0. Read
   every warning: each is a likely audible mistake, such as modulation that is clamped away, a
   modulator that nothing uses, or an envelope that never ends. Fix it, or be sure it is intended.
5. **Explain the result to the user** in sound terms: the layers, what the macros and stars do, and
   what the mod wheel, velocity and aftertouch do. Then ask them to load the preset and listen. You
   cannot hear it, so do not claim how it sounds.

## The file

```json
{"type": "Radical1Patch", "version": 166,
 "~metadata": {"name": "...", "author": "...", "comment": "...", "type": "Synth Pad", "tags": "Analog,Evolving"},
 "data": {
   "synth": {"id": "<hex>:", "layers": [...], "modulators": {"modulators": [...]},
             "soloedSubBlock": {"tag": "null", "data": null}},
   "effects": {"bypass": false, "effects": [...]},     // audio FX on the mix, in order
   "midiFx": {"chain": [...]},                         // MIDI FX, in order; keep the default Pedals
   "polyphony": 32, "pitchBendRange": 2, "gain": 1.0, "applyLimiter": false, ...UI flags}}
```

A **layer** is one sound source:
`generatorBlock` (an oscillator, a wavetable, ...) → `effectBlocks` (spectral effects, in order) →
`level × envelope × volume` → `pan`.
Radical1 is additive and spectral: blocks process partials (harmonics), not waveforms. The
`Filter` *block* shapes partials, and its cutoff is in **octaves above the note**. The `Filter`
*audio FX* is a conventional filter on the mixed output, and its cutoff is in Hz.

Layer gain: `volume` is a plain linear gain, 0..1. New top-level layers use 0.126 (−18 dB) to
leave headroom. `level` is a modulatable linear gain, 0..2, where 1 is unity. Use `level` for
velocity. Patch `gain` is 0..1 linear. Several layers sum, so lower each `volume` as you add layers.

## Rules that are easy to get wrong

- **Values are in real units, not 0..1.** The units differ by parameter: octaves, semitones,
  seconds, Hz, linear gain, cycles per beat. Look each one up. A value outside the range is clamped,
  so the knob cannot show it, and it swallows modulation.
- **Modulation:** `value = clamp(bias + Σ weight × source)`. A weight is in the parameter's own
  units, so the effect is weight × the source's output. Sources have different output ranges:
  Velocity, Envelope and a plain LFO give 0..1, a symmetric LFO or Noise gives ±0.5, and a symmetric
  Macro, KeyTrack or PitchWheel gives ±1. Keep `bias + full modulation` inside the range. `validate`
  warns only when more than half of the modulation is clamped, so check smaller overshoots yourself.
- **ModWheel, Expression, Pressure and Timbre start at 0**, and many players never move them. The
  preset must sound right with all of them at 0. Use them to add movement, not to make the core tone.
- **Ids** are `"<32 lowercase hex>:<Display Name>"`, and the hex part identifies the object. Give
  each layer, block, modulator and star a fresh id from the tool. A reference repeats the id
  exactly. A reference can only reach modulators in its own module.
- **Layer envelope:** point it at an Envelope modulator whose last segment ends at 0. Otherwise
  released notes never finish. Layers can share one Envelope modulator or have their own. Don't also
  route a layer's envelope to its `level`, because that squares it.
- **Synced rates:** when `sync` is true, a `frequency` is in cycles per beat (LFO, MSEG, arpeggiator)
  or in beats (delay times), not in Hz or seconds. The tool reports the range for the `sync` setting
  you chose.
- **Stars** (`starredName`) put a parameter on the front panel and expose it to the host. Use them for
  the few controls a player wants, such as macros or attack and release, with clear labels. Stars
  need unique `slotIndex` values, 0..15.
- **Don't invent or drop keys.** Every key a file needs is in a snippet or a template. Never add a
  key that isn't there, and never remove one: Radical1 refuses both. Leave out Module blocks and
  audio samples unless you have a working example to copy. `AdditiveSample` and `WaveTable` need
  audio data embedded in the file.
- **Formulas** (Formula, FormulaFx, and the Formula modulator) use the language in
  `reference/help/FormulaHelp.md`. If Radical1 can't use a formula, it silently uses a default
  instead. Each name a formula reads that isn't built in is a knob, 0..1, which needs its own entry
  in the block's parameter list. `validate` parses formulas the way Radical1 does and checks the
  knobs.

## Radical1 Solo

Radical1 Solo is the free edition. It loads the same files, with these limits:

- **One layer per module**, also inside Module blocks. Solo refuses a preset with more.
- **One note at a time.** Solo ignores `polyphony` and adds a ToMonophonic at the end of the MIDI
  FX chain, so each new note restarts the envelopes. Notes that a Glide MIDI FX merges stay legato. Make the single note complete: a lead, a bass, a drone, or a pad that is full on one note
  (Unison, detune, stacked partials in a Formula).
- Mixer, Route, SidechainFilter and Resonator blocks read other layers, so they have nothing to do
  in a one-layer preset. A Route inside a Module block reads the module's input, and that works.
- **Solo's browser lists only presets tagged `Solo Compatible`.** Radical1 adds the tag when it
  saves a preset, but a file you write must have it in `tags`. The templates have it. Remove it
  when you add a second layer.

A preset that fits Solo works in the full Radical1 too. Keep to these limits when the user asks for
Solo, or when one layer suits the sound. Otherwise use as many layers as the sound needs. The
validator checks that the tag agrees with the layers.

## Metadata

The preset browser uses `~metadata`. Set `name` (the file name should match it), `author`,
`comment` (one sentence about the sound and how to play it), `type`, and `tags` (comma-separated, with
no space after the commas). Optional keys are `subtype` and `character` (one of the tags).

- `type` is one of: Bass, Bowed Strings, Brass, Drums, Flute, Guitar, Mallet Instruments, Organ,
  Percussion, Piano / Keys, Plucked Strings, Reed Instruments, Sound Effects, Soundscapes,
  Synth Lead, Synth Misc, Synth Pad, Vocal.
- `tags`: the browser offers these, and you may add your own: Acoustic, Airy, Additive, Analog, Arpeggiated, Bright, Chord, Clean, Dark, Deep,
  Digital, Dirty, Distorted, Dry, Electric, Evolving, Filtered, FM, Glide / Pitch Mod, Granular,
  Huge, Human, Layered, Lead, Lick, Lo-Fi, Long Release, Melodic, Metallic, Mono Aftertouch,
  Monophonic, Percussive, Physical Model, Poly Aftertouch, Processed, Riser, Sample-based,
  Stabs & Hits, Sub, Surround, Synthetic, Tempo-synced, Top, Vinyl, Vocoded, Wet.

To install a preset, save it in the `Presets/User` folder next to `Factory` (see step 2). Radical1
then shows it in its browser.
