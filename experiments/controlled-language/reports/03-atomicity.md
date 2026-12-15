# 03 — Atomicity

Status: **completed experiments.** Rule under test: "one independently verifiable behavioral rule per statement" (`rules/atomicity.md`).

## 1. What the rule produced

- 153 observations → 837 statements (team A) and 826 (team C): **5.5 statements per observation**; held-out 6.3.
- The rule is semantic, not grammatical: a formula (48), a decision table (6) or a transition set stays one statement; one sentence with three effects becomes three.
- Shared context is repeated in every sibling, because each statement must stand alone. Normalizers report the same condition restated 3 to 9 times per observation, and in one held-out case a 23-word prefix repeated in four siblings.
- Siblings are tied by 462 relations (`exception-of`, `refines`, `depends-on`, `consequence-of`…), all inside one observation.

## 2. Do two independent normalizers decompose the same way?

Independent judge, 80 randomly sampled observations (420 statements from team A, 402 from team C).

| | Result |
|---|---|
| Observations with the same number of statements (all 153, mechanical) | 99 (65%); within one: 146 (95%) |
| Sampled observations with the same number of statements | 53 of 80 |
| Sampled observations with no difference of any kind | 40 of 80 (50%) |
| Statements with an equivalent one-to-one counterpart | 343 of 420 (82%) and 343 of 402 (85%) |
| Statements in a group that the other team cut differently | 33 and 23 |
| Same rule, different status or modal word | 23 pairs |
| Same rule, different meaning (condition, quantity, scope, exception) | 9 pairs |
| Statements with no counterpart | 12 and 4 |

- **Agreement on individual statements is high (about 83%), agreement on whole observations is a coin flip.**
- **The main disagreement is not where to cut but what status to give:** `MUST` versus `IS OBSERVED TO`, the same place both teams predicted. The adversary found 17 of 683 span-matched pairs differing in modal word and 8 in force ("owner MUST see isTrashed" against "owner MAY still fetch … and see").
- Nine pairs differ in meaning. At that rate, roughly one statement in forty-five means something different depending on who normalized it.

## 3. Does a statement keep its meaning alone?

- **Not always.** The adversary reproduced statements that are false or misleading read alone: ACT-030.n3 ("the System MUST NOT delete anything") lost the context of category deletion; PB-012.n4 and TMP-015.n6 lost a condition; PB-009.n3 contradicts its own sibling.
- **Relations between a rule and its exception survive only as a relation field.** A view or check that reads statements without their relations (as the conflict views do, deliberately) sees a rule without its exception.
- 16% of the statements carry text from the observation's uncertainty and source-conflict notes. As separate statements they look like requirements; 20 of the 26 "voice of a source" statements are written `MUST`.

## 4. What atomicity did to each downstream task

| Task | Effect of atomic statements | Evidence |
|---|---|---|
| Retrieval | none to slightly negative | right observation in top 3: A 46, B 47 of 52 (discovery); A 32, B 29 of 36 (held-out) |
| Question answering | none on discovery, negative on held-out without the glossary | correct: A 44, B 45 of 52; A 29, B 24 of 36 |
| Conflict review by LLM | **negative** | hidden discovery cases: A 31, B 27 of 32 conflicts caught. The contradicting statement falls outside the retrieved candidates, or is separated from the siblings that give it meaning. Tripling the candidates recovers most of it (30 of 32) at about 60% more tokens |
| Change tracking | **negative** | 12 real functional changes show as 12 changed units in A and 33–48 in B/C; 3 to 10 of 11 unchanged observations appear modified |
| Recognizing the same rule in an independent extraction | slightly positive | units with a one-to-one counterpart: A 22 of 49 (45%), B 92 of 157 (59%); but units with no counterpart rise from 1 to 19 |
| Localizing a change inside an observation | partly positive | in 4 of 10 modified observations at least one statement stayed untouched; in PB-E01 one narrowed condition shows as three modified statements because each repeats it |
| Splitting a coarse unit later | positive | no identity decision needed when the unit is already atomic (0 versus 3 decisions in the prototype test) |
| Storage | negative | store after load 0.72 MB (A) versus 3.6 MB (B) for the same 153 observations, mostly repeated evidence and context |

## 5. Is there a right granularity?

The experiments compare two points: the observation as written (about 90 words, several rules) and the atomic statement. Neither is right everywhere.

- **Too coarse** hurts when one rule inside a unit changes, when a unit must split, and when a check needs to cite one clause (per-clause status was the first study's top held-out failure).
- **Too fine** hurts retrieval, review size and context, and multiplies identity churn that comes from the normalizer and not from the product.
- The data points to **the unit a careful author writes naturally, with clause-level annotations inside it**: status, uncertainty and typed values attached to a span of the text, without making each span a separately stored and separately versioned requirement. That design was **not built or tested** here; it is the next experiment (report 07).

## 6. Conclusions for this report

1. Atomic decomposition is feasible and two normalizers agree on about 83% of individual statements.
2. It does not preserve context reliably: relationships move into metadata, shared conditions are duplicated, and some statements become misleading alone.
3. **Atomicity as a storage unit made every downstream task equal or worse except matching across independent extractions and later splits.**
4. The evidence does not support "one stored requirement per atomic rule". It is compatible with atomic *annotations* on a natural-language statement, which remains to be tested.
