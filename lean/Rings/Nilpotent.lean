import Mathlib

/-!
# Every nonzero nilpotent element is a zero divisor

Test case `nilpotent_is_zero_divisor` from `test-cases/rings_basic.yaml`.

Unlike the earlier cases this one does NOT have a single mathlib lemma
to invoke. The proof requires picking the smallest `n` with `a^n = 0`
and exhibiting `a^(n-1)` as the zero-divisor witness.
-/

namespace LeanFormalizer.Rings

theorem nilpotent_is_zero_divisor
    {R : Type*} [CommRing R] (a : R)
    (hne : a ≠ 0) (hnil : IsNilpotent a) :
    ∃ b : R, b ≠ 0 ∧ a * b = 0 := by
  -- Canonical proof:
  --   obtain ⟨n, hn⟩ := hnil
  --   take the smallest such n via `Nat.find`; n ≥ 2 because a ≠ 0
  --   set b = a^(n-1); then b ≠ 0 (minimality) and a*b = a^n = 0
  -- Engine emits this as a stub for now.
  sorry

end LeanFormalizer.Rings
