import Mathlib

/-!
# Kernels and ideals

Test case `kernel_is_ideal` from `test-cases/rings_basic.yaml`.

Note: in mathlib, `RingHom.ker f : Ideal R` is *definitional* — the
informal sentence "the kernel is an ideal" is already encoded in the
type. The engine's diagnostic for this case explains that an existential
restatement is unnecessary.
-/

namespace LeanFormalizer.Rings

/-- The kernel of a ring homomorphism, packaged as an `Ideal`. -/
def kernel {R S : Type*} [Ring R] [Ring S] (f : R →+* S) : Ideal R :=
  RingHom.ker f

/-- An existential restatement of "the kernel is an ideal", which the
    engine produced literally from the informal phrasing. It compiles,
    but the diagnostic flags it as awkward — see the YAML. -/
theorem kernel_is_ideal_existential
    {R S : Type*} [Ring R] [Ring S] (f : R →+* S) :
    ∃ I : Ideal R, ∀ x, x ∈ I ↔ f x = 0 :=
  ⟨RingHom.ker f, fun _ => RingHom.mem_ker⟩

/-- Test case `preimage_ideal_is_ideal`: the preimage of an ideal under
    a ring hom is an ideal. mathlib has this as `Ideal.comap`, returning
    an `Ideal R` directly — same lesson as the kernel case, generalised. -/
def preimageIdeal {R S : Type*} [Ring R] [Ring S]
    (f : R →+* S) (J : Ideal S) : Ideal R :=
  Ideal.comap f J

theorem preimage_ideal_is_ideal
    {R S : Type*} [Ring R] [Ring S] (f : R →+* S) (J : Ideal S) :
    ∃ I : Ideal R, ∀ x, x ∈ I ↔ f x ∈ J :=
  ⟨Ideal.comap f J, fun _ => Ideal.mem_comap⟩

end LeanFormalizer.Rings
