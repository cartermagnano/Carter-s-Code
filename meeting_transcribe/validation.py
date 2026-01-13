"""
Input validation utilities.
"""

import os
import subprocess
from pathlib import Path
from typing import Tuple, Optional


# Supported audio file extensions
SUPPORTED_AUDIO_EXTENSIONS = {'.m4a', '.mp3', '.wav', '.mp4', '.flac', '.aac'}


def validate_audio_file(audio_path: str) -> Tuple[bool, Optional[str]]:
    """
    Validate that an audio file exists and has a supported extension.
    
    Uses robust file finding to handle path encoding issues.
    
    Args:
        audio_path: Path to audio file
        
    Returns:
        (is_valid, error_message)
    """
    path = Path(audio_path)
    
    # Try direct access first
    if not path.exists():
        # Try using find command for files with special characters
        try:
            filename = path.name
            parent = path.parent
            
            # Use find to locate the file
            result = subprocess.run(
                ['find', str(parent), '-name', filename, '-type', 'f'],
                capture_output=True,
                text=True,
                timeout=5
            )
            
            if result.returncode == 0 and result.stdout.strip():
                found_path = result.stdout.strip().split('\n')[0]
                path = Path(found_path)
        except Exception:
            pass
    
    # Check if file exists
    if not path.exists():
        return False, f"Audio file not found: {audio_path}"
    
    if not path.is_file():
        return False, f"Path is not a file: {audio_path}"
    
    # Check extension
    ext = path.suffix.lower()
    if ext not in SUPPORTED_AUDIO_EXTENSIONS:
        return False, f"Unsupported audio file extension: {ext}. Supported: {', '.join(SUPPORTED_AUDIO_EXTENSIONS)}"
    
    return True, None


def validate_speaker_count(min_speakers: Optional[int], max_speakers: Optional[int]) -> Tuple[bool, Optional[str]]:
    """
    Validate speaker count parameters.
    
    Args:
        min_speakers: Minimum number of speakers
        max_speakers: Maximum number of speakers
        
    Returns:
        (is_valid, error_message)
    """
    # If both are None, that's valid (model will auto-detect)
    if min_speakers is None and max_speakers is None:
        return True, None
    
    # If one is provided, both must be provided
    if (min_speakers is None) != (max_speakers is None):
        return False, "Both min_speakers and max_speakers must be provided together, or both None"
    
    # Validate they are integers
    if not isinstance(min_speakers, int) or not isinstance(max_speakers, int):
        return False, "min_speakers and max_speakers must be integers"
    
    # Validate range: 1 <= min <= max <= 10
    if min_speakers < 1 or min_speakers > 10:
        return False, f"min_speakers ({min_speakers}) must be between 1 and 10"
    
    if max_speakers < 1 or max_speakers > 10:
        return False, f"max_speakers ({max_speakers}) must be between 1 and 10"
    
    if min_speakers > max_speakers:
        return False, f"min_speakers ({min_speakers}) must be <= max_speakers ({max_speakers})"
    
    return True, None


def validate_speaker_name(name: str) -> Tuple[bool, Optional[str]]:
    """
    Validate speaker name.
    
    Args:
        name: Speaker name
        
    Returns:
        (is_valid, error_message)
    """
    if not name or not name.strip():
        return False, "Speaker name cannot be empty"
    
    # Allow alphanumeric, spaces, hyphens, underscores
    # But no special characters that could break commands
    if any(c in name for c in ['"', "'", '$', '`', '\\', ';', '|', '&', '<', '>']):
        return False, "Speaker name contains invalid characters"
    
    return True, None
