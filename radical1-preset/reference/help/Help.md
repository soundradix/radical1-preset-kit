<!--
The help shown in the Help pane (the "?" on the spectrogram view) for every block and its controls,
and the Reference section of the user manual (see manual/README.md).

  # Layers / # Blocks / # Audio FX / # MIDI FX / # Modulators / # Modulator Effects / # Sources
                                        the kind of block
  ## Type                               the type as its registry names it, e.g. HarmonicDetune
  Text                                  what the block does
  - **Control**: text                   what a control does, by its label or help key

Write for sound designers and synth players, not DSP engineers: say what it does to the sound,
and enough of how that the controls make sense. Keep a block's text to two or three sentences
about it as a whole; describe each control in its own entry, in one or two sentences, rather than
in the block's text. HelpTest checks that every block and control is documented here, and nothing
else.
-->

# Layers

## Layer
A spectral synthesis chain of its own: usually a generator block followed by effect blocks. Layers
play in parallel and are summed into the spectral output, and their outputs can also be routed into
other blocks.

- **Add Block**: Adds a block to the end of the layer. Once the layer has no generator, it offers
  the generator types.
- **Amplitude**: The layer's level, shaped by its envelope. Unlike Volume, it also applies where the
  layer is routed into another block, such as Route or Mixer.
- **Cents**: Fine-tunes the layer's transposition in cents.
- **Envelope**: The envelope that shapes the layer's Amplitude. Choose any finite Envelope
  modulator.
- **Key Track**: Makes each note's pitch follow the key played. Switch it off for drones and fixed
  pitches: every note then plays at C4, transposed by the layer's pitch controls.
- **Mute**: Silences the layer in the spectral output. Its output can still be routed into other
  blocks.
- **Octaves**: Transposes the layer in whole octaves. To modulate the transposition, use Pitch.
- **Pan**: Places the layer's output in the stereo field.
- **Pitch**: Transposes the layer, like Octaves, Semitones and Cents, but can be modulated.
- **Semitones**: Transposes the layer in semitones, on top of the octaves.
- **Solo**: Makes this the only layer in the spectral output. The other layers can still be routed
  into blocks.
- **Volume**: The layer's level in the spectral output, applied after Amplitude. It does not affect
  the layer where it is routed into another block.

# Blocks

## AdditiveSample
Analyzes an audio file into its partials and plays them back as a resynthesized sound, transposed
to follow the note you play.

- **Loop**: Makes playback repeat the looped section instead of stopping at the end of the sample.
  Turning it on shows the Loop Start and Loop Length knobs.
- **Loop Length**: How long the looped section is. It applies only when looping is switched on.
- **Loop Start**: Where in the sample the looped section begins. It applies only when looping is
  switched on.
- **Normalize**: Appears only on blocks from older presets, which normalize the audio before
  analysis. Click to normalize the analyzed partials instead, as new blocks do.
- **Sample**: The file to play. Click to pick one from the Samples folder or open any WAV, AIFF,
  MP3 or .utu file. The arrows step through files, and you can also drop a file on the block.
- **Settings**: Opens the analysis settings, such as the fundamental (leave it empty to detect it)
  and how finely partials are tracked. Changing them analyzes the sample again.
- **Start**: Where in the sample playback begins when a note starts.

## AmpMod
Scales the level of every partial by the same amount. Modulate it to get tremolo or other level
movement in the middle of a chain.

- **Gain**: The level applied to the signal, from silence up to 400%. 100% leaves it unchanged.

## BasicOscillator
A classic oscillator built from the harmonics of the played note. It covers the sine, triangle,
square and sawtooth family, and the shapes between them.

- **Balance**: The mix of odd and even harmonics. Fully negative keeps only the odd ones
  (square-like), the center keeps both equally (saw-like), and fully positive keeps only the even
  ones.
- **Brightness**: How strong the upper harmonics are compared with the fundamental. 0 is a pure
  sine, and higher values let more harmonics through.
- **Presets**: Sets the knobs to a classic waveform: Sine, Triangle, Square or Sawtooth. It shows
  the waveform's name while the knobs still match it.
- **Sharpness**: The shape of the high-frequency rolloff. At low values the harmonics fade out
  quickly for a rounder tone. At high values they fade slowly for a long, buzzy top end.

## Comment
Holds a text note in the chain, so you can explain what a part of the patch does. It passes the
sound through unchanged.

- **Text**: Type your note here. It has no effect on the sound.

## Compress
An experimental level control for the whole signal. It measures the combined level of all
partials, turns the signal up when it is too quiet and down when it is too loud.

- **Attack**: How quickly the gain moves when the level crosses a threshold.
- **Hi Thresh**: The ceiling. The block turns down signals louder than this.
- **Lo Thresh**: The floor. The block turns up signals quieter than this. At its minimum, nothing
  is boosted.
- **Release**: Meant to set how quickly the gain recovers. Right now it has no effect: between the
  thresholds the gain simply stays at its last value.

## Deresonate
Removes steady, sustained partials and keeps what changes. Partials that hold a constant pitch and
level fade away. Attacks, level changes and fast-moving partials come through.

## Distortion
Adds harmonics by copying each harmonic into the harmonics above it, an octave up, two octaves up,
and so on, each copy weaker than the last. It works on the harmonic series of the played note, so
it pulls inharmonic content onto those harmonics.

- **Amount**: How strong the added harmonics are. Each octave further up is weaker by this factor.
  0 adds nothing.

## DrawSpectrum
A generator where you draw the level of each of the first 63 harmonics by hand. The drawn shape
follows the note you play.

## Filter
A filter that changes the level of each partial based on its frequency. It blends between
low-pass, band-pass and high-pass, with a resonant peak at the cutoff.

- **Altitude**: The filter type. 0 is low-pass, 1 is band-pass and 2 is high-pass, with smooth
  blends in between.
- **Cutoff**: The filter frequency. With key tracking on, it is in octaves above the note's
  fundamental. With key tracking off, it is a fixed frequency in Hz.
- **Key Track**: When on (the default), the cutoff follows the played note, so every note is
  filtered the same way. When off, the cutoff stays at a fixed frequency.
- **Mix**: How much filtering is applied. 100% is fully filtered and 0% is dry. Negative values
  invert the filter: they cut where it would normally pass.
- **Resonance**: The height of the peak at the cutoff. Higher values give a sharper, more ringing
  emphasis.
- **Width**: Stretches the filter across the spectrum. Higher values make the slopes gentler and
  the shape broader, and lower values make it steeper.

## Formula
Builds a sound from math expressions you type, which give the amplitude (`amp`) and the frequency
(`freq`) of each harmonic `h` over time. The frequency is `h*fund` unless you change it, where
`fund` is the note's fundamental. Every name in the expressions that isn't a built-in becomes a
knob.

- **Formula Help**: Shows or hides a reference panel that lists the operators, variables and
  functions you can use. The panel appears while you edit the formula.

## FormulaFx
Changes each partial of the incoming signal with math expressions you type, which give its new
amplitude (`amp`) and frequency (`freq`). In them, `amp` and `freq` are the partial's own
amplitude and frequency, and `h` is `freq` as a multiple of the note's fundamental `fund`. So
`amp*2` makes every partial louder, and `freq*2` moves every partial up an octave. Every name in
the expressions that isn't a built-in becomes a knob.

- **Formula Help**: Shows or hides a reference panel that lists the operators, variables and
  functions you can use. The panel appears while you edit the formula.

## HarmonicDetune
Shifts each partial up or down by a random amount, which roughens a clean harmonic sound into
something inharmonic or bell-like. The random pattern stays fixed until you change a seed.

- **Detune**: How far the partials can move, up to one fundamental's width either way.
- **Fast Seed**: Picks the random pattern. Even a small change gives a completely different one.
- **Slow Seed**: Also changes the random pattern, but gradually. Sweep it to make the partials
  drift smoothly.

## Identity
Passes the sound through unchanged. It is an internal, hidden block.

## Mixer
Combines several input signals into one, so you can blend sound sources or processing chains.

- **Add Channel**: Adds another input to the mix. To remove one, choose Delete Channel from that
  input's menu.
- **Level**: The volume of this input in the mix.
- **Pan**: The stereo position of this input.

## Module
Wraps a whole sub-patch, which can be loaded from a module preset, so you can use it as one block,
either as a sound source or as an effect. Its knobs are the parameters starred inside the
sub-patch.

- **Edit**: Opens the module, so you can see and edit the sub-patch inside it.

## Noisify
Adds random movement to the amplitude of each partial, which smears each one into a band of noise
around its frequency. Use it to turn clean tones breathy, airy or noisy.

- **Bandwidth**: How wide the noise band around each partial is, in Hz. 0 leaves the sound clean.

## Reduce
An experimental block that drops every partial quieter than a threshold and keeps at most 1024
partials. Use it to thin out dense material or to save CPU.

- **Threshold**: The level below which partials are removed.

## Resonator
Treats each partial of the main input as a string that rings at its frequency, and drives those
strings with the "exciter" input. The exciter's energy near each string's frequency sets it
ringing, so the output has the main input's pitches with the exciter's dynamics.

- **Exciter Gain**: How hard the exciter drives the strings.
- **Feedback**: How much of each string's ring carries over every Rate period. Below 100% it
  decays, around 100% it sustains, and above 100% it builds up (the block limits the overall level
  automatically).
- **Input Gain**: How much the main input's partial levels feed the ring. Louder partials ring on
  longer, up to the Feedback limit.
- **Rate**: The time period that Feedback applies to. Longer times give slower decays and swells.

## Route
A source that outputs a signal routed to it from somewhere else. Inside a Module, this is normally
the module's own input, so a layer there can process it.

## ShapingOscillator
An oscillator like BasicOscillator, but a repeating ripple shapes its harmonics. The ripple carves
regular notches into the spectrum, much like changing a pulse wave's width.

- **Brightness**: How strong the upper harmonics are compared with the fundamental. 0 is a pure
  sine, and higher values let more harmonics through.
- **Cycle Freq**: How quickly the ripple repeats across the harmonics. At 100% it alternates
  harmonic by harmonic (odd versus even). Lower values make wider, slower-moving notches.
- **Cycle Pos**: Moves the ripple pattern along the harmonics, which changes the harmonics it cuts.
  Sweep it for a PWM-like movement.
- **Presets**: Sets the knobs to a classic waveform: Sine, Triangle, Square or Sawtooth. It shows
  the waveform's name while the knobs still match it.
- **Sharpness**: The shape of the high-frequency rolloff. At low values the harmonics fade out
  quickly for a rounder tone. At high values they fade slowly for a long, buzzy top end.

## SidechainFilter
Filters the main input with the spectrum of the "filter" input. Each partial of the main input is
made louder or quieter according to how strong the filter input is at that frequency, so one sound
imprints its spectral shape on another, much like a vocoder.

- **Gain**: How strongly the filter input's levels shape the main input.
- **Mix**: How much of the effect is applied. 100% is fully filtered and 0% is dry. Negative values
  invert it, so the main input ducks where the filter input is loud.

## StretchTune
Stretches or squeezes the harmonic series around the fundamental, like the stretched tuning of a
piano. The fundamental stays in place, and each harmonic above it moves more than the one below.

- **Amount**: How many semitones the octave (the 2nd harmonic) moves. Higher harmonics move
  proportionally more. Positive values stretch the series and negative values compress it.

## Transpose
Shifts every partial up or down by the same musical interval.

- **Cents**: Drag to fine-tune the Shift in cents, up to just under half a semitone either way.
- **Octaves**: Drag to set the Shift in whole octaves, up to 3 either way.
- **Semitones**: Drag to set the Shift in semitones, on top of the octaves.
- **Shift**: The transposition in semitones, up to 3 octaves either way.

## Unison
Stacks several detuned copies of the input and spreads them across the stereo field, for a thick,
chorused sound.

- **Detune**: The spacing in pitch between neighboring copies.
- **Entropy**: How far each copy wanders randomly from the even spacing, which makes the stack less
  regular.
- **Mix**: The balance between the original signal and the unison stack.
- **Phase Align**: How closely the copies' starting phases line up. At 0% the phases are staggered
  for a smooth, even level. At 100% the copies start in phase, for a stronger, more coherent
  attack.
- **Spread**: How wide the copies are panned across the stereo field.
- **Voices**: How many copies to stack, from 2 to 16.

## WaterfallGlide
An experimental block where each partial glides to its new frequency instead of jumping. Ramp
lets each partial glide at a different speed, so they arrive one after another and cascade like a
waterfall.

- **Time**: How long the fundamental takes to glide. Longer times give slower, more obvious
  glides.
- **Ramp**: How much the glide time is multiplied for each octave above the fundamental. At x1,
  all partials glide together. At x2, each octave up takes twice as long. At x0.5, each octave up
  takes half as long, so the higher partials arrive first.

## WaveTable
Plays a wavetable file: a series of single-cycle waveforms that you move through. It plays them as
the harmonics of the played note.

- **Position**: Where in the table to play. Values between frames blend smoothly from one waveform
  to the next.
- **Wavetable**: The file to play. Click to pick one from the Wavetables folder or open any WAV
  file. The arrows step through files, and you can also drop a file on the block.

# Audio FX

## Chorus
Blends the sound with a copy of itself on a slowly swept short delay. The pitch wobble this
creates thickens and widens the tone. One LFO moves both channels together.

- **Intensity**: How far the delay sweeps (4–10 ms). Higher values give a deeper, more detuned
  wobble.
- **Mix**: Balance between dry and chorused signal. 50% gives the classic chorus; 100% leaves only
  the delayed copy, which sounds like pure vibrato.
- **Rate**: Speed of the sweep, from 0.01 to 10 Hz.

## Compressor
Evens out the level by turning down loud passages, so the sound stays present and steady instead
of jumping around. A fixed safety limiter on the output keeps peaks just below 0 dB.

- **Attack**: How quickly gain reduction starts once the signal gets loud (0.02–100 ms). Slower
  settings let more of each note's initial transient through.
- **Compression**: The overall amount. Turning it up lowers the threshold (−6 to −36 dB) and raises
  the ratio (1:1 to 20:1) together, and drives the input harder so the sound doesn't just get
  quieter.
- **Mix**: Blends compressed and dry signal, for parallel ("New York") compression.
- **Output**: Level after compression, ±24 dB.
- **Release**: How quickly the gain recovers after the signal drops (1 ms–1 s), or a note value
  when tempo-synced. It also releases a little faster on dense, heavily compressed material.
- **Sync**: Sets Release as a note value that follows the host tempo, instead of in milliseconds.

## Delay
A tape-style echo. Changing the delay time glides the playback head instead of jumping, so the
echoes bend in pitch. The repeats saturate gently inside the feedback loop.

- **Delay Time**: Time between echoes (2 ms–4 s), or a note value when tempo-synced.
- **Feedback**: How much of each echo feeds back into the next. Up to 100% the repeats fade out
  more and more slowly. Past 100% they grow until the saturation holds them, which gives runaway
  self-oscillation.
- **Mix**: Up to 50% the echoes fade in under the full dry signal. Above 50% the dry signal fades
  out, and 100% leaves only the echoes.
- **Ping Pong**: Bounces the echoes back and forth between the left and right channels.
- **Reverse**: Plays the echoes backwards, in chunks about half the delay time long.
- **Sync**: Sets Delay Time as a note value that follows the host tempo, instead of in
  milliseconds.

## Distortion
A waveshaper that adds harmonics by bending the waveform, from soft saturation to hard clipping.
Some automatic makeup gain makes up for level lost to the shaping.

- **Asymmetry**: Shapes the positive and negative halves of the wave differently, which adds even
  harmonics for a warmer, tube-like edge. The sign picks which half is squashed harder; at 0 both
  halves are treated the same.
- **Character**: The shape of the curve. Low values round off peaks gently; high values clip
  sharply, which sounds harsher and brighter.
- **Gain**: How hard the signal is driven into the curve, from 0 to 40. More gain means more
  distortion.
- **Mix**: Blends distorted and dry signal.
- **Presets**: Sets Character, Asymmetry and Mix to match a classic curve, such as Soft, Tube,
  Foldback or Hard. Gain is left alone, so it still sets the amount.

## Equalizer
A two-band parametric EQ. Each band is a bell that boosts or cuts around its frequency.

- **Band1 Freq**: Center frequency of the first band (20 Hz–20 kHz; default 250 Hz).
- **Band1 Gain**: Boost or cut for the first band, ±24 dB.
- **Band1 Q**: Bell shape, in steps from 1 to 4. Odd steps (1, 3) give a broad, gentle bell; even
  steps (2, 4) give a narrower, steeper one.
- **Band2 Freq**: Center frequency of the second band (20 Hz–20 kHz; default 1 kHz).
- **Band2 Gain**: Boost or cut for the second band, ±24 dB.
- **Band2 Q**: Bell shape for the second band, as for Band1 Q.

## Filter
A resonant filter for the whole mix. It removes the lows, the highs, or both around the cutoff,
and can add a resonant peak there.

- **Cutoff**: The frequency where the filter starts to act, up to 20 kHz. In bandpass mode it is
  the center of the passband.
- **Res**: Resonance, which boosts the sound around the cutoff. High settings give a sharp,
  whistling peak.
- **Style**: Ladder is a saturating, Moog-style design with a warmer, more aggressive resonance.
  SVF is a cleaner state-variable filter.
- **Type**: Lowpass keeps what is below the cutoff, Highpass keeps what is above it, and Bandpass
  keeps a band around it.

## Flanger
Mixes the sound with a copy on a very short, swept delay. This gives the classic "jet plane"
whoosh of moving comb-filter notches. The left and right sweeps are a quarter-cycle apart, which
gives a wide stereo image.

- **Depth**: How far the delay sweeps, up to 5 ms. More depth moves the notches across a wider
  range.
- **Feedback**: Feeds the delayed signal back into itself (−90% to +90%) for a more resonant,
  metallic sweep. Negative values give a hollower tone.
- **Mix**: Balance between dry and flanged signal. 50% gives the deepest notches.
- **Rate**: Speed of the sweep (0.01–10 Hz), or a note value when tempo-synced.
- **Sync**: Sets Rate as a note value that follows the host tempo, instead of in Hz.

## Gain
A simple volume control for any point in the chain.

- **Gain**: Level change, ±24 dB.

## Limiter
Holds peaks at the threshold, then raises the result so the loudest peaks land at 0 dB. This makes
the sound louder and denser. There is no look-ahead, so very fast transients can poke through.

- **Attack**: How quickly the limiter reacts to a peak (1 ms–5 s). Short settings catch more of
  each transient; longer ones let more punch through.
- **Clip**: Protect hard-clips any transient that still exceeds 0 dB after limiting. Off leaves
  such overshoots alone.
- **Release**: How quickly the gain recovers after a peak (1 ms–5 s). Short releases sound louder
  but can pump or distort low notes.
- **Stereo Link**: Link applies the same gain reduction to both channels, which keeps the stereo
  image stable. Dual Mono limits each channel on its own.
- **Threshold**: The level that peaks are held to before the gain is raised. Lower settings mean
  more limiting and a louder result.

## Phaser
Sweeps eight phase-shifting stages, tuned to musical intervals across an octave, to make moving
notches in the spectrum. The result is a swirling, vocal-like sweep. A triangle LFO moves the
notches down from about 840 Hz.

- **Depth**: How far down the sweep travels. Higher values cover a wider range of frequencies.
- **Feedback**: Feeds the output back into the stages, which sharpens the notches into resonant
  peaks. The knob gives finer control near the top of its range.
- **Mix**: Balance between dry and phased signal. 50% gives the strongest notches.
- **Rate**: Speed of the sweep, from 0.01 to 10 Hz.
- **Stereo Spread**: Offsets the right channel's sweep from the left by up to a quarter cycle, for
  a wider, more animated stereo image. 0% sweeps both channels together.

## Reverb
An algorithmic reverb that builds a lush, modulated tail from a network of delay lines and
diffusers.

- **Decay**: How long the tail rings out, from a short ambience up to about a minute.
- **Density**: How many parallel delay lines build the tail (1–12). More lines give a smoother,
  thicker tail.
- **Diffusion**: How many smearing stages each line uses (1–8). More stages blur echoes into a
  smooth wash; fewer stages leave more distinct reflections.
- **High Cut**: Removes highs above this frequency from the reverb only (400 Hz–22 kHz), for a
  darker tail.
- **Low Cut**: Removes lows below this frequency from the reverb only (20 Hz–1 kHz), to keep it
  from muddying the bass.
- **Mix**: Up to 50% the reverb fades in under the full dry signal. Above 50% the dry signal fades
  out, and 100% leaves only the reverb.
- **Mod Amount**: How much the delay lines wobble. This adds a chorus-like shimmer and smooths
  out metallic ringing.
- **Mod Rate**: Speed of that wobble.
- **Pre-delay**: Despite its name, this sets the length of the reverb's delay lines (20 ms–1 s),
  which acts as room size. Larger values give a bigger space with more widely spaced early
  echoes.

## RingModulator
Multiplies the sound by a sine wave. This replaces each frequency with sum and difference tones,
which gives clangorous, bell-like, or robotic timbres. At very low frequencies it acts as a
tremolo instead.

- **Frequency**: Frequency of the sine wave (0–8000 Hz). Below about 20 Hz you hear rhythmic
  pulsing; higher values give metallic, inharmonic tones.
- **Mix**: Balance between dry and ring-modulated signal.

# MIDI FX

## Arpeggiator
Turns held notes into a sequence that plays one note at a time at a steady speed. Hold a chord and
it plays the notes in turn, in the order and octave range that you set.

- **Align**: When on, the sequence is repeated or cut to exactly the number of steps in the box (1
  to 64). When synced, the sequence also lines up with the bar line.
- **Continuity**: When on, consecutive steps of the same key continue its voice instead of starting
  a new note on each step.
- **Mode**: The order of the notes: Up, Down, Up & Down, As Played, or Random (shuffled again each
  time the sequence starts over).
- **Octaves**: Plays the whole sequence again in this many octaves, each one higher than the last
  (1 to 8).
- **Pattern**: The sequence as editable text. Words such as asc, oct(2) or align(8) apply in order;
  acc(N) accents every Nth step and inv(N) plays N inversions.
- **Speed**: How fast the steps go: a note division of the host tempo when synced, or steps per
  second when free.
- **Swing**: Moves every second step later (positive) or earlier (negative), up to a full step. When
  synced, the swung steps are counted from the bar line.
- **Sync**: Locks the steps to the host tempo, so Speed is a note division and the steps fall on
  the beat grid.
- **Tremolo**: Repeats each note in this many octaves, one after the other, before it moves to the
  next note (1 to 4).

## DriftTune
Starts each new note in just intonation against the notes you already hold: the note snaps to the
nearest simple-ratio interval, then slowly drifts to its normal equal-tempered pitch. Chords start
pure and settle into standard tuning.

- **Grace Window**: For this long after you release all keys, a new note is still tuned against the
  last note. The effect fades the later you play, and after the window the note starts at its plain
  pitch.
- **Simplicity**: The largest number allowed in the interval ratios (1 to 20). Low values snap only
  to the purest intervals; high values offer many intervals, so notes move less.
- **Smoothing**: How long a note takes to drift from its just-tuned start to its equal-tempered
  pitch. At zero there is no drift, so notes stay in standard tuning.

## Glide
Merges notes that are close in pitch into one voice that slides between them, for legato and
portamento.

- **Glide Range**: How far apart, in semitones, two notes can be and still glide into one voice.
  Wider intervals start a separate voice; at 0 every note gets its own voice.
- **Grace Window**: For this long after you release a voice, a new note in range picks the voice up
  again and glides from where it stopped, instead of starting fresh.
- **Smoothing**: How long the slide to the new pitch takes. At zero the pitch jumps at once.
- **Target**: When several merged notes are held, picks the pitch that the voice follows: the Newest
  note, a blend weighted by Pressure (aftertouch), or the Average.

## Latch
Keeps notes sounding after you let go of the keys. Notes played while other keys are still down add
to the held chord. The first note after you let go of every key releases the old chord and starts a
new one.

## NoteContinuity
Treats every note on the same pitch as one continuous note. Playing a pitch that is already sounding
(for example from a doubled key or overlapping MIDI) continues the existing note instead of stacking
a second voice, and the note ends only when its last copy is released.

## Pedals
Adds sustain and sostenuto pedals, each driven by the MIDI controller (CC) that you choose.

- **Sostenuto**: The CC for the sostenuto pedal (66 by default), or None. It holds only the notes
  that were down when you pressed the pedal.
- **Sustain**: The CC for the sustain pedal (64 by default), or None. It holds every note until the
  pedal comes up.

## ToMonophonic
Makes the synth play one note at a time. A new note cuts off the current one, and releasing it
re-triggers the most recent key you are still holding (last-note priority).

## Tuning
Retunes incoming notes, either to standard equal temperament or to a scale built from the harmonic
series.

- **A4**: The reference pitch in Hz (440 by default). Changing it shifts every note by the same
  amount.
- **Prime**: The harmonic that the Primodal scale counts from (2, 3, 5, 7 or 11). Each semitone is
  tuned to the first harmonic above it that lands nearest, as a ratio to this one.
- **Root**: The key that the Primodal scale is built on, C to B. The root keeps its standard pitch.
- **Tuning**: Standard is normal 12-tone equal temperament. Primodal builds a 12-note scale from the
  harmonic series, set by Prime and Root.

# Modulators

## Envelope
A per-voice envelope that starts at each note-on and shapes its targets over the life of the note.
Pick a ready-made shape or build your own from segments.

- **Add Segment**: Custom mode: splits the selected segment in two at its halfway point, without
  changing the shape.
- **Amp**: Custom mode: the level of a point, 0–100%. Amp 0 is where the envelope starts. The
  selected segment runs from its left point to its right point.
- **Attack**: The time to rise from zero to full level at note-on.
- **Curve**: The shape of the selected segment, as the share of its time that it takes to cover
  half its travel. 50% is a straight line. Lower values move fast at first, higher values start
  slowly.
- **Decay**: The time to fall from full level to the Sustain level after the attack (and the hold).
- **Delete Segment**: Custom mode: removes the selected segment and gives its time to the next one.
  The last segment can't be deleted.
- **Hold**: AHDSR only: how long the envelope stays at full level after the attack before it
  decays.
- **Len**: Custom mode: the duration of the selected segment, up to 64 seconds.
- **Length**: Ramp only: the time to rise from zero to full level. With Release on, the ramp waits
  for note-off before it starts.
- **Next Segment**: Custom mode: selects the next segment to edit.
- **Preset**: Picks a ready-made shape (ADSR, AHDSR, One-Shot, Ramp), each with its own knobs, or
  Custom, where you edit the segments yourself. Editing the shape freely switches it to Custom.
- **Previous Segment**: Custom mode: selects the previous segment to edit.
- **Release**: ADSR/AHDSR: the time to fall to zero after note-off. One-Shot: the fall starts right
  after the attack. Ramp: a toggle that makes the ramp wait for note-off.
- **Release Point**: Custom mode: makes the selected segment the release. The envelope waits at the
  end of the segment before it until note-off. With no release point it never waits.
- **Sustain**: The level the envelope holds after the decay while the note is held.

## Formula
Calculates its output from a formula that you type, using built-in values such as time, fund, bpm,
playhead or voiceIndex. Any other name becomes a knob (0–100%). It runs per voice if it reads
per-voice values such as time or fund, and is global otherwise.

- **Formula Help**: Shows or hides a reference of the operators, variables, constants and functions
  that you can use. It appears while you edit the formula.

## KeyTrack
Follows the note that is played, per voice: the output rises with the pitch of the note, around a
center note that you choose.

- **Center**: The note where the output is 0.
- **Range**: How many semitones above or below Center the output reaches ±100%. Beyond that it
  stays there. At 0 it jumps between -100%, 0 and +100%.

## LFO
A repeating wave that moves its targets back and forth, from slow sweeps to fast wobble.

- **Freq**: The speed in cycles per second, up to 100 Hz. When Sync is on, it is a note length
  that locks to the host tempo and bars.
- **Phase**: Moves the wave through its cycle, 0–100% of a cycle. With Retrig, it sets where each
  note starts.
- **Retrig**: When on, each note restarts the wave. When off, all voices share one free-running
  wave.
- **Shape**: The wave: Sine, Saw, Square, Triangle or Random.
- **Symmetric**: Swings the wave around zero, above and below, instead of only above zero.
- **Sync**: Locks Freq to the host tempo as a note length. Without Retrig, the wave also lines up
  with the bars.

## MSEG
A shape that you draw from points and curves, played at a set rate as a modulator.

- **Grid**: The number of grid divisions across the shape (1 to 32). Snap and the Steps tool use it.
- **Loop**: When on, the shape repeats. When off, it plays once per note and holds the last point.
  Only available with Retrig on.
- **Phase**: Moves the position where playback starts, as a share of the shape's length. When Snap
  is on, it snaps to the grid.
- **Preset**: Browses saved MSEG shapes. Pick one to load it, save the current shape as a new
  preset, or clear the shape.
- **Rate**: The playback speed in cycles per second, up to 20 Hz. When Sync is on, it is a note
  length that locks to the host tempo.
- **Retrig**: When on, each note restarts the shape. When off, it runs free, all voices share it,
  and it always loops.
- **Snap**: Snaps points to the grid lines as you place and drag them.
- **Sync**: Locks Rate to the host tempo as a note length.
- **Tool**: Edit adds and drags points (drag a diamond to bend a curve, double-click a point to
  delete it). Draw paints the shape freehand. Steps paints flat steps, one grid cell each.

## Macro
One knob that you assign to many targets so that they move together.

- **Symmetric**: Changes the range from 0 to 100% to -100% to +100%. Turning it off moves negative
  values up to 0.
- **Value**: The macro's output. You can automate it from the host or modulate it like any other
  knob.

## Noise
Random values without smoothing. Each update gives a new value, which adds jitter and grit. All
voices share it.

- **Symmetric**: Centres the noise around zero, so it moves above and below zero instead of only
  above.

## Route
Sends another source through this modulator so that its effects can shape that source.

- **Source**: The source to send: velocity, pressure, the mod wheel, another modulator, and so on.

# Modulator Effects

## Aggregate
Merges this modulation across every playing voice into one shared value that all voices follow.

- **Mode**: How the voices combine: Max, Min, Latest (newest note), Average, or an average weighted
  by each note's velocity or pressure. These are the same choices as Global Mode, which appears when a
  per-note modulator is assigned to an effect.

## Approach
Makes the signal glide toward its input instead of jumping, with separate speeds for rising and
falling. Useful for slew limiting: fast attack with slow release, or the reverse.

- **Decrease**: How slowly the output follows when the input falls. This is roughly the time to
  cover two thirds of the gap. At zero, the output drops instantly.
- **Increase**: How slowly the output follows when the input rises. This is roughly the time to
  cover two thirds of the gap. At zero, the output jumps up instantly.
- **Initial**: The value the output starts from at each note, before it glides toward the input.

## Curve
Reshapes the signal with a bend. The incoming range is stretched from Begin to End and bent by
Curve on the way. The graph shows the result.

- **Begin**: The output when the input is at the bottom of its range. Set it above End to flip the
  signal.
- **Curve**: The input position where the output is halfway between Begin and End. At 50% the
  mapping is straight. Lower values rise fast and then level off, and higher values start slow.
- **End**: The output when the input is at the top of its range.

## Delay
Adds a delayed copy of the signal, like an echo for modulation. With feedback, the movement repeats
and fades out.

- **Delay Time**: How far behind the echo trails, from 2 ms to 3 s, or a note length when synced.
- **Feedback**: How much of the delayed signal goes back into the delay. Higher values make more
  and longer repeats.
- **Mix**: The balance between the original and the delayed signal. At 100% you hear only the
  delayed signal.
- **Sync**: Sets Delay Time in note lengths that lock to the host tempo.

## Derivative
Outputs how fast the signal changes instead of its value. A held signal gives zero, and fast
movement gives a large value.

- **Absolute**: When on (the default), direction is ignored, so both rising and falling give
  positive values. When off, falling gives negative values.
- **Scale**: Multiplies the result, which is clipped to the full modulation range. Raise it to
  respond to slow movement. Negative values invert it.
- **Smoothing**: How much the result is evened out over time. Low values react instantly but can
  be jittery. Higher values are steadier but lag behind.

## Filter
Smooths the signal or isolates its movement, like a filter for modulation. As a low-pass it rounds
off steps and jitter. As a high-pass it keeps only changes, and the output settles back to zero
when the input holds still.

- **Cutoff**: The filter frequency, 0.01 to 100 Hz. Lower values smooth more as a low-pass and
  pass only faster movement as a high-pass.
- **Low/High**: The blend from low-pass (0%) to high-pass (100%). At 50% the signal passes
  unfiltered at half level.

## Quantize
Snaps the signal to evenly spaced levels across its range, which turns smooth motion into
stair-steps.

- **Steps**: The number of equal steps across the range. With 1 step the output jumps between the
  two ends. At its maximum, the signal passes through unchanged.

# Sources

## PitchWheel
The pitch wheel's position, so it can bend more than pitch. It is the same for every voice.

## ModWheel
The mod wheel's position (MIDI CC 1), from 0 to 100%. It is the same for every voice.

## Expression
The expression pedal's position (MIDI CC 11), from 0 to 100%. It is the same for every voice.

## Velocity
How hard each note was struck, from 0 to 100%. Each voice keeps its own note's velocity for as long
as it sounds.

## Pressure
How hard you press each held key (aftertouch), from 0 to 100%. With an MPE controller every note
has its own pressure.

## Timbre
The per-note slide of an MPE controller (CC 74), usually moving your finger up or down the key,
from 0 to 100%.

## Random
A new random value, from 0 to 100%, for each note. It holds still for the life of the note, so
every note comes out a little different.
