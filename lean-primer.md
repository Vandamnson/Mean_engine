# Lean 4 for Mathematicians — Primer

A working primer aimed at mathematicians who already know the math and just need
to translate. Uses examples from this repo's existing test cases.

---

## The 30-second pitch

Lean is a programming language whose programs are proofs. By the Curry–Howard
correspondence, every theorem is a type and every proof is a term of that type.
The compiler that type-checks a program is also the proof checker. You don't
trust "the prover"; you trust the type checker, which is small and
well-understood.

So when you write

```lean
theorem foo (h : a * b = 0) : a = 0 ∨ b = 0 := mul_eq_zero.mp h
```

you are saying: `foo` is a term, of type `a = 0 ∨ b = 0`, constructed by
applying `mul_eq_zero.mp` to `h`. The compiler checks the type of
`mul_eq_zero.mp h` and either accepts (theorem proved) or rejects.

---

## Four building blocks

**1. Types.** `ℕ`, `ℤ`, `R`, `Polynomial R`, `Ideal R`, `R →+* S` (ring hom).
These are what mathematicians call "sets" or "objects". Every term has a unique
type.

**2. Terms.** `0 : ℕ`, `a + b : R`, `f x : S`, `mul_eq_zero.mp h`. Members of
their types.

**3. Propositions.** A proposition is a special kind of type:
`a = 0 ∨ b = 0`, `IsDomain (Polynomial R)`, `∃ I : Ideal R, ∀ x, x ∈ I ↔ f x = 0`.
These are types whose terms are *proofs*.

**4. Proofs.** A proof of a proposition `P` is a term of type `P`. To prove
`a = 0 ∨ b = 0` you provide a term of that type. The term might be
`Or.inl rfl`, or `mul_eq_zero.mp h`, or it might be constructed via tactics.

This is the move that confuses most mathematicians at first: "proving" and
"constructing a term of the right type" are the same activity.

---

## Two ways to write a proof

**Term mode.** You write the proof term directly:

```lean
theorem zero_product {R : Type*} [CommRing R] [IsDomain R]
    (a b : R) (h : a * b = 0) : a = 0 ∨ b = 0 :=
  mul_eq_zero.mp h
```

Use this when the proof is short and direct.

**Tactic mode.** You start with `by`, then issue tactics that incrementally
build the proof term for you:

```lean
theorem zero_product {R : Type*} [CommRing R] [IsDomain R]
    (a b : R) (h : a * b = 0) : a = 0 ∨ b = 0 := by
  exact mul_eq_zero.mp h
```

Use this for longer proofs. Inside `by`, your editor shows the goal display —
the proposition you still need to prove — and updates after every tactic.

Both produce the same compiled object. Tactics are sugar for term
construction.

---

## Typeclasses (the thing that runs everything)

```lean
theorem integral_domain_zero_product
    {R : Type*} [CommRing R] [IsDomain R] (a b : R)
    (h : a * b = 0) : a = 0 ∨ b = 0
```

The `{R : Type*}` says R is a type. The `[CommRing R]` and `[IsDomain R]` in
square brackets are *typeclass instances*: "Lean, find a witness that R is a
commutative ring; also find a witness it's a domain." When the user later
applies this theorem with `R = ℤ`, mathlib has registered `instance : CommRing ℤ`
and `instance : IsDomain ℤ`, so Lean's typeclass resolver wires them in
automatically. Inside the proof, `*`, `0`, and `mul_eq_zero` all just work
because the typeclass infrastructure tells Lean what they mean for this R.

This is why `inferInstance` proves `IsDomain (Polynomial R)` outright when
`[CommRing R] [IsDomain R]` are in scope: mathlib has registered
`Polynomial.instIsDomain`, and Lean's resolver finds it.

If you state a theorem with hypotheses too weak (`[Ring R]` instead of
`[CommRing R] [IsDomain R]`) and it depends on a typeclass that needs the
stronger ones, Lean fails with "failed to synthesise instance". That's not a
bug — it's the math being incomplete. The engine in this repo is supposed to
catch that pre-emptively.

---

## The dozen tactics that get you 80%

| Tactic                      | What it does                                                | When to use                          |
| --------------------------- | ----------------------------------------------------------- | ------------------------------------ |
| `exact e`                   | Provide proof term `e` directly                             | When you know the answer             |
| `apply f`                   | Apply lemma `f`; leave its arguments as new goals           | Backward reasoning                   |
| `intro h`                   | When goal is `P → Q`, assume `P` (calling it `h`)           | Implications, ∀                      |
| `rw [h]`                    | Rewrite goal using equation `h`                             | Equational reasoning                 |
| `simp`                      | Simplify with a database of "obvious" rewrites              | Cleaning up algebra                  |
| `obtain ⟨x, hx⟩ := h`       | Destructure an existential or conjunction                   | When `h : ∃ x, P x`                  |
| `rcases h with h₁ \| h₂`    | Case-split on a disjunction                                 | When `h : P ∨ Q`                     |
| `refine`                    | Like `exact` but with `?_` placeholders for sub-goals       | Building partial terms               |
| `ring`                      | Closes goals `lhs = rhs` in a (semi)ring                    | Pure ring algebra                    |
| `linarith` / `nlinarith`    | Linear (or polynomial) arithmetic over ordered fields       | Inequalities                         |
| `decide`                    | Closes decidable propositions by computation                | Concrete numerical claims            |
| `sorry`                     | Admit the goal without a proof                              | Placeholder while developing         |

There are dozens more, but these cover most of undergraduate math. Two
extras worth memorising: `omega` (linear arithmetic over `ℤ`/`ℕ`) and
`fin_cases h` (case-split on a `Fin n`).

---

## Finding the right mathlib lemma — the real skill

Most of "Lean fluency" is knowing which tool to reach for when you need a
lemma:

**`exact?`** — Inside a tactic proof, type `exact?` and Lean searches mathlib
for a single lemma that closes the goal. If found, it tells you exactly what
to write.

**`apply?`** — Like `exact?` but searches for lemmas whose conclusion unifies
with your goal (so the proof might still need premises).

**Loogle** — https://loogle.lean-lang.org. Search mathlib by *type signature*.
Patterns like `?a + ?b = ?b + ?a` (commutativity of addition) or
`IsNilpotent _ → _` (lemmas with `IsNilpotent` as a hypothesis).

**LeanSearch** — https://leansearch.net. Natural-language search over mathlib.
You type "every nonzero nilpotent is a zero divisor" and it returns candidate
lemma names.

**`#check foo` / `#print foo`** — In an editor, evaluate to see the type or
the definition of `foo`. Useful for understanding what something actually says.

---

## Setup

1. Install `elan` (the Lean toolchain manager):
   `curl -sSf https://raw.githubusercontent.com/leanprover/elan/master/elan-init.sh | sh`
2. Install VS Code + the **lean4** extension. Non-negotiable; the editor is
   where Lean's interactivity lives.
3. Make a project: `lake new my-proofs math` — creates a project depending
   on mathlib.
4. `cd my-proofs && lake update && lake build` — first time will download and
   build mathlib. Plan for **1–2 hours and a few GB**. Subsequent compiles
   are fast.

After that, opening any `.lean` file in VS Code gives you live type-checking,
the goal display, and `exact?`/`apply?` working in the editor.

---

## Resources, ranked by how to use them

**1. Mathematics in Lean** —
https://leanprover-community.github.io/mathematics_in_lean/. Free interactive
textbook, aimed at mathematicians. Covers basics through real algebra and
analysis. **Start here.**

**2. Natural Number Game** —
https://adam.math.hhu.de/#/g/leanprover-community/NNG4. Browser puzzle that
walks you through building ℕ from scratch in Lean. ~2 hours, no setup. Great
for "what does it actually feel like to write proofs?" Do in parallel with (1).

**3. Theorem Proving in Lean 4** —
https://leanprover.github.io/theorem_proving_in_lean4/. The official reference.
CS-flavoured, goes deeper into type theory. Read selectively when something
in (1) doesn't make sense.

**4. mathlib4 docs** —
https://leanprover-community.github.io/mathlib4_docs/. API reference. You'll
live here once you're writing real proofs.

**5. Zulip** — https://leanprover.zulipchat.com. The community chat.
Astonishingly responsive. The `#new members` stream answers genuine beginner
questions without snark. When you're stuck, ask there.

---

## Three-week getting-hands-dirty plan

**Week 1.** *Mathematics in Lean*, chapters 1–4. Type along, do every
exercise. By the end you should be able to state and prove undergraduate-level
lemmas in tactic mode.

**Week 2.** Pick five small theorems from your D&F notes that you know cold.
Formalise each one. Use `exact?` and Loogle freely. The goal is muscle memory
for the loop "write statement → run lean → read error → fix".

**Week 3.** Pick *one* small lemma that *isn't* in mathlib. Find it by trying
to formalise something and discovering mathlib doesn't have it. Or by mining
D&F exercises. Prove it. This is the moment you cross from tutoring into
formalisation — the (2) path for the engine.

After week 3, you'll have grounded intuitions about which Sengupta-flavoured
targets are feasible to start with, and we can wire the engine's compile
stage to a real `lake env lean` against your novel target.

---

## What NOT to do

- Don't read mathlib source top-down. Overwhelming, not pedagogically organised.
- Don't install Lean without `elan`. There be dragons.
- Don't ignore VS Code. The interactivity is the product.
- Don't skip typeclasses. Every error eventually traces back to instance synthesis.
- Don't try to formalise Sengupta until you've finished weeks 1–2. You'll get frustrated.

---

## Worked example, concretely tied to this repo

The case `integral_domain_zero_product` in `test-cases/rings_basic.yaml`. The
canonical Lean is:

```lean
theorem integral_domain_zero_product
    {R : Type*} [CommRing R] [IsDomain R] (a b : R)
    (h : a * b = 0) : a = 0 ∨ b = 0 :=
  mul_eq_zero.mp h
```

Reading this as a mathematician:

- `{R : Type*}` — for any type R.
- `[CommRing R]` — given a commutative-ring structure on R (typeclass arg).
- `[IsDomain R]` — given that R is a domain.
- `(a b : R)` — for any two elements a, b of R.
- `(h : a * b = 0)` — given a hypothesis h that a · b = 0.
- `: a = 0 ∨ b = 0` — the conclusion (the type of the proof we're providing).
- `:= mul_eq_zero.mp h` — the proof term.

`mul_eq_zero` is an iff: `a * b = 0 ↔ a = 0 ∨ b = 0` (in a `NoZeroDivisors`
structure, which `IsDomain` provides). `.mp` extracts the forward direction.
Applying it to `h` produces a term of type `a = 0 ∨ b = 0`. Done.

Once you internalise this reading, the engine's "translate prose to Lean"
step makes a lot more sense — and you start to see what its limits are.
