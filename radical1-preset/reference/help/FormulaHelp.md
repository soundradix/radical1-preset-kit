<!--
The help panel of the formula editor (the "?" next to a formula), and the Formulas section of the
user manual's Reference (see manual/README.md).

  Text                                  a note shown above the lists
  ## Operators / Variables / Constants / Functions
  - `name`, `name`: text                what the names mean
  - `name` (generator): text            only in the Formula block; (effect): only in FormulaFx;
                                        (generator, effect): in both, but not in modulators

The formula editor highlights the names listed under Variables, Constants and Functions.
-->

Keep the limiter on while editing: a malformed formula can output extreme values.

## Operators
- `+ - * / ** %`: Arithmetic
- `== < >`: Comparison (false = 0, true = 1)
- `()`: Parentheses for grouping; within them, an expression can span lines
- `x = ...`: Names a value for the lines below it; the last line is the result

## Variables
- `h` (generator): Current harmonic (1 = fundamental)
- `ch` (generator): Current channel, -1 = left, 1 = right (amp only)
- `freq` (effect): Current partial's frequency
- `h` (effect): freq / fund
- `amp` (effect): Current partial's amplitude on this channel (amp only)
- `ch` (effect): Current channel, -1 = left, 1 = right (amp only)
- `fund`: Layer fundamental
- `time`: Time since voice start
- `gtime`: Global time
- `releaseTime`: Time since note release, otherwise 0
- `voiceCount`: Number of playing voices
- `voiceIndex`: Which voice am I? (0 to voiceCount-1)
- `noteIndex`: Increases with each new note
- `playhead`: Playhead position in beats
- `bpm`: Transport beats per minute

## Constants
- `pi`: 3.14159...
- `e`: Euler's number (2.71828...)
- `1j`: Imaginary unit (i)

## Functions
- `sin(x)`, `cos(x)`, `tanh(x)`, `exp(x)`, `log(x)`: Core math and wave functions
- `abs(x)`, `arg(x)`, `conj(x)`, `Re(x)`, `Im(x)`: Complex math
- `limit(x)`: Clamps to the ±1 range for stability
- `round(x)`, `max(x,y)`, `min(x,y)`: Rounding and comparison
- `noise(x)`: Smoothed noise (random at integers)
- `amp(ch)` (effect): Current partial's amplitude, balanced -1 (left) to 1 (right)
- `input(h,ch)` (effect): Input spectrum at harmonic h
- `<name>(h,ch)` (generator, effect): Spectrum of a side input at harmonic h. Any name that isn't built in becomes a side input, which you choose on the block
