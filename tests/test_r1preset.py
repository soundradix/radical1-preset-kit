"""Run with `python3 -m unittest discover tests` from the repository root.

Set R1_FACTORY_PRESETS to a folder of .r1preset files (e.g. Radical1's installed Factory folder) to
also check that real presets pass the schema."""

import contextlib
import copy
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "radical1-preset" / "scripts"))
import r1preset  # noqa: E402

TEMPLATES = ROOT / "radical1-preset" / "templates"


def starter():
    return json.loads((TEMPLATES / "Starter.r1preset").read_text())


def snippet(type_name, section=None):
    if section:
        type_name = f"{section}/{type_name}"
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        r1preset.main(["snippet", type_name])
    return json.loads(out.getvalue())


def validate(preset):
    with tempfile.NamedTemporaryFile("w", suffix=".r1preset", delete=False) as f:
        json.dump(preset, f)
    try:
        return r1preset.validate_file(Path(f.name))
    finally:
        os.unlink(f.name)


def layer(preset):
    return preset["data"]["synth"]["layers"][0]


def modulators(preset):
    return preset["data"]["synth"]["modulators"]["modulators"]


def custom(mod):
    return {"tag": "ParameterSource::Custom", "data": {"name": mod["id"]}}


def pm(bias, receives=()):
    return {"bias": bias, "receives": list(receives), "starredName": None}


class Templates(unittest.TestCase):
    def test_templates_have_no_errors(self):
        for path in TEMPLATES.glob("*.r1preset"):
            with self.subTest(path.name):
                report = r1preset.validate_file(path)
                self.assertEqual(report.rejected + report.errors, [])


class Examples(unittest.TestCase):
    def test_examples_are_clean(self):
        examples = sorted((ROOT / "radical1-preset" / "examples").glob("*.r1preset"))
        self.assertTrue(examples)
        for path in examples:
            with self.subTest(path.name):
                report = r1preset.validate_file(path)
                self.assertEqual(report.rejected + report.errors + report.warnings, [])

    def test_index_lists_every_example(self):
        folder = ROOT / "radical1-preset" / "examples"
        index = (folder / "INDEX.md").read_text()
        for path in folder.glob("*.r1preset"):
            self.assertIn(f"| {path.stem} |", index)


class Snippets(unittest.TestCase):
    """Every type's snippet, put where it belongs, gives a preset Radical1 loads."""

    def check(self, preset):
        report = validate(preset)
        self.assertEqual(report.rejected + report.errors, [])

    def test_blocks(self):
        for t, entry in r1preset.CATALOG["blocks"].items():
            with self.subTest(t):
                p = starter()
                if entry["generator"]:
                    layer(p)["generatorBlock"] = snippet(t, "blocks")
                else:
                    layer(p)["effectBlocks"].append(snippet(t, "blocks"))
                self.check(p)

    def test_audio_and_midi_fx(self):
        for section, where in (("audioFx", ("effects", "effects")), ("midiFx", ("midiFx", "chain"))):
            for t in r1preset.CATALOG[section]:
                with self.subTest(t):
                    p = starter()
                    p["data"][where[0]][where[1]].append(snippet(t, section))
                    self.check(p)

    def test_layer(self):
        p = starter()
        p["~metadata"]["tags"] = ""
        p["data"]["synth"]["layers"].append(snippet("Layer"))
        self.check(p)

    def test_modulators_and_their_effects(self):
        for t in r1preset.CATALOG["modulators"]:
            with self.subTest(t):
                p = starter()
                mod = snippet(t, "modulators")
                for e in r1preset.CATALOG["modulatorEffects"]:
                    mod["modulatorEffects"].append(snippet(e, "modulatorEffects"))
                modulators(p).append(mod)
                self.check(p)


class Errors(unittest.TestCase):
    def errors_of(self, preset):
        report = validate(preset)
        return "\n".join(report.rejected + report.errors)

    def warnings_of(self, preset):
        return "\n".join(validate(preset).warnings)

    def test_unknown_key(self):
        p = starter()
        layer(p)["generatorBlock"]["block"]["data"]["detune"] = pm(0.1)
        self.assertIn("unknown key 'detune'", self.errors_of(p))

    def test_missing_key(self):
        p = starter()
        del layer(p)["pan"]
        self.assertIn("missing key 'pan'", self.errors_of(p))

    def test_unknown_block_type(self):
        p = starter()
        layer(p)["effectBlocks"].append(dict(snippet("Filter", "blocks"), block={"type": "LowPass", "data": {}}))
        self.assertIn('"LowPass" is not one of', self.errors_of(p))

    def test_bias_out_of_range(self):
        p = starter()
        f = snippet("Filter", "blocks")
        f["block"]["data"]["resonance"]["bias"] = 20
        layer(p)["effectBlocks"].append(f)
        self.assertIn("20 is outside Filter block 'Resonance''s range [0.1, 10]", self.errors_of(p))

    def test_range_follows_a_switch(self):
        p = starter()
        lfo = snippet("LFO", "modulators")
        lfo["source"]["data"]["frequency"] = {"sync": True, "frequency": pm(20.0)}
        modulators(p).append(lfo)
        self.assertIn("20 is outside LFO modulator 'Freq''s range [0, 8]", self.errors_of(p))

    def test_named_generic_parameter_out_of_range(self):
        p = starter()
        n = snippet("Noisify")
        n["block"]["data"]["parameters"]["params"][0][1]["bias"] = 400
        layer(p)["effectBlocks"].append(n)
        self.assertIn("400 is outside Noisify block 'Bandwidth''s range [0, 200]", self.errors_of(p))

    def test_weight_out_of_range(self):
        p = starter()
        layer(p)["pan"]["receives"].append({"source": {"tag": "ParameterSource::Velocity", "data": {}}, "weight": pm(5.0)})
        self.assertIn("outside the modulation depth range [-2, 2]", self.errors_of(p))

    def test_malformed_id(self):
        p = starter()
        modulators(p)[0]["id"] = "env1:Envelope 1"
        self.assertIn("must be 32 lowercase hex digits", self.errors_of(p))

    def test_dangling_reference(self):
        p = starter()
        layer(p)["level"]["receives"].append({"source": custom({"id": r1preset.new_id("Ghost")}), "weight": pm(0.5)})
        self.assertIn("which this module doesn't define", self.errors_of(p))

    def test_reference_across_module_boundary(self):
        p = starter()
        outer = modulators(p)[0]
        inner_layer = copy.deepcopy(layer(p))
        inner_layer["envelope"] = {"tag": "BuiltinEnvelope", "data": {"tag": "BuiltinEnvelope::Passthrough", "data": {}}}
        inner_layer["level"]["receives"].append({"source": custom(outer), "weight": pm(0.5)})
        inner_layer["id"] = r1preset.new_id("Inner")
        inner_layer["generatorBlock"]["id"] = r1preset.new_id("BasicOscillator")
        layer(p)["effectBlocks"].append({
            "block": {"type": "Module", "data": {
                "module": {"id": r1preset.new_id(""), "layers": [inner_layer], "modulators": {"modulators": []},
                           "soloedSubBlock": {"tag": "null", "data": None}},
                "moduleName": "Inner", "parameters": {"params": []}}},
            "bypassed": False, "id": r1preset.new_id("Module"), "inputBindings": []})
        self.assertIn("which this module doesn't define", self.errors_of(p))

    def test_generator_in_effect_slot(self):
        p = starter()
        layer(p)["effectBlocks"].append(snippet("BasicOscillator"))
        self.assertIn("is a generator; effectBlocks must be effect blocks", self.errors_of(p))

    def test_wrong_version(self):
        p = starter()
        p["version"] = 167
        self.assertIn("must be 166", self.errors_of(p))

    def test_envelope_that_never_ends(self):
        p = starter()
        modulators(p)[0]["source"]["data"]["segments"][-1]["endAmplitude"]["bias"] = 0.5
        self.assertIn("doesn't end at 0", self.warnings_of(p))

    def test_clamped_modulation(self):
        p = starter()
        layer(p)["level"] = pm(1.6, [{"source": {"tag": "ParameterSource::Velocity", "data": {}}, "weight": pm(2.0)}])
        self.assertIn("80% of the modulation is clamped away", self.warnings_of(p))

    def test_clamped_modulation_through_a_modulated_weight(self):
        p = starter()
        depth = pm(0.0, [{"source": custom(modulators(p)[0]), "weight": pm(2.0)}])
        layer(p)["level"] = pm(1.5, [{"source": {"tag": "ParameterSource::Velocity", "data": {}}, "weight": depth}])
        self.assertIn("75% of the modulation is clamped away", self.warnings_of(p))

    def test_symmetric_lfo_swings_half_its_weight(self):
        p = starter()
        lfo = snippet("LFO", "modulators")
        modulators(p).append(lfo)
        layer(p)["pan"] = pm(0.0, [{"source": custom(lfo), "weight": pm(2.0)}])
        self.assertNotIn("clamped", self.warnings_of(p))
        layer(p)["pan"] = pm(1.0, [{"source": custom(lfo), "weight": pm(2.0)}])
        self.assertNotIn("clamped", self.warnings_of(p), "a one-sided swing from the end of the range is deliberate")

    def test_pitch_wheel_on_pitch(self):
        p = starter()
        layer(p)["pitch"]["pitch"]["receives"].append({"source": {"tag": "ParameterSource::PitchWheel", "data": {}}, "weight": pm(2.0)})
        self.assertIn("bends them twice", self.warnings_of(p))

    def test_per_voice_source_on_global_effect(self):
        p = starter()
        fx = snippet("Reverb")
        fx["data"]["Mix"]["receives"].append({"source": {"tag": "ParameterSource::Velocity", "data": {}}, "weight": pm(0.3)})
        p["data"]["effects"]["effects"].append(fx)
        self.assertIn("Velocity is per note", self.warnings_of(p))

    def test_envelope_squared(self):
        p = starter()
        layer(p)["level"]["receives"].append({"source": custom(modulators(p)[0]), "weight": pm(0.5)})
        self.assertIn("squares the envelope", self.warnings_of(p))

    def test_closed_filter(self):
        p = starter()
        f = snippet("Filter", "blocks")
        f["block"]["data"]["cutoff"]["bias"] = 0.2
        layer(p)["effectBlocks"].append(f)
        self.assertIn("never opens past 0.2 octaves", self.warnings_of(p))

    def test_generic_star_label(self):
        p = starter()
        macro = snippet("Macro", "modulators")
        macro["source"]["data"]["value"]["starredName"] = {"name": r1preset.new_id("Value"), "slotIndex": 0}
        modulators(p).append(macro)
        self.assertIn("star label 'Value'", self.warnings_of(p))

    def test_loud_layers(self):
        p = starter()
        layer(p)["volume"] = 1.0
        self.assertIn("layer volumes add up to 1", self.warnings_of(p))

    def test_metadata(self):
        p = starter()
        p["~metadata"].update(type="Pad", tags="Analog, Dark")
        warnings = self.warnings_of(p)
        self.assertIn("'Pad' is not one of the browser's types", warnings)
        self.assertIn("no spaces around the commas", warnings)

    def test_solo_tag_on_several_layers(self):
        p = starter()
        p["data"]["synth"]["layers"].append(snippet("Layer"))
        self.assertIn("Radical1 Solo loads one layer per module", self.errors_of(p))

    def test_solo_tag_on_a_module_of_several_layers(self):
        p = starter()
        inner = {"id": r1preset.new_id(""), "layers": [snippet("Layer"), snippet("Layer")],
                 "modulators": copy.deepcopy(p["data"]["synth"]["modulators"]),
                 "soloedSubBlock": {"tag": "null", "data": None}}
        layer(p)["effectBlocks"].append({
            "block": {"type": "Module", "data": {"module": inner, "moduleName": "Inner", "parameters": {"params": []}}},
            "bypassed": False, "id": r1preset.new_id("Module"), "inputBindings": []})
        self.assertIn("Radical1 Solo loads one layer per module", self.errors_of(p))

    def test_one_layer_without_solo_tag(self):
        p = starter()
        p["~metadata"]["tags"] = ""
        self.assertIn("tag it 'Solo Compatible'", self.warnings_of(p))

    def test_block_that_needs_other_layers(self):
        p = starter()
        layer(p)["effectBlocks"].append(snippet("Resonator"))
        self.assertIn("Resonator reads other layers", self.warnings_of(p))

    def formula(self, amplitude, frequency="h*fund", knobs=()):
        p = starter()
        f = snippet("Formula", "blocks")
        f["block"]["data"]["amplitudeExpression"]["text"] = amplitude
        f["block"]["data"]["frequencyExpression"]["text"] = frequency
        f["block"]["data"]["parameters"]["params"] = [[name, pm(bias)] for name, bias in knobs]
        layer(p)["generatorBlock"] = f
        return p

    def test_formula_that_does_not_parse(self):
        self.assertIn("powers are written **", self.errors_of(self.formula("1/h^2")))
        self.assertIn("comparisons don't chain", self.errors_of(self.formula("(1 < h < 5)/h")))
        self.assertIn("write 0.5, not .5", self.errors_of(self.formula(".5/h")))

    def test_formula_parses_what_radical1_parses(self):
        p = self.formula("# comment\nx = h ** -1\n(x\n * 2) * (h % 2 == 1) + max(1e-3, -1j)", knobs=())
        self.assertEqual(self.errors_of(p), "")

    def test_frequency_reading_the_channel(self):
        self.assertIn("a frequency can't read ch", self.errors_of(self.formula("1/h", "h*fund*(1 + ch/100)")))

    def test_generator_reading_a_main_input(self):
        self.assertIn("only FormulaFx has a main input", self.errors_of(self.formula("input(h)")))

    def test_formula_knobs(self):
        p = self.formula("Tilt/h", knobs=[("Tlit", 0.5)])
        self.assertIn("'Tilt' isn't a built-in variable", self.warnings_of(p))
        self.assertIn("no formula reads 'Tlit'", self.warnings_of(p))
        self.assertIn("outside formula knob 'Tilt''s range [0, 1]", self.errors_of(self.formula("Tilt/h", knobs=[("Tilt", 2)])))
        self.assertNotIn("formula", self.warnings_of(self.formula("x = Tilt\nx/h**time", knobs=[("Tilt", 1)])))

    def test_unbound_side_input(self):
        self.assertIn("calls src(), which isn't a built-in function", self.warnings_of(self.formula("src(h)")))
        self.assertIn("src() has no argument", self.errors_of(self.formula("src()")))

    def test_formula_modulator_calling_a_side_input(self):
        p = starter()
        mod = snippet("Formula", "modulators")
        mod["source"]["data"]["expr"]["text"] = "lfo(time)"
        modulators(p).append(mod)
        layer(p)["pan"]["receives"].append({"source": custom(mod), "weight": pm(0.5)})
        self.assertIn("can only call the built-in functions, not lfo()", self.errors_of(p))

    def test_glide_after_pedals(self):
        p = starter()
        p["data"]["midiFx"]["chain"].append(snippet("Glide"))
        self.assertIn("put Glide before Pedals", self.warnings_of(p))
        p["data"]["midiFx"]["chain"].reverse()
        self.assertNotIn("Glide", self.warnings_of(p))

    def test_unused_modulator(self):
        p = starter()
        modulators(p).append(snippet("Macro", "modulators"))
        self.assertIn("is not used", self.warnings_of(p))


@unittest.skipUnless(os.environ.get("R1_FACTORY_PRESETS"), "set R1_FACTORY_PRESETS to check real presets")
class FactoryPresets(unittest.TestCase):
    def test_factory_presets_load(self):
        for path in sorted(Path(os.environ["R1_FACTORY_PRESETS"]).glob("*.r1preset")):
            with self.subTest(path.name):
                self.assertEqual(r1preset.validate_file(path).rejected, [])


if __name__ == "__main__":
    unittest.main()
