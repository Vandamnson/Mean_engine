# Lean Formalization Engine

A guided bridge from informal mathematics to Lean. The engine helps a
working mathematician translate a paper-style statement into a Lean
theorem, attempt a proof, and — when Lean refuses — explain *why* in
mathematician-friendly language, not in compiler-speak.

> Domain: undergraduate ring theory (Dummit &amp; Foote–style notes).
> Long-term goal: support Ambar Sengupta's work on polynomials and
> high-dimensional spheres. This is a prototype, not an automatic
> paper-formalizer.

---

## Prototype status

Today's brick: a Python pipeline + interactive web UI that walks one
test case end-to-end through the engine's seven stages and visualises
both the workflow and the per-theorem **logic graph**.

The pipeline currently replays curated YAML fixtures rather than
calling a real Lean compiler. Every stage is a pluggable function in
`engine/pipeline.py` — wiring in `lake env lean` is a swap, not a
rewrite.

---

## Quick start

```bash
git clone https://github.com/Vandamnson/Mean_engine.git
cd Mean_engine
pip3 install pyyaml
python3 engine/main.py
```

Open http://localhost:8765 . Pick a test case, click **Run pipeline**,
watch the stages light up.

If port 8765 is taken, set `PORT=9000 python3 engine/main.py`.

### Enabling the Claude chat sidebar

The right sidebar lets you talk to Claude about whichever test case is
currently selected. The selected case (informal statement, generated
Lean, compiler output, diagnostic) is auto-attached to each turn so
Claude has the context the engine just produced.

To enable it, set your Anthropic API key before starting the engine:

```bash
export ANTHROPIC_API_KEY=sk-ant-...
python3 engine/main.py
```

The startup banner will print `chat: enabled (model=…)` when it's wired
up. Without the key, the chat panel still loads but politely tells you
how to configure it instead of crashing.

Optional overrides:

| variable          | default              | meaning                                            |
| ----------------- | -------------------- | -------------------------------------------------- |
| `CHAT_MODEL`      | `claude-opus-4-6`    | model id sent to API (override with sonnet/haiku)  |
| `CHAT_MAX_TOKENS` | `1500`               | per-reply token cap                                |

---

## What the UI shows

- **Pipeline workflow** (top-left). Seven stages drawn as a left-to-right
  graph. Each stage lights blue while running, green when it completes,
  yellow if Lean produced a hint or the result is statement-only, red on
  hard failure.
- **Logic graph** (top-right). Per-theorem graph of objects, typeclasses,
  hypotheses, constructions, mathlib facts, and the goal — colour-coded
  by kind. This is the intellectual centre of the project: the LLM is
  replaceable, Lean is the verifier, the graph is the bridge.
- **Output panel** with four tabs: the generated Lean code, the
  (mocked) compiler output, the mathematician-friendly diagnostic, and
  a stage-by-stage trace of the run.
- **Claude sidebar** (right). Live chat with Claude. The currently
  selected test case — informal statement, generated Lean, compiler
  output, engine diagnostic — is sent along as context with every
  message, so you can ask questions like "why did it pick this proof?"
  or "what's the cleanest way to write this?" and get specific
  answers. Requires `ANTHROPIC_API_KEY`; see Quick start.

---

## Repository layout

```
Mean_engine/
  README.md
  roadmap.md
  test-cases/
    rings_basic.yaml         seed test cases (informal, graph, Lean, ...)
  lean/Rings/
    Basic.lean               integral-domain zero product
    Ideals.lean              kernel of a ring homomorphism
    Polynomial.lean          Polynomial R is a domain when R is
  engine/
    main.py                  HTTP server + JSON API
    pipeline.py              pipeline stages
    logic_graph.py           graph helpers, kind/colour table
    chat.py                  Anthropic chat client (stdlib-only)
    static/
      index.html             UI shell (with chat sidebar)
      app.js                 controller, vis-network setup, chat client
      style.css              dark theme
  lab-notes/
    2026-04-28.md            today's session log
  outputs/attempts/          (reserved) per-attempt artefacts
```

---

## Pipeline stages

```
informal text
  → parse_informal      extract objects / typeclasses / hypotheses / conclusion
  → build_logic_graph   lift to graph nodes and edges
  → generate_statement  produce a Lean theorem statement
  → generate_proof      produce a proof candidate (or `sorry`)
  → compile             run Lean (mocked for now)
  → classify            bucket the outcome (success / hint / error type)
  → diagnose            human-readable explanation + next step
```

Each stage is a pure function in `engine/pipeline.py`. To wire in real
Lean, replace `compile_stage` with a function that shells out to
`lake env lean` and parses its stderr.

---

## Test cases (MVP seed)

| id | informal | status |
| --- | --- | --- |
| `integral_domain_zero_product` | If `a*b = 0` in an integral domain then `a = 0 ∨ b = 0`. | SUCCESS |
| `kernel_is_ideal` | The kernel of a ring homomorphism is an ideal. | STATEMENT_SUCCESS |
| `polynomial_over_id_is_id` | If `R` is an integral domain, so is `R[x]`. | SUCCESS |

`STATEMENT_SUCCESS` is a deliberate teaching case: mathlib already records
the kernel as an `Ideal`, so the engine's existential restatement compiles
but is awkward — the diagnostic explains the gap between the informal
sentence and the cleaner Lean rendering.

---

## Adding a new test case

1. Append an entry to `test-cases/rings_basic.yaml` with the same
   shape as the existing cases.
2. Add a corresponding `.lean` file under `lean/Rings/`.
3. Reload the UI; the new case appears in the dropdown.

---

## Engine philosophy

> Start embarrassingly small. One compiling Lean theorem is worth more
> than a grand vision document. No claim without a `.lean` file. Lay
> one brick that compiles.

This prototype is the second brick. The first was the `simp` proof of
`a + 0 = a` in `lean/Rings/Basic.lean`.
