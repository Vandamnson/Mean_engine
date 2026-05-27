import Mathlib

/-!
# A class in ZMod n is a unit iff it is coprime to n

Test case `zmod_unit_iff_coprime` from `test-cases/rings_basic.yaml`.

mathlib already has `ZMod.isUnit_iff_coprime`; both directions go
through Bezout's identity.
-/

namespace LeanFormalizer.Rings

theorem zmod_unit_iff_coprime
    {n : ℕ} (a : ZMod n) :
    IsUnit a ↔ Nat.Coprime a.val n :=
  ZMod.isUnit_iff_coprime _ _

end LeanFormalizer.Rings
