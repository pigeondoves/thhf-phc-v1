#!/usr/bin/env bash
set -e

REPO_NAME="thhf-phc-v1"
echo "=== [THHF-PHC-v1 AUTOMATED RELEASE PUBLISHER] ==="

# 1. Контрольная сборка и формальная верификация перед отправкой
make all

# 2. Публикация исходного кода и Lean 4 доказательств на GitHub
echo ""
echo "[1/2] Выгрузка на GitHub..."
if command -v gh &> /dev/null && gh auth status &> /dev/null; then
    gh repo create "$REPO_NAME" --public --source=. --remote=origin --push \
        --description "THHF-PHC v1.0: Proof-Carrying Non-Transformer AI in C + Lean 4 (9.3 MB, 0 GPU)" || git push -u origin main
    echo "[OK] GitHub: https://github.com(gh api user -q .login)/$REPO_NAME"
else
    echo "[!] GitHub CLI (gh) не авторизован. Выполните: gh auth login && ./publish_release.sh"
fi

# 3. Публикация единого бинарного контейнера и весов на Hugging Face Hub
echo ""
echo "[2/2] Выгрузка на Hugging Face Hub..."
if command -v huggingface-cli &> /dev/null && hf auth whoami &> /dev/null; then
    HF_USER=$(hf auth whoami | head -n 1)
    hf repo create "$REPO_NAME" --repo-type model --exist-ok
    hf upload "$HF_USER/$REPO_NAME" . . --repo-type model \
        --exclude ".git/*" --exclude "**/__pycache__/*" --exclude "anamnesis/*.md"
    echo "[OK] Hugging Face: https://huggingface.co"
else
    echo "[!] Hugging Face CLI не авторизован. Выполните: hf auth login && ./publish_release.sh"
fi
