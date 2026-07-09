#!/usr/bin/env bash
# Stage the FINISHED, title/handle-confirmed master into the shared ready-to-upload folder.
# MANDATORY (SKILL.md Hard Rule 1 / Step 7): run AFTER the title + @handle are confirmed and the
# final master is exported, and BEFORE edit/finish.sh cleanup — so an upload-ready copy survives
# the per-video wipe. Idempotent (overwrites).
# Usage: edit/ready.sh <name>          (override the dest with READY_DIR=/some/path)
set -euo pipefail
cd "$(dirname "$0")/.."

NAME="${1:?usage: edit/ready.sh <name>}"
SRC="videos/$NAME/${NAME}_REC709.mp4"
# Default dest: a `ready-to-upload/` folder beside the repo root (override with READY_DIR=/some/path).
DEST_DIR="${READY_DIR:-$(dirname "$(pwd)")/ready-to-upload}"

[ -f "$SRC" ] || { echo "[ready] no master at $SRC — run edit/export.sh $NAME first (and confirm title/@handle)."; exit 1; }
mkdir -p "$DEST_DIR"
cp -f "$SRC" "$DEST_DIR/${NAME}_REC709.mp4"
echo "[ready] staged upload-ready copy -> $DEST_DIR/${NAME}_REC709.mp4"
ls -la "$DEST_DIR/${NAME}_REC709.mp4"
echo "[ready] safe to edit/finish.sh $NAME now — this copy survives the cleanup."
