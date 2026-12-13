#!/usr/bin/env bash
# Runs a model-roles hook script (named in $1, next to this file) with whichever Python works here.
# On Windows, `python3` can be the Microsoft Store stub, so each candidate is tried before use.
# No working Python means the hook does nothing: it fails open, never blocks a session.
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
script="$here/$1"
shift
for py in python3 python py; do
  if command -v "$py" >/dev/null 2>&1 && "$py" -c "import sys" >/dev/null 2>&1; then
    exec "$py" "$script" "$@"
  fi
done
exit 0
