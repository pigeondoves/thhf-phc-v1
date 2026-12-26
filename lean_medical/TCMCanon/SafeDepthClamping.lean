/-
  Формальная защита от пробития анатомического предела глубины (Safety Ceiling):
  1. Учёт локального коэффициента жировой клетчатки (distal vs trunk/proximal)
  2. Жёсткое усечение (clamping) эффективной глубины по пределу maxSafeMm
  3. Доказательство того, что результирующая глубина гарантированно открывает порт
     и никогда не уходит в зону перфорации (+∞).
-/

def safeEffectiveDepth (baseMm rawSatMm maxSafeMm : Nat) : Nat :=
  min (baseMm + rawSatMm) maxSafeMm

-- Теорема 1: Усечённая глубина никогда не превышает анатомический предел maxSafeMm
theorem clamped_depth_never_exceeds_limit (baseMm rawSatMm maxSafeMm : Nat) :
    safeEffectiveDepth baseMm rawSatMm maxSafeMm ≤ maxSafeMm := by
  unfold safeEffectiveDepth
  exact Nat.min_le_right _ _

-- Теорема 2: На дистальных точках (rawSatMm = 0), если baseMm ≤ maxSafeMm,
-- глубина остаётся строго равна безопасной базе (никакого фантомного удлинения на пальцах!)
theorem distal_point_ignores_bmi_bloat (baseMm maxSafeMm : Nat) (h_safe : baseMm ≤ maxSafeMm) :
    safeEffectiveDepth baseMm 0 maxSafeMm = baseMm := by
  unfold safeEffectiveDepth
  simp [Nat.min_eq_left h_safe]

-- Теорема 3: Проводимость порта при safeEffectiveDepth строго максимальна (1000) при baseMm ≤ maxSafeMm
def portConductanceSafe (baseMm maxSafeMm needleMm : Nat) : Nat :=
  if baseMm ≤ needleMm ∧ needleMm ≤ maxSafeMm then 1000 else 0

theorem clamped_depth_guarantees_conductance (baseMm rawSatMm maxSafeMm : Nat)
    (h_base_ok : baseMm ≤ maxSafeMm) :
    portConductanceSafe baseMm maxSafeMm (safeEffectiveDepth baseMm rawSatMm maxSafeMm) = 1000 := by
  unfold portConductanceSafe safeEffectiveDepth
  have h1 : baseMm ≤ min (baseMm + rawSatMm) maxSafeMm := by
    exact Nat.le_min.mpr ⟨Nat.le_add_right baseMm rawSatMm, h_base_ok⟩
  have h2 : min (baseMm + rawSatMm) maxSafeMm ≤ maxSafeMm := Nat.min_le_right _ _
  simp [h1, h2]

#check @clamped_depth_never_exceeds_limit
#check @distal_point_ignores_bmi_bloat
#check @clamped_depth_guarantees_conductance
