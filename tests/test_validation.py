"""
Unit tests for input validation.
"""

import pytest
from pathlib import Path
import tempfile
import os

# Add parent directory to path
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from meeting_transcribe.validation import (
    validate_audio_file,
    validate_speaker_count,
    validate_speaker_name
)


class TestValidateAudioFile:
    """Tests for validate_audio_file."""
    
    def test_valid_file_exists(self):
        """Test validation of existing audio file with valid extension."""
        with tempfile.NamedTemporaryFile(suffix='.m4a', delete=False) as f:
            temp_path = f.name
        
        try:
            is_valid, error = validate_audio_file(temp_path)
            assert is_valid, f"Should be valid but got error: {error}"
        finally:
            os.unlink(temp_path)
    
    def test_file_not_exists(self):
        """Test validation fails for non-existent file."""
        is_valid, error = validate_audio_file("/nonexistent/file.m4a")
        assert not is_valid
        assert "not found" in error.lower()
    
    def test_invalid_extension(self):
        """Test validation fails for unsupported extension."""
        with tempfile.NamedTemporaryFile(suffix='.txt', delete=False) as f:
            temp_path = f.name
        
        try:
            is_valid, error = validate_audio_file(temp_path)
            assert not is_valid
            assert "unsupported" in error.lower()
        finally:
            os.unlink(temp_path)
    
    def test_all_supported_extensions(self):
        """Test all supported extensions are accepted."""
        extensions = ['.m4a', '.mp3', '.wav', '.mp4', '.flac', '.aac']
        
        for ext in extensions:
            with tempfile.NamedTemporaryFile(suffix=ext, delete=False) as f:
                temp_path = f.name
            
            try:
                is_valid, error = validate_audio_file(temp_path)
                assert is_valid, f"Extension {ext} should be valid but got: {error}"
            finally:
                os.unlink(temp_path)


class TestValidateSpeakerCount:
    """Tests for validate_speaker_count."""
    
    def test_both_none_valid(self):
        """Test that both None is valid (auto-detect)."""
        is_valid, error = validate_speaker_count(None, None)
        assert is_valid
    
    def test_valid_range(self):
        """Test valid speaker counts."""
        for min_val, max_val in [(1, 1), (1, 5), (3, 3), (1, 10), (5, 10)]:
            is_valid, error = validate_speaker_count(min_val, max_val)
            assert is_valid, f"Should be valid: min={min_val}, max={max_val}, error={error}"
    
    def test_min_too_low(self):
        """Test min_speakers < 1 fails."""
        is_valid, error = validate_speaker_count(0, 3)
        assert not is_valid
        assert "between 1 and 10" in error.lower()
    
    def test_max_too_high(self):
        """Test max_speakers > 10 fails."""
        is_valid, error = validate_speaker_count(1, 11)
        assert not is_valid
        assert "between 1 and 10" in error.lower()
    
    def test_min_greater_than_max(self):
        """Test min > max fails."""
        is_valid, error = validate_speaker_count(5, 3)
        assert not is_valid
        assert "must be <=" in error.lower()
    
    def test_one_none_fails(self):
        """Test that one None and one provided fails."""
        is_valid, error = validate_speaker_count(3, None)
        assert not is_valid
        assert "both" in error.lower() or "together" in error.lower()
    
    def test_not_integers_fails(self):
        """Test that non-integers fail."""
        # Note: This tests the type check, but Python typing won't catch this at runtime
        # The function should handle this gracefully
        is_valid, error = validate_speaker_count("3", "5")
        assert not is_valid
        assert "integer" in error.lower()


class TestValidateSpeakerName:
    """Tests for validate_speaker_name."""
    
    def test_valid_names(self):
        """Test valid speaker names."""
        valid_names = ["Alice", "Bob", "Speaker_1", "John-Doe", "Test123"]
        for name in valid_names:
            is_valid, error = validate_speaker_name(name)
            assert is_valid, f"Name '{name}' should be valid but got: {error}"
    
    def test_empty_name_fails(self):
        """Test empty name fails."""
        is_valid, error = validate_speaker_name("")
        assert not is_valid
        assert "empty" in error.lower()
    
    def test_whitespace_only_fails(self):
        """Test whitespace-only name fails."""
        is_valid, error = validate_speaker_name("   ")
        assert not is_valid
    
    def test_dangerous_chars_fail(self):
        """Test names with dangerous characters fail."""
        dangerous_names = [
            'Name"Test',
            "Name'Test",
            "Name$Test",
            "Name`Test",
            "Name\\Test",
            "Name;Test",
            "Name|Test",
            "Name&Test",
            "Name<Test",
            "Name>Test"
        ]
        for name in dangerous_names:
            is_valid, error = validate_speaker_name(name)
            assert not is_valid, f"Name '{name}' should be invalid"
            assert "invalid" in error.lower()
