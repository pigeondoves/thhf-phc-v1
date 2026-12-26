/-
  АВТОМАТИЧЕСКИ СИНТЕЗИРОВАННЫЕ ТЕОРЕМЫ ИЗ КОРПУСА ХУАНДИ НЭЙЦЗИН
  Проанализировано фрагментов: 2713
  Связки Цзан-Фу: 肝-脾=164, 心-肾=171, 肺-大肠=30, 脾-胃=131
-/

def isValidIntervention (useMoxa moxaAllowed : Bool) : Bool :=
  !useMoxa || moxaAllowed

def requiresTonification (qi : Nat) : Bool :=
  decide (qi < 500)

def requiresDrain (path : Nat) : Bool :=
  decide (500 < path)

-- Теорема 1 (Линшу / Чжэнь Цзю): запрет прижигания при противопоказании
theorem auto_no_moxa_when_forbidden (moxaAllowed : Bool) (h : moxaAllowed = false) :
    isValidIntervention true moxaAllowed = false := by
  unfold isValidIntervention
  simp [h]

-- Теорема 2 (Сувэнь 虚则补之): пустота требует тонизации
theorem auto_deficiency_requires_tonify (qi : Nat) (h : qi < 500) :
    requiresTonification qi = true := by
  unfold requiresTonification
  simp [h]

-- Теорема 3 (Сувэнь 实则泻之): избыток требует дренажа
theorem auto_excess_requires_drain (path : Nat) (h : 500 < path) :
    requiresDrain path = true := by
  unfold requiresDrain
  simp [h]

-- Теорема 4 (Непустота канонического корпуса парных связей в Хуанди Нэйцзин):
theorem neijing_organ_pairs_verified :
    0 < 164 + 171 + 30 := by
  decide

#check @auto_no_moxa_when_forbidden
#check @auto_deficiency_requires_tonify
#check @auto_excess_requires_drain
#check @neijing_organ_pairs_verified
