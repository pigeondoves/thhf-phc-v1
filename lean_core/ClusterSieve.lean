/-
  Формальный фильтр «ТО / НЕ ТО» для автоматического отбора скрытых параметров
  после кластеризации корпуса Линшу:
  Кандидат принимается в модель (isAcceptedAxis = true) ТОЛЬКО ЕСЛИ:
  1. Он имеет ненулевую информационную связность (pmiScore ≥ minPmi)
  2. Он реально снижает остаточную ошибку на контрольных кейсах (errAfter < errBefore)
  3. Он не порождает новых вырожденных 2-циклов (newCycles = 0)
-/

structure ClusterCandidate where
  pmiScore  : Nat  -- сила взаимной информации в корпусе (в 10^-2)
  errBefore : Nat  -- ошибка до включения оси
  errAfter  : Nat  -- ошибка после включения оси
  newCycles : Nat  -- число новых 2-циклов в тропическом графе

def isAcceptedAxis (c : ClusterCandidate) (minPmi : Nat) : Bool :=
  decide (minPmi ≤ c.pmiScore) &&
  decide (c.errAfter < c.errBefore) &&
  decide (c.newCycles == 0)

-- Теорема 1 («НЕ БЕРЁМ»): если кластер не снижает ошибку (errBefore ≤ errAfter), он строго отвергается
theorem reject_useless_cluster (c : ClusterCandidate) (minPmi : Nat)
    (h_no_gain : c.errBefore ≤ c.errAfter) :
    isAcceptedAxis c minPmi = false := by
  unfold isAcceptedAxis
  have h_not_lt : ¬ (c.errAfter < c.errBefore) := by omega
  simp [h_not_lt]

-- Теорема 2 («НЕ БЕРЁМ»): если кластер вносит 2-цикл (0 < newCycles), он строго отвергается
theorem reject_cyclic_cluster (c : ClusterCandidate) (minPmi : Nat)
    (h_cycle : 0 < c.newCycles) :
    isAcceptedAxis c minPmi = false := by
  unfold isAcceptedAxis
  have h_ne : (c.newCycles == 0) = false := by
    cases h_eq : c.newCycles with
    | zero => omega
    | succ k => rfl
  simp [h_ne]

-- Теорема 3 («БЕРЁМ»): при высокой связности, снижении ошибки и 0 циклов ось принимается в ядро
theorem accept_valid_discovered_axis (c : ClusterCandidate) (minPmi : Nat)
    (h_pmi : minPmi ≤ c.pmiScore)
    (h_gain : c.errAfter < c.errBefore)
    (h_clean : c.newCycles = 0) :
    isAcceptedAxis c minPmi = true := by
  unfold isAcceptedAxis
  simp [h_pmi, h_gain, h_clean]

#check @reject_useless_cluster
#check @reject_cyclic_cluster
#check @accept_valid_discovered_axis
