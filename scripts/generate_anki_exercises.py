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

Usage:
    python generate_anki_exercises.py [--debug] [--dry-run] [--limit N]
                                      [--output FILE] [--input-sentences FILE]

Options:
    --debug              Show full LLM request/response for each call
    --dry-run            Don't update the output file, just show results
    --limit N            Process only N records (default: 20)
    --output FILE        Output JSON file (default: candidates-to-approve.json)
    --input-sentences    Read sentences from a JSON file (e.g.
                         candidates-to-approve.json or sentences.json) instead
                         of the Anki DB. Distractors are still drawn from the
                         DB and LLM-validated as usual; the file's own
                         distractors are discarded.
"""

import argparse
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
SENTENCES_FILE = DATA_DIR / 'sentences.json'
LLM_ENDPOINT = 'http://localhost:8080/v1/chat/completions'

# Parse command-line arguments
parser = argparse.ArgumentParser(description='Generate Anki exercises with LLM validation')
parser.add_argument('--debug', action='store_true', help='Show full LLM request/response')
parser.add_argument('--dry-run', action='store_true', help='Don\'t update output file, just show results')
parser.add_argument('--limit', type=int, default=20, help='Number of records to process (default: 20)')
parser.add_argument('--output', type=str, default=str(CANDIDATES_FILE), 
                    help='Output JSON file (default: candidates-to-approve.json)')
parser.add_argument('--input-sentences', type=str, default=None,
                    help='Read sentences from a JSON file (e.g. candidates-to-approve.json) '
                         'instead of the Anki DB. Distractors are still drawn from the DB.')
args = parser.parse_args()


def load_anki_words(db_path: Path) -> list[str]:
    """Load all Russian words from Anki database field 0 (single words only)."""
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute("SELECT flds FROM notes")
    
    words = []
    for (flds,) in cursor.fetchall():
        parts = flds.split('\x1f')
        if parts and parts[0].strip():
            word = parts[0].strip()
            # Only include single words (no spaces)
            if ' ' not in word:
                words.append(word)
    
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


def validate_distractor_with_llm(sentence: str, distractor: str) -> tuple[bool, str]:
    """
    Call local LLM to check if a sentence with the distractor makes sense.
    Returns (makes_sense, llm_response).
    """
    # Replace the hidden word with the distractor
    test_sentence = sentence.replace('___', distractor)
    
    prompt = f"""Does this Russian sentence make sense? Is it a normal, grammatically correct sentence?

Sentence: {test_sentence}

Answer with only one word: YES if it makes sense, NO if it doesn't make sense or looks wrong."""

    if args.debug:
        print(f"\n{'='*70}")
        print(f"LLM REQUEST - Full text:")
        print(f"{'='*70}")
        print(prompt)
        print(f"{'='*70}")
    
    try:
        response = requests.post(
            LLM_ENDPOINT,
            json={
                "model": "qwen4",
                "messages": [{"role": "user", "content": prompt}],
                "max_tokens": 100,
                "temperature": 0
            },
            timeout=30
        )
        response.raise_for_status()
        
        data = response.json()
        if 'choices' not in data or not data['choices']:
            raise ValueError(f"Unexpected response format: {data}")
        
        content = data['choices'][0]['message']['content']
        if content is None:
            raise ValueError(f"LLM returned None content: {data}")
        
        result = content.strip().upper()
        
        if args.debug:
            print(f"\n{'='*70}")
            print(f"LLM RESPONSE - Full text:")
            print(f"{'='*70}")
            print(result)
            print(f"Interpretation: {'MAKES SENSE' if 'YES' in result else 'DOES NOT MAKE SENSE'}")
            print(f"{'='*70}\n")
        
        return 'YES' in result, result
    except Exception as e:
        print(f"  ERROR: LLM call failed: {e}")
        if args.debug:
            print(f"  Error details: {type(e).__name__}: {e}")
            print(f"  Response: {response.text if 'response' in locals() else 'no response'}")
        # Fail fast - don't accept on error
        raise RuntimeError(f"LLM validation failed: {e}")


def generate_distractors(all_words: list[str], original_word: str, count: int = 3,
                         exclude_words: list[str] | None = None) -> list[str]:
    """Generate random distractors from the word list, excluding the original
    word and any words already in the sentence.

    Only single words of 1-10 letters are eligible (game validator's
    MAX_WORD_LEN in exercises/russian_sentence_words_data.py).
    """
    excluded = {original_word.lower()}
    if exclude_words:
        excluded.update(w.lower() for w in exclude_words)
    available = [w for w in all_words
                 if w.lower() not in excluded
                 and w.isalpha() and len(w) <= 10]
    if len(available) < count:
        print(f"  Warning: Not enough distractor words available")
        return available[:count]
    return random.sample(available, count)


def process_sentence(clean_words: list[str], hide_idx: int, source_label: str,
                     all_words: list[str], max_retries: int = 10) -> tuple[dict | None, str]:
    """
    Build a validated exercise from an already-split sentence.

    Distractors are drawn randomly from the Anki word DB (never from the
    input file's own distractors) and each is LLM-validated; distractors the
    LLM says "make sense" are replaced.
    Returns (exercise_dict, status_message) or (None, reason).
    """
    if not 0 <= hide_idx < len(clean_words):
        return None, f"hide index {hide_idx} out of range"

    answer = clean_words[hide_idx]

    # Create sentence with gap
    words_with_gap = clean_words.copy()
    words_with_gap[hide_idx] = '___'
    sentence_with_gap = ' '.join(words_with_gap)

    if args.debug:
        print(f"\n{'='*70}")
        print(f"EXERCISE GENERATION ({source_label})")
        print(f"{'='*70}")
        print(f"Words: {' '.join(clean_words)}")
        print(f"Word to hide: '{answer}' (position {hide_idx})")
        print(f"Sentence with gap: {sentence_with_gap}")
        print(f"\nGoal: Generate 3 distractors that DON'T make sense in this sentence")
        print(f"{'='*70}\n")

    # Generate and validate distractors
    distractors = []
    attempt = 0
    while attempt < max_retries and len(distractors) < 3:
        attempt += 1
        remaining = 3 - len(distractors)
        new_distractors = generate_distractors(all_words, answer, remaining,
                                               exclude_words=clean_words)

        if not new_distractors:
            return None, "couldn't generate enough distractors"

        for distractor in new_distractors:
            if args.debug:
                print(f"\n--- Distractor #{len(distractors) + 1} (attempt {attempt}) ---")
                print(f"Testing word: '{distractor}'")

            makes_sense, llm_response = validate_distractor_with_llm(sentence_with_gap, distractor)

            if makes_sense:
                if args.debug:
                    print(f"Result: LLM says this MAKES SENSE -> reject this distractor, try another")
                else:
                    print(f"  ✗ '{distractor}' makes sense (LLM: {llm_response}) - will regenerate")
            else:
                if args.debug:
                    print(f"Result: LLM says this DOESN'T make sense -> ACCEPT this distractor")
                else:
                    print(f"  ✓ '{distractor}' doesn't make sense (LLM: {llm_response}) - accepted")
                distractors.append(distractor)

    if len(distractors) == 3:
        exercise = {
            'id': f"tmp_{answer}",  # Temporary ID, will be reassigned
            'book': source_label,
            'words': clean_words,
            'hide': hide_idx,
            'distractors': distractors,
            'status': 'ai-review-accepted'
        }
        return exercise, "accepted"
    else:
        return None, f"couldn't validate 3 distractors after {max_retries} retries"


def process_anki_record(record: dict, all_words: list[str], max_retries: int = 10) -> tuple[dict | None, str]:
    """
    Process one Anki record and generate a validated exercise.
    Returns (exercise_dict, status_message).
    Returns (None, reason) if failed after max retries.
    """
    word = record['word']
    sentence = record['sentence']

    # Split sentence into words and clean
    words = sentence.split()
    clean_words = []
    for w in words:
        w_clean = w.strip('.,!?;:')
        if len(w_clean) >= 1 and len(w_clean) <= 10:
            clean_words.append(w_clean)

    if len(clean_words) < 2:
        return None, "sentence has fewer than 2 valid words"

    # Find the learning word (from field 0) in the sentence
    # The learning word should be in the sentence (case-insensitive match)
    word_lower = word.lower()
    hide_idx = None
    for i, w in enumerate(clean_words):
        if w.lower() == word_lower:
            hide_idx = i
            break

    if hide_idx is None:
        return None, f"learning word '{word}' not found in sentence"

    return process_sentence(clean_words, hide_idx, 'Anki_1000_words',
                            all_words, max_retries)


def load_sentences_from_file(path: str) -> list[dict]:
    """Load sentence exercises from a JSON file.

    Accepts both formats: a list of exercises (candidates-to-approve.json)
    or {"sentences": [...]} (sentences.json). Returns records with keys
    'label', 'words', 'hide'. The file's own distractors are discarded.
    """
    with open(path, encoding='utf-8') as f:
        data = json.load(f)

    if isinstance(data, dict):
        entries = data.get('sentences', [])
    else:
        entries = data

    records = []
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        words = entry.get('words')
        hide = entry.get('hide')
        if not isinstance(words, list) or not isinstance(hide, int):
            continue
        label = entry.get('id', 'file')
        records.append({'label': label, 'words': list(words), 'hide': hide})
    return records


def main():
    """Main execution."""
    print("="*60)
    print("Anki Exercise Generator with LLM Validation")
    print("="*60)
    print(f"Mode: {'DEBUG' if args.debug else 'NORMAL'}")
    print(f"Limit: {args.limit} records")
    print(f"Dry-run: {'YES (no file updates)' if args.dry_run else 'NO (will update JSON)'}")
    if args.input_sentences:
        print(f"Input sentences: {args.input_sentences}")
    print()

    print("Loading Anki database...")
    if not ANKI_DB.exists():
        print(f"Error: Anki database not found at {ANKI_DB}")
        sys.exit(1)

    # Load all words for distractor generation
    all_words = load_anki_words(ANKI_DB)
    print(f"Loaded {len(all_words)} Russian words from Anki")

    # Extract sentences: from file if --input-sentences given, else from Anki DB
    if args.input_sentences:
        records = load_sentences_from_file(args.input_sentences)
        print(f"Loaded {len(records)} sentences from {args.input_sentences}")
    else:
        records = extract_anki_sentences(ANKI_DB)
        print(f"Extracted {len(records)} sentences from Anki")
    print()

    # Process each record
    accepted = []
    rejected = []

    for i, record in enumerate(records[:args.limit], 1):
        if args.input_sentences:
            label = record['label']
            display = f"{label}: {' '.join(record['words'])}"
            # Keep the summary label with the rejection reason
            record = dict(record, word=label)
            exercise, status = process_sentence(record['words'], record['hide'],
                                                label, all_words)
        else:
            display = record['word']
            exercise, status = process_anki_record(record, all_words)

        print(f"\n{'='*60}")
        print(f"[{i}/{min(args.limit, len(records))}] Processing: {display}")
        print(f"{'='*60}")
        
        if exercise:
            accepted.append(exercise)
            print(f"\n✓ RESULT: ACCEPTED")
            words_display = exercise['words'].copy()
            words_display[exercise['hide']] = '___'
            print(f"  Sentence: {' '.join(words_display)}")
            print(f"  Answer: {exercise['words'][exercise['hide']]}")
            print(f"  Distractors: {', '.join(exercise['distractors'])}")
        else:
            rejected.append((record, status))
            print(f"\n✗ RESULT: REJECTED")
            print(f"  Reason: {status}")
    
    # Summary
    print(f"\n\n{'='*60}")
    print("SUMMARY")
    print(f"{'='*60}")
    print(f"Processed: {min(args.limit, len(records))} records")
    print(f"Accepted: {len(accepted)}")
    print(f"Rejected: {len(rejected)}")
    
    if rejected:
        print(f"\nRejected records:")
        for record, reason in rejected:
            print(f"  - {record['word']}: {reason}")
    
    if accepted:
        print(f"\nAccepted exercises ({len(accepted)} total):")
        for i, ex in enumerate(accepted, 1):
            words_display = ex['words'].copy()
            answer = ex['words'][ex['hide']]
            words_display[ex['hide']] = '___'
            print(f"\n  {i}. Sentence: {' '.join(words_display)}")
            print(f"     Answer: {answer}")
            print(f"     Distractors: {', '.join(ex['distractors'])}")
    
    # Update output file unless dry-run
    output_path = Path(args.output)
    if not args.dry_run and accepted:
        print(f"\nUpdating {output_path}...")
        
        # Load existing file or create new structure
        if output_path.exists():
            with open(output_path, encoding='utf-8') as f:
                output_data = json.load(f)
        else:
            # Determine structure based on filename
            if 'sentences.json' in output_path.name:
                output_data = {'sentences': []}
            else:
                output_data = []
            print(f"File not found, creating new: {output_path}")

        # Assign proper IDs for candidates file
        if isinstance(output_data, list):
            max_draft_id = max((int(c['id'][1:]) for c in output_data
                                if c['id'].startswith('d')), default=0)
            for ex in accepted:
                max_draft_id += 1
                ex['id'] = f"d{max_draft_id:04d}"
            output_data.extend(accepted)
        elif isinstance(output_data, dict) and 'sentences' in output_data:
            if output_data['sentences']:
                max_id = max(int(s['id'][1:]) for s in output_data['sentences'])
            else:
                max_id = 0
            for ex in accepted:
                max_id += 1
                ex['id'] = f"s{max_id:03d}"
                # Remove candidate-specific fields
                ex.pop('book', None)
                ex.pop('status', None)
            output_data['sentences'].extend(accepted)
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(output_data, f, ensure_ascii=False, indent=2)
            f.write('\n')
        
        print(f"Added {len(accepted)} exercises to {output_path}")
    elif args.dry_run:
        print(f"\n[DRY-RUN] Would update {output_path} with {len(accepted)} exercises")
    else:
        print(f"\nNo exercises to add")


if __name__ == '__main__':
    main()