/-
  Формальная модель трёх расширений (Этап III):
  1. Цикл угнетения У-Син Кэ (克) + Чудесные сосуды (奇经八脉)
  2. Суточные 2-часовые окна Цзы-У Лю-Чжу (Ши-чэнь: hour / 2 < 12)
  3. Безусловная защита дистальных портов (isDistal = true -> sat = 0 при любом BMI)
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

-- Цикл угнетения Кэ (克): Wood -> Earth -> Water -> Fire -> Metal -> Wood
def controlsElement : WuXing → WuXing
  | WuXing.Wood  => WuXing.Earth
  | WuXing.Earth => WuXing.Water
  | WuXing.Water => WuXing.Fire
  | WuXing.Fire  => WuXing.Metal
  | WuXing.Metal => WuXing.Wood

-- Пары Чудесных сосудов (Ба Май Цзяо Хуэй Сюэ: SP<->PC, LU<->KI, SI<->BL, TE<->GB)
def isExtraordinaryPair (m1 m2 : Meridian) : Bool :=
  (m1 == Meridian.SP && m2 == Meridian.PC) || (m1 == Meridian.PC && m2 == Meridian.SP) ||
  (m1 == Meridian.LU && m2 == Meridian.KI) || (m1 == Meridian.KI && m2 == Meridian.LU) ||
  (m1 == Meridian.SI && m2 == Meridian.BL) || (m1 == Meridian.BL && m2 == Meridian.SI) ||
  (m1 == Meridian.TE && m2 == Meridian.GB) || (m1 == Meridian.GB && m2 == Meridian.TE)

def isFullCanonHit (pred target : Meridian) : Bool :=
  let ep := elementOf pred
  let et := elementOf target
  ep == et || controlsElement ep == et || controlsElement et == ep || isExtraordinaryPair pred target

-- Теорема 1: Цикл Кэ и Чудесные сосуды закрывают перекрёстные случаи (напр. Дерево LR -> Земля SP и SP <-> PC)
theorem ke_and_extraordinary_rescue_residuals :
    isFullCanonHit Meridian.LR Meridian.SP = true ∧
    isFullCanonHit Meridian.SP Meridian.PC = true := by
  decide

-- Теорема 2: Суточное окно Цзы-У Лю-Чжу (индекс стражи Ши-чэнь строго в [0..11] для любого часа < 24)
def shichenIndex (hour24 : Nat) : Nat :=
  hour24 / 2

theorem circadian_shichen_bounded (hour24 : Nat) (h_valid : hour24 < 24) :
    shichenIndex hour24 < 12 := by
  unfold shichenIndex
  omega

-- Теорема 3: Безусловный дистальный барьер (не зависит от флага highBmi)
def calcSatBonus (isDistal highBmi : Bool) (rawSat : Nat) : Nat :=
  if isDistal then 0 else if highBmi then rawSat else 0

theorem distal_always_zero_sat (highBmi : Bool) (rawSat : Nat) :
    calcSatBonus true highBmi rawSat = 0 := by
  unfold calcSatBonus
  rfl

#check @ke_and_extraordinary_rescue_residuals
#check @circadian_shichen_bounded
#check @distal_always_zero_sat
