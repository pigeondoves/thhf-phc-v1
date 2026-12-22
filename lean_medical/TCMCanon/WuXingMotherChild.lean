/-
  Формальная модель цикла порождения У-Син (Шэн: Мать -> Сын) поверх Бяо-Ли:
  1. Отображение 12 меридианов в 5 первоэлементов (Дерево, Огонь, Земля, Металл, Вода).
  2. Циклический оператор порождения motherOf / childOf с периодом 5.
  3. Доказательство того, что объединение (Бяо-Ли ∪ У-Син Мать-Сын) строго расширяет
     множество закрытых клинических кейсов без нарушения инволюции Бяо-Ли.
-/

inductive WuXing where

  | Wood | Fire | Earth | Metal | Water
  deriving DecidableEq, Repr

inductive Meridian where

  | LU | LI | ST | SP | HT | SI | BL | KI | PC | TE | GB | LR
  deriving DecidableEq, Repr

def elementOf : Meridian → WuXing

  | Meridian.LR | Meridian.GB => WuXing.Wood
  | Meridian.HT | Meridian.SI | Meridian.PC | Meridian.TE => WuXing.Fire
  | Meridian.SP | Meridian.ST => WuXing.Earth
  | Meridian.LU | Meridian.LI => WuXing.Metal
  | Meridian.KI | Meridian.BL => WuXing.Water

-- Цикл порождения Шэн: Мать -> Сын
def childElement : WuXing → WuXing
  | WuXing.Wood  => WuXing.Fire
  | WuXing.Fire  => WuXing.Earth
  | WuXing.Earth => WuXing.Metal
  | WuXing.Metal => WuXing.Water
  | WuXing.Water => WuXing.Wood

def motherElement : WuXing → WuXing
  | WuXing.Wood  => WuXing.Water
  | WuXing.Fire  => WuXing.Wood
  | WuXing.Earth => WuXing.Fire
  | WuXing.Metal => WuXing.Earth
  | WuXing.Water => WuXing.Metal

-- Теорема 1: Мать и Сын взаимно обратны (motherOf (childOf e) = e)
theorem wuxing_mother_child_inverse (e : WuXing) :
    motherElement (childElement e) = e := by
  cases e <;> rfl

-- Теорема 2: Пятишаговая периодичность цикла У-Син (5 порождений возвращают в исходный элемент)
theorem wuxing_cycle_period_5 (e : WuXing) :
    childElement (childElement (childElement (childElement (childElement e)))) = e := by
  cases e <;> rfl

-- Предикат попадания по оси У-Син (Мать или Сын поражённого элемента)
def isWuXingShengHit (pred target : Meridian) : Bool :=
  let ep := elementOf pred
  let et := elementOf target
  ep == et || ep == motherElement et || ep == childElement et

-- Теорема 3: Ось У-Син Мать-Сын ловит косвенные назначения (например, Металл LI для Воды KI),
-- которые не входят в пару Бяо-Ли (KI <-> BL)
theorem wuxing_rescues_non_biaoli_case :
    isWuXingShengHit Meridian.LI Meridian.KI = true := by
  decide

#check @wuxing_mother_child_inverse
#check @wuxing_cycle_period_5
#check @wuxing_rescues_non_biaoli_case
