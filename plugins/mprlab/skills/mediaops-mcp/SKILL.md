---
name: mediaops-mcp
description: "Use when operating MediaOps through a configured Model Context Protocol server: read the workflow catalog, upload input assets, create and follow media jobs, and download verified output assets."
license: Apache-2.0
deployment:
  include:
  - all
compatibility: "Requires a configured MediaOps MCP server and bearer authentication for the MediaOps API."
---

# MediaOps MCP

MediaOps runs media workflows as authenticated service jobs.
The MCP server is a client of that service. The backend owns workflow execution, provider credentials, job state, and accepted output assets.

## Prerequisites

- Use a configured MediaOps MCP server. Its command is `mediaops mcp serve`. This skill contains no executable.
- Supply `api.base_url` and `api.bearer_token` in the client configuration. Keep the token out of prompts and logs.
- Use network access to the configured API.
- Keep local uploads and downloads inside the configured workspace.

If the connection or a necessary tool is absent, report it and stop. Do not substitute a direct command-line call.

## Workflow

1. Call `tools/list`. The returned input schemas are the argument contract. The `mediaops://schemas/tools` resource contains the same descriptors.
2. Call `mediaops.workflows.list` and read the capability catalog to select an operation.
3. Upload each input file as an asset with `mediaops.assets.upload`.
4. Call `mediaops.jobs.create` with one stable idempotency key. Its `request` contains `operation`, `arguments`, `inputs`, and `dry_run`.
   Use the selected workflow's schema for `arguments` and relative bindings for `inputs`.
5. Follow the job with `mediaops.jobs.get` or `mediaops.jobs.wait`.
6. Download the output with `mediaops.assets.download`. The client verifies byte counts and SHA-256 digests.

Use the project tools only when the user works with a saved MediaOps project.

## Cost and mutation

- Set `dry_run` explicitly in each request. A dry run starts no provider work and creates no media.
- A paid job needs a server started with `--allow-paid` and a matching `request.confirm_provider_spend`.
- A provider mutation needs a server started with `--allow-mutating` and `request.confirm_mutation: true`.
- Set a confirmation field only after the user approves that operation.
- Get confirmation from the user before you delete an asset, a job, or a project.

## Results and errors

- Read `isError` first. Then use `structuredContent` as the primary result.
- On an error, use `error.code` to separate configuration, schema, and service failures. Correct schema errors from the current descriptor.
- `mediaops.jobs.wait` returns an error for a failed, cancelled, or interrupted job.
- The end of a wait does not cancel the job. Use `mediaops.jobs.cancel` for an explicit cancellation.
- Use `mediaops.jobs.resume` for the same job when the service permits recovery. Do not create a duplicate job.
