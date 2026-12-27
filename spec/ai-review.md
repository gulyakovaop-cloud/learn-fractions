# AI Review Process for Candidate Sentences

## Purpose

Review draft sentences extracted from kids books and ensure each has:
- One clearly correct answer that makes sense in context
- Three distractors that are grammatically possible but semantically wrong
- Only ONE option that a native speaker would choose

## Status Values

- `draft` — not yet reviewed
- `ai-review-accepted` — passed review, ready for promotion to sentences.json
- `ai-review-discarded` — failed review, needs manual correction or removal

## Review Criteria

For each draft, check:

1. **Sentence completeness**: Does the sentence (with one word hidden) read naturally?
2. **Correct answer**: Does the hidden word clearly belong in the sentence?
3. **Distractor quality**: Are all 3 distractors:
   - Grammatically possible (correct case/form for the gap)
   - Semantically wrong (absurd or doesn't fit the context)
   - Not ambiguous (a native speaker would not pick them)
4. **No ambiguity**: Exactly one option makes sense; the other three are clearly wrong

## Review Process

For each draft:

1. Read the sentence with the hidden word replaced by `___`
2. List all 4 options (correct answer + 3 distractors)
3. Ask: "Which ONE would a native Russian speaker choose?"
4. If only one makes sense → mark `ai-review-accepted`
5. If multiple could work or distractors are too good → mark `ai-review-discarded`

## Batch Review

Process drafts in batches of 20-50 for efficiency:

```python
# Load candidates
candidates = json.load(open('candidates-to-approve.json'))

# Find next unreviewed batch
drafts_to_review = [d for d in candidates if d['status'] == 'draft'][:20]

# Review each one
for draft in drafts_to_review:
    # ... review logic ...
    draft['status'] = 'ai-review-accepted'  # or 'ai-review-discarded'

# Save
json.dump(candidates, f)
```

## Common Rejection Reasons

- **Distractor fits too well**: A distractor is also a reasonable answer
- **Wrong grammatical form**: Distractor doesn't match the required case/tense
- **Absurd distractor**: Clearly wrong and not tempting enough
- **Ambiguous sentence**: Multiple options could work contextually
- **Poor sentence**: The original book sentence is too complex or unclear when simplified

## Example

**Draft d0001:**
```
Sentence: ___ со мной играть
Options: Будешь, ведро, кактус, табуретку
```

**Review:**
- "Будешь со мной играть?" — correct, natural question ✓
- "Ведро со мной играть?" — absurd (bucket playing with me) ✗
- "Кактус со мной играть?" — absurd (cactus playing with me) ✗
- "Табуретку со мной играть?" — absurd (stool playing with me) ✗

**Result:** `ai-review-accepted` — only "Будешь" makes sense

## Promotion to Main File

Once a draft is `ai-review-accepted`, it can be promoted to sentences.json:
- Assign a new ID (next sequential number)
- Remove the `book` field
- Add to the main sentences list
- Run validation tests