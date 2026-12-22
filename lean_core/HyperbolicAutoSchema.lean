structure PatientMeasure (n : Nat) where
  weights : List Nat
  h_len   : weights.length = n
  h_sum   : weights.foldl (· + ·) 0 = 1000

theorem measure_nonempty {n : Nat} (m : PatientMeasure n) :
    0 < m.weights.foldl (· + ·) 0 := by
  rw [m.h_sum]
  decide

theorem pathology_zero_at_equilibrium (r_milli : Nat) :
    r_milli = 0 ↔ r_milli * r_milli = 0 := by
  constructor
  · intro h; subst h; rfl
  · intro h
    cases r_milli with
    | zero => rfl
    | succ k => simp [Nat.succ_mul] at h

#check @measure_nonempty
#check @pathology_zero_at_equilibrium
