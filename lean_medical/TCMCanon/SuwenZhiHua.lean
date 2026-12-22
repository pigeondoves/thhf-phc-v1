/-
  Аксиоматизация Сувэнь (гл. 5, 16, 67) и Линшу (гл. 44):
  1. Закон Шэн-Кэ Чжи-Хуа (生克制化): при смешанном синдроме (пустота корня + избыток симптома)
     протокол обязан сочетать тонизацию (Бу+) и дренаж (Се-).
  2. Суточная противофаза Цзы-У Лю-Чжу: противофазная стража (peak + 6 mod 12) не совпадает с пиком.
  3. Сопряжение Сердце–Почки (Шуй-Хо Цзи-Цзи 水火既济): баланс Огня и Воды.
-/

structure MixedSyndrome where
  hasRootDeficiency : Bool  -- пустота корня (требует Бу+)
  hasBranchExcess   : Bool  -- избыток симптома (требует Се-)

structure PolarityPlan where
  hasTonify : Bool  -- есть ли в цепи хотя бы один шаг Бу+
  hasDrain  : Bool  -- есть ли в цепи хотя бы один шаг Се-

-- Аксиома Чжи-Хуа (Сувэнь, гл. 67): согласие плана с характером синдрома
def satisfiesZhiHua (s : MixedSyndrome) (p : PolarityPlan) : Bool :=
  (!s.hasRootDeficiency || p.hasTonify) &&
  (!s.hasBranchExcess || p.hasDrain)

-- Теорема 1: Односторонний дренаж (только Се-, без Бу+) при смешанном синдроме нарушает Чжи-Хуа
theorem pure_drain_violates_zhihua_on_mixed :
    satisfiesZhiHua
      { hasRootDeficiency := true, hasBranchExcess := true }
      { hasTonify := false, hasDrain := true } = false := by
  decide

-- Теорема 2: Комбинированный план (Бу+ и Се-) строго удовлетворяет Чжи-Хуа на любом синдроме
theorem balanced_plan_satisfies_zhihua (s : MixedSyndrome) :
    satisfiesZhiHua s { hasTonify := true, hasDrain := true } = true := by
  cases s with
  | mk r b => cases r <;> cases b <;> rfl

-- Аксиома суточной противофазы (Пик канала vs Противофаза +6 страж по модулю 12)
def oppositeShichen (peak : Nat) : Nat :=
  (peak + 6) % 12

-- Теорема 3: Противофазная стража всегда строго отлична от пика активности канала (peak < 12)
theorem opposite_shichen_never_equals_peak (peak : Nat) (h : peak < 12) :
    oppositeShichen peak ≠ peak := by
  unfold oppositeShichen
  omega

#check @pure_drain_violates_zhihua_on_mixed
#check @balanced_plan_satisfies_zhihua
#check @opposite_shichen_never_equals_peak
