export const meta = {
  name: 'cl-normalize-discovery',
  description: 'Two independent teams normalize the 153 discovery observations per repo (variant B)',
  phases: [{ title: 'Normalize' }],
}
const ROOT = '/home/jeroen/code/protoku/atlas/semantic-modeling-research'
const E = ROOT + '/experiments/controlled-language'
const repos = ['actual', 'pocketbase', 'temporal', 'immich']
const common = (team, repo) => `You are a NORMALIZER (team ${team}) in a research project that tests whether software-behavior observations can be rewritten as atomic statements in a controlled natural language without losing or inventing meaning. Work in \`${ROOT}\`.

Your input: the observations with \`repo\` = \`${repo}\` in \`observations/_combined/discovery.jsonl\` (all of them for this repo; envelope in \`observations/EVIDENCE_FORMAT.md\`).
Your rules (follow them exactly, they are frozen): \`${E}/FORMAT.md\`, \`${E}/rules/controlled-language.md\`, \`${E}/rules/atomicity.md\`, \`${E}/rules/ambiguity.md\`, \`${E}/rules/NORMALIZER_GUIDE.md\`. This is the NO-GLOSSARY variant: keep the observation's own domain words, invent your own concept ids for the \`terms\` field as the rules describe, and write a local vocabulary. Do NOT read \`${E}/rules/terminology.md\` or anything in \`${E}/glossary/\`.

Output (create the folder): \`${E}/normalized/discovery/${team}/${repo}/statements.jsonl\`, \`observations.jsonl\`, \`local_vocabulary.jsonl\`, and \`NOTES.md\` (counts; every place the rules were unclear, contradictory or did not fit, with obs ids; what you could not normalize safely; honest count of judgment calls; rough effort).
Run the linter and fix everything it reports:
\`.venv/bin/python ${E}/rules/lint.py <statements> <observations> observations/_combined/discovery.jsonl --vocab <local_vocabulary> --subset\`

Hard requirements: the observation is the only source of meaning – add nothing, upgrade no status, drop nothing silently (use \`residual\`/\`dropped\`); put every interpretation you had to make under \`assumptions\` or \`ambiguities\`. Normalize the \`claim\` and, as the rules prescribe, uncertainty and source conflicts. Work observation by observation and really write each statement by reading the observation (no bulk templating of content). You may build the JSONL with a script in your scratch folder that contains your hand-written statements. Do not change the rules files; if a rule is wrong, follow it anyway and report it.
Do NOT read: \`observations/_heldout/\`, \`evaluations/\`, \`models/\`, \`results/\`, \`reports/\`, \`${E}/private/\`, \`${E}/evaluations/\`, other teams' or other repos' output folders under \`${E}/normalized/\`${team === 'C' ? `, and in particular nothing under \`${E}/normalized/discovery/A/\` (the rule designer's own work – you are the independent check and must rely only on the written rules)` : ''}.
Scratch only in \`/tmp/claude-1000/s/129898598010/scratchpad/norm_${team}_${repo}/\`. If a \`.md\` write is refused, return its content in your final message.
Final message: number of observations, statements, concepts; linter result; normalizable full/partial/none counts; number of judgment calls; the 5 most important rule problems.`
const jobs = []
for (const repo of repos) {
  jobs.push({ team: 'A', repo, prompt: common('A', repo) + `\n\nTeam A extra: you belong to the rule designer's side. You may read the designer's pilot in \`${E}/normalized/discovery/A/pilot_statements.jsonl\`, \`pilot_observations.jsonl\`, \`pilot_local_vocabulary.jsonl\` and \`PILOT_LOG.md\`. For pilot observations of your repo, start from the pilot statements (copy them, correct them if they break the final rules) and reuse the pilot's concept ids where the concept is the same; normalize all remaining observations yourself.` })
  jobs.push({ team: 'C', repo, prompt: common('C', repo) })
}
const results = await parallel(jobs.map(j => () => agent(j.prompt, { label: `norm:${j.team}:${j.repo}`, phase: 'Normalize' }).then(r => ({ team: j.team, repo: j.repo, report: r }), e => ({ team: j.team, repo: j.repo, error: e.message }))))
return results
