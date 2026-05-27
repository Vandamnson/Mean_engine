# Roadmap

Ordered loosely by dependency. Anything below "Wire in real Lean" is
speculative until the prior milestones land.

## Now (prototype)

- [x] Repo scaffold (`engine/`, `test-cases/`, `lean/Rings/`, `lab-notes/`).
- [x] 3 seed test cases in `test-cases/rings_basic.yaml`.
- [x] Lean files for each case (`Basic.lean`, `Ideals.lean`, `Polynomial.lean`).
- [x] Python pipeline with 7 stages and pluggable stage functions.
- [x] HTTP server + JSON API (`/api/cases`, `/api/case/{id}`, `/api/run/{id}`, `/api/pipeline`).
- [x] Interactive UI with pipeline workflow graph and per-theorem logic graph.

## Next (still without real Lean)

- [ ] Add the remaining 7 ring-theory test cases from the project README,
  reaching the 10–30-case benchmark.
- [ ] Replace hand-written logic graphs with a small parser that builds
  the graph from `extracted_objects` / `hypotheses` / `conclusion`.
- [ ] Add a "compare statements" view so the user can see two engine
  attempts side-by-side (e.g. existential vs definitional `kernel_is_ideal`).
- [ ] Persist runs under `outputs/attempts/<case-id>/<timestamp>.json` so
  a session's history survives a restart.

## Wire in real Lean

- [ ] Stand up a `lake` project under `lean/` so the existing files
  compile against mathlib.
- [ ] Implement `compile_stage` for real: shell out to `lake env lean`,
  capture stdout / stderr, return them as the stage payload.
- [ ] Map common Lean error strings to the project's error categories
  (`unknown identifier`, `missing import`, `typeclass inference failure`,
  `coercion mismatch`, `proof goal mismatch`, `tactic failure`, ...).
- [ ] Re-run all seed cases against real Lean and reconcile the YAML's
  expected outputs with reality. Keep a `mocked: true` flag on cases
  whose `compiler_output` is still curated.

## LLM-assisted authoring

- [ ] Add a "From informal text" stage 0: paste a sentence, propose
  `extracted_objects` / `hypotheses` / `conclusion` automatically.
- [ ] Add an "edit and re-run" loop: after a failure, let the user
  tweak the candidate Lean and re-compile.
- [ ] Cache prior runs and suggest similar past cases to seed new ones.

## Toward Sengupta's work

Strictly out of scope until the ring-theory MVP is solid. Then:

- [ ] Survey which results from the polynomial / high-dimensional sphere
  papers fit naturally inside mathlib's existing infrastructure.
- [ ] Identify *missing* mathlib infrastructure and log it as gaps,
  not as engine failures.
- [ ] Pick one self-contained lemma and run it through the engine end-to-end.
