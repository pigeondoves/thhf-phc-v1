/-
  Формальная модель «Виртуального пациента-Тамагочи» (Ports-Channels-Extrema):
  1. У пациента есть запас Жизненной Ци (vitalQi) и энергия патологии (pathEnergy).
  2. Если пациента не поддерживать или перегрузить токсичными уколами,
     vitalQi падает до 0 или pathEnergy пробивает летальный порог -> "сгуфился" (isGuofied).
  3. Порт (точка акупунктуры) меняет проводимость канала пропорционально глубине интерфейса.
-/

structure PatientVitalState where
  vitalQi    : Nat  -- запас жизненной Ци (0..1000, 0 = смерть от истощения)
  pathEnergy : Nat  -- энергия патологического застоя/жара (0..1000, >= 1000 = смерть от кризиса)

def isGuofied (s : PatientVitalState) : Bool :=
  s.vitalQi == 0 || s.pathEnergy >= 1000

-- Естественный тик времени без подпитки (метаболическое истощение vitalQi на decay)
def timeTickDecay (s : PatientVitalState) (decay : Nat) : PatientVitalState :=
  { vitalQi := s.vitalQi - decay, pathEnergy := s.pathEnergy + (decay / 2) }

-- Теорема 1: Если пациента не кормить/не поддерживать (decay >= vitalQi), он гарантированно сгуфится
theorem neglect_causes_guofied (s : PatientVitalState) (decay : Nat)
    (h_neglect : s.vitalQi ≤ decay) :
    isGuofied (timeTickDecay s decay) = true := by
  unfold isGuofied timeTickDecay
  have h0 : s.vitalQi - decay = 0 := Nat.sub_eq_zero_of_le h_neglect
  simp [h0]

-- Теорема 2: Портальное воздействие (Бу+ поднимает vitalQi, Се- сбрасывает pathEnergy)
-- удерживает пациента в живой зоне (isGuofied = false)
def portIntervention (s : PatientVitalState) (boostQi dropPath : Nat) : PatientVitalState :=
  { vitalQi := s.vitalQi + boostQi, pathEnergy := s.pathEnergy - dropPath }

theorem valid_port_keeps_alive (s : PatientVitalState) (boostQi dropPath : Nat)
    (h_alive_qi : 0 < s.vitalQi + boostQi)
    (h_safe_path : s.pathEnergy - dropPath < 1000) :
    isGuofied (portIntervention s boostQi dropPath) = false := by
  unfold isGuofied portIntervention
  have h1 : (s.vitalQi + boostQi == 0) = false := by
    cases h_eq : s.vitalQi + boostQi with
    | zero => omega
    | succ k => rfl
  have h2 : (s.pathEnergy - dropPath >= 1000) = false := by
    simp; omega
  simp [h1, h2]

#check @neglect_causes_guofied
#check @valid_port_keeps_alive
