---
name: sdd-develop
description: Develop a scoped request with official Spec Kit and Core-owned governance, returning to the agent only for semantic work or actual user decisions.
---

## Normal execution

Use the installed project runner, explicit cwd/workdir and actual target Feature IDs. Load `session --agent AGENT` only if common facts are missing. `develop-enter FEATURE_UUID --agent AGENT --stdin` receives actual request context and returns the existing mode, Work ID and scoped artifact/code locations. Missing assignee needs the actual user name; pass --assignee NAME to enter and Core records it together with entry. New Feature Discovery follows sdd-init before registration; provisional candidates have no permanent UUID. Never overwrite valid official intent.

Entry stdin is a JSON object, e.g. `{"objective":"Actual requested change"}`. Optional background/requirements/constraints are nonblank strings, not lists; omit unknown facts. --context is a JSON FILE PATH, not free text. Use `describe develop-enter` if unknown; never guess request/development_context aliases.

Continue that explicit Work through `develop-run WORK_ID --stdin`. Send actual semantic preparation, performed official procedures/reviews, changed Source Map deltas, actual scope findings and completion findings; Core derives policy, approvals, Gate order/validity, execution, state and evidence. If input details are unknown, use `describe` or relevant --help, not Core source/tests/product design. Existing low-level CLI is compatibility/diagnosis only. Do not surround run with status/profile/gates/stage/transition/finish calls or run an external test and then repeat it as a Gate. Do not create transport JSON/summary/cache files.

Prefer the returned input_contract/contract for the current boundary; do not prefetch all of describe when entry will provide it. Full describe remains available for missing optional input/repair. preparation.profile.risks requires EVERY documented boolean; missing means unknown input, never false. completion.findings is a nonempty array of actual assessment/evidence objects, e.g. `{"completion":{"findings":[{"assessment":"SAFE","evidence":"Actual verified impact conclusion"}]}}`; SAFE requires actual verification.

Collect currently answerable facts before calling Core. Read related small files/needed sections and installed official prerequisites in independent batches, inspecting every result. Do not stop for one model turn per file or per already-known field. Reuse the current describe output; supported topics are develop-enter, develop-run, analysis-record (no finish topic).

After actual implementation/review, combine current analysis + preparation + performed procedures + completion in ONE develop-run object when available. Send these existing inputs as top-level JSON fields; this is not a new phase. Omit unneeded fields. Never split known answers merely to learn the next request; honor genuinely new findings, strict approval, native entry and current review-token boundaries. submission tells currently missing/stale inputs and fields to resubmit; no pending payload is queued.

Default: OMIT completion.evidence and let Core use its actual Gate reports. If an explicit evidence selection is necessary, use `[{"ref":"actual/project/report"}]`, never a string array. procedures.*.evidence instead uses reference strings. Avoid redundant code references when actual Gate reports already cover completion; additional evidence must support an actual relevant conclusion.

## Act only on the returned boundary

- semantic_assessment / semantic_verification_policy / official_work: judge actual scope/risk and perform the required installed official Skill in its full contract. Read [official semantic work](references/official-steps.md) when needed. Core never invents semantic results.
- semantic_analysis_recheck: inspect changed_refs and scoped previous findings, which are NOT current approval. Reassess actual Discovery/dependencies AND changed profile/procedure evidence listed in submission, then return available actual results together through develop-run. Preserve true complete/partial/unanalysed scope and all required active reports. Never refresh hashes or mark READY merely to proceed.
- implementation_or_semantic_verification / semantic_review: implement within authorized scope, verify actual requirements/contracts and supply true findings/procedures/review evidence. Choose sufficient tests using [test selection](references/test-selection.md); Core executes deterministic mandatory checks. Investigate critical UNKNOWN/CONFLICT; approval does not resolve them.
- user_approval: show the exact current scope/risk/check preview, wait for actual user approval and pass its hash with --confirm. Never infer consent. Existing project CEO delegation is checked by Core only for its documented eligible commands; Reader does not approve. Scope/retirement/Sync/version approvals remain explicit.
- workspace_entry / semantic_integration: read [native Workspace and integration judgment](references/isolated.md), prove actual same-session tool/cwd/permission/Hook targets, and return adapter or integration judgment. Core owns FIFO/Gates/publication; do not edit origin or silently fall back to Direct.
- repair: correct the actual stated cause. Preserve files and current unrelated PASS; do not retry unchanged errors. Use public describe/help/detail first. Relevant internal code is a last resort for a genuine unresolved Core defect; never patch the installed Core or weaken mandatory safety.
- completed/report: inspect returned verification, including all stderr/warnings and evidence references. If available and original_output_required is false, no routine log-tail query is needed merely to repeat the same proof. If true/unavailable, or actual diagnostics/ambiguity/project policy needs it, inspect the original using the provided detail/evidence. This is recorded completion proof, never fresh revalidation after changes; do not infer warning-free or unreported test counts. Git and Team Publication require their own user instruction.

Before requesting completion, finish actual official task checkboxes and submit the final tasks/procedure evidence. Never complete the Work and only then edit its supporting tasks. Do not force unchanged code Gates to rerun just for a task marker update; Core decides validity from actual declared inputs.

Reuse session.git.available. If false, skip Git diff/status and optional .gitignore reads. If unknown and a Git-only check is necessary, establish availability once with a quiet read-only probe before requesting verbose Git operations; never initialize Git automatically. Read optional files only when they exist.

Resume the explicit same Work in a new native session when appropriate; suspended requires actual resume intent and resume:true, failed requires a new related Work, completed never reopens. Restore missing current scope/artifact/Gate/Workspace facts only. A new Isolated session must prove adapter targets again. Do not force one forever session or a new session per Work.
