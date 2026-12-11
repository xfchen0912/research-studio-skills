# Research Studio Skills

Two independent Codex skills for scientific manuscripts and publication figures. Both can use a shared project file to check panel references across a paper.

[中文说明](README.zh-CN.md) · [开发计划](PLAN.md)

| Entry point | Use it for |
| --- | --- |
| [Manuscript Studio](skills/manuscript-studio/SKILL.md) | Reviewing or editing a manuscript, preserving live Zotero citations, checking equations and supplementary files |
| [Figure Studio](skills/figure-studio/SKILL.md) | Planning panels at print size, choosing a style, comparing spatial views and auditing exports |

## Current scope

The skills provide written workflows and reference profiles. A small Python checker validates panel references in a synthetic project manifest. Word generation, Zotero automation, plotting and graphical preflight remain roadmap items. The example declares panel metadata only.

## Check the scaffold

From the repository root, with Python 3.9+ and PyYAML 6 installed, run

```sh
python3 -B -m unittest discover -s tests -v
PYTHONPATH=src python3 -B -m research_studio.shared.manifest examples/demo/project.yaml
```

A successful demo resolves manuscript references against four declared panels. The tests also exercise a missing panel and duplicate identifiers. The metadata check does not inspect DOCX or PDF contents.

## Try the skills

Open the corresponding skill directory in a skill-enabled workspace or install each directory independently. The written workflows and profiles are self-contained. The optional checker runs from this repository.

- `$manuscript-studio Review this draft against my reference manuscript. List the high-priority issues by page and line.`
- `$figure-studio Plan a 180 mm composite figure with one shared legend and matched spatial crops. Use the nm-pub-v1 profile.`

Use project-local settings for paths, identifiers and palettes. Keep unpublished inputs in the paper's own workspace. See [contributor guidance](AGENTS.md).
