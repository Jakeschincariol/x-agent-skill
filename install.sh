#!/usr/bin/env bash
# install.sh: link the x-agent skills into your agents and set up the accounts folder.
# Safe to re-run. Changes nothing outside the agent skill folders, the accounts folder,
# with --home the x-agent config file (${XDG_CONFIG_HOME:-~/.config}/x-agent/config),
# and with --force a backup folder next to each skills folder.
set -euo pipefail

usage() {
  cat <<'EOF'
Usage: ./install.sh [options]

Links every skills/x-* folder of this repo into each agent's skill folder, then
sets up the accounts folder: shared.md, .gitignore, .env.example, a git repo.
Links, not copies: a `git pull` here updates every agent.

  --agents LIST     comma list of claude,codex,maki (default: every one installed)
  --skills-dir DIR  also link into DIR, for any other agent (repeatable)
  --home DIR        accounts folder, saved to the x-agent config file for every skill
                    (default: $X_AGENT_HOME, else the saved one, else ~/x-agents)
  --no-home         only link the skills
  --force           move a skill folder that is not a link to this repo out of the
                    way, into <skills folder>.x-agent-backup-<time>/
  --uninstall       remove the links into this repo; the accounts folder is kept
  --dry-run         print what would change, change nothing
  -h, --help        this text
EOF
}

REPO=$(CDPATH='' cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)
ACCOUNT_PY="$REPO/skills/x-post/account.py"
CONFIG_BASE=${XDG_CONFIG_HOME:-$HOME/.config}

agents=""
extra_dirs=()
home=""
do_home=1
force=0
uninstall=0
dry=0

# An option's value: present, and not the next option (`--home --dry-run` must not eat the dry run).
value() {
  case "${2-}" in
    ""|-*) echo "install.sh: $1 needs a value" >&2; usage >&2; exit 2 ;;
  esac
}

while [ $# -gt 0 ]; do
  case "$1" in
    --agents) value "$@"; agents=$2; shift 2 ;;
    --skills-dir) value "$@"; extra_dirs+=("$2"); shift 2 ;;
    --home) value "$@"; home=$2; shift 2 ;;
    --no-home) do_home=0; shift ;;
    --force) force=1; shift ;;
    --uninstall) uninstall=1; shift ;;
    --dry-run) dry=1; shift ;;
    -h|--help) usage; exit 0 ;;
    *) echo "install.sh: unknown option $1" >&2; usage >&2; exit 2 ;;
  esac
done

command -v python3 >/dev/null || { echo "install.sh: python3 is required" >&2; exit 2; }

run() {
  if [ "$dry" = 1 ]; then echo "  would run: $*"; else "$@"; fi
}

# What was done: silent in a dry run, where the "would run" line already says it.
report() {
  [ "$dry" = 1 ] || echo "$@"
}

real() { python3 -c 'import os, sys; print(os.path.realpath(sys.argv[1]))' "$1"; }

agent_dir() {
  case "$1" in
    claude) echo "$HOME/.claude/skills" ;;
    codex) echo "${CODEX_HOME:-$HOME/.codex}/skills" ;;
    maki) echo "$CONFIG_BASE/maki/skills" ;;
    *) echo "install.sh: unknown agent '$1' (claude, codex, maki)" >&2; exit 2 ;;
  esac
}

if [ -z "$agents" ]; then
  found=()
  [ -d "$HOME/.claude" ] && found+=(claude)
  [ -d "${CODEX_HOME:-$HOME/.codex}" ] && found+=(codex)
  [ -d "$CONFIG_BASE/maki" ] && found+=(maki)
  agents=$(IFS=,; echo "${found[*]:-}")
fi

dirs=()
IFS=, read -r -a names <<< "$agents"
for a in "${names[@]+"${names[@]}"}"; do
  [ -n "$a" ] && dirs+=("$(agent_dir "$a")")
done
dirs+=("${extra_dirs[@]+"${extra_dirs[@]}"}")

if [ ${#dirs[@]} -eq 0 ]; then
  echo "No agent found (checked $HOME/.claude, ${CODEX_HOME:-$HOME/.codex}, $CONFIG_BASE/maki)." \
       "Name one with --agents or --skills-dir." >&2
fi

skills=("$REPO"/skills/x-*/)
stamp=$(date +%Y%m%d%H%M%S)

for d in "${dirs[@]+"${dirs[@]}"}"; do
  d=${d%/}
  echo "$d"
  [ "$uninstall" = 1 ] || [ -d "$d" ] || run mkdir -p "$d"
  bak="$d.x-agent-backup-$stamp"
  bak_made=0
  for s in "${skills[@]}"; do
    s=${s%/}
    name=$(basename "$s")
    t="$d/$name"
    ours=0
    if [ -L "$t" ] && [ "$(real "$t")" = "$(real "$s")" ]; then ours=1; fi
    if [ "$uninstall" = 1 ]; then
      if [ "$ours" = 1 ]; then
        run rm "$t"; report "  removed  $name"
      fi
      continue
    fi
    if [ "$ours" = 1 ]; then
      echo "  ok       $name"
      continue
    fi
    if [ -e "$t" ] || [ -L "$t" ]; then
      if [ "$force" = 0 ]; then
        echo "  skipped  $name: $t exists and is not a link to this repo (--force moves it aside)"
        continue
      fi
      if [ "$bak_made" = 0 ]; then
        [ -d "$bak" ] || run mkdir -p "$bak"
        bak_made=1
      fi
      run mv "$t" "$bak/$name"; report "  moved    $name -> $bak/$name"
    fi
    run ln -s "$s" "$t"; report "  linked   $name"
  done
done

if [ "$uninstall" = 1 ]; then
  report "Uninstalled. The accounts folder is untouched."
  exit 0
fi

if [ "$do_home" = 1 ]; then
  echo
  home_args=()
  [ -n "$home" ] && home_args=(--home "$home")
  run python3 "$ACCOUNT_PY" init "${home_args[@]+"${home_args[@]}"}"
  # The home init used, asked from account.py itself, not parsed from a display.
  h=$(python3 "$ACCOUNT_PY" path home "${home_args[@]+"${home_args[@]}"}")
  # Its own repo: a parent repo (dotfiles, a home-wide repo) would track the accounts.
  if command -v git >/dev/null; then
    top=$(git -C "$h" rev-parse --show-toplevel 2>/dev/null || true)
    if [ "$(real "${top:-/nonexistent}")" != "$(real "$h")" ]; then
      run git init -q "$h"; report "git init    $h"
    fi
  fi
fi

echo
command -v twitter >/dev/null || echo "twitter-cli not found: /x-post stops at copy-ready text. To publish:
  uv tool install twitter-cli    (https://github.com/jackwener/twitter-cli)"
cat <<EOF
Next: add an account, fill in its files, then put its login and @handle in
<name>.env (see .env.example).
  python3 "$ACCOUNT_PY" init <name> --short <s>
  python3 "$ACCOUNT_PY" paths --account <s>
EOF
