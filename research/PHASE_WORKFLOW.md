# OMEGA Phase Workflow

## 1. Source of truth

The Phase Issue is the executable research specification. This file defines the process; the Issue defines the task-specific scope.

Before starting:
1. Read the Phase Issue in full.
2. Read every dependency Issue and linked Decision/Audit.
3. Check the current `ROADMAP.md` and repository state.
4. Confirm constraints, data provenance, and expected deliverables.
5. If the Issue is ambiguous or conflicts with prior decisions, stop and ask for clarification. Do not silently broaden scope.

## 2. Branch naming

Create one branch per Phase from the latest `main`:

```text
phase/<phase-id>-<slug>
```

Examples:
- `phase/phase0-research-control`
- `phase/d22-stratified-selfplay`
- `phase/d23-value-generalization`

Do not reuse a branch for unrelated Phases. Do not force-push unless explicitly authorized.

## 3. Execution

- Work only within the Phase Issue's Scope and Non-goals.
- Keep unrelated changes out of the Phase branch.
- Do not change training settings, model architecture, data-generation logic, or evaluation methodology unless the Issue explicitly authorizes it.
- Preserve checkpoints, replay buffers, raw data, and prior reports.
- Keep `web/` untouched unless explicitly authorized by a separate Issue.
- For experiments, record exact config, seeds, code commit, runtime/device, data split, sample/game counts, termination reasons, and artifact paths.
- Separate facts from interpretations. Use the evidence vocabulary in `ROADMAP.md`.
- A failed experiment is a valid deliverable when the result is reproducible and documented.

## 4. Validation

Run relevant tests and audits. Report:
- commands and environment;
- pass/fail counts;
- experiment protocol and seed list;
- raw-data and report locations;
- deviations from the Issue;
- unresolved risks and limitations.

Do not claim a performance or strength improvement from loss changes alone. Distinguish search behavior, training metrics, and independent playing strength.

## 5. Pull Request

Every Phase PR must:
- reference its Issue using `Closes #N` only when the PR is intended to close it on merge; otherwise use `Refs #N`;
- summarize scope and changed files;
- list tests and experiment results;
- identify untouched protected areas;
- link reports and artifacts;
- state remaining uncertainties.

Human review and approval are required before merge. Do not enable automatic merge or merge a Phase PR without explicit human approval.

## 6. Completion

After merge:
1. Update the Phase Issue with the final result and evidence classification.
2. Update `ROADMAP.md` status and dependencies.
3. Create or update Decision/Audit Issues for important adoption or rejection decisions.
4. Close the Phase Issue only when its Exit Criteria are met.
5. Start the next Phase from the updated `main`.

## 7. Phase status vs evidence status

Phase status describes project workflow: PLANNED, ACTIVE, BLOCKED, COMPLETED, REJECTED.

Evidence status describes claims: OBSERVED, REPRODUCED, HYPOTHESIS, UNVERIFIED, REJECTED, INCONCLUSIVE.

A Phase may be COMPLETED while its central hypothesis is REJECTED or INCONCLUSIVE, provided the experiment and reporting Exit Criteria were met.
