#!/usr/bin/env python3
"""
Fix speaker labels in transcription JSON files.

This script corrects speaker assignments based on known correct mappings.
Useful when diarization assigns speakers in the wrong order.

Preserves the transcription schema and updates all speaker references consistently.
"""

import json
import argparse
import sys
from pathlib import Path

# Try to import schema validation
try:
    from meeting_transcribe.schemas import validate_transcription
    SCHEMA_AVAILABLE = True
except ImportError:
    SCHEMA_AVAILABLE = False


def fix_speaker_labels(json_file: str, speaker_map: dict, output_file: str = None):
    """
    Fix speaker labels in a JSON transcription file.
    
    Preserves schema and updates all speaker references:
    - segments[].speaker
    - segments[].all_speakers (if present)
    - speakers list (if present)
    
    Args:
        json_file: Path to input JSON file
        speaker_map: Dictionary mapping old speaker labels to new ones
                    e.g., {"SPEAKER_00": "Carter", "SPEAKER_01": "Theo"}
        output_file: Optional output file path (default: input_file_corrected.json)
        
    Returns:
        Path to output file
    """
    # Load the JSON
    with open(json_file, 'r') as f:
        data = json.load(f)
    
    # Validate schema if available
    if SCHEMA_AVAILABLE:
        is_valid, error = validate_transcription(data)
        if not is_valid:
            print(f"Warning: Input file does not match expected schema: {error}")
            print("Continuing anyway...")
    
    # Update top-level speakers list if present
    if 'speakers' in data and isinstance(data['speakers'], list):
        data['speakers'] = [
            speaker_map.get(s, s) for s in data['speakers']
        ]
    
    # Update all segments
    updated_count = 0
    for segment in data.get('segments', []):
        old_speaker = segment.get('speaker')
        if old_speaker in speaker_map:
            segment['speaker'] = speaker_map[old_speaker]
            updated_count += 1
        
        # Also update all_speakers if present
        if 'all_speakers' in segment and isinstance(segment['all_speakers'], list):
            segment['all_speakers'] = [
                speaker_map.get(s, s) for s in segment['all_speakers']
            ]
    
    # Ensure schema_version is set if missing
    if 'schema_version' not in data:
        data['schema_version'] = '1.0.0'
    
    # Determine output file
    if output_file is None:
        input_path = Path(json_file)
        output_file = str(input_path.parent / f"{input_path.stem}_corrected{input_path.suffix}")
    
    # Validate output schema if available
    if SCHEMA_AVAILABLE:
        is_valid, error = validate_transcription(data)
        if not is_valid:
            print(f"Warning: Output does not match expected schema: {error}")
            print("Saving anyway...")
    
    # Save the corrected file
    with open(output_file, 'w') as f:
        json.dump(data, f, indent=2)
    
    print(f"✓ Fixed {updated_count} speaker labels")
    print(f"✓ Updated speakers list: {data.get('speakers', [])}")
    print(f"✓ Saved corrected file to: {output_file}")
    return output_file


def main():
    parser = argparse.ArgumentParser(
        description='Fix speaker labels in transcription JSON files'
    )
    parser.add_argument(
        'json_file',
        help='Path to the JSON transcription file'
    )
    parser.add_argument(
        '--map',
        nargs=2,
        metavar=('OLD', 'NEW'),
        action='append',
        help='Speaker mapping: --map SPEAKER_00 Carter (can be used multiple times)'
    )
    parser.add_argument(
        '--output', '-o',
        help='Output file path (default: input_file_corrected.json)'
    )
    
    args = parser.parse_args()
    
    # Build speaker map
    if not args.map:
        print("Error: No speaker mappings provided")
        print("Example: --map SPEAKER_00 Carter --map SPEAKER_01 Theo")
        sys.exit(1)
    
    speaker_map = {old: new for old, new in args.map}
    
    # Fix the labels
    try:
        fix_speaker_labels(args.json_file, speaker_map, args.output)
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == '__main__':
    main()
