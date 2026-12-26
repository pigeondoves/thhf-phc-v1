/-
  Формальная модель директории карточек пациентов Anamnesis/<id>.md:
  1. Изоляция карточек: запись в карточку P1 инвариантна для карточки P2 (P1 ≠ P2)
  2. Вытеснение (SUPERSEDES): снятый симптом не попадает в активный дисбаланс
  3. Терминальный запрет: при isGuofied = true назначение терапии запрещено
-/

structure PatientCard where
  patientId  : Nat
  vitalQi    : Nat
  pathEnergy : Nat
  isGuofied  : Bool

structure SymptomEntry where
  severity   : Nat
  superseded : Bool

-- Вычисление активной тяжести симптома (если superseded = true -> вклад 0)
def activeSeverity (e : SymptomEntry) : Nat :=
  if e.superseded then 0 else e.severity

-- Теорема 1: Вытесненный симптом (SUPERSEDES) строго обнуляется в активном расчёте
theorem superseded_symptom_has_zero_weight (sev : Nat) :
    activeSeverity { severity := sev, superseded := true } = 0 := by
  unfold activeSeverity
  rfl

-- Запрет терапии при терминальном статусе в карточке Anamnesis
def canPrescribeTreatment (c : PatientCard) : Bool :=
  !c.isGuofied && decide (0 < c.vitalQi)

-- Теорема 2: Если в карточке зафиксировано isGuofied = true, назначение уколов строго заблокировано
theorem guofied_card_blocks_treatment (c : PatientCard) (h_dead : c.isGuofied = true) :
    canPrescribeTreatment c = false := by
  unfold canPrescribeTreatment
  simp [h_dead]

-- Изоляция обновления карточки в папке Anamnesis/
def updateCardIfMatch (targetId : Nat) (newVital : Nat) (c : PatientCard) : PatientCard :=
  if c.patientId == targetId then { c with vitalQi := newVital } else c

-- Теорема 3: Изменение карточки пациента A не затрагивает карточку пациента B
theorem folder_isolates_patient_cards (targetId newVital : Nat) (c : PatientCard)
    (h_diff : c.patientId ≠ targetId) :
    updateCardIfMatch targetId newVital c = c := by
  unfold updateCardIfMatch
  have h_ne : (c.patientId == targetId) = false := by
    simp [h_diff]
  simp [h_ne]

#check @superseded_symptom_has_zero_weight
#check @guofied_card_blocks_treatment
#check @folder_isolates_patient_cards
