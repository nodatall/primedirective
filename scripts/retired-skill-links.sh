#!/usr/bin/env bash

remove_owned_retired_skill_link() {
  local root_dir="$1"
  local link_path="$2"
  local skill_name="${link_path##*/}"
  local link_target

  if [[ ! -L "$link_path" || -f "$root_dir/skills/$skill_name/SKILL.md" ]]; then
    return 0
  fi

  # Preserve trailing newlines in the target so the skill name matches exactly.
  if ! link_target="$(readlink -n "$link_path" && printf '.')"; then
    return 0
  fi
  link_target="${link_target%.}"

  # Compare the existing parent directories by file identity. The retired leaf
  # is gone, but installs through two paths to this checkout share that parent.
  if [[ "$link_target" == /*/skills/"$skill_name" && "${link_target%/*}" -ef "$root_dir/skills" ]]; then
    rm -f -- "$link_path"
    echo "Removed retired skill ${skill_name} -> ${link_path}"
  fi
}
