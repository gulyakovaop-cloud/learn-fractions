# TASK 11: Russian Reading Exercises — Batch of Three

Three sibling exercises at the TASK10 level: short Russian text, pick-from-4
options, no typing, Russian-only UI. Each one is a plain `Exercise` subclass
with its own JSON data file and validation test, following the TASK10
architecture exactly (`QuestionItem` per content row, framework picker,
no retries, health via `GameManager`).

Suggested implementation order: 11A (letter in word) → 11B (true/false) →
11C (sentence assembly), easiest first.

---

## 11A. Missing Letter in a Word (Вставь букву в слово)

Easier sibling of TASK10: one **letter** (not a whole word) is hidden inside
a real word; the kid picks the missing letter from 4 options.

### Content rules

- Every word is **4–6 Cyrillic letters** and is a concrete, kid-known noun
  (предмет): animal, food, home, nature. No abstract words.
- Exactly one letter is hidden per word — **never the first letter** (so the
  word shape stays recognizable) and never a duplicated-position ambiguity
  (see distractor rule).
- **Distractor:** 3 other single letters (→ 4 options total), hand-picked per
  word in the data file. Distractor letters must not create a second real
  Russian word ("к_шка": picking `о` must be the only sensible reading; a
  distractor that makes «катка» would be a bad pick — avoid).
- Hidden positions vary across the data set (not always the middle).

### Data file

`data/exercises/russian_word_letters/words.json`

```json
{
  "words": [
    {
      "id": "w001",
      "word": "кошка",
      "display": "к_шка",
      "hide": 1,
      "distractors": ["а", "о", "у"]
    }
  ]
}
```

- `word` — the full word (source of truth).
- `display` — word with the hidden letter replaced by `_` (stored explicitly
  so a human can eyeball that the right slot is marked; loader verifies it
  matches `word` + `hide`).
- `hide` — 0-based index of the hidden letter.
- `distractors` — exactly 3 letters, none equal to the hidden letter.

### Flow

Prompt «Прочитай слово. Какой буквы не хватает?», word rendered large with
the gap, 4 letter options (click or 1–4). Same feedback pattern as TASK10.

---

## 11B. True or False Sentence (Правда или неправда?)

Reading comprehension with only **2 options**: a short sentence appears; the
kid clicks Да or Нет. Half the sentences are false — the falseness must be
obvious from world knowledge (kids' facts), not from subtle grammar.

### Content rules

- Sentence is **3–5 words**, every word **3–6 Cyrillic letters** (shorter
  bound than TASK10 — comprehension, not word-shape recall).
- False sentences are simple factual negations of common kid knowledge:
  «Корова гавкает» (Нет), «Снег белый» (Да), «Рыбы летают по деревьям» (Нет).
- Mix roughly 50/50 Да/Нет; no negation traps («Не…» sentences) in v1.

### Data file

`data/exercises/russian_true_false/sentences.json`

```json
{
  "sentences": [
    {
      "id": "tf001",
      "text": "Корова гавкает",
      "answer": false
    }
  ]
}
```

### Flow

Prompt «Правда это или неправда?», sentence rendered large, two big buttons
Да / Нет (click or keys 1/2, or Д/Н). Correct → health up; wrong → health
down and show the right answer with a one-line hint («Корова мычит, а не
гавкает.» — optional `explanation` field, free text, shown only on wrong
answers).

---

## 11C. Sentence Assembly (Собери предложение)

A sentence shown as **4 shuffled word tiles**; the kid clicks the tiles in
the correct order to rebuild the sentence. Reading + word order in one.

### Content rules

- Same word constraints as TASK10 (4–5 words, 4–5 letters each) but the
  word order must be the *natural* Russian one a 3rd grader would produce
  (SVO-ish); avoid sentences where two orders are both natural, or list the
  canonical order as the only accepted one in the data file.
- Sentence must remain a sensible sentence even with its most flexible
  element moved (i.e. don't rely on case endings the kid can't see).

### Data file

`data/exercises/russian_sentence_build/sentences.json`

```json
{
  "sentences": [
    {
      "id": "b001",
      "words": ["Мама", "дала", "коту", "кашу"],
      "shuffled": ["кашу", "Мама", "коту", "дала"]
    }
  ]
}
```

- `words` — canonical order (source of truth).
- `shuffled` — presentation order; loader verifies it is a permutation of
  `words` and is **not** equal to the canonical order (never show it
  already solved).

### Flow

Prompt «Собери предложение.» Tiles are rendered in `shuffled` order. The kid
clicks tiles one by one; each clicked tile moves into the next slot of the
answer line above; clicking a placed tile returns it. When 4 slots are
filled, the answer is checked automatically:
- Correct → health up, success sound, "Next".
- Wrong → health down, shake/error sound, tiles return to shuffled state to
  try again **within the same sentence** (the one exception to no-retries:
  rearranging is the exercise, so a wrong build is not a scored answer —
  only the final submitted build is scored, and a wrong final build counts
  as one wrong answer before moving on).

---

## Shared rules (all three)

- **Review batch first:** 10 content rows per exercise, reviewed by parent
  before expansion, exactly like TASK10 Phase 1 → Phase 2.
- **Validation test per exercise:** `tests/test_russian_word_letters.py`,
  `tests/test_russian_true_false.py`, `tests/test_russian_sentence_build.py`
  — each validates the data-file rules (fail-fast) plus exercise logic,
  mirroring `tests/test_russian_sentence_words.py`.
- **Registration:** module in `exercises/`, import in `exercises/__init__.py`,
  instance added to the list in `learn_pygame_solid.py`.
- **No audio, no images in v1** — pure text; TTS/pictures possible later.
- **Fail fast** on missing or invalid data files.

## Rollout plan

1. Phase 1: 11A implemented with 10 words → parent review.
2. Phase 2: 11B implemented with 10 sentences → parent review.
3. Phase 3: 11C implemented with 10 sentences → parent review.
4. Phase 4: expand each data file toward ~100 rows in reviewable batches.