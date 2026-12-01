# Compatibility and genuine fault diagnosis only

Normal development uses develop-run. These retained low-level interfaces are for compatibility/diagnosis, never a required normal Agent-managed chain. Core owns their deterministic sequencing; all safety/approval/evidence constraints remain binding.

Follow the shared conversation protocol below. Reuse existing facts and ask only the next material question. The initial request authorizes ordinary implementation, verification, repair and completion within its concrete scope; do not ask permission at every step. Git/rollback remain user actions.

Mandatory Gates/evidence must be current before advancing or completing; FAIL/UNKNOWN/NOT_RUN/STALE blocks the applicable stage. Repairable failures stay in_progress; intentional pauses suspend; failed is terminal. Never rewrite approved intent to match code. Shared rules and the current applicable reference are binding, not optional advice.

## Development mode and same-session routing

At first SpecThread use in this session, call `python3 .specify/sdd-core session --agent AGENT` only if these current common facts are not already known. It returns bounded project/architecture/constraints and Feature locations, no Work Item history. Reuse the actual session context across Work Items; re-query only related facts after changed inputs, integration, uncertainty or compaction. Create no session summary or cache file.

For an existing target, call `develop-enter FEATURE_UUID ... --agent AGENT --stdin` with ONLY the actual request_context (background/objective/requirements/constraints, omit unknown values). This single call checks versions, mode, assignee, preflight, creates the pending Work and returns scoped current source/policy/artifact locations. Do not repeat developer-profile-status, mode, preflight and start around it. A blocked missing assignee requires the actual nonblank user name; `developer-profile --name NAME` generates its UUID inside Core. Never infer or skip the assignee. Resume the explicit suspended Work ID after current-scope checks; do not create a new Work for resume. Failed retry uses a new ID with --related. For isolated new-Feature Discovery use develop-enter --discovery --stdin and preserve the existing adapter/Discovery boundaries below.

Default to Fileless CLI: simple IDs/status/options are argv, semantic objects are stdin, existing state is read by Core. Never create REQUEST/PROFILE/GATES/STEP/COMPLETE JSON just to call Core. Keep actual evidence, snapshots, publication packages and journals. Use `query --feature UUID` for current target/source map/policy/artifact locations; `query --document PATH --section HEADING` for a needed section. `query --work UUID` or --history only when a specific past reason, resumed work or user history request needs it. Do not return entire YAML/history to Core. Source Map record deltas use changes=[{feature_id,expected:record_hash_or_null,sources:[...]}] with source-map --stdin; preserve CAS.

Use the mode returned by develop-enter at the canonical origin; do not issue a duplicate mode query. Direct retains the workflow below; short Core locks/CAS protect metadata but do not isolate application edits. Only an explicit user choice changes mode. In Isolated use the following route instead of origin edits or ordinary `complete`:

Read [Isolated execution](isolated.md) ONLY when mode is Isolated, before any private-target write/integration. Missing verified adapter capabilities BLOCK this mode; never fall back silently.

## Match and preflight

Run from the initialized target project. Match existing Features from actual specs/source/relationships. The develop-enter call includes `preflight develop` checks, using the current agent (codex or claude) and full affected scope. not_started blocks development; partial requires an active READY target and verified critical dependency safety against unanalysed areas. complete never bypasses target checks. A blocker stops that operation; continue independent verified work only.

For a genuinely new Feature, first use preflight init, official specify/clarify and the installed sdd-init Discovery contract. Preserve requirements/acceptance scenarios/exceptions during splits/merges. Prepare its official spec/plan and register only after READY with feature-register --stdin; persist current analysis. Keep existing UUIDs and use no permanent ID for provisional candidates. Never create over an existing valid spec/plan; use the official revision flow and the correct active Feature path. New Feature tests/reviews must come from its actual plan, not invented success checks.

If versions block entry, Core replacement is a user action. For requested synchronization prepare version-sync --stdin with actual input files and existing quality commands, obtain explicit approval of the exact preview, then --confirm HASH. Recheck readiness afterward. Never silently update Core or auto commit.

Create pending work through develop-enter, retaining the legacy start only for explicit compatibility workflows. A failed retry is a NEW Work Item with --related FAILED_UUID. Resume only the same suspended ID after checking current scope/artifacts/profile/Gates; preserve unrelated edits. completed/failed never reopen.

## Bound the work before expanding

Use features/source-map/verification/current work records to locate the target. Analysis scope L1=target requirement/artifacts/code/tests; L2=direct dependencies/contracts; L3=propagating indirect impact; L4=whole project. Start L1 and expand on actual contract/consumer/global-constraint uncertainty, not profile name or file count. Inspect headings/search/related sections first: spec acceptance/common constraints, relevant plan/tasks/predecessors, affected contracts/data/research and project/architecture/decisions policies. Stop when target requirements, applicable constraints, direct effects and a justified unchanged boundary are known, with no important uncertainty/conflict. Do not omit common exceptions or required official scope.

Within this Work Item reuse supported facts, findings, contracts and test methods from current context/existing records. Revisit only judgments affected by changed requirements/contracts/implementation/dependencies/environment, uncertainty or resume validity checks. After context loss reconstruct from existing Work Item/Baseline/evidence; add no cache, intermediate analysis report or context DB. Fact reuse is not PASS reuse.

## Risk profile and reusable policy

Read `.specify/baseline/verification.yaml` once for applicable project/Feature rules. It stores definitions, not PASS. If unconfigured, discover real methods through the sdd-init verification contract; unknown methods do not mean no verification. Never duplicate test/CI configuration or reanalyze unchanged project scope.

Use `develop-prepare ID --stdin --apply` for ordinary preparation. Its profile object contains: reason, basis (real local evidence refs), nonempty findings and EVERY boolean risk key:
`breaking_api`, `migration`, `auth`, `security`, `transactions`, `architecture`, `broad_dependencies`, `new_feature`, `contract_changed`, `cross_feature`, `schema_change`.
The first seven imply Strict minimum; the next four imply Standard; otherwise Lightweight is a candidate. Classify actual contracts, dependencies and uncertainty, not patch/file count. Core validates the floor and monotonic history; it does not perform semantic source analysis. Set uncertain=true for important unresolved judgment. CONFLICT and critical UNKNOWN remain blocked, not solved by a higher profile or approval. SAFE also needs concrete evidence.

conditions may contain spec_changed/clarify/discovery booleans; additional_steps adds obligations. Strict requires considerations for checklist/analyze/converge, each {required:boolean, reason:concrete explanation}. Project mandatory checks apply regardless of profile. True risks and existing required steps cannot be removed in this Work Item.

In the same payload include only extra gates (omit or [] to compose existing policy) and actually completed/reused procedures keyed by step. Core reuses profile reason/basis, composes mandatory policy, validates everything and atomically saves once. Do not send existing Gate definitions back. Use --apply for clear Lightweight/Standard classification within scope. Strict first classification/escalation/new high-risk facts or important uncertainty requires showing the exact risk/scope/verification preview, waiting for actual user consent, then --confirm HASH. Never fabricate consent or treat computing a hash as approval. Host execution permissions still apply.

### Office CEO delegation

For `develop-prepare`, `verification-policy`, `profile`, `gates` and `gate-refresh` only, ask Core for the exact read-only preview first. If concrete approval is required, run `python3 .specify/sdd-core office-approval`. When it reports `ceo_gate_approval: true`, announce the specific approval and submit the same preview hash with `--ceo-confirm HASH` instead of asking again. Core checks the active project delegation and recomputes the hash. If the delegation expires, use the documented user approval flow; if the plan changed, re-preview it. Reader does not delegate Core approvals. Scope expansion, retirement, reconciliation and version synchronization still use their normal approval paths. Keep mandatory policy, evidence and stage checks. Never report a failed Gate as passed.

## Select and perform official steps

Before an official step is required by the selected profile, changed intent or project policy, read [Select and perform official steps](official-steps.md). Reuse the current loaded reference; read it again only after relevant changes or actual context loss.

## Choose sufficient tests and consistency checks

Before choosing or changing test scope, read [Choose sufficient tests and consistency checks](test-selection.md). Reuse the current loaded reference; read it again only after relevant changes or actual context loss.

## Gate execution and selective evidence

Before executing/revising/revalidating Gates; mandatory checks always apply, read [Gate execution and selective evidence](gates.md). Reuse the current loaded reference; read it again only after relevant changes or actual context loss.

## Management and completion

Before completion or an intentional pause/failure, read [Management and completion](completion.md). Reuse the current loaded reference; read it again only after relevant changes or actual context loss.

## Minimum sufficient execution and safe reuse

Before reusing a test environment or an existing execution result, read [Minimum sufficient execution and safe reuse](execution-reuse.md). Reuse the current loaded reference; read it again only after relevant changes or actual context loss.
