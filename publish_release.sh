#!/usr/bin/env bash
set -e
echo "=== [THHF-PHC-v1 RELEASE PUBLISHER (GitHub + Hugging Face)] ==="
make all
echo "[1/2] Для публикации кода на GitHub выполните:"
echo "  git init && git add . && git commit -m 'Release THHF-PHC-v1 (57 Lean 4 verified modules)'"
echo "  gh repo create thhf-phc-v1 --public --source=. --push"
echo ""
echo "[2/2] Для выгрузки бинарных весов и Model Card на Hugging Face Hub выполните:"
echo "  huggingface-cli login"
echo "  huggingface-cli repo create thhf-phc-v1 --type model || true"
echo "  huggingface-cli upload thhf-phc-v1 . . --repo-type model"
