# Changelog

All notable changes to this project will be documented in this file.

## [Unreleased]

### Features
- Add the NameSignal, MediaOps MCP, and MPR Integration skills for Marco Polo
  Research Lab services.
- Connect the NameSignal skill to the hosted MCP endpoint with browser sign-in.
  The skill no longer uses a local server or a session cookie.
- Add MCP contract tests for the MediaOps, NameSignal, and LLM Proxy servers.
- Move the collection to `MarcoPoloResearchLab/skills`, rename the plugin to
  `mprlab`, add a plugin for each product skill, and add Claude Code packages.
- License the NameSignal, MediaOps MCP, MPR Integration, and STE Writing skills
  under Apache-2.0. The other skills keep the PolyForm Noncommercial license.
- Add the STE Writing skill with its own review commands for Simplified
  Technical English.
- Add the portable Simp repository simplification skill for Codex, Claude Code,
  Gemini CLI, and Antigravity with a forward-only current-functionality
  contract.
- Add Agent Runtime provider adapters for Codex and Claude Code, and a launcher
  that runs a workflow step on another provider.
- Build a declared binary for each selected target that the skill supports, and
  report an outdated binary in `--check`.

## [v1.0.1] - 2026-03-31

### Improvements
- Refined release workflow steps for initial version handling and changelog creation.

### Docs
- Updated documentation to clarify the initial release tagging and version selection process.

## [v1.0.0] - 2026-03-31

### Features
- Add comprehensive Email Cleanup skill with Gmail protection-first framework
- Add tidy-folder skill for semantic folder organization

### Improvements
- Rename Git skills for clarity
- Restore personal git skills

### Docs
- Add subagent runtime routing metadata for Git Commit and Release
- Add portable prompt versions and setup guides for Claude and Gemini
