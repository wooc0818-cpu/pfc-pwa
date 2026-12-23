#!/bin/zsh
set -euo pipefail

cd "$(dirname "$0")/.."

echo "1) 최신 데이터 변경 여부 확인 및 암호화 빌드..."
OUT="$(python3 scripts/build.py --if-changed)"
echo "$OUT"
if echo "$OUT" | grep -q "^SKIP:"; then
  exit 0
fi

echo "2) 변경 사항 커밋..."
if git diff --quiet data.enc.json sw.js 2>/dev/null && [ -z "$(git status --porcelain data.enc.json sw.js)" ]; then
  echo "변경된 파일이 없습니다."
  exit 0
fi

STAMP="$(date '+%Y-%m-%d %H:%M')"
git add data.enc.json sw.js
git commit -m "update: 펀더멘털 점검 데이터 갱신 ($STAMP)"

echo "3) GitHub Pages 반영(push)..."
git push
echo "완료! 1~2분 뒤 스마트폰 PWA 앱을 새로 열면 최신 데이터가 반영됩니다."
