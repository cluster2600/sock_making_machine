#!/usr/bin/env bash
# Rebuild the locally patched NOCA CLI (Windows durable-install fix).
#
# Applies bench/noca-windows-durable.patch to the NOCA checkout
# (RunLevel Limited -> Highest at both scheduled-task registrations, plus
# fixed Windows stage root C:\noca-services-root instead of %TEMP%), then
# builds and installs it as ~/.local/bin/noca. The stock release binary is
# backed up once to ~/.local/bin/noca.v0.0.1.orig.
#
# Why: on DESKTOP-7H2JAM9 (Win11 build 26300) the stock Limited task cannot
# open the Session-0-created global service-lock mutexes from Session 2
# (ACL), dies before its status writer, and every vm add times out on
# health checks. Highest (same user, elevated) works. The %TEMP% stage
# root is also one Disk Cleanup away from deleting the controllers.
set -euo pipefail

NOCA_DIR="${NOCA_DIR:-$HOME/projects/NOCA}"
PATCH="$(cd "$(dirname "$0")/.." && pwd)/noca-windows-durable.patch"
BIN="$HOME/.local/bin/noca"

cd "$NOCA_DIR"
if git apply --check "$PATCH" 2>/dev/null; then
  git apply "$PATCH"
  echo "applied $PATCH"
elif git apply -R --check "$PATCH" 2>/dev/null; then
  echo "patch already applied"
else
  echo "error: patch does not apply cleanly (checkout diverged?)" >&2
  exit 1
fi

if [ ! -e "$HOME/.local/bin/noca.v0.0.1.orig" ] && [ -e "$BIN" ]; then
  cp "$BIN" "$HOME/.local/bin/noca.v0.0.1.orig"
  echo "backed up stock binary to ~/.local/bin/noca.v0.0.1.orig"
fi

go build -o "$BIN" .
chmod +x "$BIN"
"$BIN" version
echo "installed patched noca -> $BIN"
