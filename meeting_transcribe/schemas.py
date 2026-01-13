"""
JSON Schema definitions for transcription output.

This module defines the stable output schema for transcription results,
ensuring consistency for UI and summarizer integration.
"""

from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass, asdict
from pathlib import Path
import json


@dataclass
class Word:
    """Word-level transcription data."""
    word: str
    start: float
    end: float
    confidence: Optional[float] = None


@dataclass
class Segment:
    """A single transcription segment with speaker assignment."""
    start: float
    end: float
    speaker: str
    text: str
    overlapping: bool = False
    all_speakers: Optional[List[str]] = None
    words: Optional[List[Word]] = None
    confidence: Optional[float] = None


@dataclass
class RecordingMetadata:
    """Metadata about the source recording."""
    file_path: str
    duration_seconds: Optional[float] = None
    sample_rate: Optional[int] = None
    channels: Optional[int] = None
    format: Optional[str] = None


@dataclass
class TranscriptionSchema:
    """Complete transcription output schema."""
    schema_version: str = "1.0.0"
    recording: Optional[RecordingMetadata] = None
    speakers: List[str] = None
    segments: List[Segment] = None
    overlaps: Optional[List[Dict[str, Any]]] = None
    overlap_count: int = 0
    
    def __post_init__(self):
        """Initialize default values."""
        if self.speakers is None:
            self.speakers = []
        if self.segments is None:
            self.segments = []
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        result = {
            'schema_version': self.schema_version,
            'recording': asdict(self.recording) if self.recording else None,
            'speakers': self.speakers,
            'segments': [],
            'overlaps': self.overlaps or [],
            'overlap_count': self.overlap_count
        }
        
        # Convert segments
        for seg in self.segments:
            seg_dict = {
                'start': seg.start,
                'end': seg.end,
                'speaker': seg.speaker,
                'text': seg.text,
                'overlapping': seg.overlapping
            }
            if seg.all_speakers is not None:
                seg_dict['all_speakers'] = seg.all_speakers
            if seg.words is not None:
                seg_dict['words'] = [asdict(w) for w in seg.words]
            if seg.confidence is not None:
                seg_dict['confidence'] = seg.confidence
            result['segments'].append(seg_dict)
        
        return result
    
    def to_json(self, indent: int = 2) -> str:
        """Convert to JSON string."""
        return json.dumps(self.to_dict(), indent=indent)
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'TranscriptionSchema':
        """Create from dictionary."""
        # Handle recording
        recording = None
        if data.get('recording'):
            recording = RecordingMetadata(**data['recording'])
        
        # Handle segments
        segments = []
        for seg_data in data.get('segments', []):
            words = None
            if seg_data.get('words'):
                words = [Word(**w) for w in seg_data['words']]
            
            segment = Segment(
                start=seg_data['start'],
                end=seg_data['end'],
                speaker=seg_data['speaker'],
                text=seg_data['text'],
                overlapping=seg_data.get('overlapping', False),
                all_speakers=seg_data.get('all_speakers'),
                words=words,
                confidence=seg_data.get('confidence')
            )
            segments.append(segment)
        
        return cls(
            schema_version=data.get('schema_version', '1.0.0'),
            recording=recording,
            speakers=data.get('speakers', []),
            segments=segments,
            overlaps=data.get('overlaps'),
            overlap_count=data.get('overlap_count', 0)
        )
    
    @classmethod
    def from_json_file(cls, file_path: str) -> 'TranscriptionSchema':
        """Load from JSON file."""
        with open(file_path, 'r') as f:
            data = json.load(f)
        return cls.from_dict(data)


def validate_transcription(data: Dict[str, Any]) -> Tuple[bool, Optional[str]]:
    """
    Validate transcription data against schema.
    
    Returns:
        (is_valid, error_message)
    """
    # Check required top-level fields
    required_fields = ['schema_version', 'speakers', 'segments']
    for field in required_fields:
        if field not in data:
            return False, f"Missing required field: {field}"
    
    # Check schema version
    if not isinstance(data['schema_version'], str):
        return False, "schema_version must be a string"
    
    # Check speakers
    if not isinstance(data['speakers'], list):
        return False, "speakers must be a list"
    
    # Check segments
    if not isinstance(data['segments'], list):
        return False, "segments must be a list"
    
    # Validate each segment
    for i, seg in enumerate(data['segments']):
        if not isinstance(seg, dict):
            return False, f"segments[{i}] must be a dictionary"
        
        required_seg_fields = ['start', 'end', 'speaker', 'text']
        for field in required_seg_fields:
            if field not in seg:
                return False, f"segments[{i}] missing required field: {field}"
        
        # Validate types
        if not isinstance(seg['start'], (int, float)):
            return False, f"segments[{i}].start must be a number"
        if not isinstance(seg['end'], (int, float)):
            return False, f"segments[{i}].end must be a number"
        if not isinstance(seg['speaker'], str):
            return False, f"segments[{i}].speaker must be a string"
        if not isinstance(seg['text'], str):
            return False, f"segments[{i}].text must be a string"
        
        # Validate timing
        if seg['start'] >= seg['end']:
            return False, f"segments[{i}]: start ({seg['start']}) must be < end ({seg['end']})"
    
    return True, None
