#!/bin/bash
# usage: setup.sh [--no-rebuild]
set -e
D=~/cmddb
export PATH="$HOME/.local/bin:$PATH"
cd "$D"
if ! python3 -c 'import venv, ensurepip' 2>/dev/null; then
  echo "Missing python3-venv. Run: sudo apt install python3-venv"
  exit 1
fi
rm -rf "$D/venv"
python3 -m venv "$D/venv"
"$D/venv/bin/pip" install --quiet duckdb duckdb-cli
mkdir -p ~/.local/bin
chmod +x "$D/cmdinfo" "$D/rebuild.sh"
ln -sf "$D/cmdinfo" ~/.local/bin/cmdinfo
if ! command -v duckdb >/dev/null 2>&1; then
  ln -sf "$D/venv/bin/duckdb" ~/.local/bin/duckdb
fi
if ! command -v harlequin >/dev/null 2>&1; then
  if command -v uv >/dev/null 2>&1; then
    uv tool install harlequin
  elif command -v pipx >/dev/null 2>&1; then
    pipx install harlequin
  else
    python3 -m venv "$D/hqvenv"
    "$D/hqvenv/bin/pip" install --quiet harlequin
    ln -sf "$D/hqvenv/bin/harlequin" ~/.local/bin/harlequin
  fi
fi
case ":$PATH:" in
  *":$HOME/.local/bin:"*) ;;
  *) echo "WARNING: add ~/.local/bin to PATH" ;;
esac
if [ "$1" != "--no-rebuild" ]; then
  "$D/rebuild.sh"
fi
echo "setup complete"
