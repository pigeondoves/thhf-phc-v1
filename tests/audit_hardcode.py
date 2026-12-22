#!/usr/bin/env python3
import os
import re
import ast
import glob, sys
sys.path.insert(0, os.path.join(os.path.abspath(os.path.join(os.path.join(os.path.dirname(__file__), ".."), "..")), 'python_api'))
from i18n_bundle import L

ROOT = os.path.abspath(os.path.join(os.path.join(os.path.dirname(__file__), ".."), ".."))
py_files = sorted(glob.glob(os.path.join(ROOT, "python_api/*.py")))
c_files = sorted(glob.glob(os.path.join(ROOT, "runtime_c/*.c")))

ALLOWED_NUMS = {0, 1, 2, -1, 0.0, 1.0, 2.0, -1.0}
ALLOWED_CH = {"LU", "LI", "ST", "SP", "HT", "SI", "BL", "KI", "PC", "TE", "GB", "LR", "GV", "CV"}

findings = {
    "AST_WORD_LIST": [],
    "BYTECODE_CONST": [],
    "MAGIC_NUMBER": [],
    "HARDCODED_PATH": [],
}

def walk_code_consts(code_obj, fname):
    for c in code_obj.co_consts:
        if isinstance(c, tuple) and len(c) >= 3:
            str_items = [x for x in c if isinstance(x, str)]
            if len(str_items) >= 3 and set(str_items) != set(code_obj.co_names) and not all(s in ALLOWED_CH or re.fullmatch(r"[A-Z]{2}\d*", s) or s.isidentifier() for s in str_items):
                findings["BYTECODE_CONST"].append((fname, code_obj.co_firstlineno, f"co_consts tuple len={len(str_items)}: {str_items[:4]}"))
        elif hasattr(c, "co_consts"):
            walk_code_consts(c, fname)

for fp in py_files:
    fname = os.path.basename(fp)
    src = open(fp, encoding="utf-8").read()
    tree = ast.parse(src, filename=fname)

    # 1. Инспекция байткода (co_consts) на скрытые кортежи констант
    code_obj = compile(tree, fname, "exec")
    walk_code_consts(code_obj, fname)

    # 2. Глубокий AST-анализ (словари, пути и магические числа PLR2004)
    for node in ast.walk(tree):
        if isinstance(node, (ast.List, ast.Tuple, ast.Set)):
            str_elts = [e.value for e in node.elts if isinstance(e, ast.Constant) and isinstance(e.value, str)]
            if len(str_elts) >= 3 and not all(s in ALLOWED_CH or re.fullmatch(r"[A-Z]{2}\d*", s) for s in str_elts):
                findings["AST_WORD_LIST"].append((fname, node.lineno, f"len={len(str_elts)}: {str_elts[:4]}"))

        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            if "/root/" in node.value or "/tmp/" in node.value:
                findings["HARDCODED_PATH"].append((fname, node.lineno, repr(node.value)))

        # Детектор магических чисел в сравнениях (if x < 500, x > 0.45 и т.д.)
        if isinstance(node, ast.Compare):
            for comp in [node.left] + node.comparators:
                if isinstance(comp, ast.Constant) and isinstance(comp.value, (int, float)) and not isinstance(comp.value, bool):
                    if comp.value not in ALLOWED_NUMS:
                        findings["MAGIC_NUMBER"].append((fname, node.lineno, L("AUDIT_MAGIC_NUM", val=comp.value)))

# 3. Сканирование C-исходников на жёстко вшитые пути
for fp in c_files:
    fname = os.path.basename(fp)
    for idx, line in enumerate(open(fp, encoding="utf-8"), 1):
        if '"/root/' in line or '"/tmp/' in line:
            findings["HARDCODED_PATH"].append((fname, idx, line.strip()[:90]))

total = sum(len(v) for v in findings.values())
print(L("AUDIT_HEADER", total=total))
for cat, items in findings.items():
    print(f"\n[{cat}: {len(items)}]")
    for fn, line, desc in items[:15]:
        print(f"  • {fn}:{line} -> {desc}")
    if len(items) > 15:
        print(L("AUDIT_MORE", count=len(items) - 15))
