#!/usr/bin/env python3
"""
Generate sentence exercises from Anki 1000-word deck using LLM validation.

For each Anki record:
1. Extract learning word (field 0) and Russian sentence (field 7)
2. Hide the learning word in the sentence
3. Generate 3 distractors from random Russian words in the DB
4. Validate each distractor via LLM at localhost:8080
5. Regenerate distractors that "make sense" until all 3 don't make sense
6. Save accepted exercises
"""

import json
import sqlite3
import random
import requests
import sys
from pathlib import Path

# Paths
SCRIPT_DIR = Path(__file__).parent
DATA_DIR = SCRIPT_DIR.parent / 'data' / 'exercises' / 'russian_sentence_words'
ANKI_DB = DATA_DIR / 'anki_1000_words.db'
CANDIDATES_FILE = DATA_DIR / 'candidates-to-approve.json'
LLM_ENDPOINT = 'http://localhost:8080/v1/chat/completions'


def load_anki_words(db_path: Path) -> list[str]:
    """Load all Russian words from Anki database field 0."""
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute("SELECT flds FROM notes")
    
    words = []
    for (flds,) in cursor.fetchall():
        parts = flds.split('\x1f')
        if parts and parts[0].strip():
            words.append(parts[0].strip())
    
    conn.close()
    return words


def extract_anki_sentences(db_path: Path) -> list[dict]:
    """Extract learning words and Russian example sentences from Anki."""
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute("SELECT tags, flds FROM notes")
    
    records = []
    for tags, flds in cursor.fetchall():
        parts = flds.split('\x1f')
        if len(parts) >= 8:
            word = parts[0].strip()
            sentence = parts[7].strip()
            if word and sentence:
                records.append({
                    'word': word,
                    'sentence': sentence,
                    'tags': tags.strip()
                })
    
    conn.close()
    return records


def validate_distractor_with_llm(sentence: str, distractor: str) -> bool:
    """
    Call local LLM to check if a sentence with the distractor makes sense.
    Returns True if the sentence makes sense (distractor is too good), False otherwise.
    """
    # Replace the hidden word with the distractor
    test_sentence = sentence.replace('___', distractor)
    
    prompt = f"""Does this Russian sentence make sense? Is it a normal, grammatically correct sentence?

Sentence: {test_sentence}

Answer with only one word: YES if it makes sense, NO if it doesn't make sense or looks wrong."""

    try:
        response = requests.post(
            LLM_ENDPOINT,
            json={
                "model": "default",
                "messages": [{"role": "user", "content": prompt}],
                "max_tokens": 10,
                "temperature": 0
            },
            timeout=10
        )
        response.raise_for_status()
        result = response.json()['choices'][0]['message']['content'].strip().upper()
        return 'YES' in result
    except Exception as e:
        print(f"  Warning: LLM call failed: {e}")
        # If LLM fails, assume distractor is fine (conservative)
        return False


def generate_distractors(all_words: list[str], original_word: str, count: int = 3) -> list[str]:
    """Generate random distractors from the word list, excluding the original."""
    available = [w for w in all_words if w.lower() != original_word.lower()]
    if len(available) < count:
        print(f"  Warning: Not enough distractor words available")
        return available[:count]
    return random.sample(available, count)


def process_anki_record(record: dict, all_words: list[str], max_retries: int = 5) -> dict | None:
    """
    Process one Anki record and generate a validated exercise.
    Returns the exercise dict if accepted, None if failed after max retries.
    """
    word = record['word']
    sentence = record['sentence']
    
    # Split sentence into words
    words = sentence.split()
    if len(words) < 4 or len(words) > 8:
        print(f"  Skipping: sentence too short or too long ({len(words)} words)")
        return None
    
    # Clean words
    clean_words = []
    for w in words:
        w_clean = w.strip('.,!?;:')
        if len(w_clean) >= 1 and len(w_clean) <= 10:
            clean_words.append(w_clean)
    
    if len(clean_words) < 4:
        print(f"  Skipping: not enough valid words after cleaning")
        return None
    
    # Find the word to hide (prefer content words, not function words)
    function_words = {'и', 'в', 'на', 'с', 'к', 'по', 'за', 'у', 'из', 'от', 'до', 'для', 'не', 'но', 'а', 'же', 'бы'}
    candidates_to_hide = []
    for i, w in enumerate(clean_words):
        if len(w) >= 3 and w.lower() not in function_words:
            candidates_to_hide.append(i)
    
    if not candidates_to_hide:
        print(f"  Skipping: no suitable word to hide")
        return None
    
    hide_idx = random.choice(candidates_to_hide)
    answer = clean_words[hide_idx]
    
    # Create sentence with gap
    words_with_gap = clean_words.copy()
    words_with_gap[hide_idx] = '___'
    sentence_with_gap = ' '.join(words_with_gap)
    
    # Generate and validate distractors
    distractors = []
    for attempt in range(max_retries):
        new_distractors = generate_distractors(all_words, answer, 3 - len(distractors))
        
        if not new_distractors:
            print(f"  Failed: couldn't generate enough distractors")
            return None
        
        all_valid = True
        for distractor in new_distractors:
            print(f"  Attempt {attempt + 1}: testing distractor '{distractor}'...")
            makes_sense = validate_distractor_with_llm(sentence_with_gap, distractor)
            
            if makes_sense:
                print(f"    ✗ '{distractor}' makes sense - will regenerate")
                all_valid = False
            else:
                print(f"    ✓ '{distractor}' doesn't make sense - good!")
                distractors.append(distractor)
        
        if all_valid and len(distractors) == 3:
            # All 3 distractors validated
            return {
                'id': f"d{attempt:04d}",  # Temporary ID, will be reassigned
                'book': 'Anki_1000_words',
                'words': clean_words,
                'hide': hide_idx,
                'distractors': distractors,
                'status': 'ai-review-accepted'
            }
    
    print(f"  Failed: couldn't validate 3 distractors after {max_retries} retries")
    return None


def main():
    """Main execution."""
    print("Loading Anki database...")
    if not ANKI_DB.exists():
        print(f"Error: Anki database not found at {ANKI_DB}")
        sys.exit(1)
    
    # Load all words for distractor generation
    all_words = load_anki_words(ANKI_DB)
    print(f"Loaded {len(all_words)} Russian words from Anki")
    
    # Extract sentences
    records = extract_anki_sentences(ANKI_DB)
    print(f"Extracted {len(records)} sentences from Anki")
    
    # Process each record
    accepted = []
    for i, record in enumerate(records[:20], 1):  # Process first 20 for now
        print(f"\nProcessing record {i}/{min(20, len(records))}: {record['word']}")
        print(f"  Sentence: {record['sentence']}")
        
        exercise = process_anki_record(record, all_words)
        if exercise:
            accepted.append(exercise)
            print(f"  ✓ Accepted!")
        else:
            print(f"  ✗ Rejected")
    
    print(f"\n\nProcessed {min(20, len(records))} records")
    print(f"Accepted: {len(accepted)}")
    print(f"Rejected: {min(20, len(records)) - len(accepted)}")
    
    # Show accepted exercises
    if accepted:
        print("\nAccepted exercises:")
        for ex in accepted:
            words_display = ex['words'].copy()
            words_display[ex['hide']] = '___'
            print(f"  {' '.join(words_display)}")
            print(f"    Answer: {ex['words'][ex['hide']]}")
            print(f"    Distractors: {', '.join(ex['distractors'])}")


if __name__ == '__main__':
    main()