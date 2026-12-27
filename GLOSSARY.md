# Glossary

Domain language for learn-fractions. This file names concepts only — no
implementation details.

## Exercise

One learning activity the kid can be asked to do (e.g. a multiplication
drill, a Russian letter listening task). An exercise generates questions,
validates guesses, and presents itself on screen.

## Question

A single prompt within an exercise, drawn from the exercise's universe of
possible questions. The picker decides which question comes next.

## Guess

The learner's answer to the current question. A guess may be *invalid* —
not an answer the exercise can score (e.g. a click outside the options) —
in which case the question stays open and the learner may try again.

## Normalized Event

A platform-free description of learner input: a click at a position, or a
key press expressed as a named semantic action. Exercises receive only
Normalized Events; they never see platform-native input objects.

## Event Translation

The mapping from platform-native input to Normalized Events. It owns the
platform's key and pointer names and hides them from the exercise
language. Each platform adapter provides one translation.

## Semantic Action

A named input intent — *select* an option (1–4), or *confirm* — that an
exercise can act on without knowing which physical key or gesture
produced it. Option keys (digits and letters) all name the same *select*
action; navigation keys (*Space*, *Enter*) name *confirm*.

## Progress

The session's health and endgame state: how well the learner is doing,
whether the session is complete or should be retried, and which answers
are worth reviewing.

## Confirm

The semantic action of asking to proceed — after a guess it moves to the
next question; at endgame it restarts the session.

## Report

A summary of past attempts, generated from the recorded log of guesses.
