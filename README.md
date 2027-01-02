# MPR Lab Skills

This repository provides thirteen agent skills for Codex, Claude Code, and Antigravity CLI.
Use them to work with Marco Polo Research Lab services, ship code, and organize documents, mail, and photos.

- [Skills](#skills)
- [Installation](#installation)
- [Compatibility and prerequisites](#compatibility-and-prerequisites)
- [Usage examples](#usage-examples)
- [Skill development](#skill-development)
- [License](#license)

## Skills

### Marco Polo Research Lab services

These skills use [Marco Polo Research Lab](https://mprlab.com) products. Each product controls its own accounts, access, and prices.

| Skill | What it does and when to use it | Codex | Claude Code |
|---|---|---|---|
| [NameSignal](namesignal/SKILL.md) | Generate business names and check a name's availability with [NameSignal](https://namesignal.mprlab.com). | `mprlab:namesignal` | `/namesignal` |
| [MediaOps MCP](mediaops-mcp/SKILL.md) | Run media workflows as MediaOps jobs and download the verified output. | `mprlab:mediaops-mcp` | `/mediaops-mcp` |
| [MPR Integration](mpr-integration/SKILL.md) | Add TAuth, `mpr-ui`, LLM Proxy, Ledger, or Pingwin to an application and verify the integration. | `mprlab:mpr-integration` | `/mpr-integration` |

### Code and Git

| Skill | What it does and when to use it | Codex | Claude Code |
|---|---|---|---|
| [Git Commit](gitcommit/README.md) | Validate repository changes, generate a commit message, and commit or push when the work is ready. | `mprlab:Git Commit` | `/git-commit` |
| [Git Release](gitrelease/README.md) | Prepare and publish verified artifacts when a repository is ready for release. | `mprlab:Git Release` | `/git-release` |
| [Review Fix](review-fix/README.md) | Run the native Codex reviewer, validate findings, fix confirmed defects with regression tests, and re-review until clean or stopped. | `mprlab:Review Fix` | Codex only |
| [Simp](simp/README.md) | Audit or simplify complex code while preserving current supported functionality. | `mprlab:simp` | `/simp` |
| [Agent Runtime](agent-runtime/README.md) | Supply shared roles and host configuration when skills need delegation or independent review. | `mprlab:agent-runtime` | `/agent-runtime` |

### Documents, mail, and files

| Skill | What it does and when to use it | Codex | Claude Code |
|---|---|---|---|
| [Whip](whip/README.md) | Revise or restructure documents while preserving approved facts, decisions, and citations. | `mprlab:whip` | `/whip` |
| [STE Writing](ste-writing/SKILL.md) | Write and review technical documents in ASD-STE100 Simplified Technical English. | `mprlab:ste-writing` | `/ste-writing` |
| [Email Cleanup](email-cleanup/README.md) | Review and sort a crowded Gmail mailbox while protecting important records and active conversations. | `mprlab:Email Cleanup` | `/email-cleanup` |
| [Tidy Folder](tidy-folder/README.md) | Organize cluttered folders by subject or project so files are easier to find. | `mprlab:Tidy Folder` | `/tidy-folder` |
| [Museum Catalog (macOS only)](museum-catalog/SKILL.md) | Identify museum artworks, add concise metadata in Apple Photos, and separate family, artwork, and architecture photos. | `mprlab:museum-catalog` | `/museum-catalog` |

## Installation

Use a plugin for Codex or Claude Code. Use the collection installer for any supported agent.

| Plugin | Contents |
|---|---|
| `mprlab` | All skills. In Claude Code, this plugin does not contain Review Fix. |
| `namesignal` | NameSignal only. |
| `mediaops-mcp` | MediaOps MCP only. |
| `mpr-integration` | MPR Integration only. |
| `ste-writing` | STE Writing only. |

Install `mprlab`, or install the single skills that you need. The `mprlab` plugin already contains them.

### Codex plugin

Add the marketplace from GitHub, and then install a plugin:

```bash
codex plugin marketplace add MarcoPoloResearchLab/skills --ref master
codex plugin add mprlab@mprlab
```

For one product, use its plugin name, such as `namesignal@mprlab`.

The previous name of this plugin was `tyemirov@agent-skills`. If you have it, remove it and install `mprlab@mprlab`.
This GitHub marketplace is separate from the universal public plugin directory.
Directory publication requires [submission and approval](https://developers.openai.com/plugins/deploy/submission).

The installed skills use the names in the Codex column of the skill tables.

### Claude Code plugin

Add the marketplace from GitHub, and then install a plugin:

```bash
claude plugin marketplace add MarcoPoloResearchLab/skills
claude plugin install mprlab@mprlab
```

For one product, use its plugin name, such as `namesignal@mprlab`.
Claude Code puts the plugin name before the skill name, such as `/mprlab:simp`.
The commands in the Claude Code column of the skill tables apply to the collection installer.

### Collection installer

The public repository contains the installer and required runtime dependency.
Use a POSIX environment for the collection installer. It uses `fcntl` file locks.
Install Git, `uv`, Python 3.11 or later, and the selected agent CLI before installation.
The installer declares its PyYAML and tomli-w dependencies in inline metadata.
`uv` can retrieve these packages when they are absent from its cache.
Clone the public repository once:

```bash
git clone https://github.com/MarcoPoloResearchLab/skills.git
cd skills
```

Install all skills, shared roles, and bundled Codex reviewers with one command:

```bash
./install-skills
```

The command requires no private repository access.
Keep this checkout available because installed skills link to its files.
Run the same command again to install new skills.
Existing unrelated skills and controller model settings remain unchanged.
A conflicting skill or edited role file stops installation before profile changes.

Use `--target codex` to select Codex explicitly.
Use `--skill whip` to select Whip and its reviewer.
For workflows such as `gitcommit`, the installer adds `agent-runtime` automatically.
Use `--check` to verify installed files without changes.

The installer detects supported agent commands through `PATH`.
It reads each skill's YAML affinity declaration before installation.
It installs only skills that permit the detected agent.
Use `--dry-run` to inspect the operations without changes.

The public `agent-runtime` package owns shared role assignments and host bindings.
Task `agents/runtime.yaml` files reference the installed `mprlab-governor` contract.
The public installer includes this dependency with selected workflows.
Use `--dry-run` for a preview and `--check` for a read-only drift check.

### Antigravity CLI

[Antigravity CLI](https://antigravity.google/docs/getting-started?tab=cli) runs through the `agy` executable.
The Antigravity App is a separate desktop application.
Install all permitted skills and shared roles for the CLI:

```bash
./install-skills --target antigravity
./install-skills --target antigravity --check
```

The installer requires `agy` on `PATH` and uses `~/.gemini/antigravity-cli/skills/` for CLI skills.
`--antigravity-home` or `ANTIGRAVITY_HOME` changes the `.gemini` root, not the skills subdirectory.
The desktop app uses `~/.gemini/config/skills/` for global skills.
Existing desktop skills and model settings remain unchanged.
The installer adds shared roles under `~/.gemini/config/agents/` and a marked section in `~/.gemini/GEMINI.md`.
These role and rule locations are shared across Antigravity surfaces.
See Google's [skills](https://antigravity.google/docs/skills), [subagents](https://antigravity.google/docs/subagents), and [rules](https://antigravity.google/docs/rules) documentation.

## Compatibility and prerequisites

Each skill documents its own tools, access, and optional features.
The `compatibility` header declares specific environment requirements.
The `deployment` header selects agent hosts. It does not select an operating system.
These requirements come from the source. Platform execution evidence remains specific to each recorded test.

| Skill | Bundled implementation | Main requirements and conditional features |
|---|---|---|
| [Agent Runtime](agent-runtime/SKILL.md#compatibility-and-prerequisites) | Python renderer | Python 3.10+, PyYAML, tomli-w. Role execution needs host-supported delegation. |
| [Email Cleanup](email-cleanup/SKILL.md#compatibility-and-prerequisites) | Instructions | Authenticated Gmail connector and network. Label and Trash operations need mutation tools. |
| [Git Commit](gitcommit/SKILL.md#compatibility-and-prerequisites) | Instructions and role contract | Git, configured `gix` provider, repository checks. Examples use Bash. Push needs remote authentication. |
| [Git Release](gitrelease/SKILL.md#compatibility-and-prerequisites) | Bash and Python helpers | Bash 4.2+, Git, Make, `timeout`, `uv`, Python 3.10+. Container, Pages, and Go targets add tools. |
| [Museum Catalog](museum-catalog/SKILL.md#compatibility-and-prerequisites) | Python, JXA, and Swift helpers | macOS only. Photos automation, Python 3.10+, `uv`, `osascript`, `sips`. OCR adds Swift and Apple frameworks. |
| [Review Fix](review-fix/SKILL.md#compatibility-and-prerequisites) | Python helper | Codex CLI with `codex exec review`. `--pr` adds `gh`, an open pull request, and a clean tree. |
| [Simp](simp/SKILL.md#compatibility-and-prerequisites) | Instructions | Repository-specific tools. Apply mode needs an independent verifier. |
| [STE Writing](ste-writing/SKILL.md#reference) | Python review commands | `uv`, Python 3.11+. The first reference command downloads the official PDF. Changed-prose review needs Git. |
| [Tidy Folder](tidy-folder/SKILL.md#compatibility-and-prerequisites) | Python helpers | Python 3.10+, `uv`, declared scanner packages, and shebang execution. OCR, media, and vision add dependencies. `mdls` is macOS-specific. |
| [Whip](whip/SKILL.md#compatibility-and-prerequisites) | Python text checkers | Python 3.10+, `uv`. Substantial revisions need independent review. Native documents need editor or API access. |
| [MediaOps MCP](mediaops-mcp/SKILL.md#prerequisites) | Instructions | Configured MediaOps MCP server, API bearer authentication, and network access. |
| [MPR Integration](mpr-integration/SKILL.md#prerequisites) | Python and browser helpers | `uv`, Python 3.11+, Bash, Git, configured agent runner. Browser checks add Node 22.12+, npm, and Puppeteer. |
| [NameSignal](namesignal/SKILL.md#prerequisites) | Instructions | MCP client with Streamable HTTP and OAuth support, a NameSignal account, and network access. Some operations use credits. |

## Usage examples

### Museum visits in Apple Photos

**Platform: macOS only.**
Run this skill on the Mac with the local Photos library.
Use Museum Catalog to identify artwork from placards or visual comparisons.
The artwork title goes in Photos Title.
Artist, year, medium, and essential uncertainty go in the caption.
Family, artwork, and architecture photos have separate albums.

The primary subject determines the album.
`Family & People` requires visible faces with a person or group as the primary subject.
Artwork and architecture photos can contain background faces.

Keep visit records and personal photos in a private directory outside this repository.
The skill includes local Photos automation and Apple Vision OCR for macOS.
The assistant verifies artwork details and organizes albums.
The helper previews metadata changes before an explicit apply command.
See [Museum Catalog](museum-catalog/SKILL.md) for the workflow and helper commands.

### Whip document revisions

Whip preserves approved document content through baseline comparisons and independent review.
See [Whip](whip/README.md) for the method, examples, and reviewer setup.

The plugin bundle contains Whip, but its reviewer needs the setup described in the Whip README.

### Simp across hosts

Simp's complete directory can be linked into each host without changing its
workflow:

| Host | Invocation | Personal/global discovery path |
|---|---|---|
| Codex | `$simp audit repo` | `~/.agents/skills/simp/` |
| Claude Code | `/simp audit repo` | `~/.claude/skills/simp/` |
| OpenCode | `Use the simp skill to audit this repository.` | `~/.config/opencode/skills/simp/` |
| Antigravity CLI (`agy`) | `/simp audit repo` | `~/.gemini/antigravity-cli/skills/simp/` |
| Antigravity App (desktop, manual installation) | `Use the simp skill to audit this repository.` | `~/.gemini/config/skills/simp/` |

See [`simp/README.md`](simp/README.md) for project-scoped locations and apply
mode examples.

## Skill development

### Skill format

Each skill is a self-contained directory with a `SKILL.md` file containing YAML
frontmatter (`name`, `description`) and the full workflow prompt. Each skill declares its installer selection under `deployment`.
The Markdown workflow remains shared across agents.

Optional metadata files:

- `agents/openai.yaml`: UI metadata, invocation policy, and default prompts for
  Codex.
- `agents/runtime.yaml`: subagent routing when a host supports explicit `model`
  and `reasoning_effort` controls. Routing files distinguish `fork-safe` steps
  from `same-worktree` steps so Git mutations stay in the live repository.

### Installer declarations

A skill can declare a binary in `agents/install.toml`.
The installer builds it once when a selected target supports the skill, and writes it to `--bin-dir`.
An absent build tool stops installation before any change.
With `build.revision`, `--check` runs the installed binary with those arguments and compares the source commit in the output with the checkout.

Every skill must declare `deployment` in its `SKILL.md` YAML header.
The installer reads this custom field to select agents.

For all supported installed agents:

```yaml
deployment:
  include:
  - all
```

Use `"*"` in place of `all` for the same selection. Quote the asterisk in YAML.

For selected agents:

```yaml
deployment:
  include:
  - openai
  - muse
```

To exclude specific agents:

```yaml
deployment:
  exclude:
  - claude
```

The agent names are `openai`, `claude`, `opencode`, `antigravity`, and `muse`.
`openai` selects Codex. Its command name and CLI target remain `codex`.
`antigravity` selects Antigravity CLI, whose executable is `agy`.
Declare exactly one of `include` or `exclude` with a nonempty list of distinct names.
`include` accepts specific names or one `all` or `"*"` entry.
`exclude` accepts only specific names.
Missing declarations, unknown agents, and invalid fields stop installation before target changes.
Duplicate skill directory names across collections also stop installation.

### Plugin packages

This repository is a plugin marketplace for Codex and Claude Code:

- `./.agents/plugins/marketplace.json` lists the Codex packages in `./plugins/`.
- `./.claude-plugin/marketplace.json` lists the source skill directories for Claude Code.

Regenerate the checked-in packages and marketplaces from the source skill directories:

```bash
./sync-plugins.sh
```

By default, this only updates these repository files. It does not register or install anything
in the local agent configuration.

Use `./sync-plugins.sh --help` for options such as `--plugin-parent`,
`--marketplace-path`, `--marketplace-name`, and `--dry-run`.

### MCP contract tests

These tests compare the MediaOps skill with a real MCP server and check the sign-in discovery of the hosted NameSignal and LLM Proxy endpoints. They skip each server that you do not select:

```bash
MEDIAOPS_MCP_SERVER=/path/to/mediaops MCP_HOSTED=1 \
  uv run --with pytest python -m pytest tests/test_mcp_contracts.py
```

The tests supply no valid identity. They do not sign in, use credits, or start a job.

## Contributing

See the [contributor guide](CONTRIBUTING.md) for Python helper requirements and examples.

## License

| Skills | License | Licensor |
|---|---|---|
| NameSignal, MediaOps MCP, MPR Integration, STE Writing | [Apache License 2.0](namesignal/LICENSE). Commercial use is permitted. | Marco Polo Research Lab LLC |
| All other skills and repository files | [PolyForm Noncommercial 1.0.0](LICENSE). See [commercial licensing](COMMERCIAL_LICENSE.md). | Vadym Temirov |

The `LICENSE` and `NOTICE` files in each Apache-licensed skill directory control that directory and its copies in `plugins/`.
The product names, service accounts, and hosted services have separate terms.
