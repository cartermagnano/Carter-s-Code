#!/bin/bash
# Audio Transcription and Diarization Script
# Usage: ./transcribe.sh <audio_file> [model] [min_speakers] [max_speakers]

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
AUDIO_FILE="$1"
MODEL="${2:-medium}"  # Default to medium
MIN_SPEAKERS="${3:-}"
MAX_SPEAKERS="${4:-}"

# Check if audio file is provided
if [ -z "$AUDIO_FILE" ]; then
    echo "Error: Audio file path is required"
    echo "Usage: ./transcribe.sh <audio_file> [model] [min_speakers] [max_speakers]"
    echo "Example: ./transcribe.sh audio.m4a medium 2 2"
    exit 1
fi

# Validate audio file exists
if [ ! -f "$AUDIO_FILE" ]; then
    echo "Error: Audio file not found: $AUDIO_FILE" >&2
    echo "Please provide the full path to the audio file." >&2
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
    exit 1
fi

# Validate speaker counts if provided
if [ -n "$MIN_SPEAKERS" ] && [ -n "$MAX_SPEAKERS" ]; then
    # Validate they are integers
    if ! [[ "$MIN_SPEAKERS" =~ ^[0-9]+$ ]] || ! [[ "$MAX_SPEAKERS" =~ ^[0-9]+$ ]]; then
        echo "Error: min_speakers and max_speakers must be integers" >&2
        exit 1
    fi
    
    # Validate range: 1 <= min <= max <= 10
    if [ "$MIN_SPEAKERS" -lt 1 ] || [ "$MIN_SPEAKERS" -gt 10 ]; then
        echo "Error: min_speakers must be between 1 and 10" >&2
        exit 1
    fi
    
    if [ "$MAX_SPEAKERS" -lt 1 ] || [ "$MAX_SPEAKERS" -gt 10 ]; then
        echo "Error: max_speakers must be between 1 and 10" >&2
        exit 1
    fi
    
    if [ "$MIN_SPEAKERS" -gt "$MAX_SPEAKERS" ]; then
        echo "Error: min_speakers ($MIN_SPEAKERS) must be <= max_speakers ($MAX_SPEAKERS)" >&2
        exit 1
    fi
fi

# Build command as array (safe, no eval needed)
CMD_ARRAY=("python" "$MAIN_PY" "--input" "$AUDIO_FILE" "--model" "$MODEL")

# Add speaker counts if provided
if [ -n "$MIN_SPEAKERS" ] && [ -n "$MAX_SPEAKERS" ]; then
    CMD_ARRAY+=("--min-speakers" "$MIN_SPEAKERS" "--max-speakers" "$MAX_SPEAKERS")
fi

# Automatically use enrolled speakers if available (improves speaker labeling accuracy)
CMD_ARRAY+=("--use-enrolled-speakers")

# Run the command
echo "Transcribing: $AUDIO_FILE"
echo "Model: $MODEL"
if [ -n "$MIN_SPEAKERS" ] && [ -n "$MAX_SPEAKERS" ]; then
    echo "Speakers: $MIN_SPEAKERS-$MAX_SPEAKERS"
fi
echo ""

# Execute command array (safe, no eval)
"${CMD_ARRAY[@]}"
