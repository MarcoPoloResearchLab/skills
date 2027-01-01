# Host Integration

Use this reference when you implement a host adapter for `ste assist`.
The host owns model selection, service authorization, and edit authority.
The command owns prose selection, reference context, response checks, and correction limits.

## Command

```bash
uv run --script "$STE_WRITING_SKILL/scripts/ste.py" assist README.md --repo . --changed --apply --json
```

Use `--apply` only when the caller authorized source edits.
Without this option, the command returns proposals and leaves source unchanged.
Supply explicit paths to restrict the changed-prose scope.

Use `--max-rounds` for one to three attempts per passage. The default is two.
Use `--max-passages` for one to twenty passages. The default is twenty.

The command writes one JSON event per output line.
It reads one JSON response per input line.
Keep the channel open until the final result.

## Correction Request

For each `request` event, send its `prompt` to the selected model without tools or conversation history.
Return the model text with the matching request ID:

```json
{"id":"1:1","text":"Make sure [[L0]] stays unchanged.\n<STE_END>"}
```

The prompt includes one passage, specific findings, and bounded reference excerpts.
The model copies each literal placeholder exactly once.
The command restores the original literals after it validates the response.
The final marker identifies a completed response when the host does not expose a finish reason.
The command rejects empty responses and responses without that marker.

Stop the child process when model generation fails or the caller cancels the operation.
Report the original error to the caller.
Do not replace an error with a successful language result.

## Final Result

The last event has `type: result`.
It lists corrected passages, proposals, and unresolved findings.
The exit status is `0` for a mechanical pass, `1` for unresolved passages, and `2` for an input or reference error.

The command stops repeated findings and attempts beyond the selected limit.
It leaves source unchanged when a response changes protected content or tracked meaning markers.
It reports source conflicts when files change during model generation.
Table cells and unsupported source spans require manual correction.
Large passages also require manual correction.

Keep reference excerpts in the private runtime channel and reference cache.
Keep them out of maintained reports and product files.
Record model outputs and acceptance decisions separately from reference content.
Return unresolved proposals to the producing agent for meaning review.
The result always leaves complete language acceptance to that agent.
