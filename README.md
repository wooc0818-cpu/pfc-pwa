# 보유종목 펀더멘털 점검 PWA

GitHub Pages에 올려 스마트폰 홈 화면에서 앱처럼(PWA) 열어보는 개인용 펀더멘털 점검 대시보드입니다.

- **보안**: 평문 데이터(`data.json`, `holdings.json`)는 저장소에 올라가지 않습니다. `scripts/build.py`가 `PBKDF2-HMAC-SHA256 (310,000회) + AES-256-CBC + HMAC-SHA256(Encrypt-then-MAC)`으로 암호화한 `data.enc.json`만 배포합니다.
- **오프라인 지원**: 서비스워커(`sw.js`)가 온라인일 때 최신 버전을 먼저 받고, 오프라인일 때는 직전 캐시를 보여줍니다.

## 1. 최초 1회 설정 (터미널에서 실행)

```bash
cd /Users/jeon-woocheol/pfc-pwa

# 1) 비밀번호를 입력해 암호화 데이터(data.enc.json) 생성
python3 scripts/build.py

# 2) Git 초기화 및 GitHub 저장소 생성·푸시 (wooc0818-cpu 계정)
git init -b main
git add .
git commit -m "init: 보유종목 펀더멘털 점검 PWA"
/Users/jeon-woocheol/.local/bin/gh repo create wooc0818-cpu/pfc-pwa --public --source=. --remote=origin --push
```

그다음 GitHub 저장소 **Settings → Pages → Build and deployment**:
- Source: **Deploy from a branch**
- Branch: **`main`** / **`/ (root)`** → **Save**

1~2분 뒤 `https://wooc0818-cpu.github.io/pfc-pwa/` 로 접속합니다.

## 2. 스마트폰 홈 화면에 앱으로 추가

- **아이폰 (Safari)**: 주소 접속 → 비밀번호 입력(기기 저장 체크 가능) → 하단 **공유(↑)** → **홈 화면에 추가**
- **안드로이드 (Chrome)**: 주소 접속 → 비밀번호 입력 → 우측 상단 **⋮** → **앱 설치** 또는 **홈 화면에 추가**

## 3. 매주 업데이트 방법

주간 점검으로 `~/.claude/scheduled-tasks/pfc-work/data.json`이 갱신된 뒤 아래 한 줄만 실행하면 됩니다.

```bash
zsh /Users/jeon-woocheol/pfc-pwa/scripts/deploy.sh
```
