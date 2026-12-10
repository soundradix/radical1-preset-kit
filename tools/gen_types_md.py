#!/usr/bin/env python3
"""Writes radical1-preset/reference/types.md: every block, effect and modulator type, what it does
(from Radical1's in-app help) and each parameter's JSON key, range and default (from the catalog)."""

import json
import re
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent / "radical1-preset"
sys.path.insert(0, str(SKILL / "scripts"))
import r1preset  # noqa: E402

SECTIONS = [
    ("blocks", "Blocks", "Blocks", "A layer's `generatorBlock.block` or one of its `effectBlocks[*].block`: "
     "`{\"type\": T, \"data\": {...}}`, wrapped in a sub-block `{\"block\", \"bypassed\", \"id\", \"inputBindings\"}`."),
    ("audioFx", "Audio FX", "Audio FX", "An entry of `data.effects.effects`: `{\"type\": T, \"data\": {...}}`. "
     "These process the mixed output, so they are global: per-voice sources read 0 here."),
    ("midiFx", "MIDI FX", "MIDI FX", "An entry of `data.midiFx.chain`: `{\"type\": T, \"data\": {...}}`."),
    ("modulators", "Modulators", "Modulators", "The `source` of an entry of `modulators.modulators`: "
     "`{\"tag\": \"Modulator::T\", \"data\": {...}}`. See modulation.md for output ranges."),
    ("modulatorEffects", "Modulator Effects", "Modulator Effects", "An entry of a modulator's `modulatorEffects`: "
     "`{\"source\": {\"tag\": \"ModulatorEffect::T\", \"data\": {...}}, \"bypass\": false}`."),
]


def help_sections(text):
    text = re.sub(r"\A\s*<!--.*?-->\s*", "", text, flags=re.S)
    out, kind, name = {}, None, None
    for line in text.splitlines():
        if line.startswith("# "):
            kind, name = line[2:].strip(), None
        elif line.startswith("## "):
            name = line[3:].strip()
            out[(kind, name)] = []
        elif name is not None:
            out[(kind, name)].append(line)
    parsed = {}
    for key, lines in out.items():
        body = "\n".join(lines).strip()
        bullets = re.split(r"\n(?=- \*\*)", body)
        prose = bullets[0] if not bullets[0].startswith("- **") else ""
        controls = {}
        for b in bullets[1 if prose else 0:]:
            m = re.match(r"- \*\*(.+?)\*\*: (.*)", b, flags=re.S)
            if m:
                controls[m.group(1)] = " ".join(m.group(2).split())
        parsed[key] = (" ".join(prose.split()), controls)
    return parsed


# What the catalog and the help can't say
NOTES = {
    ("midiFx", "Arpeggiator"): """`pattern` is the arpeggio as words separated by single spaces, applied in order. If any word is not
one of these, the whole pattern is ignored and notes play as held:
`asPlayed`, `asc`, `desc`, `perm` (random order) choose the order; `oct(N)` repeats the sequence in N
octaves (1..8); `trem(N)` repeats each note in N octaves (1..4); `rev` reverses the sequence and `fr`
plays it forward then back; `align(N)` repeats or cuts the sequence to N steps (1..64); `acc(N)`
accents every Nth step; `inv(N)` plays N inversions. The UI's modes write: Up `asc`, Down `asc rev`,
Up & Down `asc fr`, As Played `asPlayed`, Random `perm`, with `oct`/`trem` after the order word and
before `rev`/`fr`, e.g. `asc oct(2) fr align(16)`.""",
    ("blocks", "Formula"): """`amplitudeExpression` and `frequencyExpression` are formulas (see `help/FormulaHelp.md`), worked
out for each harmonic `h`. Every name a formula reads that isn't built in is a knob: a `["Name", parameter]`
entry in `parameters.params`, 0..1 (the knob shows 0..100 %). The frequency can't read `ch`. If Radical1
can't use a formula, it keeps `1/h**2` (amplitude) or `h*fund` (frequency) and doesn't tell anyone.
Calling a function that isn't built in reads a side input, bound in the sub-block's `inputBindings`;
unbound, it reads 0. A result that isn't a finite number, or is enormous, becomes 0. `validate` checks all of this,
but not the values: work out the spectrum at a few notes and knob settings yourself. `fund` is the
layer's fundamental in Hz, after the layer's `pitch`. `log` is the natural logarithm. `noise(x)` is
smooth, about 0..1, and random at whole numbers.""",
    ("blocks", "FormulaFx"): """Like Formula, but it transforms its input: `freq`, `amp` and `h` (= freq / fund) describe each
incoming partial, and `input(h, ch)` reads the input at any harmonic. The frequency can't read `ch` or
`amp`. If Radical1 can't use a formula, it keeps `amp` or `freq`, which pass the input through.""",
    ("modulators", "Formula"): """`expr` is a formula (see `help/FormulaHelp.md`). It can call only the built-in functions;
otherwise Radical1 keeps `0`. Every name it reads that isn't built in is a knob in `params.params`, 0..1.
Its output is not clamped, so keep it in 0..1 (or ±1) like the other sources, and weights mean what they say.""",
    ("blocks", "BasicOscillator"): """The UI's waveform menu writes these values (`brightness`, `sharpness`, `balance`): Sine 0, 1, 0;
Triangle 0.25, 1, -1; Square 0.5, 1, -1; Sawtooth 0.5, 1, 0. Values in between give the shapes between.""",
    ("blocks", "ShapingOscillator"): """The UI's waveform menu writes `brightness` and `sharpness` as BasicOscillator does. Square sets
`cycleFreq` 1 and `cyclePos` 0.5. The others set `cycleFreq` 0, which Radical1 reads as 0.001, the
bottom of its range: write 0.001.""",
    ("audioFx", "Distortion"): """`makeup` restores the level that the distortion takes away: 0 adds no gain, 1 restores the full
level. New presets use 0.5.""",
    ("midiFx", "Glide"): """Notes that merge share one voice, so its envelopes keep running and don't restart: that is legato.
A note more than `glideRange` semitones from every held note starts a new voice with fresh envelopes.
`smoothing` is the slide time and `graceWindow` the pick-up time, both in seconds. Put Glide before
Pedals: after it, the sustain pedal holds released keys, so new notes merge into the sustained voice
and glide from it. For a mono lead,
put Glide before ToMonophonic: notes within range slide, and the rest cut the old note off and start
again. Radical1 Solo puts a ToMonophonic at the end of the chain itself.""",
    ("midiFx", "ToMonophonic"): """Each new note ends the current one and starts a new voice, so envelopes restart on every note. Put
Glide before it to make notes within Glide's range legato.""",
    ("modulators", "MSEG"): "The help says Rate goes up to 20 Hz; Radical1 1.0 accepts up to 100 Hz (the table is right).",
    ("modulators", "Envelope"): "Segments are explained in modulation.md, under Envelope.",
}


def plain_keys(node, params, path=""):
    """The keys of a default JSON that aren't parameters: switches, choices, plain numbers."""
    out = []
    if isinstance(node, dict):
        if {"bias", "receives", "starredName"} <= node.keys():
            return []
        for k, v in node.items():
            p = f"{path}.{k}" if path else k
            if isinstance(v, (dict, list)) and not (isinstance(v, dict) and "tag" in v and "data" in v and not v["data"]):
                out += plain_keys(v, params, p)
            elif p not in ("type", "source.tag", "tag"):
                out.append((p, v))
    return out


def plain_range(section, type_name, path):
    p = r1preset.PLAIN_RANGES.get((section, type_name, path))
    return f" ({r1preset.fmt(p.lo)} .. {r1preset.fmt(p.hi)} {p.unit})" if p else ""


def cell(text):
    return str(text).replace("|", "\\|")


def main():
    catalog = r1preset.CATALOG
    help_ = help_sections((SKILL / "reference" / "help" / "Help.md").read_text())
    out = [
        "# Types and parameters (Radical1 1.0, schema 166)",
        "",
        "Generated by `tools/gen_types_md.py` from the parameter catalog and Radical1's in-app help.",
        "For one type at a time, `scripts/r1preset.py params TYPE` prints the same, and",
        "`scripts/r1preset.py snippet TYPE` prints its default JSON.",
        "",
        "Columns: **range** is what the value may be (Radical1 clamps anything outside it); **reads** is",
        "the value at 0, 25, 50, 75 and 100 % of the knob's travel and what the knob shows for it, which",
        "tells you the unit and the curve (`1.44 → 144c` means the value is in semitones); **depth** is",
        "the range of a modulation weight on it. A path with `{Name}` is the `[\"Name\", parameter]` pair",
        "of that name in the list.",
        "",
    ]
    out += ["## Patch and layers", "",
            "The patch's and each layer's own parameters (`r1preset.py params Layer`). Paths are from the top of the file.", "",
            "| JSON path | range | default | reads | depth |", "|---|---|---|---|---|"]
    for path, spec in catalog["patch"].items():
        reads = r1preset.readings(spec, " · ")
        out.append(f"| `{path}` | {r1preset.fmt(spec['min'])} .. {r1preset.fmt(spec['max'])} | {r1preset.fmt(spec['default'])} "
                   f"| {cell(reads)} | ±{r1preset.fmt(r1preset.weight_range(spec)[1])} |")
    out += ["", "Plain numbers (not modulatable):", ""]
    out += [f"- `{key[1]}`: {r1preset.fmt(p.lo)} .. {r1preset.fmt(p.hi)} {p.unit}"
            for key, p in r1preset.PLAIN_RANGES.items() if key[0] == "patch"]
    out += ["", "In the UI, Amplitude is `level`; Octaves, Semitones, Cents and Pitch are all `pitch.pitch` (in "
            "semitones); Volume is `volume`.", ""]
    _, layer_help = help_.get(("Layers", "Layer"), ("", {}))
    if layer_help:
        out += ["", "Layer controls, as the help describes them:", ""] + [f"- **{k}**: {v}" for k, v in layer_help.items()]
    out.append("")

    for section, title, help_kind, intro in SECTIONS:
        out += [f"## {title}", "", intro, ""]
        for t, entry in catalog[section].items():
            prose, controls = help_.get((help_kind, t), ("", {}))
            roles = ""
            if section == "blocks":
                roles = " — " + "/".join(r for r in ("generator", "effect") if entry[r]) + f" ({entry['category']})"
            out += [f"### {t}{roles}", ""]
            if prose:
                out += [prose, ""]
            params = entry["parameters"]
            documented = set()
            if params:
                out += ["| JSON path | label | range | default | reads | depth | what it does |", "|---|---|---|---|---|---|---|"]
                for path, spec in params.items():
                    label = spec.get("label", "")
                    documented.add(label)
                    reads = r1preset.readings(spec, " · ")
                    default = r1preset.fmt(spec["default"]) if "default" in spec else "varies"
                    out.append(
                        f"| `{cell(path)}` | {cell(label)} | {r1preset.fmt(spec['min'])} .. {r1preset.fmt(spec['max'])} "
                        f"| {default} | {cell(reads)} | ±{r1preset.fmt(r1preset.weight_range(spec)[1])} | {cell(controls.get(label, ''))} |")
                out.append("")
            for variant in entry.get("variants", []):
                (when, value), = variant["when"].items()
                for path, spec in variant["parameters"].items():
                    reads = r1preset.readings(spec, " · ")
                    out.append(f"When `{when}` is `{json.dumps(value)}`, `{path}` is {r1preset.fmt(spec['min'])} .. "
                               f"{r1preset.fmt(spec['max'])} and reads {reads}.")
                out.append("")
            plain = plain_keys(entry["default"], params)
            if plain:
                out += ["Other keys, with their defaults: " + ", ".join(f"`{p}` = `{r1preset.fmt(v) if isinstance(v, float) else json.dumps(v)}`" + plain_range(section, t, p)
                                                                    for p, v in plain), ""]
            for key, p in r1preset.PLAIN_RANGES.items():
                if key[:2] == (section, t) and key[-1].endswith(".bias"):
                    out += [f"`{key[-1]}` has an effect only within {r1preset.fmt(p.lo)} .. {r1preset.fmt(p.hi)}: {p.unit}.", ""]
            if (section, t) in NOTES:
                out += [NOTES[(section, t)], ""]
            rest = {k: v for k, v in controls.items() if k not in documented}
            if rest:
                out += ["Other controls (plain fields, switches and choices):", ""]
                out += [f"- **{k}**: {v}" for k, v in rest.items()]
                out.append("")
    (SKILL / "reference" / "types.md").write_text("\n".join(out))


if __name__ == "__main__":
    main()
