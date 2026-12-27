# AI Review Process for Candidate Sentences

## Purpose

Review draft sentences extracted from kids books and ensure each has:
- One clearly correct answer that makes sense in context
- Three distractors that are grammatically possible but semantically wrong
- Only ONE option that a native speaker would choose

## Status Values

- `draft` — not yet reviewed
- `ai-review-accepted` — passed AI review, waiting for user approval
- `ai-review-discarded` — failed AI review, needs manual correction or removal
- `user-accepted` — user approved, promoted to sentences.json

## Review Criteria

For each draft, check:

1. **Sentence completeness**: Does the sentence (with one word hidden) read naturally?
2. **Correct answer**: Does the hidden word clearly belong in the sentence?
3. **Distractor quality**: Is each distractor grammatically mismatched or absurd
   in context — so a beginning reader can eliminate it by reading?
   **Important:** "too trivial" distractors (wrong case, wrong part of speech,
   obviously absurd nouns like "табуретку со мной играть") are FINE and even
   desirable. This is reading practice, not a logic puzzle. The goal is for the
   child to read the visible words and recognize the correct form.
4. **The only rejection reason — ambiguity**: a distractor is a *valid
   alternative answer* — grammatically correct AND semantically plausible in
   context, so the child could reasonably pick it (e.g. "А потом торт застрял",
   "Но Саша снова бегал", "И спал себе на здоровье").

Discard a draft only when at least one distractor competes with the answer.
Form-mismatch distractors never cause rejection.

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

- **Distractor fits too well**: A distractor is also a grammatically valid and
  semantically plausible answer (e.g. "Но Саша снова ___" with distractor "бегал"
  — "But Sasha ran again" is perfectly valid Russian)
- **Ambiguous sentence**: The visible context doesn't uniquely point to the answer
- **Poor sentence**: The original book sentence is too complex or unclear when simplified

NOT rejection reasons:
- Distractor in the wrong grammatical case/form (good — teaches form recognition)
- Distractor is absurd/silly (good — early readers enjoy and benefit)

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