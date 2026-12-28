# TASK 10: Russian Sentence Words — "Which word is missing?"

## Objective

A reading exercise: the learner sees a short Russian sentence with **one word
hidden** and picks the correct word from 4 options. This builds word
recognition in context — the child reads the whole sentence and uses meaning
to choose the word that belongs in the gap.

Follows the Task 7/9 conventions: plain `Exercise` subclass, `QuestionItem`
universe, framework picker, gamified feedback via `GameManager`.

## Sentence rules (content constraints)

- **Sentence length:** 3–5 words (the loader allows 3–8; 3-word sentences
  are simpler and fine for young learners).
- **Word length:** every word is exactly **4–5 Cyrillic letters** (no
  punctuation inside words; the only punctuation is the final period).
  Words are 4+ letters by nature — there are no usable 1–3 letter Russian
  content words, so the minimum is 4.
- **Vocabulary:** everyday simple words a young kid is likely to know —
  home, family, food, animals, seasons, common verbs. No abstract vocabulary.
- **Hidden word:** exactly one word per sentence is replaced by a blank.
- **Distractors:** 3 short words per sentence (→ 4 answer options total:
  correct word + 3 distractors). Distractor rules:
  - Hand-picked per sentence in the data file (not auto-generated).
  - Same length range as the hidden word: 4–5 letters, so all options look
    similar at a glance.
  - Clearly does **not** fit the gap: either grammatically impossible
    (wrong case/number agreement with the surrounding words) or
    semantically nonsensical in the sentence ("Папа утром кофе спал").
  - Not already present in the sentence (no duplicate options).
- **Hide position:** varies per sentence across the full data set
  (subject, verb, object, adverb…). The hidden word should not always be
  the same position, so the child actually reads the whole sentence.

## Data file

Single JSON file, human-readable so a parent can review every sentence:

`data/exercises/russian_sentence_words/sentences.json`

```json
{
  "sentences": [
    {
      "id": "s001",
      "words": ["Папа", "утром", "кофе", "выпил"],
      "hide": 3,
      "distractors": ["спал", "думал", "бегал"]
    }
  ]
}
```

Field rules:

- `id` — stable unique id, `s001`…`s100`.
- `words` — the full sentence, words in normal order (no trailing period).
- `hide` — 0-based index of the word to hide.
- `distractors` — exactly 3 words.

The exercise module loads this file at startup and **fails fast** with a clear
error if it is missing or violates the rules below.

## Validation script

`tests/test_russian_sentence_words.py` validates every sentence in the data
file:

1. Sentence has 3–5 words.
2. Every word (and every distractor) is 4–5 letters, Cyrillic only.
3. `hide` is a valid index.
4. Exactly 3 distractors; none equals any word in the sentence; none
   duplicates another distractor.
5. Option count is 4 (correct + 3 distractors), all distinct.
6. All `id`s unique.

Run this after every data-file edit (the 10-sentence review batch and each
later expansion to 100).

## Exercise flow

1. Pick a sentence from the universe (one `QuestionItem` per sentence; the
   hidden word is part of the item, see "Architecture" below).
2. Show the sentence with the hidden word replaced by a blank:
   - Prompt (Russian only): «Прочитай предложение. Какое слово пропущено?»
   - Sentence line, e.g.: `Папа утром кофе ______`
3. Show 4 word options below the sentence (click or press 1–4), shuffled.
4. Correct → health up, success sound, positive flash, "Next".
5. Wrong → health down, error sound, show the correct word, "Next".
   (No retries — same rule as Task 7.)

## Architecture

- New class `RussianSentenceWordsExercise` in
  `exercises/russian_sentence_words_exercise.py`, subclass of `Exercise`.
- Question universe: one `QuestionItem` per sentence, keyed by sentence id
  (`QuestionItem(('sentence', 's001'))`), per the Task 9 picker framework.
  The data file row is attached to the item so no regeneration is needed.
- After a wrong answer, the same sentence is **not** re-asked immediately
  (unlike the letter exercise — the sentence itself is the content). The
  picker moves on; distractor order is reshuffled if the same sentence
  reappears later.
- Register the exercise in `exercises/__init__.py` and add it to the exercise
  list in `learn_pygame_solid.py`.
- No audio, no images in v1 — pure text exercise. (Optional TTS reading of
  the sentence can be a later phase.)

## Rollout plan

1. **Phase 1 (this task):** data file with **10 sentences**, exercise
   implemented and working, validation test passing. ✅ Done.
   → **Parent reviews all 10 sentences** and confirms they are simple enough.
2. **Phase 2:** expand the data file toward **100 sentences** in batches,
   keeping the 4–5 word / 4–5 letter constraints and balanced hide
   positions. Each batch passes the validation script and is spot-checked.

## First 10 sentences (draft for review)

| # | Sentence | Hidden word | Distractors |
|---|----------|-------------|-------------|
| 1 | Папа утром кофе **выпил** | выпил | спал, думал, бегал |
| 2 | Заяц **лужу** очень любил | лужу | гора, река, зима |
| 3 | **Мама** кашу утром дала | мама | папа, торт, зима |
| 4 | Щенок рыбу очень **любит** | любит | бегал, играл, летел |
| 5 | Наши дети **школу** любят | школу | крыша, лужа, река |
| 6 | Рыжая **кошка** мышь ищет | кошка | диван, торт, зима |
| 7 | Зимой **снег** выпал утром | снег | торт, борщ, кофе |
| 8 | Ночью сова **ловит** мышей | ловит | спит, поют, думал |
| 9 | Утром **птицы** тихо поют | птицы | диван, торт, дверь |
| 10 | Мама коту **дала** кашу | дала | ждал, спал, бегал |

All sentences are 4 words; every word is 4–5 letters. Hide positions vary
(verb, object, subject, adverb-ish). Note: in this 10-sentence draft position
2 appears most often; the full 100-sentence set will balance positions
subject/verb/object/adverb roughly evenly.

**Review checklist for parent:** are all words familiar to the kid? Are any
sentences ambiguous (could two options both "work")? Any distractor that is
too close to the correct answer, or too obviously wrong?