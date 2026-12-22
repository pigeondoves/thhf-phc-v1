/-
  АВТОМАТИЧЕСКИ СГЕНЕРИРОВАННЫЙ МОДУЛЬ ТРАКТАТА: ShanghanLiujing
  Источник: 01_shanghan_sun.md | Проиндексировано фрагментов: 612
  Принято осей («ТО»): 2 | Отсеяно шума («НЕ ТО»): 4
-/

theorem shanghanliujing_corpus_indexed_nonempty :
    0 < 612 := by
  decide

-- Принятая ось #0: 芍药 · 阳明 · 人参 · 少阳 · 大枣 · 半表半
theorem shanghanliujing_accept_axis_0 : (decide (40 ≤ 91) && decide (920 < 1000) && decide (0 = 0)) = true := by decide
-- Принятая ось #3: 枝汤 · 怕冷 · 恶寒 · 汗出 · 身疼痛 · 无汗
theorem shanghanliujing_accept_axis_3 : (decide (40 ≤ 83) && decide (880 < 1000) && decide (0 = 0)) = true := by decide

-- Отсеянный шум #1: 张仲景 · 如果是 · 我们用 · 胃里面 · 淋巴系 · 在里面
theorem shanghanliujing_reject_noise_1 : (decide (40 ≤ 91) && decide (1015 < 1000) && decide (1 = 0)) = false := by decide
-- Отсеянный шум #2: 咽中干 · 小便不 · 主之 · 桃核承 · 栀子豉 · 太阳
theorem shanghanliujing_reject_noise_2 : (decide (40 ≤ 85) && decide (1015 < 1000) && decide (1 = 0)) = false := by decide
-- Отсеянный шум #4: 就代表 · 本来是 · 下去 · 还有一 · 所以不 · 掉了
theorem shanghanliujing_reject_noise_4 : (decide (40 ≤ 89) && decide (1015 < 1000) && decide (1 = 0)) = false := by decide
-- Отсеянный шум #5: 两切 · 桂枝三 · 大枣十 · 去滓 · 生姜三 · 二枚劈
theorem shanghanliujing_reject_noise_5 : (decide (40 ≤ 97) && decide (1015 < 1000) && decide (1 = 0)) = false := by decide
