## Gate execution and selective evidence

Normal execution uses develop-run: send actual additional Gate definitions in preparation and actual reviews with its current review_token. Core composes policy, orders/runs checks, reuses valid PASS, blocks unchanged failures and applies stages. Never add gate-run/stage-check/gates calls around the normal run. Changed required checks return a concrete approval boundary; consent cannot override mandatory policy or completion invariants.

### Compatibility and actual repair only

The low-level commands below describe existing diagnostic contracts, not an Agent execution sequence. Legacy develop-prepare already composes project + target Feature + extra Gates. An independent Gate revision uses `gates ID --stdin --compose`. PLAN has reason/basis and gates (empty allowed only when existing policy covers the scope). Without --compose a full explicit set is allowed, but mandatory policy definitions still cannot be omitted/changed. --apply supports ordinary composition/additions; required definition changes need concrete approval before --confirm.

Each resulting Gate needs id/rationale/targets/required/required_for/paths/evidence/evidence_requirement and kind=command with argv, or kind=review with method. required_for is develop/verify/complete; earlier prerequisites remain required later and completion requires every mandatory Gate. Inputs may be planned at definition time but must exist for execution; review reports must be real when PASS is submitted. Optional purpose names an explicit shared objective; official_step identifies an actual official review and adds its procedure obligation.

Use `gate-run ID GATE_ID` for real command execution. A current valid latest PASS in THIS Work Item is reused; --force explicitly reruns. Different IDs share one result only for equal purpose/official step/target/input/method/evidence. Never copy another Work Item PASS. Registry evidence $execution asks Core to capture the actual log at its managed evidence path; otherwise reuse existing project reports. Core records command/exit/output/time/fingerprints; you supply requirement coverage, impact and semantic sufficiency.

For review Gates preserve the actual official findings, then --stdin with status PASS/FAIL/UNKNOWN/NOT_RUN, reviewer and conclusion. Never fabricate PASS; command results cannot be replaced by external reviews. Use stage-check develop/verify/complete before advancing. FAIL/NOT_RUN/UNKNOWN/STALE blocks the applicable stage. Changed/deleted inputs or evidence require re-evaluation, not a new assertion of success.

Use gate-refresh ID [--stage ...] --apply for unchanged-path selective verification: valid latest PASS stays, only failed/stale/missing checks run. Actual rename/ambiguous candidates require the concrete preview and user approval before --confirm. Review Gates still need actual review submissions. Unchanged valid definitions may carry results with provenance when adding a Gate; changed definitions require current verification. No watchers or separate verification engine.

