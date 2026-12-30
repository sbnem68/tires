# Journey recovery patch — plan before implementation

This is the plan of record for landing the attached
`Tires4Today-journey-recovery-review.patch` (35 files against `main` `7228b26`) as the fix slice for
the seven findings recorded in `docs/RELAY_AND_AVAILABILITY_NOTES.md` section 7 and `AGENT_LOG.md`
AG-0301. It is written before any code is touched so that a session that stops mid-way leaves the
next one a route rather than a half-applied tree.

## What the patch is, and what it is not

It is a proposed, unmerged change that addresses all seven findings. It is not a deployment, not a
migration, not a release approval, and it does not claim the hosted application changed. The patch's
own review document (`docs/JOURNEY_RECOVERY_PATCH_REVIEW.md`, added by the patch) states its limits;
they are repeated here because they bind this slice: provider acceptance is not inbox delivery, the
F4 time-zone finding was an inference and still needs a Toronto-browser walk, and the 14 legacy
checkpoint failures in the backend suite are the expected seed failures this repository already
documents rather than regressions.

## Where it bridges each finding

| Finding | Patch response | Judged |
|---|---|---|
| F5 a "Gone" answer has no path forward | records an honest driver update when the preferred channel is email; when the address is absent, the preference is phone/text, the transport is held/failed/console, or an exception is raised, it records a manual-contact requirement instead of claiming delivery; the desk rescue queue proposes alternatives without calling them confirmed | the largest conversion leak, and the patch closes it without inventing a confirmed price |
| F1 the desk form opens on the optimistic answer | form starts on the recorded outcome or an empty choice, hides the yes-only price until yes is chosen, requires an explicit change, and the server checks the previous outcome | directly closes the false-yes route AG-0301 named |
| F2 a shop cannot take a yes back | explicit withdrawal from the shop's reply link and from the desk on the shop's word, both with a second confirmation, invalidating the quote and stopping new acceptances, keeping booked status for human reconciliation instead of claiming a cancellation | correct: it does not pretend a booked visit was cancelled |
| F3 the quote page invents a delivery failure | quote email state distinguishes real-provider acceptance, a known failed or non-real attempt, and missing evidence | closes the contradiction between the page and the desk trail |
| F4 timestamps five hours ahead | offset-less appointment inputs interpreted in the request city's zone, ambiguous DST times rejected rather than guessed, quote and availability views in the city zone, other operational views labelled browser-local | closes the mislabelled hour; the DST rejection is stricter than the finding asked for and is the right call |
| F6 the "gone" acknowledgement is written for the wrong branch | acknowledgement copy corrected with the rest of the shop reply changes | yes |
| F7 the results-page sentence | the patch fixes the same sentence, but this branch already carries AG-0297's wording ("We verify this set of four is still available") | **skipped**: the patch hunk does not apply here and the existing wording is already grammatical |

## Order of work

1. Apply the patch with `frontend/src/components/site/OffersResults.jsx` excluded, because AG-0297
   already fixed that sentence on this branch and the patch's hunk conflicts with it.
2. Read every hunk that touches money, booking or the shop's answer before running anything, since a
   patch of 604 insertions is not trusted because it is large.
3. Run the frontend suite and the production build. Run the backend suite only if a database is
   available in this sandbox; if it is not, say so in the entry rather than implying the backend ran.
4. Run `python3 scripts/agent_log_check.py`, then record the result with an entry that states exactly
   which suites ran and which did not.

## What this slice will not do

- No deployment, no migration, no hosted database write, no release approval. Schema stays `0027`.
- No claim that the F4 fix is proven for a Toronto user: the sandbox browser runs on UTC, so the walk
  that proves it belongs to a session with a Toronto clock.
- No rewrite of the patch's own review document. If a claim in it proves wrong under test, the
  correction goes in the log entry that names it rather than silently editing the text.
