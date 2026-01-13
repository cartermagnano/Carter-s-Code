#!/bin/bash
# Speaker Enrollment Script
# Usage: ./enroll_speakers.sh <speaker_name> <audio_file>

set -euo pipefail

# Get the directory where this script is located
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
cd "$SCRIPT_DIR"

# Activate virtual environment if it exists
if [ -d "venv" ]; then
    source venv/bin/activate
elif [ -d "../venv" ]; then
    source ../venv/bin/activate
fi

# Get arguments
SPEAKER_NAME="$1"
AUDIO_FILE="$2"

# Check if arguments are provided
if [ -z "$SPEAKER_NAME" ] || [ -z "$AUDIO_FILE" ]; then
    echo "Error: Speaker name and audio file are required"
    echo "Usage: ./enroll_speakers.sh <speaker_name> <audio_file>"
    echo "Example: ./enroll_speakers.sh Carter /path/to/carter_init.m4a"
    exit 1
fi

# Validate audio file exists
if [ ! -f "$AUDIO_FILE" ]; then
    echo "Error: Audio file not found: $AUDIO_FILE" >&2
    exit 1
fi

# Validate audio file extension
AUDIO_EXT="${AUDIO_FILE##*.}"
SUPPORTED_EXTS=("m4a" "mp3" "wav" "mp4" "flac" "aac")
VALID_EXT=false
for ext in "${SUPPORTED_EXTS[@]}"; do
    if [ "$AUDIO_EXT" = "$ext" ]; then
        VALID_EXT=true
        break
    fi
done

if [ "$VALID_EXT" = false ]; then
    echo "Error: Unsupported audio file extension: .$AUDIO_EXT" >&2
    echo "Supported extensions: ${SUPPORTED_EXTS[*]}" >&2
    exit 1
fi

# Validate speaker name (basic check - no empty, no special chars that break commands)
if [ -z "$SPEAKER_NAME" ] || [[ "$SPEAKER_NAME" =~ [^a-zA-Z0-9_-] ]]; then
    echo "Error: Speaker name must be non-empty and contain only alphanumeric characters, hyphens, or underscores" >&2
    exit 1
fi

# Find main.py
MAIN_PY=""
if [ -f "data/src/main.py" ]; then
    MAIN_PY="data/src/main.py"
elif [ -f "src/main.py" ]; then
    MAIN_PY="src/main.py"
elif [ -f "main.py" ]; then
    MAIN_PY="main.py"
else
    echo "Error: Could not find main.py"
    echo "Please ensure main.py exists in one of these locations:"
    echo "  - data/src/main.py"
    echo "  - src/main.py"
    echo "  - main.py"
    exit 1
fi

# Try common enrollment command patterns
echo "Enrolling speaker: $SPEAKER_NAME"
echo "Using audio file: $AUDIO_FILE"
echo ""

# Try different command patterns (adjust based on your main.py implementation)
# Pattern 1: --enroll-speaker
if python "$MAIN_PY" --enroll-speaker "$SPEAKER_NAME" "$AUDIO_FILE" 2>&1; then
    exit 0
fi

# Pattern 2: --speaker-name and --speaker-audio
if python "$MAIN_PY" --speaker-name "$SPEAKER_NAME" --speaker-audio "$AUDIO_FILE" 2>&1; then
    exit 0
fi

# Pattern 3: enroll subcommand
if python "$MAIN_PY" enroll "$SPEAKER_NAME" "$AUDIO_FILE" 2>&1; then
    exit 0
fi

# If none worked, show help and error
echo "Error: Could not determine enrollment command." >&2
echo "Trying to show help:" >&2
python "$MAIN_PY" --help 2>&1 || true

echo "" >&2
echo "Please check the help output above and use the correct enrollment command." >&2
echo "Common patterns:" >&2
echo "  python $MAIN_PY --enroll-speaker \"$SPEAKER_NAME\" \"$AUDIO_FILE\"" >&2
echo "  python $MAIN_PY --speaker-name \"$SPEAKER_NAME\" --speaker-audio \"$AUDIO_FILE\"" >&2
echo "  python $MAIN_PY enroll \"$SPEAKER_NAME\" \"$AUDIO_FILE\"" >&2
exit 1
