# Modulation reference (schema 166)

Read this before you write any `ParameterModel`, modulator, or layer envelope. Ranges for individual
parameters are in the parameter catalog. This file explains how the values combine.

## 1. The ParameterModel equation

Every continuous parameter in a preset is a `ParameterModel`:

```json
{"bias": 0.4, "receives": [ {"source": <ParameterSource>, "weight": <ParameterModel>} ], "starredName": null}
```

Radical1 computes this value for each voice, many times per second:

```
value = clamp_to_param_range( bias + Σ weight_i × source_i )
```

- `bias` uses the parameter's own units. The catalog gives these units, for example semitones, octaves,
  seconds, linear gain, or Hz.
- `weight` is a full `ParameterModel` in the parameter's "differential" units. That is the same physical
  unit, as a signed difference. The weight is also clamped, to ±(max − min) of the parameter. Weights are
  linear in the value, not in knob position. A weight of 3 on Resonance adds 3.0 to the resonance value,
  not "30 % of the knob".
- Only the sum is clamped, not the bias. The loader does not validate ranges. An out-of-range bias loads
  without an error, and it "eats" modulation. For example, a cutoff bias of 12 with an LFO of ±2 stays
  pinned at the maximum of 9.
- NaN becomes 0. An unknown or missing source contributes 0. There is no error.
- `receives` can be empty (`[]`). `starredName` is `null` unless the parameter is starred (§8).
- Some fields are plain numbers, not ParameterModels: layer `volume`, MSEG point `time`/`amplitude`/`curve`,
  and patch `gain`. You cannot modulate them.

What a weight means in practice: the change at the target equals the weight times the source value.
So the source's output range (below) sets the useful weight. With a symmetric LFO (±0.5), a weight of
1.0 on pitch gives ±0.5 semitone. With Velocity (0..1), a weight of 1.0 adds 0 to 1 unit.

## 2. Sources a receive can hold (`ParameterSource`)

JSON: `{"tag": "ParameterSource::<Kind>", "data": {}}`. Custom is the exception, see below.

| Kind | Output | Scope | Updates |
|---|---|---|---|
| `Velocity` | 0..1 (MIDI velocity / 127) | per voice | fixed at note-on |
| `Pressure` | 0..1 | per voice | live. Default input is channel/poly aftertouch. **0 on keyboards without aftertouch.** Forced to 0 at note-off. |
| `Timbre` | 0..1 | per voice | live. The input CC is set in the user's MIDI settings, not in the preset. Often 0. |
| `Random` | 0..1 uniform | per voice | new value at each note-on, constant for the note |
| `ModWheel` | 0..1 (CC 1) | global | live. **Starts at 0** until the player moves it. |
| `Expression` | 0..1 (CC 11) | global | live. **Starts at 0**, not 1. |
| `PitchWheel` | −1..1 | global | live. The note pitch is **already bent** by `pitchBendRange`, so routing this to pitch bends twice. |
| `Custom` | output of a modulator in the same module | see §4 | see §3 |

Custom JSON: `{"tag": "ParameterSource::Custom", "data": {"name": "<32hex>:<Display Name>"}}`.
`"name": null` is valid and gives a constant 0.

"Global" sources have one value for the whole synth. "Per voice" sources have one value per note.
A per-voice source used on a global parameter (the main `effects` chain, MIDI FX, §4) reads 0.
The UI does not offer them there. To use them, wrap them in a modulator (for example `Route`).

Design rule: the patch must sound right with ModWheel = Expression = Pressure = Timbre = 0. Use these
controllers only to add movement. Do not let the core tone depend on them.

## 3. Modulators

Modulators live in a module's `modulators.modulators` array. Each entry is a `ModulatorModel`:

```json
{
  "id": "a1000000000000000000000000000001:LFO 1",
  "source": {"tag": "Modulator::LFO", "data": { ... }},
  "modulatorEffects": [],
  "globalMode": {"tag": "Aggregation::Max", "data": []},
  "disabled": false,
  "collapsed": false,
  "color": [0.92, 0.84, 0.13, 1.0]
}
```

- `disabled: true` makes the output a constant 0 everywhere. A layer envelope that points at a disabled
  modulator falls back to `Flat`.
- `collapsed` and `color` affect only the UI. The color snaps to the nearest palette color on load.
- `modulatorEffects` post-process the output (§5). `globalMode` is explained in §4.

The output range of each modulator matters, because it sets what a weight of 1 means:

| Type | Output range | Per voice or global |
|---|---|---|
| Envelope | 0..1 | per voice |
| LFO | 0..1, or **−0.5..+0.5** if `symmetric` | global if `retrig` is false, per voice if true |
| MSEG | 0..1 (point amplitudes) | global if `retrig` is false, per voice if true |
| Macro | 0..1, or **−1..+1** if `symmetric` | global, unless its `value` receives per-voice sources |
| KeyTrack | −1..+1 | per voice |
| Noise | 0..1, or −0.5..+0.5 if `symmetric` | global |
| Formula | declared 0..1, but not clamped | per voice if it uses voice variables |
| Route | range of the wrapped source | same as the wrapped source |

Note that a symmetric LFO is ±0.5 and a symmetric Macro is ±1. In both modes the LFO peak-to-peak
swing is 1.0, so the weight equals the total peak-to-peak depth.

### Envelope (`Modulator::Envelope`)

```json
{"startAmplitude": PM, "segments": [ {"duration": PM, "endAmplitude": PM, "curve": PM}, ... ],
 "releaseSegmentIndex": 2, "forceCustomEditorMode": false}
```

- The envelope starts at `startAmplitude` (0..1). Each segment moves from the current level to its
  `endAmplitude` (0..1) in `duration` seconds (0..64).
- `curve` (0..1) is the "half point": the time fraction at which the segment has covered half its travel.
  0.5 is linear. Below 0.5 the change is fast first, then slow; use this for natural decays and releases
  (the defaults are 0.155 for decay and 0.31 for release). Above 0.5 the change is slow first, then fast.
  At 0 the segment jumps at its start. At 1 the segment jumps at its end.
- `releaseSegmentIndex = r` (when 0 ≤ r < segment count):
  - While the note is held, the envelope plays segments `0 .. r−1` and then **holds** at the end level of
    segment `r−1`. This is the sustain. You do not need a long, flat "sustain segment".
  - At note-off, the envelope goes to segment `r` at once, from its current level, and plays to the end.
    Then it holds the last `endAmplitude`.
  - With `r = 0`, the envelope holds `startAmplitude` until note-off.
- With `releaseSegmentIndex = −1` (or ≥ the segment count), there is no release stage. All segments play
  from note-on, whether the note is held or not, and the envelope holds the last level.
- The segment parameters are ParameterModels, so they can be modulated per voice. For example,
  Velocity can shorten the attack.
- `forceCustomEditorMode` affects only the UI. Use `false`. The UI shows ADSR knobs when the shape is
  `start 0, [A→1, D→S, R→0], releaseSegmentIndex 2`, with all amplitude fields unmodulated.

Standard ADSR (A 5 ms, D 300 ms, S 0.7, R 400 ms):

```json
{"tag": "Modulator::Envelope", "data": {
  "startAmplitude": {"bias": 0.0, "receives": [], "starredName": null},
  "segments": [
    {"duration": {"bias": 0.005, "receives": [], "starredName": null},
     "endAmplitude": {"bias": 1.0, "receives": [], "starredName": null},
     "curve": {"bias": 0.5, "receives": [], "starredName": null}},
    {"duration": {"bias": 0.3, "receives": [], "starredName": null},
     "endAmplitude": {"bias": 0.7, "receives": [], "starredName": null},
     "curve": {"bias": 0.155, "receives": [], "starredName": null}},
    {"duration": {"bias": 0.4, "receives": [], "starredName": null},
     "endAmplitude": {"bias": 0.0, "receives": [], "starredName": null},
     "curve": {"bias": 0.31, "receives": [], "starredName": null}}
  ],
  "releaseSegmentIndex": 2, "forceCustomEditorMode": false}}
```

### LFO (`Modulator::LFO`)

```json
{"frequency": {"sync": false, "frequency": PM}, "phase": PM,
 "shape": {"tag": "LFOShape::Sine", "data": []}, "symmetric": true, "retrig": false}
```

- Shapes (unipolar form, over one cycle):
  - `Sine` starts at its **minimum**.
  - `Saw` ramps from 0 up to 1.
  - `Square` is 0 for the first half and 1 for the second half.
  - `Triangle` goes 0 → 1 → 0.
  - `Random` is a new random step level each cycle (sample and hold at the LFO rate).
- `symmetric: true` subtracts 0.5, so the output is −0.5..+0.5. Use this for vibrato, tremolo around a
  center value, and pan.
- `phase` (0..1, in cycles) is an offset. 0.25 = 90°.
- `retrig: true` restarts the cycle at each note-on (per voice).
- `retrig: false` makes the LFO free-running. All voices share its phase, which follows host time. With
  `sync`, it locks to the host's bar and beat grid.
- `frequency` is a `SyncFreqModel` (§6). The default is free-running at 5 Hz.

### MSEG (`Modulator::MSEG`)

```json
{"points": [{"time": 0.0, "amplitude": 1.0, "curve": 0.5}, ..., {"time": 1.0, "amplitude": 0.0, "curve": 0.5}],
 "rate": {"sync": true, "frequency": PM}, "phase": PM,
 "loop": true, "retrig": true, "snap": false, "gridSegments": 8}
```

- Points are plain numbers. `time` is 0..1 inside one cycle and must not decrease. The first point must be
  at 0 and the last point at 1. At most two points can share one time; this makes a vertical jump.
- `amplitude` should be 0..1. It is not clamped, but range-based effects and aggregation assume 0..1.
- `curve` shapes the segment that goes to the next point. It uses the same half-point meaning as the
  envelope curve (0.5 = linear, 1.0 = hold, then jump).
- `rate` gives the number of whole shape cycles per unit time (§6). The default is synced at 0.5
  cycles/beat, which is one cycle per 2 beats.
- `loop: false` plays the shape once and holds the last point.
- `retrig` works as it does for the LFO. `phase` (0..1) offsets the start.
- `snap` and `gridSegments` affect only the editor.

### Macro (`Modulator::Macro`)

```json
{"value": PM, "symmetric": false}
```

The output equals `value` after its own modulation, clamped to 0..1 (or −1..1 if `symmetric`). A macro is
a knob that you route to many targets. Star its `value` to put the knob on the front panel (§8). Because
`value` is a ParameterModel, it can also receive modulation. For example, a macro can be "ModWheel plus
an offset".

### KeyTrack (`Modulator::KeyTrack`)

```json
{"centerKey": 60, "range": 48}
```

The output is `clamp((note − centerKey) / range, −1, 1)`. `note` is the played MIDI note number (0..127),
before layer transposition. With `range: 0`, the output is the sign only (−1, 0, or +1). With range 48 and
a cutoff without key tracking, a weight of 4.0 octaves gives 1:1 tracking: 48 semitones map to 4 octaves.

### Noise (`Modulator::Noise`)

```json
{"symmetric": false}
```

The output is a new uniform random value many times per second. This is very rough. Put a
`Filter` effect after it to make slow random drift.

### Formula (`Modulator::Formula`)

```json
{"expr": {"text": "0.5 + 0.5*sin(2*pi*time*rate)"}, "params": {"params": [["rate", PM]]}}
```

- The formula is one expression. You can use the built-ins (`sin cos exp log abs tanh round limit min
  max noise ...`), the constants `pi` and `e`, and these variables: `time` (seconds since note-on),
  `releaseTime` (seconds since note-off, 0 while held), `fund` (Hz), `noteIndex`, `voiceIndex`,
  `voiceCount`, `gtime`, `playhead` (PPQ), and `bpm`.
- Every other identifier becomes a knob in `params`. These knobs are ParameterModels, 0..1, and can be
  modulated.
- You cannot define your own functions. Text that does not parse silently becomes `0`.
- The output is not clamped, so keep it in 0..1 yourself.
- A formula that uses `time`, `releaseTime`, `fund`, `noteIndex`, or `voiceIndex` is per voice.

### Route (`Modulator::Route`)

```json
{"source": {"tag": "ParameterSource::Velocity", "data": {}}}
```

Route wraps any `ParameterSource`, including a Custom, so that you can add `modulatorEffects`. Example:
Velocity with a `Curve` effect makes a velocity curve. ModWheel with a `Filter` effect smooths the mod
wheel. Route is also the way to bring a per-voice source onto a global parameter.

## 4. Per voice vs global, and `globalMode`

Each modulator is evaluated per voice, and also once in a global context for global consumers. Global
consumers are the patch `effects` chain, MIDI FX, and global modulators that read other modulators.

- A per-voice consumer (any layer or block parameter) always sees its own voice's value.
- A global consumer that reads a per-voice modulator sees an aggregate of all sounding voices. The
  aggregation is chosen with `globalMode`:

| `globalMode` tag | Value seen globally | With no voices |
|---|---|---|
| `Aggregation::Max` (default) | largest voice value | lower end of the range |
| `Aggregation::Min` | smallest voice value | upper end of the range |
| `Aggregation::Latest` | value of the most recent note | last value |
| `Aggregation::Average` | mean | 0 |
| `Aggregation::VelWeighted` | mean weighted by velocity | 0 |
| `Aggregation::PressureWeighted` | mean weighted by pressure | 0 |

`globalMode` has no effect on per-voice consumers. Leave it as `Max` unless a global effect reads the
modulator. To make every voice see the aggregate as well, add an `Aggregate` effect (§5).

Modulators are scoped to their module. A `Custom` resolves only against the `modulators` of the module
that contains the parameter. A parameter inside a sub-module (a `Module` block) cannot see the parent's
modulators, and the parent cannot see the sub-module's modulators. Such a reference reads 0. To drive a
sub-module parameter from outside, star it inside the sub-module (§8). It then appears in the Module
block's `parameters`, where the parent's modulators can reach it.

## 5. Modulator effects (`modulatorEffects`)

Effects are applied in array order. Each element is
`{"source": {"tag": "ModulatorEffect::<Kind>", "data": {...}}, "bypass": false}`.
Several effects rescale the signal across the modulator's **declared** range from the table in §3. That is
one more reason to keep MSEG amplitudes and Formula output in 0..1.

| Kind | Fields (defaults) | Behavior | Output range |
|---|---|---|---|
| `Filter` | `cutoff` Hz 0.01..100 (1), `lowHigh` 0..1 (0) | one-pole smoothing. `lowHigh` 0 = low-pass, 1 = high-pass, 0.5 = flat at half gain | input range |
| `Approach` | `initial` −1..1 (0), `increase` s (0.1), `decrease` s (0.1) | slews toward the input with separate rise and fall time constants (seconds to 63 %). Starts at `initial` on each voice. 0 = instant | input range |
| `Curve` | `begin` −1..1 (0), `curve` 0..1 (0.5), `end` −1..1 (1) | maps the input range to 0..1, applies the half-point curve, then maps to `begin..end`. `begin 1, end 0` inverts the signal | between `begin` and `end` |
| `Quantize` | `steps` 1..∞ (8) | snaps to `steps+1` evenly spaced levels across the input range | input range |
| `Derivative` | `smoothing` 0..1 (0.75), `scale` multiplier (1), `absolute` bool (true) | rate of change per second × `scale`, smoothed, clamped | 0..1, or −1..1 if not absolute |
| `Delay` | `delayTime` SyncFreq (Time mode: synced beats 0..24, or 0.002..3 s free; default synced 1 beat), `mix` 0..1 (0.25), `feedback` 0..1 (0.25) | echoes the modulation signal. Result clamped to ±1 | input range |
| `Aggregate` | `aggregation` (an `Aggregation` tag) | replaces each voice's value with the cross-voice aggregate, which makes the modulator global | input range |

Every effect field except `absolute` and `aggregation` is a ParameterModel.

## 6. `SyncFreqModel`: `{"sync": bool, "frequency": PM}`

The `frequency.bias` unit depends on `sync`:

| Use | `sync: false` | `sync: true` |
|---|---|---|
| LFO `frequency`, MSEG `rate`, Arpeggiator `speed` (Freq mode) | **Hz**, 0..100 | **cycles per beat** (quarter note), 0..8 |
| Delay `delayTime`, Compressor `release`, mod-effect `Delay` (Time mode) | **seconds** (block-specific range) | **beats**, 0..24 |

Cycles per beat: `0.25` = 1 bar (in 4/4), `0.5` = half note, `1` = quarter, `2` = eighth, `4` = sixteenth,
`8` = thirty-second. For a triplet, multiply by 1.5 (`3` = eighth triplet). For a dotted note, multiply by
2/3 (`1.333` = dotted eighth). Time mode uses the inverse: `0.75` beats = dotted eighth, `1` = quarter. The
field is still called `frequency` in Time mode, but it holds a time.

Weights on `frequency` use the same unit (Hz, cycles/beat, seconds, or beats). The phase of a synced,
free-running (non-retrig) LFO locks to the host grid.

## 7. Layer `envelope` and voice lifetime

The final gain of a layer is `level × envelope × volume`. `level` is a ParameterModel, linear, 0..2, where
1 = unity. `envelope` is one of the following:

```json
"envelope": {"tag": "ParameterSource::Custom", "data": {"name": "<32hex>:Amp Env"}}
"envelope": {"tag": "BuiltinEnvelope", "data": {"tag": "BuiltinEnvelope::Flat", "data": {}}}
"envelope": {"tag": "BuiltinEnvelope", "data": {"tag": "BuiltinEnvelope::Passthrough", "data": {}}}
```

- **Custom** uses the raw output of a modulator, normally an Envelope. A missing id makes the **layer
  silent**. If it points to a non-envelope modulator, such as an LFO, the output is used as-is and is
  never forced to 0.
- **Flat** is 1 while the key is held and 0 from note-off. This is an organ-style gate with no release.
- **Passthrough** is always 1. Use it for utility layers (Mixer, Route, a sub-Module, or effect-only
  layers) whose input already has an envelope. The UI also uses it for new layers inside sub-modules
  when there is no suitable envelope.

A voice ends only after note-off, once its output has faded to silence.
Therefore:

- The **release segment must end at `endAmplitude` 0**. If the envelope holds a non-zero level after
  release, or if a generator layer uses Passthrough, the voice never ends until it is stolen. This wastes
  polyphony and CPU, and the UI warns about an "infinite envelope".
- A held note whose envelope has decayed to 0 keeps its voice silently until note-off.
- Do not also modulate `level` with the same envelope. That squares the envelope.

## 8. Starring (`starredName`)

`"starredName": {"name": "<32hex>:<Label>", "slotIndex": 0}` puts that parameter's **bias** on the front
panel as a knob called `<Label>`. At the top level, slot `i` is also host automation parameter
"Control i+1" and can take a MIDI CC mapping. Receives still add on top of the starred bias.

- There are at most **16** stars per scope (`slotIndex` 0..15). The top level shows at least 8 slots.
- Slot indexes must be unique within a scope. On load, the top-level indexes are repaired: a duplicate or
  out-of-range index moves to the lowest free slot, and stars beyond 16 are removed.
- Inside a sub-module, stars are renumbered 0..n−1. Each one becomes an entry in the Module block's
  `"parameters": {"params": [["<same 32hex>:<Label>", PM], ...]}`. That entry shares its bias with the
  inner parameter, so keep the two biases equal. The entry also has its own receives from the parent's
  modulators, and it can be starred again in the parent scope.
- Any ParameterModel can be starred, including a macro `value`, an envelope segment `duration`, or an
  effect parameter. Use short, descriptive labels such as "Cutoff", "Attack", or "Detune". Do not use the
  generic "Value".

## 9. Ids and references

- An id is a string: `"<32 lowercase hex>:<Display Name>"`. Only the first 32 hex characters identify
  the object. The display name is shown in the UI.
- References match on the hex part:
  - Write a reference exactly as its definition, with the same hex digits in the same case. Copy the
    display name too.
  - The hex must be exactly 32 characters, followed by `:`.
  - Use a **different hex value for each distinct object in the whole file**: modules, layers, sub-blocks,
    modulators, and star names. A hex value used twice, even in different modules, can connect the wrong
    objects. Exception: a star name and its Module block `parameters` key must match.
- Inside one module, modulator ids must be unique. Sub-block ids and layer ids must also be unique.
- `inputBindings`: `[["<input name>", {"tag": "SubBlock::Target::BlockTarget"|"LayerTarget"|"InputTarget", "data": ...}]]`.
  BlockTarget and LayerTarget take an id in the same module. InputTarget takes a name such as
  `"Module Input"`. A dangling target becomes silence, not a load error.
- `soloedSubBlock`: always write `{"tag": "null", "data": null}`. If it holds a layer id, only that layer
  is heard.
- A schema violation, such as a missing required key or a wrong type, makes the whole preset fail to
  load. A bad reference or an out-of-range value never fails the load. It only produces silence, a 0,
  or a clamped value.

## 10. Modulating modulators, weights, and cycles

- Modulator parameters are ParameterModels and accept receives. Examples: LFO `frequency` and `phase`,
  envelope segment fields, macro `value`, and effect fields. A Macro can drive an LFO rate, and Velocity
  can drive the attack time.
- A receive `weight` is a ParameterModel too, so **a source can scale another source's depth**. This is
  the standard way to give a controller depth control: put the LFO weight bias at 0, and give the weight a
  ModWheel receive. Weight-of-weight values use the same unit, and their clamp range is usually twice as wide.
- Modulators that read other modulators are evaluated in dependency order. Cycles, including
  self-modulation, are allowed and do not cause an error. Inside a cycle, one link reads the value from
  a moment earlier (and 0 at note-on). Do not use cycles unless you want
  feedback.

## 11. Worked patterns

`PM(x)` means `{"bias": x, "receives": [], "starredName": null}`.

**Velocity → level** (0.35 at pp, 1.0 at ff):

```json
"level": {"bias": 0.35, "starredName": null, "receives": [
  {"source": {"tag": "ParameterSource::Velocity", "data": {}}, "weight": PM(0.65)}]}
```

**Mod-wheel vibrato on layer pitch** (`pitch.pitch` is in semitones, ±36, relative to the played note when
`keyTrack` is true; it is relative to C4 when `keyTrack` is false). Use LFO `"…01:Vibrato"`: Sine,
`symmetric: true`, `retrig: false`, `sync: false`, frequency 5.5 Hz. With the mod wheel fully up, the
depth is 0.6 × 1 × (±0.5) = ±0.3 semitone:

```json
"pitch": {"keyTrack": true, "pitch": {"bias": 0.0, "starredName": null, "receives": [
  {"source": {"tag": "ParameterSource::Custom", "data": {"name": "a1000000000000000000000000000001:Vibrato"}},
   "weight": {"bias": 0.0, "starredName": null, "receives": [
     {"source": {"tag": "ParameterSource::ModWheel", "data": {}}, "weight": PM(0.6)}]}}]}}
```

**Filter envelope on cutoff.** Filter-block `cutoff` is in **octaves**, 0..9. With `keyTrack: true`, 0 is
the note's own fundamental, so 3 means 3 octaves above the note. With `keyTrack: false`, the value is in
octaves above 27.5 Hz. Here a 1.5-octave base opens by up to 4.5 more octaves, and velocity scales the
amount (weight 1.5 + 3 × vel):

```json
"cutoff": {"bias": 1.5, "starredName": null, "receives": [
  {"source": {"tag": "ParameterSource::Custom", "data": {"name": "a1000000000000000000000000000002:Filter Env"}},
   "weight": {"bias": 1.5, "starredName": null, "receives": [
     {"source": {"tag": "ParameterSource::Velocity", "data": {}}, "weight": PM(3.0)}]}}]}
```

`Filter Env` is an Envelope such as `start 0 → (0.003 s → 1) → (0.4 s → 0.2, curve 0.2) → release (0.3 s → 0)`,
with `releaseSegmentIndex: 2`. It is not the layer envelope, so its last level only needs to be 0 if you
want the filter to close.

**One macro on several targets, starred as "Tone":**

```json
{"id": "a1000000000000000000000000000003:Tone", "source": {"tag": "Modulator::Macro", "data": {
  "symmetric": false,
  "value": {"bias": 0.5, "receives": [],
            "starredName": {"name": "a1000000000000000000000000000004:Tone", "slotIndex": 0}}}},
 "modulatorEffects": [], "globalMode": {"tag": "Aggregation::Max", "data": []},
 "disabled": false, "collapsed": false, "color": [0.05, 0.51, 0.87, 1.0]}
```

Then add receives that point at `"a1000000000000000000000000000003:Tone"`. For example, the cutoff gets
weight 3.0 (+3 octaves at full), and a 0..1 brightness gets weight 0.4. Set each target's bias to the
value it should have at macro = 0, so that bias + weight stays inside the range.

**Velocity curve via Route:** a `Modulator::Route` with source Velocity and the effect
`Curve {begin 0, curve 0.3, end 1}`. Point the receives at the Route's id instead of at Velocity.

## 12. Pitfalls

1. **Thinking in normalized 0..1.** A bias is in real units. Filter cutoff 0.2 means 0.2 octave above the
   fundamental, which passes little more than the fundamental: right for a sub or a kick, and almost
   closed for anything else. Most tones want 2..6, or a low cutoff that an envelope opens. Resonance 0.2 is below the neutral
   0.707 (the range is 0.1..10). Level 1.0 is unity, and the maximum is 2. Check every number against
   the catalog.
2. **Weights are linear in value units, not in knob travel.** A weight of 2 on Resonance adds +2.0. A
   weight of 5 on an LFO frequency adds 5 Hz. A weight of 1 on envelope `duration` adds 1 second.
3. **Bias + full modulation must stay in range.** If bias + max(weight × source) goes past the maximum,
   the top of the modulation range does nothing. Example: level bias 1.6 + Velocity × 1.0 clamps at 2.0
   for any velocity above 0.4.
4. **Source ranges are different.** A symmetric LFO or Noise is ±0.5, but a symmetric Macro and KeyTrack
   are ±1, and PitchWheel is ±1. Velocity, Envelope, and a unipolar LFO are 0..1, so they only add. For
   an LFO that moves around the bias, set `symmetric: true`.
5. **Controllers start at 0.** ModWheel, Expression, Pressure, and Timbre are 0 until the player uses
   them. Do not make Expression or Pressure a multiplier that the core sound depends on.
6. **Pressure drops to 0 at note-off.** A cutoff driven by pressure closes during the release.
7. **Per-voice sources on global parameters read 0.** This applies to the main `effects` chain
   and MIDI FX. Use a Route or another modulator, and choose its `globalMode`.
8. **Custom references are module-scoped.** A reference across a sub-module boundary reads 0.
   A missing layer-envelope reference makes the layer silent.
9. **The amplitude envelope must end at 0 after release.** Otherwise voices never end.
10. **Clamped sums hide mistakes.** Nothing warns you. A bias at a range edge plus a one-sided source can
    produce no audible modulation at all.
11. **PitchWheel → pitch bends twice.** Notes already bend by `pitchBendRange` (semitones, a patch-level
    integer). Use the PitchWheel source for other targets.
12. **Exponential knobs feel linear in JSON.** For a parameter whose curve gives more knob travel to small
    values (resonance, durations, frequencies), a weight that "looks small" can still be a large change
    at the low end.

## 13. Common mistakes in generated presets

- **Filter cutoff written as a fraction.** A `cutoff` of 0.1–0.3 with `keyTrack: true`, and nothing that
  opens it far, is a filter nearly closed at the fundamental. That is right for kicks and subs; other
  sounds want 2..6 octaves, or a low cutoff that an envelope opens by several octaves. Don't compensate
  with large Pressure or LFO weights: the tone then depends on aftertouch that most players don't send.
- **Resonance written as a fraction.** Values of 0.08–0.6 are below the neutral 0.707, and anything below
  the minimum of 0.1 is clamped.
- **Level that saturates.** `level` 1.6 + Velocity × 1.0, or 1.2 + 1.0, clamps at 2.0 for most of the
  velocity range. Use bias + weight ≤ 2, and normally ≤ 1.
- **Weights out of proportion to the source range.** For example: pan with a symmetric LFO at weight 1.09,
  plus Pressure 0.52, plus KeyTrack 0.28 (the pan range is −1..1); ModWheel × 3.0 on resonance; or
  Velocity × 2.0 on level.
- **A redundant long "sustain" segment.** A 10 s segment from 0.72 to 0.72 before the release adds
  nothing. Sustain is the hold at the end of segment `releaseSegmentIndex − 1`.
- **Core tone driven by controllers that start at 0.** ModWheel on resonance and Pressure on cutoff, with
  a bias that is unusable on its own.
- **Generic star labels.** A macro starred as "Value", or macros left with default names such as
  "Macro 1". Give the macro and its star a meaningful name.
- **Rates chosen without considering the effect.** A 25 Hz retriggered sine on pan sounds like rough
  audio-rate wobble, not motion. Typical motion rates are 0.05–8 Hz, or synced values of 0.25–4
  cycles/beat.

Good presets usually do this: they use few receives with deliberate depths, they put controller depth
control on the *weight* (an LFO weight with a bias of 0 and ModWheel on the weight), they use Velocity on
a filter-envelope weight rather than directly on the cutoff, and they star a small set of clearly named
macros or envelope times.
