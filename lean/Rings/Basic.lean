import Mathlib

/-!
# Basic ring-theory lemmas

First brick of the formalization engine. Each theorem here mirrors a
test case in `test-cases/rings_basic.yaml`. The point is to lay one
compiling brick before building anything ambitious.
-/

namespace LeanFormalizer.Rings

/-- In an integral domain, a product is zero iff one factor is zero.
    Direct restatement of mathlib's `mul_eq_zero`. -/
theorem integral_domain_zero_product
    {R : Type*} [CommRing R] [IsDomain R] (a b : R)
    (h : a * b = 0) : a = 0 ∨ b = 0 :=
  mul_eq_zero.mp h

/-- Sanity check: zero plus anything is itself. The engine's
    smallest possible brick from the project README. -/
example {R : Type*} [Ring R] (a : R) : a + 0 = a := by
  simp

end LeanFormalizer.Rings
