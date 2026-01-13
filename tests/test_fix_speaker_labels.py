"""
Unit tests for fix_speaker_labels.
"""

import pytest
import json
import tempfile
from pathlib import Path

# Add parent directory to path
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from fix_speaker_labels import fix_speaker_labels


def create_test_transcription():
    """Create a test transcription JSON."""
    return {
        "schema_version": "1.0.0",
        "speakers": ["SPEAKER_00", "SPEAKER_01"],
        "segments": [
            {
                "start": 0.0,
                "end": 5.0,
                "speaker": "SPEAKER_00",
                "text": "Hello, this is speaker one.",
                "overlapping": False
            },
            {
                "start": 5.0,
                "end": 10.0,
                "speaker": "SPEAKER_01",
                "text": "Hello, this is speaker two.",
                "overlapping": False,
                "all_speakers": ["SPEAKER_01"]
            },
            {
                "start": 10.0,
                "end": 15.0,
                "speaker": "SPEAKER_00",
                "text": "Back to speaker one.",
                "overlapping": False
            }
        ]
    }


class TestFixSpeakerLabels:
    """Tests for fix_speaker_labels function."""
    
    def test_basic_fix(self):
        """Test basic speaker label fixing."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(create_test_transcription(), f)
            input_file = f.name
        
        try:
            speaker_map = {
                "SPEAKER_00": "Alice",
                "SPEAKER_01": "Bob"
            }
            
            output_file = fix_speaker_labels(input_file, speaker_map)
            
            # Load and verify
            with open(output_file, 'r') as f:
                result = json.load(f)
            
            # Check speakers list updated
            assert result['speakers'] == ["Alice", "Bob"]
            
            # Check segments updated
            assert result['segments'][0]['speaker'] == "Alice"
            assert result['segments'][1]['speaker'] == "Bob"
            assert result['segments'][2]['speaker'] == "Alice"
            
            # Check all_speakers updated
            assert result['segments'][1]['all_speakers'] == ["Bob"]
            
            # Check schema_version preserved
            assert result['schema_version'] == "1.0.0"
            
        finally:
            Path(input_file).unlink(missing_ok=True)
            Path(output_file).unlink(missing_ok=True)
    
    def test_partial_mapping(self):
        """Test fixing only some speakers."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(create_test_transcription(), f)
            input_file = f.name
        
        try:
            speaker_map = {
                "SPEAKER_00": "Alice"
                # SPEAKER_01 not mapped
            }
            
            output_file = fix_speaker_labels(input_file, speaker_map)
            
            # Load and verify
            with open(output_file, 'r') as f:
                result = json.load(f)
            
            # Check only mapped speaker updated
            assert result['segments'][0]['speaker'] == "Alice"
            assert result['segments'][1]['speaker'] == "SPEAKER_01"  # Not mapped
            assert result['segments'][2]['speaker'] == "Alice"
            
        finally:
            Path(input_file).unlink(missing_ok=True)
            Path(output_file).unlink(missing_ok=True)
    
    def test_preserves_schema(self):
        """Test that schema structure is preserved."""
        transcription = create_test_transcription()
        transcription['recording'] = {
            "file_path": "/test/audio.m4a",
            "duration_seconds": 15.0
        }
        transcription['overlaps'] = []
        transcription['overlap_count'] = 0
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(transcription, f)
            input_file = f.name
        
        try:
            speaker_map = {"SPEAKER_00": "Alice", "SPEAKER_01": "Bob"}
            output_file = fix_speaker_labels(input_file, speaker_map)
            
            # Load and verify all fields preserved
            with open(output_file, 'r') as f:
                result = json.load(f)
            
            assert 'recording' in result
            assert 'overlaps' in result
            assert 'overlap_count' in result
            assert result['recording']['file_path'] == "/test/audio.m4a"
            
        finally:
            Path(input_file).unlink(missing_ok=True)
            Path(output_file).unlink(missing_ok=True)
    
    def test_adds_schema_version_if_missing(self):
        """Test that schema_version is added if missing."""
        transcription = create_test_transcription()
        del transcription['schema_version']
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(transcription, f)
            input_file = f.name
        
        try:
            speaker_map = {"SPEAKER_00": "Alice"}
            output_file = fix_speaker_labels(input_file, speaker_map)
            
            # Load and verify schema_version added
            with open(output_file, 'r') as f:
                result = json.load(f)
            
            assert 'schema_version' in result
            assert result['schema_version'] == "1.0.0"
            
        finally:
            Path(input_file).unlink(missing_ok=True)
            Path(output_file).unlink(missing_ok=True)
