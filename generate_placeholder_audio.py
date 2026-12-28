#!/usr/bin/env python3
"""
Generate placeholder audio files for Russian letter listening exercise.

This creates simple tone-based placeholder audio for testing.
Replace these with real recordings or TTS-generated audio for production.
"""

import os
import struct
import wave
import math

# Generate a simple sine wave tone
def generate_tone(filename, frequency=440, duration=0.3, sample_rate=22050):
    """Generate a sine wave tone and save as WAV."""
    num_samples = int(sample_rate * duration)
    
    with wave.open(filename, 'w') as wav_file:
        wav_file.setnchannels(1)  # Mono
        wav_file.setsampwidth(2)  # 16-bit
        wav_file.setframerate(sample_rate)
        
        for i in range(num_samples):
            # Generate sine wave
            value = int(32767 * 0.3 * math.sin(2 * math.pi * frequency * i / sample_rate))
            wav_file.writeframes(struct.pack('<h', value))

# Letter IDs from russian_alphabet_data.py
LETTER_IDS = [
    'a', 'b', 'v', 'g', 'd', 'e', 'zh', 'z', 'i', 'invest',
    'k', 'l', 'm', 'n', 'o', 'p', 'r', 's', 't', 'u',
    'f', 'kh', 'ts', 'ch', 'sh', 'shch', 'hard', 'y', 'soft',
    'e_ery', 'yu', 'ya', 'yo'
]

# Generate different frequencies for each letter (for testing)
BASE_FREQ = 200

def main():
    """Generate placeholder audio files."""
    audio_dir = os.path.join(os.path.dirname(__file__), 'data', 'exercises', 'russian_listening', 'audio')
    os.makedirs(audio_dir, exist_ok=True)
    
    print(f"Generating placeholder audio files in: {audio_dir}")
    
    # Generate letter audio files
    for i, letter_id in enumerate(LETTER_IDS):
        # Different frequency for each letter (200 Hz + 10 Hz per letter)
        frequency = BASE_FREQ + (i * 10)
        filename = os.path.join(audio_dir, f'letter_{letter_id}_1.wav')
        generate_tone(filename, frequency=frequency, duration=0.5)
        print(f"  Generated: {os.path.basename(filename)}")
    
    # Generate effects
    effects_dir = os.path.join(os.path.dirname(__file__), 'data', 'effects')
    os.makedirs(effects_dir, exist_ok=True)
    
    # Correct sound: ascending tone
    correct_file = os.path.join(effects_dir, 'correct.wav')
    generate_tone(correct_file, frequency=880, duration=0.2)
    print(f"  Generated: correct.wav")
    
    # Incorrect sound: descending tone
    incorrect_file = os.path.join(effects_dir, 'incorrect.wav')
    generate_tone(incorrect_file, frequency=220, duration=0.3)
    print(f"  Generated: incorrect.wav")
    
    print(f"\nDone! Generated {len(LETTER_IDS)} letter files + 2 effect files.")
    print("NOTE: These are placeholder tones. Replace with real recordings or TTS for production.")

if __name__ == '__main__':
    main()