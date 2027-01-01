#!/usr/bin/env bash

set -euo pipefail

repo_root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
plugin_parent="${PLUGIN_PARENT:-$repo_root/plugins}"
marketplace_path="${MARKETPLACE_PATH:-$repo_root/.agents/plugins/marketplace.json}"
claude_marketplace_path="${CLAUDE_MARKETPLACE_PATH:-$repo_root/.claude-plugin/marketplace.json}"
marketplace_name="${MARKETPLACE_NAME:-mprlab}"
marketplace_display_name="${MARKETPLACE_DISPLAY_NAME:-MPR Lab Skills}"
plugin_name="${PLUGIN_NAME:-mprlab}"
plugin_display_name="${PLUGIN_DISPLAY_NAME:-MPR Lab}"
plugin_category="${PLUGIN_CATEGORY:-Productivity}"
codex_home="${CODEX_HOME:-$HOME/.codex}"
codex_skills_dir="$codex_home/skills"
python_cmd="${PYTHON:-python3}"
dry_run=0
remove_direct_skills=0

usage() {
  cat <<'EOF'
Usage: sync-plugins.sh [--plugin-parent PATH] [--plugin-name NAME] [--plugin-display-name NAME] [--marketplace-path PATH] [--marketplace-name NAME] [--marketplace-display-name NAME] [--codex-home PATH] [--dry-run] [--remove-direct-skills]

Regenerate this repository's checked-in Codex plugins and the Codex and Claude Code marketplaces.
The collection plugin contains every skill. Each product skill also has its own plugin.
Claude Code reads the source skill directories, so it needs no copies.

Defaults:
  plugin parent:      ./plugins
  plugin name:        mprlab
  marketplace JSON:   ./.agents/plugins/marketplace.json
  marketplace name:   mprlab
  Claude marketplace: ./.claude-plugin/marketplace.json (CLAUDE_MARKETPLACE_PATH)
  Codex home:         $CODEX_HOME or ~/.codex

Options:
  --plugin-parent PATH      Parent directory for plugin packages.
  --plugin-name NAME        Plugin identifier and namespace prefix.
  --plugin-display-name NAME
                            Plugin display name written to plugin.json.
  --marketplace-path PATH   Marketplace JSON to create or update.
  --marketplace-name NAME   Marketplace identifier written to marketplace.json.
  --marketplace-display-name NAME
                            Marketplace display name written to marketplace.json.
  --codex-home PATH         Codex home used when removing old direct skill links.
  --dry-run                 Show planned filesystem and Codex operations.
  --remove-direct-skills    Remove old ~/.codex/skills symlinks that point at this repo.
  -h, --help                Show this help.
EOF
}

log() {
  printf '%s\n' "$*"
}

run() {
  if [[ "$dry_run" -eq 1 ]]; then
    printf '[dry-run] %s\n' "$*"
  else
    "$@"
  fi
}

canonical_path() {
  local path_name="$1"
  if command -v realpath >/dev/null 2>&1; then
    realpath "$path_name"
  else
    readlink -f "$path_name"
  fi
}

resolve_link_target() {
  local link_path="$1"
  local raw_target
  local link_dir

  raw_target="$(readlink "$link_path")"
  if [[ "$raw_target" == /* ]]; then
    printf '%s\n' "$raw_target"
    return 0
  fi

  link_dir="$(cd -- "$(dirname -- "$link_path")" && pwd)"
  printf '%s/%s\n' "$link_dir" "$raw_target"
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --plugin-parent)
      if [[ $# -lt 2 ]]; then
        log "Missing value for --plugin-parent"
        exit 1
      fi
      plugin_parent="$2"
      shift 2
      ;;
    --plugin-name)
      if [[ $# -lt 2 ]]; then
        log "Missing value for --plugin-name"
        exit 1
      fi
      plugin_name="$2"
      shift 2
      ;;
    --plugin-display-name)
      if [[ $# -lt 2 ]]; then
        log "Missing value for --plugin-display-name"
        exit 1
      fi
      plugin_display_name="$2"
      shift 2
      ;;
    --marketplace-path)
      if [[ $# -lt 2 ]]; then
        log "Missing value for --marketplace-path"
        exit 1
      fi
      marketplace_path="$2"
      shift 2
      ;;
    --marketplace-name)
      if [[ $# -lt 2 ]]; then
        log "Missing value for --marketplace-name"
        exit 1
      fi
      marketplace_name="$2"
      shift 2
      ;;
    --marketplace-display-name)
      if [[ $# -lt 2 ]]; then
        log "Missing value for --marketplace-display-name"
        exit 1
      fi
      marketplace_display_name="$2"
      shift 2
      ;;
    --codex-home)
      if [[ $# -lt 2 ]]; then
        log "Missing value for --codex-home"
        exit 1
      fi
      codex_home="$2"
      codex_skills_dir="$codex_home/skills"
      shift 2
      ;;
    --dry-run)
      dry_run=1
      shift
      ;;
    --remove-direct-skills)
      remove_direct_skills=1
      shift
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      log "Unknown argument: $1"
      usage
      exit 1
      ;;
  esac
done

skill_specs="$(cat <<'EOF'
agent-runtime
email-cleanup
gitcommit
gitrelease
mediaops-mcp
mpr-integration
museum-catalog
namesignal
review-fix
simp
ste-writing
tidy-folder
whip
EOF
)"

# Skills that also ship as separate plugins. Keep this list equal to PRODUCTS below.
product_specs=(namesignal mediaops-mcp mpr-integration ste-writing)

legacy_plugin_names=(tyemirov email-cleanup git-commit git-release tidy-folder)

log "Repo root: $repo_root"
log "Plugin parent: $plugin_parent"
log "Plugin: $plugin_name"
log "Marketplace: $marketplace_path"
log "Marketplace name: $marketplace_name"

if [[ ! "$plugin_name" =~ ^[a-z0-9]([a-z0-9-]{0,62}[a-z0-9])?$ ]]; then
  log "Invalid plugin name: $plugin_name"
  log "Plugin names must be lower-case kebab-case and at most 64 characters."
  exit 1
fi

while IFS= read -r skill_dir; do
  [[ -z "$skill_dir" ]] && continue

  source_dir="$repo_root/$skill_dir"
  if [[ ! -d "$source_dir" || ! -f "$source_dir/SKILL.md" ]]; then
    log "Missing skill directory: $source_dir"
    exit 1
  fi
done <<< "$skill_specs"

# Copy the named source skills into one plugin package.
sync_package() {
  local package_name="$1"
  local skill_parent="${plugin_parent:?}/${package_name:?}/skills"
  shift
  log "Syncing plugin bundle: $package_name"
  if [[ "$dry_run" -eq 1 ]]; then
    for skill_dir in "$@"; do
      log "[dry-run] sync $repo_root/$skill_dir to $skill_parent/$skill_dir"
    done
    return 0
  fi
  rm -rf "${plugin_parent:?}/${package_name:?}/skills"
  mkdir -p "$plugin_parent/$package_name/.codex-plugin" "$skill_parent"
  for skill_dir in "$@"; do
    cp -a "$repo_root/$skill_dir" "$skill_parent/"
    find "$skill_parent/$skill_dir" -type d \( -name __pycache__ -o -name .pytest_cache -o -name node_modules \) -prune -exec rm -rf {} +
    find "$skill_parent/$skill_dir" -type f \( -name '*.pyc' -o -name '*.pyo' \) -delete
    rm -rf "${skill_parent:?}/${skill_dir:?}/evals/fixtures"
  done
}

all_skills=()
while IFS= read -r skill_dir; do
  [[ -n "$skill_dir" ]] && all_skills+=("$skill_dir")
done <<< "$skill_specs"

sync_package "$plugin_name" "${all_skills[@]}"
for product in "${product_specs[@]}"; do
  sync_package "$product" "$product"
done

if [[ "$plugin_parent" == "$repo_root/plugins" ]]; then
  for stale_plugin_name in "${legacy_plugin_names[@]}"; do
    [[ "$stale_plugin_name" == "$plugin_name" ]] && continue
    run rm -rf "${plugin_parent:?}/${stale_plugin_name:?}"
  done
fi

if [[ "$dry_run" -eq 1 ]]; then
  log "[dry-run] write plugin manifests, $marketplace_path, and $claude_marketplace_path"
else
  "$python_cmd" - "$plugin_parent" "$marketplace_path" "$claude_marketplace_path" \
    "$marketplace_name" "$marketplace_display_name" "$plugin_name" "$plugin_display_name" "$plugin_category" \
    "${all_skills[@]}" <<'PY'
import json
import sys
from pathlib import Path

(plugin_parent, codex_marketplace, claude_marketplace, marketplace_name,
 marketplace_display_name, plugin_name, plugin_display_name, category, *skills) = sys.argv[1:]
VERSION = "0.1.0"
DEVELOPER = "Marco Polo Research Lab"
WEBSITE = "https://mprlab.com"
REPOSITORY = "https://github.com/MarcoPoloResearchLab/skills"
# These skills run only in Codex, as their deployment headers state.
CODEX_ONLY = {"review-fix"}
COLLECTION = {
    "description": "Thirteen agent skills for Marco Polo Research Lab services, technical writing, code review, Git workflows, document regression checks, Gmail cleanup, file organization, and museum photo catalogs.",
    "display": plugin_display_name,
    "short": "Skills for MPR Lab services, code, documents, email, and files",
    "long": "MPR Lab includes NameSignal, MediaOps MCP, MPR Integration, STE Writing, Email Cleanup, Git Commit, Git Release, Museum Catalog for macOS, Review Fix, Simp, Tidy Folder, Whip, and Agent Runtime skills.",
    "prompts": [
        "Use NameSignal to generate and check business names.",
        "Use MPR Lab skills to commit current repo changes.",
        "Use MPR Lab skills to clean up Gmail safely.",
        "Use Review Fix to review and fix the current changes with the native Codex reviewer.",
        "Use Simp to audit a repository for forward-only simplifications.",
        "Use MPR Lab skills to organize a folder.",
        "Use Museum Catalog to catalog a museum visit in Apple Photos.",
        "Use Whip to revise a document and verify that approved content is preserved.",
    ],
}
PRODUCTS = {
    "namesignal": {
        "description": "Generate business names and check a name's availability with NameSignal.",
        "display": "NameSignal",
        "short": "Generate and check business names",
        "prompts": ["Use NameSignal to generate and check business names."],
    },
    "mediaops-mcp": {
        "description": "Run media workflows as MediaOps jobs and download the verified output.",
        "display": "MediaOps",
        "short": "Run media workflows with MediaOps",
        "prompts": ["Use MediaOps to run a media workflow and download the output."],
    },
    "mpr-integration": {
        "description": "Add TAuth, mpr-ui, LLM Proxy, Ledger, or Pingwin to an application and verify the integration.",
        "display": "MPR Integration",
        "short": "Integrate and verify MPR Lab services",
        "prompts": ["Use MPR Integration to add TAuth to this application and verify the login."],
    },
    "ste-writing": {
        "description": "Write and review technical documents in ASD-STE100 Simplified Technical English.",
        "display": "STE Writing",
        "short": "Write technical English with STE checks",
        "prompts": ["Use STE Writing to review this technical document without changing its meaning."],
    },
}


def write(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


packages = {plugin_name: COLLECTION, **PRODUCTS}
for name, package in packages.items():
    write(Path(plugin_parent) / name / ".codex-plugin/plugin.json", {
        "name": name,
        "version": VERSION,
        "description": package["description"],
        "author": {"name": DEVELOPER, "url": WEBSITE},
        "homepage": WEBSITE,
        "repository": REPOSITORY,
        **({"license": "Apache-2.0"} if name in PRODUCTS else {}),
        "skills": "./skills/",
        "interface": {
            "displayName": package["display"],
            "shortDescription": package["short"],
            "longDescription": package.get("long", package["description"]),
            "developerName": DEVELOPER,
            "category": category,
            "capabilities": ["Interactive", "Write"],
            "defaultPrompt": package["prompts"],
        },
    })

write(Path(codex_marketplace).expanduser(), {
    "name": marketplace_name,
    "interface": {"displayName": marketplace_display_name},
    "plugins": [{
        "name": name,
        "source": {"source": "local", "path": f"./plugins/{name}"},
        "policy": {"installation": "AVAILABLE", "authentication": "ON_INSTALL"},
        "category": category,
    } for name in packages],
})

# The Claude Code entries read the source directories. Without a version, Claude Code uses the commit.
write(Path(claude_marketplace).expanduser(), {
    "name": marketplace_name,
    "description": "Agent skills from Marco Polo Research Lab.",
    "owner": {"name": DEVELOPER, "url": WEBSITE},
    "plugins": [{
        "name": name,
        "source": "./" if name == plugin_name else f"./{name}",
        "strict": False,
        "description": (package["description"] if name != plugin_name
                        else "Agent skills for Marco Polo Research Lab services, technical writing, Git workflows, document regression checks, Gmail cleanup, file organization, and museum photo catalogs."),
        "homepage": WEBSITE,
        "repository": REPOSITORY,
        "category": category.lower(),
        **({"license": "Apache-2.0"} if name in PRODUCTS else {}),
        **({"skills": [f"./{skill}" for skill in skills if skill not in CODEX_ONLY]} if name == plugin_name else {}),
    } for name, package in packages.items()],
})
PY
fi

if [[ "$remove_direct_skills" -eq 1 ]]; then
  log "Removing direct Codex skill symlinks that point at this repo"
  while IFS= read -r skill_dir; do
    [[ -z "$skill_dir" ]] && continue
    link_path="$codex_skills_dir/$skill_dir"
    source_path="$repo_root/$skill_dir"
    if [[ -L "$link_path" ]]; then
      current_target="$(resolve_link_target "$link_path")"
      if [[ -e "$current_target" ]]; then
        current_target="$(canonical_path "$current_target")"
      fi
      source_path="$(canonical_path "$source_path")"
      if [[ "$current_target" == "$source_path" ]]; then
        run unlink "$link_path"
      else
        log "Skipped unrelated skill link: $link_path -> $current_target"
      fi
    fi
  done <<< "$skill_specs"
fi


log "Done."
