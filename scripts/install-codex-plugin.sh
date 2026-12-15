#!/usr/bin/env bash

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
source "$ROOT_DIR/scripts/retired-skill-links.sh"
MARKETPLACE_DIR="${HOME}/.agents/plugins"
MARKETPLACE_PATH="${MARKETPLACE_DIR}/marketplace.json"
CODEX_CONFIG_DIR="${HOME}/.codex"
CODEX_CONFIG_PATH="${CODEX_CONFIG_DIR}/config.toml"
CODEX_SKILLS_DIR="${CODEX_CONFIG_DIR}/skills"
CODEX_PLUGIN_DIR="${CODEX_CONFIG_DIR}/plugins"
CODEX_PLUGIN_PATH="${CODEX_PLUGIN_DIR}/prime-directive"
CODEX_BIN="${CODEX_BIN:-}"

if [[ -z "$CODEX_BIN" ]]; then
  if [[ -x "/Applications/ChatGPT.app/Contents/Resources/codex-cli/bin/codex" ]]; then
    CODEX_BIN="/Applications/ChatGPT.app/Contents/Resources/codex-cli/bin/codex"
  elif [[ -x "/Applications/ChatGPT.app/Contents/Resources/codex" ]]; then
    CODEX_BIN="/Applications/ChatGPT.app/Contents/Resources/codex"
  elif command -v codex >/dev/null 2>&1; then
    CODEX_BIN="$(command -v codex)"
  else
    echo "Cannot install Prime Directive plugin: Codex CLI is unavailable" >&2
    exit 1
  fi
fi

mkdir -p "$MARKETPLACE_DIR"
mkdir -p "$CODEX_CONFIG_DIR"
mkdir -p "$CODEX_SKILLS_DIR"
mkdir -p "$CODEX_PLUGIN_DIR"

if [[ -e "$CODEX_PLUGIN_PATH" && ! -L "$CODEX_PLUGIN_PATH" ]]; then
  echo "Cannot link Prime Directive plugin: $CODEX_PLUGIN_PATH is not a symlink" >&2
  exit 1
fi
ln -sfn "$ROOT_DIR" "$CODEX_PLUGIN_PATH"
echo "Linked Prime Directive plugin -> $CODEX_PLUGIN_PATH"

python3 - "$MARKETPLACE_PATH" "$CODEX_CONFIG_PATH" "$ROOT_DIR" <<'PY'
import json
import sys
from pathlib import Path

marketplace_path = Path(sys.argv[1]).expanduser()
config_path = Path(sys.argv[2]).expanduser()
repo_root = Path(sys.argv[3]).resolve()
plugin_name = "prime-directive"
marketplace_name = "local-marketplace"
plugin_config_key = f'{plugin_name}@{marketplace_name}'

plugin_entry = {
    "name": plugin_name,
    "source": {
        "source": "local",
        "path": "./.codex/plugins/prime-directive",
    },
    "policy": {
        "installation": "AVAILABLE",
        "authentication": "ON_INSTALL",
    },
    "category": "Coding",
}

if marketplace_path.exists():
    try:
        data = json.loads(marketplace_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        data = {}
else:
    data = {}

if not isinstance(data, dict):
    data = {}

plugins = data.get("plugins")
if not isinstance(plugins, list):
    plugins = []

updated = False
new_plugins = []
for plugin in plugins:
    if not isinstance(plugin, dict):
        continue
    if plugin.get("name") == plugin_name:
        new_plugins.append(plugin_entry)
        updated = True
    else:
        new_plugins.append(plugin)

if not updated:
    new_plugins.append(plugin_entry)

data["name"] = data.get("name") or marketplace_name
interface = data.get("interface")
if not isinstance(interface, dict):
    interface = {}
interface["displayName"] = interface.get("displayName") or "Local plugins"
data["interface"] = interface
data["plugins"] = new_plugins

marketplace_path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")

section_header = f'[plugins."{plugin_config_key}"]'
enabled_line = "enabled = true"

if config_path.exists():
    config_text = config_path.read_text(encoding="utf-8")
else:
    config_text = ""

if section_header not in config_text:
    suffix = "" if not config_text or config_text.endswith("\n") else "\n"
    config_text = f"{config_text}{suffix}\n{section_header}\n{enabled_line}\n"
else:
    lines = config_text.splitlines()
    output_lines = []
    in_target_section = False
    enabled_written = False
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("[") and stripped.endswith("]"):
            if in_target_section and not enabled_written:
                output_lines.append(enabled_line)
                enabled_written = True
            in_target_section = stripped == section_header
        if in_target_section and stripped.startswith("enabled"):
            output_lines.append(enabled_line)
            enabled_written = True
        else:
            output_lines.append(line)
    if in_target_section and not enabled_written:
        output_lines.append(enabled_line)
    config_text = "\n".join(output_lines) + "\n"

config_path.write_text(config_text, encoding="utf-8")

print(f"Registered {plugin_name} in {marketplace_path}")
print(f"Enabled {plugin_config_key} in {config_path}")
PY

"$CODEX_BIN" plugin add prime-directive@local-marketplace --json >/dev/null
echo "Refreshed prime-directive@local-marketplace plugin cache"

active_skills=()
for skill_dir in "$ROOT_DIR"/skills/*; do
  if [[ ! -d "$skill_dir" ]]; then
    continue
  fi
  if [[ ! -f "$skill_dir/SKILL.md" ]]; then
    continue
  fi
  skill_name="$(basename "$skill_dir")"
  active_skills+=("$skill_name")
  target_path="${CODEX_SKILLS_DIR}/${skill_name}"
  if [[ -e "$target_path" && ! -L "$target_path" ]]; then
    echo "Skipped skill ${skill_name}: ${target_path} already exists as a real directory"
    continue
  fi
  ln -sfn "$skill_dir" "$target_path"
  echo "Linked skill ${skill_name} -> ${target_path}"
done

for target_path in "$CODEX_SKILLS_DIR"/*; do
  if [[ ! -L "$target_path" ]]; then
    continue
  fi
  skill_name="${target_path##*/}"
  case "$skill_name" in
    create-architecture|bootstrap-repo-rules|plan-to-goal)
      remove_owned_retired_skill_link "$ROOT_DIR" "$target_path"
      continue
      ;;
  esac
  resolved_path="$(readlink "$target_path")"
  case "$resolved_path" in
    "$ROOT_DIR"/skills/*)
      is_active=false
      for active_skill in "${active_skills[@]}"; do
        if [[ "$active_skill" == "$skill_name" ]]; then
          is_active=true
          break
        fi
      done
      if [[ "$is_active" == false ]]; then
        rm "$target_path"
        echo "Removed retired skill ${skill_name} -> ${target_path}"
      fi
      ;;
  esac
done
