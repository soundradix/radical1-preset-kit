#!/usr/bin/env python3
"""Author and check Radical1 presets (.r1preset), schema version 166 (Radical1 1.0).

    r1preset.py validate FILE...       schema, ranges, references and sanity checks
    r1preset.py summary FILE           a compact, readable outline of a preset
    r1preset.py types                  every block, effect and modulator type
    r1preset.py params TYPE            a type's parameters: range, default, units
    r1preset.py snippet TYPE [NAME]    a type's default JSON, ready to paste, with fresh ids
                                       (TYPE may need its section: audioFx/Delay, modulatorEffects/Delay)
    r1preset.py id NAME                a fresh id, "<32 hex>:<NAME>"

Needs only the Python 3 standard library.
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
import uuid
from dataclasses import dataclass, field
from pathlib import Path

import r1formula

HERE = Path(__file__).resolve().parent
REFERENCE = HERE.parent / "reference"
SCHEMA_VERSION = 166

ID_RE = re.compile(r"^([0-9a-f]{32}):(.*)$", re.S)
SECTIONS = ("blocks", "audioFx", "midiFx", "modulators", "modulatorEffects")


def load_json(path: Path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


SCHEMA = load_json(REFERENCE / "schema" / f"patch_{SCHEMA_VERSION}.json")
CATALOG = load_json(REFERENCE / "catalog.json")


def new_id(name: str) -> str:
    return f"{uuid.uuid4().hex}:{name}"


def num(v) -> float:
    if v == "inf":
        return math.inf
    if v == "-inf":
        return -math.inf
    return float(v)


def fmt(v) -> str:
    if isinstance(v, str):
        return v
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    return f"{v:.4g}" if isinstance(v, float) else str(v)


# ---------------------------------------------------------------- schema ----


class SchemaChecker:
    """The subset of JSON Schema draft-07 the Radical1 schema uses, checked the way Radical1 does:
    every listed key is required, and a key the schema doesn't list fails the load."""

    def __init__(self, schema):
        self.defs = schema["definitions"]
        self.top = schema

    def resolve(self, s):
        while "$ref" in s:
            s = self.defs[s["$ref"].split("/")[-1]]
        return s

    def check(self, value, s=None, path="$") -> list[str]:
        s = self.resolve(self.top if s is None else s)
        if "oneOf" in s:
            return self.check_one_of(value, s["oneOf"], path)
        if "const" in s:
            return [] if value == s["const"] else [f"{path}: expected {json.dumps(s['const'])}, got {json.dumps(value)[:80]}"]
        t = s.get("type")
        if t is None:
            return []
        if t == "object":
            if not isinstance(value, dict):
                return [f"{path}: expected an object, got {json.dumps(value)[:80]}"]
            props = s.get("properties", {})
            errors = [f"{path}: missing key {k!r}" for k in s.get("required", props) if k not in value]
            for k, v in value.items():
                if k not in props:
                    errors.append(f"{path}: unknown key {k!r} (Radical1 refuses to load it; expected one of {sorted(props)})")
                else:
                    errors += self.check(v, props[k], f"{path}.{k}")
            return errors
        if t == "array":
            if not isinstance(value, list):
                return [f"{path}: expected an array, got {json.dumps(value)[:80]}"]
            items = s.get("items")
            if isinstance(items, list):
                if len(value) != len(items):
                    return [f"{path}: expected exactly {len(items)} items, got {len(value)}"]
                return [e for i, (v, it) in enumerate(zip(value, items)) for e in self.check(v, it, f"{path}[{i}]")]
            if items is None:
                return []
            return [e for i, v in enumerate(value) for e in self.check(v, items, f"{path}[{i}]")]
        ok = {
            "string": lambda v: isinstance(v, str),
            "boolean": lambda v: isinstance(v, bool),
            "integer": lambda v: isinstance(v, int) and not isinstance(v, bool),
            "number": lambda v: isinstance(v, (int, float)) and not isinstance(v, bool),
            "null": lambda v: v is None,
        }[t](value)
        return [] if ok else [f"{path}: expected {t}, got {json.dumps(value)[:80]}"]

    def discriminator(self, option):
        option = self.resolve(option)
        for key in ("type", "tag"):
            const = option.get("properties", {}).get(key, {}).get("const")
            if const is not None:
                return key, const
        return None

    def check_one_of(self, value, options, path):
        failures = []
        for option in options:
            errors = self.check(value, option, path)
            if not errors:
                return []
            failures.append((option, errors))
        # A tagged union: report the errors of the branch the value names, not every branch's.
        if isinstance(value, dict):
            for option, errors in failures:
                d = self.discriminator(option)
                if d and value.get(d[0]) == d[1]:
                    return errors
            names = [d[1] for o in options if (d := self.discriminator(o))]
            if names:
                key = self.discriminator(options[0])[0]
                return [f"{path}: {key} {json.dumps(value.get(key))} is not one of {names}"]
        best = min(failures, key=lambda f: len(f[1]))[1]
        return best if len(best) <= 3 else [f"{path}: matches none of the allowed forms; e.g. " + best[0]]


# ------------------------------------------------------------- semantics ----


@dataclass
class Report:
    rejected: list[str] = field(default_factory=list)  # Radical1 refuses to load the preset
    errors: list[str] = field(default_factory=list)  # it loads, but something is silently wrong
    warnings: list[str] = field(default_factory=list)  # likely a mistake

    @property
    def failed(self):
        return bool(self.rejected or self.errors)

    def reject(self, path, msg):
        self.rejected.append(f"{path}: {msg}")

    def error(self, path, msg):
        self.errors.append(f"{path}: {msg}")

    def warn(self, path, msg):
        self.warnings.append(f"{path}: {msg}")


def split_path(pattern):
    """`data.params{Gain}.x[*]` -> ['data', 'params{Gain}', 'x[*]']"""
    return re.findall(r"[^.\[{]+(?:\[\*\]|\{[^}]*\})*", pattern)


def walk_pattern(node, parts, path):
    """Yields (path, value) for each match of a catalog path. `[*]` is every element of an array;
    `{Name}` is the value of the `[Name, value]` pair in an array of pairs."""
    if not parts:
        yield path, node
        return
    key, *selectors = re.findall(r"^[^\[{]+|\[\*\]|\{[^}]*\}", parts[0])
    if not isinstance(node, dict) or key not in node:
        return
    nodes = [(f"{path}.{key}", node[key])]
    for sel in selectors:
        if sel == "[*]":
            nodes = [(f"{p}[{i}]", v) for p, n in nodes if isinstance(n, list) for i, v in enumerate(n)]
        else:
            name = sel[1:-1]
            nodes = [(f"{p}[{i}][1]", v[1]) for p, n in nodes if isinstance(n, list)
                     for i, v in enumerate(n) if isinstance(v, list) and len(v) == 2 and v[0] == name]
    for p, n in nodes:
        yield from walk_pattern(n, parts[1:], p)


def get_path(node, dotted):
    for key, index in re.findall(r"([^.\[]+)|\[(\d+)\]", dotted):
        try:
            node = node[key] if key else node[int(index)]
        except (KeyError, IndexError, TypeError):
            return None
    return node


def find_keys(node, key, path):
    if isinstance(node, dict):
        for k, v in node.items():
            if k == key:
                yield f"{path}.{k}", v
            else:
                yield from find_keys(v, key, f"{path}.{k}")
    elif isinstance(node, list):
        for i, v in enumerate(node):
            yield from find_keys(v, key, f"{path}[{i}]")


def id_uuid(value):
    m = ID_RE.match(value) if isinstance(value, str) else None
    return m.group(1) if m else None


def weight_range(spec):
    lo, hi = num(spec["weightMin"]), num(spec["weightMax"])
    return (lo, hi) if lo <= hi else (-math.inf, math.inf)  # an integer curve's depth overflows


def readings(spec, sep=" | ") -> str:
    """What the knob shows for values along its travel, which tells the unit: `1.44 → 144c` is semitones."""
    return sep.join(f"{fmt(s['value'])} → {s['text']}" for s in spec["samples"])


def unit_of(spec) -> str:
    first, last = spec["samples"][0], spec["samples"][-1]
    return f" (the knob shows {fmt(first['value'])} as {first['text']} and {fmt(last['value'])} as {last['text']})"


@dataclass(frozen=True)
class Plain:
    """A plain (unmodulatable) number the catalog's ParameterModels don't cover."""
    lo: float
    hi: float
    unit: str
    soft: bool = False  # outside is unusual rather than wrong


PLAIN_RANGES = {
    ("patch", "data.polyphony"): Plain(1, 100, "voices"),
    ("patch", "data.pitchBendRange"): Plain(0, 48, "semitones"),
    ("patch", "data.gain"): Plain(0.0, 1.0, "linear gain (1 = 0 dB)"),
    ("patch", "data.synth.layers[*].volume"): Plain(0.0, 1.0, "linear gain (1 = 0 dB)"),
    ("patch", "data.synth.layers[*].color[*]"): Plain(0.0, 1.0, "RGBA component"),
    ("patch", "data.synth.modulators.modulators[*].color[*]"): Plain(0.0, 1.0, "RGBA component"),
    ("blocks", "Unison", "data.numVoices"): Plain(2, 16, "voices (even)"),
    ("audioFx", "Distortion", "data.makeup"): Plain(0.0, 1.0, "0 adds no gain, 1 restores the full level", soft=True),
    ("audioFx", "Reverb", "data.Density"): Plain(1, 12, "integer"),
    ("audioFx", "Reverb", "data.Diffusion"): Plain(1, 8, "integer"),
    ("audioFx", "Reverb", "data.Pre-delay"): Plain(0.0, math.inf, "seconds: the length of the delay lines, so the "
                                                         "room size; only 0.02 .. 1 makes a difference"),
    ("audioFx", "Reverb", "data.Decay.bias"): Plain(0.05, 60.0, "seconds; the reverb treats anything longer as 60",
                                                    soft=True),
    ("midiFx", "Pedals", "data.sustainCc"): Plain(0, 127, "MIDI CC"),
    ("midiFx", "Pedals", "data.sostenutoCc"): Plain(0, 127, "MIDI CC"),
    ("midiFx", "Tuning", "data.a4"): Plain(380.0, 480.0, "Hz", soft=True),
    ("modulators", "KeyTrack", "data.centerKey"): Plain(0, 127, "MIDI note"),
    ("modulators", "MSEG", "data.points[*].time"): Plain(0.0, 1.0, "fraction of the cycle"),
    ("modulators", "MSEG", "data.points[*].amplitude"): Plain(0.0, 1.0, "", soft=True),
    ("modulators", "MSEG", "data.points[*].curve"): Plain(0.0, 1.0, "half point"),
}

# A formula's free names are its knobs: 0..1, shown as a percentage.
FORMULA_KNOB = {"min": 0.0, "max": 1.0, "default": 0.0, "weightMin": -1.0, "weightMax": 1.0,
                "samples": [{"knob": k, "value": k, "text": f"{k:.0%}"} for k in (0.0, 0.25, 0.5, 0.75, 1.0)]}
VOICE_VARIABLES = {"time", "fund", "gtime", "releaseTime", "voiceCount", "voiceIndex", "noteIndex", "playhead", "bpm"}


@dataclass(frozen=True)
class FormulaLanguage:
    rows: frozenset       # per-partial variables, which aren't knobs
    channel: frozenset    # differ between the channels, so a frequency can't read them
    functions: frozenset  # the block's own functions, which aren't side inputs
    main_input: bool
    defaults: dict        # what Radical1 keeps when it refuses an expression


FORMULA_BLOCKS = {
    "Formula": FormulaLanguage(frozenset({"h", "ch"}), frozenset({"ch"}), frozenset(), False,
                               {"amplitudeExpression": "1/h**2", "frequencyExpression": "h*fund"}),
    "FormulaFx": FormulaLanguage(frozenset({"h", "ch", "freq", "amp"}), frozenset({"ch", "amp"}), frozenset({"amp"}), True,
                                 {"amplitudeExpression": "amp", "frequencyExpression": "freq"}),
}

FORMULA_KNOB_PATHS = {("blocks", "Formula"): "data.parameters.params", ("blocks", "FormulaFx"): "data.parameters.params",
                      ("modulators", "Formula"): "data.params.params"}

SOURCE_RANGES = {
    "ParameterSource::PitchWheel": (-1.0, 1.0),
}


class Scope:
    """One module: its modulators, which only its own parameters can reference."""

    def __init__(self, module):
        self.modulators = {}
        for mod in ((module.get("modulators") or {}).get("modulators")) or []:
            uid = id_uuid(mod.get("id"))
            if uid:
                self.modulators[uid] = mod


class Validator:
    def __init__(self, preset, report: Report):
        self.preset = preset
        self.r = report
        self.referenced: set[str] = set()

    # -- modulation sources --

    def source_range(self, source, scope, seen=()):
        """What a source outputs, so what a weight of 1 on it means."""
        tag = (source or {}).get("tag", "")
        if tag != "ParameterSource::Custom":
            return SOURCE_RANGES.get(tag, (0.0, 1.0))
        uid = id_uuid(((source or {}).get("data") or {}).get("name"))
        mod = scope.modulators.get(uid)
        if mod is None or uid in seen:
            return 0.0, 0.0
        src = mod.get("source") or {}
        data = src.get("data") if isinstance(src.get("data"), dict) else {}
        kind = src.get("tag", "")
        symmetric = data.get("symmetric") is True
        if kind in ("Modulator::LFO", "Modulator::Noise") and symmetric:
            return -0.5, 0.5
        if kind == "Modulator::KeyTrack" or (kind == "Modulator::Macro" and symmetric):
            return -1.0, 1.0
        if kind == "Modulator::Route":
            return self.source_range(data.get("source"), scope, seen + (uid,))
        return 0.0, 1.0

    def check_sources(self, pm, path, scope):
        """Every receive's source, at any depth, must be one this module can see."""
        for i, rcv in enumerate(pm.get("receives") or []):
            rpath = f"{path}.receives[{i}]"
            self.check_source(rcv.get("source") or {}, f"{rpath}.source", scope)
            if isinstance(rcv.get("weight"), dict):
                self.check_sources(rcv["weight"], f"{rpath}.weight", scope)

    def check_source(self, source, path, scope):
        if source.get("tag") != "ParameterSource::Custom":
            return
        name = (source.get("data") or {}).get("name")
        uid = id_uuid(name)
        if name is None:
            self.r.warn(path, "a Custom source with no modulator reads 0")
        elif uid is None:
            self.r.error(path, f"modulator reference {name!r} is not an id ('<32 hex>:<name>')")
        elif uid not in scope.modulators:
            self.r.error(path, f"refers to modulator {name!r}, which this module doesn't define; it reads 0")
        else:
            self.referenced.add(uid)
            defined = scope.modulators[uid].get("id")
            if defined != name:
                self.r.warn(path, f"says {name!r} but the modulator is {defined!r}; keep the names in step")

    # -- parameters --

    def reach(self, pm, scope):
        """The lowest and highest bias plus modulation, before clamping; a weight's own modulation counts."""
        lo = hi = num_or(pm.get("bias"), 0.0)
        for rcv in pm.get("receives") or []:
            wlo, whi = self.reach(rcv.get("weight") or {}, scope)
            slo, shi = self.source_range(rcv.get("source"), scope)
            products = [w * s for w in (wlo, whi) for s in (slo, shi)]
            lo += min(products)
            hi += max(products)
        return lo, hi

    def check_param(self, pm, spec, path, what, scope):
        if not isinstance(pm, dict) or "bias" not in pm:
            return
        lo, hi = num(spec["min"]), num(spec["max"])
        try:
            b = num(pm["bias"])
        except (TypeError, ValueError):
            return
        unit = unit_of(spec)
        if not lo <= b <= hi:
            msg = f"{fmt(b)} is outside {what}'s range [{fmt(lo)}, {fmt(hi)}]{unit}; Radical1 clamps it"
            near = math.isfinite(hi - lo) and min(abs(b - lo), abs(b - hi)) <= 0.005 * (hi - lo)
            (self.r.warn if near else self.r.error)(f"{path}.bias", msg)
        wlo, whi = weight_range(spec)
        for i, rcv in enumerate(pm.get("receives") or []):
            rpath = f"{path}.receives[{i}]"
            weight = rcv.get("weight") or {}
            try:
                w = num(weight.get("bias"))
            except (TypeError, ValueError):
                continue
            if not wlo <= w <= whi:
                self.r.error(f"{rpath}.weight.bias", f"{fmt(w)} is outside the modulation depth range "
                                                     f"[{fmt(wlo)}, {fmt(whi)}] of {what}")
            if w == 0 and not weight.get("receives"):
                self.r.warn(rpath, "weight 0 with nothing modulating it: this modulation does nothing")
        lo_total, hi_total = self.reach(pm, scope)
        if pm.get("receives") and (hi_total <= lo or lo_total >= hi):
            self.r.warn(path, f"bias plus modulation always lies outside [{fmt(lo)}, {fmt(hi)}]: the parameter "
                              f"sits clamped at one end and the modulation is inaudible")
        elif pm.get("receives") and hi_total > lo_total:
            inside = min(hi_total, hi) - max(lo_total, lo)
            if inside / (hi_total - lo_total) < 0.45:
                self.r.warn(path, f"bias plus modulation spans [{fmt(lo_total)}, {fmt(hi_total)}] but the range is "
                                  f"[{fmt(lo)}, {fmt(hi)}]: {1 - inside / (hi_total - lo_total):.0%} of the modulation is clamped away")

    def check_type_params(self, section, type_name, obj, path, label, scope):
        entry = CATALOG[section].get(type_name)
        if entry is None:
            return
        params = dict(entry["parameters"])
        for variant in entry.get("variants", []):
            if all(get_path(obj, k) == v for k, v in variant["when"].items()):
                params.update(variant["parameters"])
        for pattern, spec in params.items():
            if re.search(r"\[\d+\]", pattern):
                continue
            for p, pm in walk_pattern(obj, split_path(pattern), path):
                self.check_param(pm, spec, p, f"{label} {spec.get('label') or pattern.split('.')[-1]!r}", scope)
        for key, plain in PLAIN_RANGES.items():
            if key[0] == section and key[1:-1] == (type_name,):
                self.check_plain(obj, key[-1], path, plain)

    def check_plain(self, root, pattern, path, plain: Plain):
        for p, v in walk_pattern(root, split_path(pattern), path):
            if isinstance(v, (int, float)) and not isinstance(v, bool) and not plain.lo <= v <= plain.hi:
                (self.r.warn if plain.soft else self.r.error)(
                    p, f"{fmt(v)} is outside [{fmt(plain.lo)}, {fmt(plain.hi)}] {plain.unit}".rstrip())

    # -- structure --

    def run(self):
        data = self.preset.get("data", {})
        synth = data.get("synth", {})
        top = Scope(synth)

        for pattern, spec in CATALOG["patch"].items():
            for p, pm in walk_pattern(self.preset, split_path(pattern), "$"):
                self.check_param(pm, spec, p, pattern.split(".")[-1], top)
        for key, plain in PLAIN_RANGES.items():
            if key[0] == "patch":
                self.check_plain(self.preset, key[1], "$", plain)

        for i, fx in enumerate((data.get("effects") or {}).get("effects") or []):
            self.check_type_params("audioFx", fx.get("type"), fx, f"$.data.effects.effects[{i}]", f"{fx.get('type')} effect", top)
        for i, fx in enumerate((data.get("midiFx") or {}).get("chain") or []):
            self.check_type_params("midiFx", fx.get("type"), fx, f"$.data.midiFx.chain[{i}]", f"{fx.get('type')} MIDI FX", top)
        chain = [fx.get("type") for fx in (data.get("midiFx") or {}).get("chain") or []]
        if "Glide" in chain and "Pedals" in chain and chain.index("Pedals") < chain.index("Glide"):
            self.r.warn("$.data.midiFx.chain", "Pedals comes before Glide, so the sustain pedal holds released keys and "
                                               "new notes glide from the sustained voice; put Glide before Pedals")
        for path, pm in find_params(data.get("effects"), "$.data.effects") + find_params(data.get("midiFx"), "$.data.midiFx"):
            self.check_sources(pm, path, top)
            for rpath, source in receive_sources(pm, path):
                if source.get("tag") in PER_VOICE_SOURCES:
                    self.r.warn(rpath, f"{source['tag'].split('::')[-1]} is per note, and the audio and MIDI FX are "
                                       f"global: it reads 0 here. Wrap it in a Route modulator and pick its globalMode")

        layers = [l for l in synth.get("layers") or [] if not l.get("muted")]
        volume = sum(l.get("volume", 0) for l in layers if isinstance(l.get("volume"), (int, float)))
        if volume > 0.5:
            self.r.warn("$.data.synth.layers", f"the layer volumes add up to {fmt(volume)} ({20 * math.log10(volume):+.1f} dB "
                                               f"before level and envelope); new layers use 0.126 (-18 dB) for headroom")

        self.check_module(synth, "$.data.synth", is_top=True)
        self.check_stars()
        self.check_solo(synth)

    def check_solo(self, synth):
        tags = str((self.preset.get("~metadata") or {}).get("tags", "")).split(",")
        tagged = SOLO_TAG in tags
        crowded = crowded_module(synth, "$.data.synth")
        if tagged and crowded:
            self.r.error(crowded, f"Radical1 Solo loads one layer per module, but this module has more; "
                                  f"remove the {SOLO_TAG!r} tag or the extra layers")
        elif not tagged and not crowded:
            self.r.warn("$.~metadata.tags", f"this preset fits Radical1 Solo (one layer); tag it {SOLO_TAG!r} "
                                            f"so Solo's browser lists it")
        if not crowded:
            for i, layer in enumerate(synth.get("layers") or []):
                for j, sub in enumerate(layer.get("effectBlocks") or []):
                    btype = (sub.get("block") or {}).get("type")
                    if btype in SOLO_HIDDEN_BLOCKS:
                        self.r.warn(f"$.data.synth.layers[{i}].effectBlocks[{j}]",
                                    f"{btype} reads other layers, and a one-layer preset has none")

    def check_module(self, module, path, is_top):
        scope = Scope(module)
        ids: dict[str, str] = {}

        def own_id(value, where, kind):
            m = ID_RE.match(value) if isinstance(value, str) else None
            if not m:
                self.r.error(where, f"id {value!r} must be 32 lowercase hex digits, ':', then a display name "
                                    f"(e.g. {new_id('LFO 1')!r}); Radical1 keys everything by the hex part")
                return
            if m.group(1) in ids:
                report = self.r.error if kind == "modulator" else self.r.warn
                report(where, f"hex {m.group(1)} is already used at {ids[m.group(1)]}; give every {kind} its own")
            ids.setdefault(m.group(1), where)

        layers = module.get("layers") or []
        if is_top and not layers:
            self.r.warn(f"{path}.layers", "no layers: the preset makes no sound")
        if is_top and layers and all(l.get("muted") for l in layers):
            self.r.warn(f"{path}.layers", "every layer is muted: the preset makes no sound")
        if (module.get("soloedSubBlock") or {}).get("tag") not in (None, "null"):
            self.r.warn(f"{path}.soloedSubBlock", "a soloed layer silences the rest; write {\"tag\": \"null\", \"data\": null}")

        modulators = ((module.get("modulators") or {}).get("modulators")) or []
        for i, mod in enumerate(modulators):
            mpath = f"{path}.modulators.modulators[{i}]"
            own_id(mod.get("id"), f"{mpath}.id", "modulator")
            src = mod.get("source") or {}
            kind = str(src.get("tag", "")).removeprefix("Modulator::")
            self.check_type_params("modulators", kind, src, f"{mpath}.source", f"{kind} modulator", scope)
            self.check_modulator(kind, src.get("data") or {}, f"{mpath}.source.data", scope)
            for j, eff in enumerate(mod.get("modulatorEffects") or []):
                ekind = str((eff.get("source") or {}).get("tag", "")).removeprefix("ModulatorEffect::")
                self.check_type_params("modulatorEffects", ekind, eff, f"{mpath}.modulatorEffects[{j}]", f"{ekind} modulator effect", scope)
            for p, pm in find_params(mod, mpath):
                self.check_sources(pm, p, scope)

        for i, layer in enumerate(layers):
            lpath = f"{path}.layers[{i}]"
            own_id(layer.get("id"), f"{lpath}.id", "layer")
            subs = [("generatorBlock", layer.get("generatorBlock") or {})] + [
                (f"effectBlocks[{j}]", s) for j, s in enumerate(layer.get("effectBlocks") or [])]
            for where, sub in subs:
                own_id(sub.get("id"), f"{lpath}.{where}.id", "block")
            self.check_layer(layer, lpath, is_top, scope)
            for where, sub in subs:
                self.check_subblock(sub, f"{lpath}.{where}", scope, generator=where == "generatorBlock")

        for i, mod in enumerate(modulators):
            uid = id_uuid(mod.get("id"))
            if uid and uid not in self.referenced:
                self.r.warn(f"{path}.modulators.modulators[{i}]",
                            f"modulator {mod.get('id')!r} is not used by any parameter or layer envelope")

    def check_layer(self, layer, path, is_top, scope):
        for rpath, source in receive_sources((layer.get("pitch") or {}).get("pitch"), f"{path}.pitch.pitch"):
            if source.get("tag") == "ParameterSource::PitchWheel":
                self.r.warn(rpath, "notes already bend by pitchBendRange; PitchWheel on pitch bends them twice")
        env_name = ((layer.get("envelope") or {}).get("data") or {}).get("name")
        for rpath, source in receive_sources(layer.get("level"), f"{path}.level"):
            if env_name and id_uuid((source.get("data") or {}).get("name")) == id_uuid(env_name):
                self.r.warn(rpath, "the layer's amplitude envelope also modulates its level, which squares the envelope")
        for key in ("level", "pan"):
            if isinstance(layer.get(key), dict):
                self.check_sources(layer[key], f"{path}.{key}", scope)
        if isinstance((layer.get("pitch") or {}).get("pitch"), dict):
            self.check_sources(layer["pitch"]["pitch"], f"{path}.pitch.pitch", scope)

        env = layer.get("envelope") or {}
        builtin = (env.get("data") or {}).get("tag") if env.get("tag") == "BuiltinEnvelope" else None
        if env.get("tag") == "ParameterSource::Custom":
            name = (env.get("data") or {}).get("name")
            mod = scope.modulators.get(id_uuid(name))
            if mod is None:
                self.r.error(f"{path}.envelope", f"refers to modulator {name!r}, which this module doesn't define; the layer is silent")
            else:
                self.referenced.add(id_uuid(name))
                src = mod.get("source") or {}
                if src.get("tag") == "Modulator::Envelope":
                    segs = src["data"].get("segments") or []
                    end = (segs[-1].get("endAmplitude") or {}) if segs else {}
                    if segs and (end.get("bias") != 0 or end.get("receives")):
                        self.r.warn(f"{path}.envelope", "the amplitude envelope doesn't end at 0, so released notes never finish and hold their voices")
                elif src.get("tag") != "Modulator::MSEG":
                    self.r.warn(f"{path}.envelope", f"the amplitude envelope is a {src.get('tag')}, not an Envelope; it never forces notes to end")

        # A muted layer only feeds others; an envelope on `level`, or one inside a Module block, shapes the
        # layer instead of its envelope.
        shaped_elsewhere = layer.get("muted") or any(
            s.get("tag") == "ParameterSource::Custom" for _, s in receive_sources(layer.get("level"), "")) or any(
            (b.get("block") or {}).get("type") in ("Mixer", "Route", "Module")
            for b in [layer.get("generatorBlock") or {}] + (layer.get("effectBlocks") or []))
        if is_top and not shaped_elsewhere and builtin == "BuiltinEnvelope::Flat":
            self.r.warn(f"{path}.envelope", "Flat is an organ-style gate: no attack, no release; use an Envelope modulator unless that's the intent")
        if is_top and not shaped_elsewhere and builtin == "BuiltinEnvelope::Passthrough":
            self.r.warn(f"{path}.envelope", "Passthrough on a sounding layer: its notes never end")

    def check_subblock(self, sub, path, scope, generator):
        block = sub.get("block") or {}
        btype = block.get("type")
        entry = CATALOG["blocks"].get(btype)
        if entry and generator and not entry["generator"]:
            self.r.error(f"{path}.block.type", f"{btype} is an effect block; a layer's generatorBlock must be a generator")
        if entry and not generator and not entry["effect"]:
            self.r.error(f"{path}.block.type", f"{btype} is a generator; effectBlocks must be effect blocks")
        for p, pm in find_params(block.get("data"), f"{path}.block.data", skip=("module",)):
            self.check_sources(pm, p, scope)
        if btype == "Filter":
            d = block.get("data") or {}
            bias = lambda k: (d.get(k) or {}).get("bias")
            cutoff = d.get("cutoff") or {}
            reach = num_or(cutoff.get("bias"), 9) + sum(
                max(0.0, num_or((r.get("weight") or {}).get("bias"), 0) * self.source_range(r.get("source"), scope)[1])
                for r in cutoff.get("receives") or [])
            if d.get("keyTrack") and reach < 1.5 and num_or(bias("altitude"), 1) < 0.5 and num_or(bias("mix"), 0) > 0.5:
                self.r.warn(f"{path}.block.data.cutoff", f"this low-pass never opens past {fmt(reach)} octaves above the note, "
                                                         f"so only the lowest harmonics pass: right for a sub or a kick, "
                                                         f"dull for most else (2..6 octaves is typical)")
        if btype in FORMULA_BLOCKS:
            self.check_formula_block(sub, path, scope)
        if btype == "Module":
            self.check_module((block.get("data") or {}).get("module") or {}, f"{path}.block.data.module", is_top=False)
            return
        self.check_type_params("blocks", btype, block, f"{path}.block", f"{btype} block", scope)

    def check_modulator(self, kind, data, path, scope):
        if kind == "Envelope":
            segs = data.get("segments") or []
            rel = data.get("releaseSegmentIndex")
            if not segs:
                self.r.error(f"{path}.segments", "an envelope needs at least one segment")
            elif isinstance(rel, int) and not -1 <= rel < len(segs):
                self.r.warn(f"{path}.releaseSegmentIndex", f"{rel} is past the last segment, so the envelope has no release; use -1 to say so")
        elif kind == "MSEG":
            times = [p.get("time") for p in data.get("points") or [] if isinstance(p.get("time"), (int, float))]
            if times != sorted(times):
                self.r.error(f"{path}.points", "MSEG point times must not decrease")
            elif times and (times[0] != 0 or times[-1] != 1):
                self.r.error(f"{path}.points", "an MSEG's first point is at time 0 and its last at time 1")
        elif kind == "Route":
            self.check_source(data.get("source") or {}, f"{path}.source", scope)
        elif kind == "Formula":
            f = self.parse_formula(data, "expr", path, "0")
            if f and f.calls:
                calls = ", ".join(f"{n}()" for n, _ in sorted(f.calls))
                self.r.error(f"{path}.expr.text", f"a Formula modulator can only call the built-in functions, not {calls}; "
                                                  f"Radical1 refuses it and uses '0' instead")
                f = None
            self.check_formula_knobs(data.get("params"), f"{path}.params",
                                     f.variables - VOICE_VARIABLES if f else None, scope)

    # -- formulas --

    def parse_formula(self, holder, key, path, fallback):
        text = (holder.get(key) or {}).get("text")
        try:
            return r1formula.parse(text) if isinstance(text, str) else None
        except r1formula.FormulaError as e:
            self.r.error(f"{path}.{key}.text", f"Radical1 can't parse this formula: {e}. It uses {fallback!r} instead")
            return None

    def check_formula_block(self, sub, path, scope):
        block = sub.get("block") or {}
        lang = FORMULA_BLOCKS[block.get("type")]
        data = block.get("data") or {}
        dpath = f"{path}.block.data"
        knobs, side_inputs = set(), set()
        for key, fallback in lang.defaults.items():
            f = self.parse_formula(data, key, dpath, fallback)
            refusal = None
            if f and not lang.main_input and any(n == "input" for n, _ in f.calls):
                refusal = "only FormulaFx has a main input for input() to read"
            elif f and key == "frequencyExpression" and f.variables & lang.channel:
                refusal = (f"a frequency can't read {', '.join(sorted(f.variables & lang.channel))}, "
                           f"because a partial has one frequency on both channels")
            if refusal:
                self.r.error(f"{dpath}.{key}.text", f"Radical1 refuses this formula: {refusal}. It uses {fallback!r} instead")
            if f is None or refusal:
                knobs = None
                continue
            for name, arity in sorted(f.calls):
                if arity == 0:
                    self.r.error(f"{dpath}.{key}.text", f"{name}() has no argument, so it reads 0; a side input "
                                                        f"takes a harmonic: {name}(h) or {name}(h, ch)")
            if knobs is not None:
                knobs |= f.variables - lang.rows - VOICE_VARIABLES
            side_inputs |= {n for n, a in f.calls if a and n not in lang.functions and n != "input"}
        bound = {b[0] for b in sub.get("inputBindings") or [] if isinstance(b, list) and b}
        for name in sorted(side_inputs - bound):
            self.r.warn(f"{path}.inputBindings", f"the formula calls {name}(), which isn't a built-in function, so it is a "
                                                 f"side input; nothing is bound to it, so it reads 0")
        self.check_formula_knobs(data.get("parameters"), f"{dpath}.parameters", knobs, scope)

    def check_formula_knobs(self, group, path, knobs, scope):
        """`knobs` is the formula's free names, or None if a formula didn't parse."""
        entries = [e for e in (group or {}).get("params") or [] if isinstance(e, list) and len(e) == 2]
        names = {name for name, _ in entries}
        for i, (name, pm) in enumerate(entries):
            ppath = f"{path}.params[{i}]"
            if knobs is not None and name not in knobs:
                self.r.warn(ppath, f"no formula reads {name!r}, so this knob does nothing")
            self.check_param(pm, FORMULA_KNOB, f"{ppath}[1]", f"formula knob {name!r}", scope)
        for name in sorted((knobs or set()) - names):
            self.r.warn(f"{path}.params", f"{name!r} isn't a built-in variable, so it is a knob of the formula, but it "
                                          f"has no entry here and stays at 0. Add [\"{name}\", {{\"bias\": ..., "
                                          f"\"receives\": [], \"starredName\": null}}], or fix the name (FormulaHelp.md)")

    def check_stars(self):
        slots = {}
        for path, star in find_keys(self.preset, "starredName", "$"):
            if not star or ".module." in path:  # a sub-module numbers its own stars
                continue
            slot = star.get("slotIndex")
            if not isinstance(slot, int) or not 0 <= slot < 16:
                self.r.warn(path, f"slotIndex {slot!r}: the front panel has slots 0..15; Radical1 moves or drops it")
            elif re.fullmatch(r"Value|Macro \d+|", str(star.get("name", "")).partition(":")[2]):
                self.r.warn(path, f"star label {str(star.get('name')).partition(':')[2]!r} tells the player nothing; name what it controls")
            if isinstance(slot, int) and slot in slots:
                self.r.warn(path, f"star slot {slot} is also used at {slots[slot]}; Radical1 moves one to a free slot")
            slots.setdefault(slot, path)


PER_VOICE_SOURCES = {"ParameterSource::Velocity", "ParameterSource::Pressure", "ParameterSource::Timbre",
                     "ParameterSource::Random"}


SOLO_TAG = "Solo Compatible"
SOLO_HIDDEN_BLOCKS = {"Mixer", "Route", "SidechainFilter", "Resonator"}


def crowded_module(module, path):
    """The path of the first module, at any depth, with more than one layer: what Radical1 Solo can't load."""
    layers = module.get("layers") or []
    if len(layers) > 1:
        return f"{path}.layers"
    for i, layer in enumerate(layers):
        subs = [("generatorBlock", layer.get("generatorBlock") or {})] + [
            (f"effectBlocks[{j}]", s) for j, s in enumerate(layer.get("effectBlocks") or [])]
        for where, sub in subs:
            block = sub.get("block") or {}
            if block.get("type") == "Module":
                found = crowded_module((block.get("data") or {}).get("module") or {},
                                       f"{path}.layers[{i}].{where}.block.data.module")
                if found:
                    return found
    return None


def num_or(v, default):
    try:
        return num(v)
    except (TypeError, ValueError):
        return default


def receive_sources(pm, path):
    """(path, source) of every receive on a ParameterModel, including those on its weights."""
    out = []
    for i, rcv in enumerate((pm or {}).get("receives") or []):
        out.append((f"{path}.receives[{i}]", rcv.get("source") or {}))
        out += receive_sources(rcv.get("weight"), f"{path}.receives[{i}].weight")
    return out


def find_params(node, path, skip=()):
    """Every ParameterModel under `node` (not inside a receive), with its path."""
    out = []
    if isinstance(node, dict):
        if "bias" in node and "receives" in node and "starredName" in node:
            return [(path, node)]
        for k, v in node.items():
            if k not in skip:
                out += find_params(v, f"{path}.{k}", skip)
    elif isinstance(node, list):
        for i, v in enumerate(node):
            out += find_params(v, f"{path}[{i}]", skip)
    return out


def validate_file(path: Path) -> Report:
    report = Report()
    try:
        preset = load_json(path)
    except (OSError, json.JSONDecodeError) as e:
        report.reject("$", f"not readable JSON: {e}")
        return report
    if not isinstance(preset, dict):
        report.reject("$", "a preset is a JSON object")
        return report
    if preset.get("version") != SCHEMA_VERSION:
        report.reject("$.version", f"must be {SCHEMA_VERSION}; this kit describes Radical1 1.0's schema")
    if preset.get("type") != "Radical1Patch":
        report.reject("$.type", "must be \"Radical1Patch\"")
    report.rejected += SchemaChecker(SCHEMA).check(preset)
    check_metadata(preset.get("~metadata"), path, report)
    if not report.rejected:  # semantic checks assume the structure is sound
        Validator(preset, report).run()
    return report


PRESET_TYPES = {
    "Bass", "Bowed Strings", "Brass", "Drums", "Flute", "Guitar", "Mallet Instruments", "Organ", "Percussion",
    "Piano / Keys", "Plucked Strings", "Reed Instruments", "Sound Effects", "Soundscapes", "Synth Lead",
    "Synth Misc", "Synth Pad", "Vocal"}


def check_metadata(meta, path: Path, report: Report):
    if not isinstance(meta, dict):
        return
    for k in ("name", "author", "comment", "tags", "type"):
        if k not in meta:
            report.warn("$.~metadata", f"no {k!r}: the preset browser shows and searches it")
    if "type" in meta and meta["type"] not in PRESET_TYPES:
        report.warn("$.~metadata.type", f"{meta['type']!r} is not one of the browser's types: {sorted(PRESET_TYPES)}")
    tags = meta.get("tags")
    if isinstance(tags, str) and re.search(r"\s,|,\s", tags):
        report.warn("$.~metadata.tags", "no spaces around the commas: \"Analog,Evolving\", not \"Analog, Evolving\"")
    if "name" in meta and meta["name"] != path.stem:
        report.warn("$.~metadata.name", f"{meta['name']!r} differs from the file name {path.stem!r}")


# ---------------------------------------------------------------- output ----


def find_type(name):
    """`TYPE` or `SECTION/TYPE`; several sections share names (Filter, Delay, Distortion, ...)."""
    if name.lower() in ("patch", "layer"):
        return [("patch", name.capitalize())]
    section, _, t = name.rpartition("/")
    hits = [(s, k) for s in SECTIONS if section in ("", s) for k in CATALOG[s] if k.lower() == t.lower()]
    if not hits:
        sys.exit(f"no type {name!r}; see `r1preset.py types`")
    return hits


def cmd_types(_):
    for section in SECTIONS:
        print(f"{section}:")
        for t, e in CATALOG[section].items():
            extra = ""
            if section == "blocks":
                roles = [r for r in ("generator", "effect") if e[r]]
                extra = f"  ({'/'.join(roles)}, {e['category']})"
            elif "category" in e:
                extra = f"  ({e['category']})"
            print(f"  {t}{extra}")


def cmd_params(args):
    for section, t in find_type(args.type):
        print(f"{section} / {t}")
        params = CATALOG["patch"] if section == "patch" else CATALOG[section][t]["parameters"]
        for path, spec in params.items():
            texts = readings(spec)
            label = f" \"{spec['label']}\"" if "label" in spec else ""
            default = fmt(spec["default"]) if "default" in spec else "(varies)"
            print(f"  {path}{label}\n      range [{fmt(spec['min'])}, {fmt(spec['max'])}]  default {default}  "
                  f"weight [{', '.join(map(fmt, weight_range(spec)))}]\n      value → shown as: {texts}")
        if (section, t) in FORMULA_KNOB_PATHS:
            print(f"  {FORMULA_KNOB_PATHS[section, t]}{{NAME}}: one knob per name the formulas read that isn't built in\n"
                  f"      range [0, 1]  default 0  weight [-1, 1]  (see reference/help/FormulaHelp.md)")
        for key, plain in PLAIN_RANGES.items():
            if key[0] == section and key[1:-1] == (() if section == "patch" else (t,)):
                kind = "the range that has an effect" if key[-1].endswith(".bias") else "plain number, not modulatable"
                print(f"  {key[-1]} ({kind})\n      range [{fmt(plain.lo)}, {fmt(plain.hi)}] {plain.unit}")


def fresh_ids(node):
    """Replaces every id in a default JSON with a fresh one of the same name."""
    if isinstance(node, dict):
        return {k: (new_id(ID_RE.match(v).group(2)) if k == "id" and isinstance(v, str) and ID_RE.match(v) else fresh_ids(v))
                for k, v in node.items()}
    if isinstance(node, list):
        return [fresh_ids(v) for v in node]
    return node


def cmd_snippet(args):
    hits = find_type(args.type)
    if len(hits) > 1:
        sys.exit(f"{args.type!r} is ambiguous; say which: " + ", ".join(f"{s}/{t}" for s, t in hits))
    section, t = hits[0]
    if section == "patch":
        template = load_json(HERE.parent / "templates" / ("Blank.r1preset" if t == "Patch" else "Starter.r1preset"))
        print(json.dumps(fresh_ids(template if t == "Patch" else template["data"]["synth"]["layers"][0]), indent=2))
        return
    default = fresh_ids(CATALOG[section][t]["default"])
    name = args.name or t
    if section == "blocks":
        out = {"block": default, "bypassed": False, "id": new_id(name), "inputBindings": []}
    elif section == "modulators":
        out = {"collapsed": False, "color": [0.38, 0.84, 0.12, 1.0], "disabled": False,
               "globalMode": {"data": [], "tag": "Aggregation::Max"}, "id": new_id(name),
               "modulatorEffects": [], "source": default}
    else:
        out = default
    print(json.dumps(out, indent=2))


def cmd_summary(args):
    preset = load_json(Path(args.file))
    meta = preset.get("~metadata", {})
    data = preset["data"]
    print(f"{meta.get('name', '?')}  [{meta.get('type', '')}; {meta.get('tags', '')}]  {meta.get('comment', '')}")
    print(f"polyphony {data.get('polyphony')}, bend ±{data.get('pitchBendRange')}, gain {fmt(data.get('gain'))}, limiter {data.get('applyLimiter')}")
    names = {}
    for _, mod in find_keys(data, "modulators", "$"):
        if isinstance(mod, dict):
            for m in mod.get("modulators", []):
                names[id_uuid(m.get("id"))] = m.get("id", "").partition(":")[2]

    def pm(v):
        if not isinstance(v, dict) or "bias" not in v:
            return fmt(v) if not isinstance(v, (dict, list)) else None
        s = fmt(v["bias"])
        for r in v.get("receives", []):
            src = r["source"]
            sname = names.get(id_uuid((src.get("data") or {}).get("name")), "") or src["tag"].split("::")[-1]
            w = r["weight"]
            if w.get("receives"):
                s += f" + ({pm(w)})*{sname}"
            else:
                s += f" {'+' if num(w['bias']) >= 0 else '-'} {fmt(abs(num(w['bias'])))}*{sname}"
        if v.get("starredName"):
            s += " ★"
        return s

    def params(d, indent):
        parts = []
        for k, v in (d or {}).items():
            if isinstance(v, dict) and "frequency" in v and "sync" in v:
                parts.append(f"{k}={pm(v['frequency'])} ({'synced' if v['sync'] else 'free'})")
            elif isinstance(v, dict) and isinstance(v.get("params"), list):
                parts += [f"{name.partition(':')[2] if ID_RE.match(name) else name}={pm(p)}" for name, p in v["params"]]
            elif isinstance(v, dict) and set(v) == {"text"}:
                parts.append(f"{k}=`{'; '.join(line.strip() for line in str(v['text']).splitlines() if line.strip())}`")
            elif (text := pm(v)) is not None:
                parts.append(f"{k}={text}")
        if parts:
            print(" " * indent + ", ".join(parts))

    def module(m, indent):
        pad = " " * indent
        for mod in m["modulators"]["modulators"]:
            print(f"{pad}modulator {mod['id'].partition(':')[2]}: {mod['source']['tag'].split('::')[-1]}"
                  + ("" if not mod.get("modulatorEffects") else
                     " + " + ", ".join(e["source"]["tag"].split("::")[-1] for e in mod["modulatorEffects"])))
            params(mod["source"]["data"], indent + 4)
            for i, seg in enumerate(mod["source"]["data"].get("segments", [])):
                print(f"{pad}    seg{i}: " + ", ".join(f"{k}={pm(v)}" for k, v in seg.items()))
        for layer in m["layers"]:
            env = layer["envelope"]
            envname = names.get(id_uuid((env.get("data") or {}).get("name")), (env.get("data") or {}).get("tag", "?"))
            print(f"{pad}layer {layer['id'].partition(':')[2]}{' (muted)' if layer.get('muted') else ''}: envelope {envname}, "
                  f"volume {fmt(layer['volume'])}, level {pm(layer['level'])}, pan {pm(layer['pan'])}, "
                  f"pitch {pm(layer['pitch']['pitch'])}{'' if layer['pitch']['keyTrack'] else ' (no keytrack)'}")
            for sub in [layer["generatorBlock"]] + layer["effectBlocks"]:
                block = sub["block"]
                print(f"{pad}  {block['type']}{' (bypassed)' if sub.get('bypassed') else ''}")
                if block["type"] == "Module":
                    params({"parameters": block["data"].get("parameters")}, indent + 6)
                    module(block["data"]["module"], indent + 6)
                else:
                    params(block.get("data"), indent + 6)

    module(data["synth"], 0)
    for fx in data["effects"]["effects"]:
        print(f"fx {fx['type']}{' (bypassed)' if fx['data'].get('bypass') else ''}")
        params(fx["data"], 4)
    for fx in data["midiFx"]["chain"]:
        print(f"midi fx {fx['type']}")
        params(fx["data"], 4)


def cmd_validate(args):
    failed = False
    for f in args.files:
        report = validate_file(Path(f))
        status = "REJECTED" if report.rejected else "FAIL" if report.errors else "ok"
        print(f"{status}  {f}  ({len(report.rejected)} load errors, {len(report.errors)} errors, "
              f"{len(report.warnings)} warnings)")
        for e in report.rejected:
            print(f"  won't load: {e}")
        for e in report.errors:
            print(f"  error: {e}")
        for w in report.warnings:
            print(f"  warning: {w}")
        failed |= report.failed
    return 1 if failed else 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("validate"); p.add_argument("files", nargs="+"); p.set_defaults(fn=cmd_validate)
    p = sub.add_parser("summary"); p.add_argument("file"); p.set_defaults(fn=cmd_summary)
    p = sub.add_parser("types"); p.set_defaults(fn=cmd_types)
    p = sub.add_parser("params"); p.add_argument("type"); p.set_defaults(fn=cmd_params)
    p = sub.add_parser("snippet"); p.add_argument("type"); p.add_argument("name", nargs="?"); p.set_defaults(fn=cmd_snippet)
    p = sub.add_parser("id"); p.add_argument("name"); p.set_defaults(fn=lambda a: print(new_id(a.name)))
    args = ap.parse_args(argv)
    return args.fn(args) or 0


if __name__ == "__main__":
    sys.exit(main())
