import os
import time

class AudioRecorder:
    """Helper class for managing audio recording state"""
    
    def __init__(self):
        self.is_recording = False
        self.recording_start_time = None
        self.max_recording_duration = 180  # 3 minutes max
        self.silence_threshold = 10  # 10 seconds of silence
    
    def start_recording(self):
        """Start recording session"""
        self.is_recording = True
        self.recording_start_time = time.time()
    
    def stop_recording(self):
        """Stop recording session"""
        self.is_recording = False
        self.recording_start_time = None
    
    def get_recording_duration(self):
        """Get current recording duration in seconds"""
        if not self.is_recording or not self.recording_start_time:
            return 0
        return time.time() - self.recording_start_time
    
    def has_exceeded_max_duration(self):
        """Check if recording has exceeded maximum duration"""
        return self.get_recording_duration() > self.max_recording_duration
    
    def should_auto_stop(self, silence_duration):
        """Determine if recording should auto-stop based on silence"""
        return silence_duration >= self.silence_threshold