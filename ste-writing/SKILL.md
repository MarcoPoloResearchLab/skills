---
name: ste-writing
description: Write and review English technical documents in ASD-STE100 Simplified Technical English with local dictionary lookup and automated checks. Use for technical documentation when STE is required.
license: Apache-2.0
deployment:
  include:
  - all
compatibility: "Requires uv and Python 3.11 or later. The first reference command downloads the official PDF from asd-ste100.org. The changed-prose review requires Git."
---

# Simplified Technical English

Preserve technical meaning while you write clear technical documents.
Use ASD-STE100 Issue 9 when the user or the selected repository requires STE.
Read the repository documentation rules and terminology before prose edits.

## Procedure

1. Read [the writing rules](references/writing-rules.md).
2. Prepare the verified reference. If this step fails, report the error and do not edit the prose.
3. Write the required facts and instructions.
4. Review the changed prose with the shared command.
5. Correct each finding that does not change the meaning.
6. Review the remaining words and rules against the reference.
7. Report the reviewed scope and the remaining findings.

Keep recommendations optional. Preserve conditions, exceptions, numbers, negation, and ownership boundaries.
A mechanical pass does not establish complete STE compliance.
The producing agent owns the language and dictionary review.

## Commands

Set `STE_WRITING_SKILL` to the directory that contains this file.

```bash
uv run --script "$STE_WRITING_SKILL/scripts/ste.py" prepare --json
uv run --script "$STE_WRITING_SKILL/scripts/ste.py" review --repo . --changed --json
uv run --script "$STE_WRITING_SKILL/scripts/ste.py" review README.md --section-mode 'Context=description' --json
uv run --script "$STE_WRITING_SKILL/scripts/ste.py" lookup should --json
uv run --script "$STE_WRITING_SKILL/scripts/ste.py" lookup 6.6 --kind rule --json
```

These commands do not change the documents.
The `--changed` option selects prose blocks that intersect changed lines relative to `HEAD`.
Use `--base REVISION` for a different comparison revision.
Use `--section-mode 'HEADING=procedure'` or `--section-mode 'HEADING=description'` to classify a section.

| Exit status | Meaning |
| --- | --- |
| `0` | The mechanical checks pass, or no changed prose exists. |
| `1` | The review has findings, or the lookup has no match. |
| `2` | The input or the reference is not valid. |

For a mechanical check without the reference, run `scripts/check-ste` with the document paths.

## Terminology

The review reads repository terms from `.mprlab/TERMINOLOGY.md` when that file exists.
Write each term as a list item, such as ``- `API`: A public interface.``
Put verbs below a heading that contains the word "verbs".
Keep general words out of this file.

## Reference

ASD owns the ASD-STE100 specification. This skill does not include its text.
The command downloads the official PDF, verifies its SHA-256 digest, and keeps it in `~/.cache/ste-writing`.
Use `STE_REFERENCE_CACHE` or `--cache-dir` to select a different directory outside the repository.
Keep the PDF and its extracted text out of product files, commits, and reports.

## Assisted correction

A host can send each finding to a model and apply the accepted corrections.
[QwenOC](https://github.com/tyemirov/QwenOC) supplies this function through its native `ste_assist` tool.
In that host, call the tool with the selected Markdown paths. Then review each proposal that it did not apply.

For a different host, read [the adapter protocol](references/assist-protocol.md).
For model evaluation, use [the cases](evals/cases.json). Record the outputs, the mechanical findings, and a separate meaning review.
