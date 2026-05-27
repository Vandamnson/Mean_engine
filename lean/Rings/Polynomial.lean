import Mathlib

/-!
# Polynomial rings over integral domains

Test case `polynomial_over_id_is_id`. mathlib provides
`Polynomial.instIsDomain`, so typeclass inference closes the goal.
-/

namespace LeanFormalizer.Rings

example {R : Type*} [CommRing R] [IsDomain R] :
    IsDomain (Polynomial R) :=
  inferInstance

end LeanFormalizer.Rings
