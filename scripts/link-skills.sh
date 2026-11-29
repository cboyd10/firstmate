#!/usr/bin/env bash
# Link every skill folder (one holding a SKILL.md) in this checkout's buckets,
# flat, into ~/.claude/skills (Claude Code), ~/.agents/skills (Junie and other
# tools), and ~/.junie/skills when ~/.junie exists (Junie reads it first).
# Agent files a skill keeps in its agents/ folder (agents/*.md) are linked
# the same way, flat, into ~/.claude/agents, ~/.agents, and ~/.junie/agents
# when ~/.junie exists.
# Re-run after pulling, switching checkouts, or adding a skill.
#   link-skills.sh --work [--move-aside]   work + shared (teammates)
#   link-skills.sh --all  [--move-aside]   every bucket
# Links into any firstmate checkout, or dead links left by one that moved,
# are replaced. Anything else with the same name as one of our skills is a
# clash: the script asks before moving it, alone, to
# <target>.replaced/<name>-<date>; --move-aside answers yes. Nothing
# else in the target folders is touched, and nothing is deleted except this
# checkout's own stale links.
set -euo pipefail

REPO="$(cd "$(dirname "$(readlink -f "$0")")/.." && pwd)"
BUCKETS=(); MOVE_ASIDE=""
for arg in "$@"; do
  case "$arg" in
    --work) BUCKETS=(work shared) ;;
    --all)  BUCKETS=(work personal shared) ;;
    --move-aside) MOVE_ASIDE=1 ;;
    *) BUCKETS=(); break ;;
  esac
done
if [ ${#BUCKETS[@]} -eq 0 ]; then
  echo "usage: $0 --work | --all [--move-aside]" >&2; exit 2
fi
TARGETS=("$HOME/.claude/skills" "$HOME/.agents/skills")
AGENT_TARGETS=("$HOME/.claude/agents" "$HOME/.agents")
if [ -d "$HOME/.junie" ]; then TARGETS+=("$HOME/.junie/skills"); AGENT_TARGETS+=("$HOME/.junie/agents"); fi

# Collect first, so a clash changes nothing.
declare -A FROM=() AFROM=()
NAMES=(); AGENTS=()
for bucket in "${BUCKETS[@]}"; do
  for skill_md in "$REPO/skills/$bucket"/*/SKILL.md; do
    [ -e "$skill_md" ] || continue
    dir="$(dirname "$skill_md")"; name="$(basename "$dir")"
    if [ -n "${FROM[$name]:-}" ]; then
      echo "error: skill '$name' is in both ${FROM[$name]} and $bucket" >&2; exit 1
    fi
    FROM[$name]=$bucket; NAMES+=("$name")
    for agent_md in "$dir"/agents/*.md; do
      [ -e "$agent_md" ] || continue
      agent="$(basename "$agent_md")"
      if [ -n "${AFROM[$agent]:-}" ]; then
        echo "error: agent '$agent' is in both ${AFROM[$agent]} and $agent_md" >&2; exit 1
      fi
      AFROM[$agent]=$agent_md; AGENTS+=("$agent")
    done
  done
done

# True when $1 is a link into a firstmate checkout (this one or another), or
# a dead link shaped like one: a checkout that moved or was deleted leaves
# links to .../skills/<bucket>/<name> or .../skills/<bucket>/<skill>/agents/<name>.
ours() {
  [ -L "$1" ] || return 1
  local dest root name
  dest="$(readlink "$1")"; root="${dest%%/skills/*}"
  [ "$root" != "$dest" ] || return 1
  [ -f "$root/scripts/link-skills.sh" ] && return 0
  [ -e "$1" ] && return 1
  name="$(basename "$1")"
  case "${dest#"$root"}" in
    /skills/work/"$name" | /skills/personal/"$name" | /skills/shared/"$name") return 0 ;;
    /skills/work/*/agents/"$name" | /skills/personal/*/agents/"$name" | /skills/shared/*/agents/"$name") return 0 ;;
  esac
  return 1
}

CLASHES=()
for target in "${TARGETS[@]}"; do
  [ -L "$target" ] && continue   # the old whole-folder link; replaced below
  for name in "${NAMES[@]}"; do
    entry="$target/$name"
    if { [ -e "$entry" ] || [ -L "$entry" ]; } && ! ours "$entry"; then CLASHES+=("$entry"); fi
  done
done
for target in "${AGENT_TARGETS[@]}"; do
  for agent in "${AGENTS[@]}"; do
    entry="$target/$agent"
    if { [ -e "$entry" ] || [ -L "$entry" ]; } && ! ours "$entry"; then CLASHES+=("$entry"); fi
  done
done

if [ ${#CLASHES[@]} -gt 0 ]; then
  echo "These have the same name as a skill in this repo, so tools would load them instead:" >&2
  printf '  %s\n' "${CLASHES[@]}" >&2
  if [ -z "$MOVE_ASIDE" ]; then
    if [ -t 0 ]; then
      read -r -p "Move these aside (to <folder>.replaced/<name>-$(date +%F)) and link ours? [y/N] " answer
      case "$answer" in [yY]*) MOVE_ASIDE=1 ;; esac
    fi
  fi
  if [ -z "$MOVE_ASIDE" ]; then
    echo "error: nothing changed. Move them yourself, or rerun with --move-aside." >&2; exit 1
  fi
  for entry in "${CLASHES[@]}"; do
    aside="$(dirname "$entry").replaced"; base="$aside/$(basename "$entry")-$(date +%F)"
    dest="$base"; n=2
    while [ -e "$dest" ] || [ -L "$dest" ]; do dest="$base-$n"; n=$((n + 1)); done
    mkdir -p "$aside"; mv "$entry" "$dest"
    echo "moved $entry -> $dest"
  done
fi

for target in "${TARGETS[@]}"; do
  if [ -L "$target" ]; then rm "$target"; fi   # the old whole-folder link (removes only the link)
  mkdir -p "$target"
  find "$target" -maxdepth 1 -type l -lname "$REPO/skills/*" -delete   # our stale links
  for name in "${NAMES[@]}"; do
    ln -sfn "$REPO/skills/${FROM[$name]}/$name" "$target/$name"
  done
  echo "linked ${#NAMES[@]} skills into $target"
done

for target in "${AGENT_TARGETS[@]}"; do
  mkdir -p "$target"
  find "$target" -maxdepth 1 -type l -name '*.md' -lname "$REPO/skills/*" -delete   # our stale agent links
  for agent in "${AGENTS[@]}"; do
    ln -sfn "${AFROM[$agent]}" "$target/$agent"
  done
  [ ${#AGENTS[@]} -eq 0 ] || echo "linked ${#AGENTS[@]} agents into $target"
done
