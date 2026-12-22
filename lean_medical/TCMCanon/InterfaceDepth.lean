/-
  Формальная верификация физики слойной глубины (Zc013: 经络的层深与界面判据):
  1. Учёт толщины подкожно-жирового слоя (BMI-SAT) при расчёте глубины фасциального интерфейса
  2. Пороговый резонанс: попадание в фасциальный интерфейс открывает канал, недокол даёт 0
  3. Перекол (needleDepth > maxSafeDepth) аннигилируется в тропический барьер (+∞)
-/

structure MeridianInterface where
  baseFasciaMm : Nat  -- базовая глубина фасции из depth_paths.json (в 0.1 мм)
  satBmiMm     : Nat  -- поправка на подкожно-жировой слой SAT / лишний вес (в 0.1 мм)
  maxSafeMm    : Nat  -- анатомический предел безопасной глубины (в 0.1 мм)
  h_valid_geom : baseFasciaMm + satBmiMm ≤ maxSafeMm

def effectiveDepth (m : MeridianInterface) : Nat :=
  m.baseFasciaMm + m.satBmiMm

-- Проводимость порта (в промилле 0..1000) в зависимости от глубины укола needleMm
def portConductance (m : MeridianInterface) (needleMm : Nat) : Nat :=
  if needleMm < effectiveDepth m then
    0     -- недокол: игла осталась в подкожной клетчатке, фасциальный порт закрыт
  else if needleMm ≤ m.maxSafeMm then
    1000  -- точное попадание в фасциальный интерфейс канала
  else
    0     -- перекол: выход за безопасный слой (в тропике -> +∞)

-- Теорема 1: Лишний вес (satBmiMm > 0) строго увеличивает требуемую глубину интерфейса
theorem bmi_increases_interface_depth (m : MeridianInterface) (h_obese : 0 < m.satBmiMm) :
    m.baseFasciaMm < effectiveDepth m := by
  unfold effectiveDepth
  omega

-- Теорема 2: Стандартный укол без поправки на лишний вес (needle = baseFasciaMm)
-- при наличии SAT-слоя (satBmiMm > 0) даёт нулевую проводимость (порт остаётся закрытым!)
theorem standard_depth_fails_on_high_bmi (m : MeridianInterface) (h_obese : 0 < m.satBmiMm) :
    portConductance m m.baseFasciaMm = 0 := by
  unfold portConductance effectiveDepth
  have h_lt : m.baseFasciaMm < m.baseFasciaMm + m.satBmiMm := by omega
  simp [h_lt]

-- Теорема 3: Укол с учётом поправки BMI-SAT (needle = effectiveDepth m) гарантированно открывает порт (1000)
theorem adapted_depth_opens_port (m : MeridianInterface) :
    portConductance m (effectiveDepth m) = 1000 := by
  unfold portConductance
  have h1 : ¬ (effectiveDepth m < effectiveDepth m) := Nat.lt_irrefl _
  have h2 : effectiveDepth m ≤ m.maxSafeMm := m.h_valid_geom
  simp [h1, h2]

#check @bmi_increases_interface_depth
#check @standard_depth_fails_on_high_bmi
#check @adapted_depth_opens_port
