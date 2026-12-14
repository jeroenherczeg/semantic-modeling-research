# Blind edit list for encoders

`edits.jsonl` is a shuffled flat list of independent edits (`op` add / modify / remove against an
observation id, with the full new natural-language claim). `dataset` says which base data the edit applies to:
`discovery` = the 153 discovery observations; `evolution-<repo>` = `experiments/versioning/evolution/<repo>/before.jsonl`.
Encode EACH edit on its own, as if it were the only change being proposed against the base dataset.
You are not told which edits belong together or what any of them is meant to test.
