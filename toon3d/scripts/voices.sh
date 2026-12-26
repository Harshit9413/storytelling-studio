#!/bin/bash
# CFG=config/NAME.json scripts/voices.sh [SEED SCENE-LINE ...]   needs VoiceStudio (github.com/debpalash/VoiceStudio) with the OmniVoice model
H="$(cd "$(dirname "$0")" && pwd)"; V="${VOICESTUDIO:-$HOME/projects/VoiceStudio}"
[ -x "$V/.venv/bin/python" ] || { echo "VoiceStudio is not in $V: set VOICESTUDIO, or use the Kokoro voices (scripts/v.sh voice)"; exit 1; }
cd "$V" && PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$V" HF_HUB_OFFLINE=1 exec .venv/bin/python "$H/voices.py" "$@"
