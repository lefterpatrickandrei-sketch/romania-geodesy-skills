#!/usr/bin/env bash
# Romania Geodesy Skills installer (Linux/macOS).
#   ./install.sh [--venv] [--skip-grid]      link skills, fetch grid, optional venv + self-test
#   ./install.sh --uninstall                 remove the links
set -euo pipefail
REPO="$(cd "$(dirname "$0")" && pwd)"
VENV=0; SKIP_GRID=0; UNINSTALL=0
for a in "$@"; do case "$a" in
  --venv) VENV=1;; --skip-grid) SKIP_GRID=1;; --uninstall) UNINSTALL=1;;
  *) echo "unknown option $a"; exit 2;; esac; done

TARGETS=("$HOME/.claude/skills" "$HOME/.agents/skills" "$HOME/.codex/skills" "$HOME/.gemini/antigravity/skills")
for t in "${TARGETS[@]}"; do
  [ -d "$(dirname "$t")" ] || { echo "skip (agent not installed): $t"; continue; }
  mkdir -p "$t"
  for s in "$REPO"/skills/*/; do
    name="$(basename "$s")"; link="$t/$name"
    if [ -L "$link" ]; then rm "$link"; elif [ -e "$link" ]; then echo "exists, not a link, left untouched: $link"; continue; fi
    [ "$UNINSTALL" = 1 ] || ln -s "${s%/}" "$link"
  done
  echo "$([ "$UNINSTALL" = 1 ] && echo removed || echo linked) skills: $t"
done
[ "$UNINSTALL" = 1 ] && exit 0

DATA="${XDG_DATA_HOME:-$HOME/.local/share}/romgeo"; GRID="$DATA/rom_grid3d_25.09.spg"
if [ "$SKIP_GRID" = 0 ]; then
  mkdir -p "$DATA"
  [ -f "$GRID" ] || curl -fsSL -o "$GRID" \
    "https://github.com/cartografie-ro/romgeo-grid/raw/main/grids/25.09/rom_grid3d_25.09.spg"
  echo "ROMGEO grid: $GRID  ->  add to your shell profile: export ROMGEO_GRID=\"$GRID\""
fi
if [ "$VENV" = 1 ]; then
  python3 -m venv "$DATA/.venv"
  "$DATA/.venv/bin/pip" install -q romgeo numba numpy pyproj shapely pyshp pyyaml pytest
  ROMGEO_GRID="$GRID" "$DATA/.venv/bin/python" "$REPO/skills/ro-coordinates-datums/scripts/ro_transform.py" --selftest
  echo "Python for the skill scripts: $DATA/.venv/bin/python"
fi
