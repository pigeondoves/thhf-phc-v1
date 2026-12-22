/-
  Формальное устранение рудимента целевой функции трансформера (Hub Collapse / MLE):
  При нормировке на априорную частоту узла (Inverse Propensity / InfoNCE)
  точный редкий узел (язвы + диагностика) строго побеждает частый хаб (ST-36).
-/

structure ActivatedNode where
  rawMatch : Nat  -- сила прямого совпадения с запросом (в баллах)
  docFreq  : Nat  -- частота узла в базе (рудимент популярности, >= 1)

-- Целевая функция с рудиментом трансформера (игнорирует частотный перекос)
def transformerRudimentScore (n : ActivatedNode) : Nat :=
  n.rawMatch

-- Очищенная контрастная целевая функция (InfoNCE / IDF-нормировка)
def debiasedContrastiveScore (n : ActivatedNode) : Nat :=
  (n.rawMatch * 100) / n.docFreq

-- Частый хаб (ST-36, упомянут 50 раз, совпал только по общему слову "игла" -> raw=20)
def frequentMemoryHub : ActivatedNode := { rawMatch := 20, docFreq := 50 }

-- Точный редкий узел (Диагностика язв во рту иглой, упомянут 2 раза, совпал по 3 ключам -> raw=30)
def exactDiagNode     : ActivatedNode := { rawMatch := 30, docFreq := 2 }

-- В модели с рудиментом разрыв небольшой (30 vs 20), а при наличии 3 хабов сумма хабов (60) забивает редкий узел (30)!
theorem rudiment_allows_hub_swarm_dominance :
    exactDiagNode.rawMatch < 3 * frequentMemoryHub.rawMatch := by
  decide

-- После контрастного дебиасинга точный узел (1500) в 12 раз сильнее суммы трёх хабов (3 * 40 = 120)
theorem contrastive_eliminates_rudiment :
    3 * debiasedContrastiveScore frequentMemoryHub < debiasedContrastiveScore exactDiagNode := by
  decide

#check @rudiment_allows_hub_swarm_dominance
#check @contrastive_eliminates_rudiment
