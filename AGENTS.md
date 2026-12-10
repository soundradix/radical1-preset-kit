# Agent instructions

To create, edit or check a Radical1 preset (`.r1preset`), follow `radical1-preset/SKILL.md`.
It points to the reference files and the `radical1-preset/scripts/r1preset.py` tool.

When changing this repository, run `python3 -m unittest discover tests`. After a change to
`reference/catalog.json` or `reference/help/Help.md`, regenerate `reference/types.md` with
`python3 tools/gen_types_md.py`.
