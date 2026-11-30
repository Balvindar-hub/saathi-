#!/usr/bin/env bash
# Usage (Git Bash):  bash push-to-github.sh https://github.com/<you>/saathi.git
set -e
REMOTE="${1:?Pass your empty GitHub repo URL, e.g. https://github.com/you/saathi.git}"
git init -b main
git add .
git commit -m "Saathi MVP: voice-first health companion (simulated emergency flow)"
git remote add origin "$REMOTE" 2>/dev/null || git remote set-url origin "$REMOTE"
git push -u origin main
