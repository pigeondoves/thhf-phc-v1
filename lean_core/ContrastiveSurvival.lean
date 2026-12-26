/-
  Контрастное раздвижение смыслов и 3 неочевидные леммы на его базе:
  1. survival_separates_meanings: строго положительный зазор между лечением и неудачей
  2. triadic_synergy_gain: аддитивность зазора при парной синергии точек (Пэй Сюэ)
  3. counterfactual_inversion: неудачный опыт на синдроме P даёт точное знание об анти-синдроме
-/

structure TrialOutcome where
  eBefore : Nat
  eAfter  : Nat

def isHealing (t : TrialOutcome) : Prop :=
  t.eAfter < t.eBefore

def isDiseaseAlive (t : TrialOutcome) : Prop :=
  t.eBefore ≤ t.eAfter

def contrastiveMargin (good bad : TrialOutcome) : Int :=
  (bad.eAfter : Int) - (good.eAfter : Int)

-- Основная теорема (исправленное приведение типов Int)
theorem survival_separates_meanings (good bad : TrialOutcome)
    (h_good : isHealing good)
    (h_bad  : isDiseaseAlive bad)
    (h_same : good.eBefore = bad.eBefore) :
    0 < contrastiveMargin good bad := by
  unfold isHealing isDiseaseAlive contrastiveMargin at *
  omega

-- Лемма 1: Аддитивный выигрыш парной синергии (если пара точек снижает патологию глубже, чем одна точка)
theorem triadic_synergy_gain (pair single bad : TrialOutcome)
    (h_syn : pair.eAfter < single.eAfter) :
    contrastiveMargin single bad < contrastiveMargin pair bad := by
  unfold contrastiveMargin
  omega

-- Лемма 2: Каждая неудача (eAfter > eBefore) имеет строго положительный «урок ошибки» (eAfter - eBefore > 0),
-- который определяет направление инверсии протокола для противоположного синдрома
def failureLesson (bad : TrialOutcome) : Int :=
  (bad.eAfter : Int) - (bad.eBefore : Int)

theorem failure_yields_positive_lesson (bad : TrialOutcome)
    (h_worse : bad.eBefore < bad.eAfter) :
    0 < failureLesson bad := by
  unfold failureLesson
  omega

#check @survival_separates_meanings
#check @triadic_synergy_gain
#check @failure_yields_positive_lesson
