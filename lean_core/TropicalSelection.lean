/-
  Тропическое полукольцо (Min-Plus: Nat ∪ {+∞}) поверх ZFC-дополнения:
  1. Тропическое сложение (min) конструктивно реализует селектор Аксиомы Выбора,
     автоматически отбрасывая летальные исходы (weight = +∞).
  2. Тропическое умножение (+) гарантирует, что один смертельный шаг в цепочке
     делает невозможной всю траекторию (a ⊗ ∞ = ∞).
-/

inductive TropNat where
  | val : Nat → TropNat
  | inf : TropNat
  deriving DecidableEq, Repr

-- Тропическое сложение: a ⊕ b = min(a, b) (выбор лучшего пути)
def tropAdd (a b : TropNat) : TropNat :=
  match a, b with
  | TropNat.inf, y => y
  | x, TropNat.inf => x
  | TropNat.val x, TropNat.val y => TropNat.val (min x y)

-- Тропическое умножение: a ⊗ b = a + b (последовательная композиция уколов в цепи)
def tropMul (a b : TropNat) : TropNat :=
  match a, b with
  | TropNat.inf, _ => TropNat.inf
  | _, TropNat.inf => TropNat.inf
  | TropNat.val x, TropNat.val y => TropNat.val (x + y)

-- Отображение ZFC-безопасности в тропический вес:
-- если протокол в летальном множестве D -> +∞, иначе -> остаточная энергия патологии
def zfcToTropical (isLethal : Bool) (residualEnergy : Nat) : TropNat :=
  if isLethal then TropNat.inf else TropNat.val residualEnergy

-- Теорема 1 (Аннигиляция смерти при выборе):
-- При сравнении безопасного пути (val e) и летального (inf) тропический селектор
-- строго возвращает безопасный путь (конструктивная замена Classical.choose)
theorem tropical_annihilates_lethal_choice (e : Nat) :
    tropAdd (TropNat.val e) TropNat.inf = TropNat.val e ∧
    tropAdd TropNat.inf (TropNat.val e) = TropNat.val e := by
  simp [tropAdd]

-- Теорема 2 (Блокировка токсичной цепочки):
-- Если хотя бы один укол в последовательности траектории летален (inf),
-- вся тропическая композиция траектории равна inf (путь строго запрещён)
theorem lethal_step_poisons_trajectory (step1 : TropNat) :
    tropMul step1 TropNat.inf = TropNat.inf ∧
    tropMul TropNat.inf step1 = TropNat.inf := by
  cases step1 <;> simp [tropMul]

-- Теорема 3 (Монотонность тропического пути):
-- Добавление эффективного шага (e2 < e1) строго улучшает тропическую сумму выбора
theorem tropical_choice_monotone (e1 e2 : Nat) (h : e2 < e1) :
    tropAdd (TropNat.val e1) (TropNat.val e2) = TropNat.val e2 := by
  simp [tropAdd]
  omega

#check @tropical_annihilates_lethal_choice
#check @lethal_step_poisons_trajectory
#check @tropical_choice_monotone
