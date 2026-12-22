/-
  СЕРТИФИКАТ ОТБОРА СКРЫТЫХ ОСЕЙ ЛИНШУ (ClusterSieve.lean):
  Принято («ТО»): 1 кластеров | Отсеяно («НЕ ТО»): 7 кластеров
-/

theorem sieve_accepts_cluster_0 : (decide (45 ≤ 96) && decide (775 < 1000) && decide (0 = 0)) = true := by decide

theorem sieve_rejects_cluster_1 : (decide (45 ≤ 97) && decide (1020 < 1000) && decide (1 = 0)) = false := by decide
theorem sieve_rejects_cluster_2 : (decide (45 ≤ 87) && decide (1020 < 1000) && decide (1 = 0)) = false := by decide
theorem sieve_rejects_cluster_3 : (decide (45 ≤ 90) && decide (1020 < 1000) && decide (1 = 0)) = false := by decide
theorem sieve_rejects_cluster_4 : (decide (45 ≤ 89) && decide (1020 < 1000) && decide (1 = 0)) = false := by decide
theorem sieve_rejects_cluster_5 : (decide (45 ≤ 95) && decide (1020 < 1000) && decide (1 = 0)) = false := by decide
theorem sieve_rejects_cluster_6 : (decide (45 ≤ 96) && decide (1020 < 1000) && decide (1 = 0)) = false := by decide
theorem sieve_rejects_cluster_7 : (decide (45 ≤ 97) && decide (1020 < 1000) && decide (1 = 0)) = false := by decide
