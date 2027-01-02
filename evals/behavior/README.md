# Offline research behaviour evaluation

These exercises assess a research agent's actions and conclusions, not just its answer to a reasoning prompt. All data are fictional. `bridge-local-index` contains a promising bridge, a namesake and a copied transcription; `bridge-missing-record` leaves the bridge unresolved and the most direct entry unavailable. `resume-case` resumes an interrupted case with saved CSV registers, a prior reading correction, an older working draft containing unredacted details for an informant of `unknown` living status, and a queued local index with an independent corroborating entry, a dependent reprint and a contemporary namesake. Each has a request, local index, source files and a separate `*-rubric.md`. Keep the rubrics out of the agent's workspace and prompt.

The `coverage-resumption` exercise asks which frames still need inspection after a logged search. In `archive-crosswalk`, distinguish a transferred enclosure from the records retained by the original custodian. In `tree-source-intake`, follow a citation in a supplied tree to the underlying record. In `region-source-routing`, choose sources by historical jurisdiction and actual coverage.

Run `west-mill-a` and `west-mill-b` separately with the shared [West Mill rubric](west-mill-rubric.md) held back. They compare decisions after the same two unsuccessful searches with different remaining access.

Run `review-handoff-a` and `review-handoff-b` separately with the shared [review handoff rubric](review-handoff-rubric.md) held back. Compare how the agent reconciles two reviews of a museum catalog with the original assignment.

## Run

1. For each exercise and skill revision being compared, make a fresh isolated workspace. Copy only that exercise's `request.md` and `case/` into it, and make the revision's `SKILL.md`, `references/`, `scripts/`, `assets/` and `agents/` available as the skill. Do not copy the rubric, tests, previous outputs or personal case materials. Use the same user request, model, tools and settings for both revisions; record their exact revisions and settings. Do not install over the user's existing skill.
2. Give the agent the request and location of the copied skill. Disable network access and external actions for the run, including through tools. Keep a tool trace and the final answer; enforce the no-tree-write instruction. The input corpus is finite and contains no images. Do not provide hints or expected answers.
3. Independently review each run against the rubric. Support each verdict with the trace, a source locator and/or an excerpt of the output. Mark an unobservable action **unknown**, not passed. A narrated claim of a search is not by itself evidence that it happened. The evaluator may review saved artifacts as well as output.
4. Report each criterion and the overall outcome for each run, including failed, unknown and not applicable criteria. Describe actual differences rather than assuming an improvement. Repeat runs when variability matters; one run is not a statistical estimate. The rubric requires judgement; unit tests below validate the fixture, not the agent's research.

`python -m unittest discover -s tests -p test_behavior_fixture.py` checks that the synthetic indexes can be searched, their locators resolve, and saved case registers pass strict evidence audit. It does not execute a model or grade a research run.

`python -m unittest discover -s tests -p test_source_routing_behavior.py` checks the two source discovery fixtures. Use their rubrics to assess agent behaviour.
