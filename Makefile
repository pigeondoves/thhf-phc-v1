CC ?= gcc
CFLAGS = -O2 -fno-tree-vectorize -shared -fPIC
LEAN ?= $(shell which lean 2>/dev/null || echo ~/.elan/bin/lean)

.PHONY: all build verify test clean

all: build verify test

build:
	@echo "[BUILD] Компиляция нативных C-ядер THHF..."
	$(CC) $(CFLAGS) runtime_c/poincare.c -o weights/libpoincare.so -lm
	$(CC) $(CFLAGS) runtime_c/qi_sim.c -o weights/libqi_sim.so -lm
	$(CC) $(CFLAGS) runtime_c/phb_runtime.c -o weights/libphb_runtime.so -lm
	$(CC) $(CFLAGS) runtime_c/connectome_cnb.c -o weights/libcnb_runtime.so -lm
	$(CC) $(CFLAGS) runtime_c/tropical_forge.c weights/libqi_sim.so -o weights/libtropical_forge.so -Wl,-rpath,'$$ORIGIN' -lm
	@echo "[BUILD] Готово: 5 библиотек .so собраны."

verify:
	@echo "[VERIFY] Формальная проверка всех модулей Lean 4 в lean_core/..."
	@count=0; for f in lean_core/*.lean; do \
		$(LEAN) "$$f" >/dev/null || { echo "[FAIL] $$f"; exit 1; }; \
		count=$$((count+1)); \
	done; \
	echo "[VERIFY] PASS: все $$count модулей Lean 4 доказаны с нулём ошибок!"

test:
	@echo "[TEST] Сквозной прогон пятислойного расслоения (без трансформеров)..."
	@python3 tests/test_smoke.py

clean:
	rm -f weights/*.so
