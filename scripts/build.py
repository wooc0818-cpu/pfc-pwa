#!/usr/bin/env python3
"""
보유종목 펀더멘털 점검 PWA 암호화 빌드 스크립트.
- 입력: ~/.claude/scheduled-tasks/pfc-work/data.json
        (선택) ~/Library/Application Support/Übersicht/widgets/my-dashboard/pfc-app/holdings.json
- 출력: data.enc.json (PBKDF2-HMAC-SHA256 310,000회 + AES-256-CBC + HMAC-SHA256 Encrypt-then-MAC)
- 평문 금융 데이터는 저장소 폴더에 남기지 않습니다.
"""
from __future__ import annotations
import argparse
import base64
import datetime
import getpass
import gzip
import hashlib
import hmac
import json
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DATA = Path.home() / ".claude/scheduled-tasks/pfc-work/data.json"
DEFAULT_HOLDINGS = Path.home() / "Library/Application Support/Übersicht/widgets/my-dashboard/pfc-app/holdings.json"
DEFAULT_PASS_FILE = Path.home() / ".config/pfc-pwa/pass"
OUT_FILE = ROOT / "data.enc.json"
HASH_FILE = ROOT / ".last-build-hash"
SW_FILE = ROOT / "sw.js"

ITERATIONS = 310_000


def encrypt_payload(payload_bytes: bytes, passphrase: str) -> dict:
    gz_bytes = gzip.compress(payload_bytes, compresslevel=9)
    salt = os.urandom(16)
    iv = os.urandom(16)
    dk = hashlib.pbkdf2_hmac("sha256", passphrase.encode("utf-8"), salt, ITERATIONS, dklen=64)
    aes_key, mac_key = dk[:32], dk[32:]

    proc = subprocess.run(
        ["/usr/bin/openssl", "enc", "-aes-256-cbc", "-K", aes_key.hex(), "-iv", iv.hex()],
        input=gz_bytes,
        capture_output=True,
        check=True,
    )
    ct = proc.stdout
    mac = hmac.new(mac_key, salt + iv + ct, hashlib.sha256).digest()

    return {
        "v": 1,
        "alg": "PBKDF2-SHA256+AES-256-CBC+HMAC-SHA256",
        "iter": ITERATIONS,
        "gz": True,
        "salt": base64.b64encode(salt).decode("ascii"),
        "iv": base64.b64encode(iv).decode("ascii"),
        "mac": base64.b64encode(mac).decode("ascii"),
        "ct": base64.b64encode(ct).decode("ascii"),
        "built_at": datetime.datetime.now().strftime("%Y-%m-%d %H:%M"),
    }


def read_passphrase(pass_env: str | None, pass_file: Path | None) -> str:
    if pass_env:
        pw = os.environ.get(pass_env, "")
        if not pw:
            sys.exit(f"오류: 환경변수 {pass_env}가 비어 있습니다.")
        return pw
    if pass_file and pass_file.exists():
        pw = pass_file.read_text(encoding="utf-8").strip()
        if len(pw) < 6:
            sys.exit(f"오류: 비밀번호 파일({pass_file})의 값이 6자 미만입니다.")
        return pw
    if not sys.stdin.isatty():
        sys.exit(
            f"오류: 비대화형 실행에서는 비밀번호 파일({DEFAULT_PASS_FILE})이 필요합니다.\n"
            f"터미널에서 1회 설정: mkdir -p ~/.config/pfc-pwa && chmod 700 ~/.config/pfc-pwa && "
            f"read -s 'PW?비밀번호: ' && print -r -- \"$PW\" > ~/.config/pfc-pwa/pass && chmod 600 ~/.config/pfc-pwa/pass"
        )
    first_time = not OUT_FILE.exists()
    pw = getpass.getpass("PWA 잠금 비밀번호 입력: ")
    if len(pw) < 6:
        sys.exit("오류: 비밀번호는 6자 이상으로 입력해 주세요.")
    if first_time:
        pw2 = getpass.getpass("비밀번호 다시 입력(확인): ")
        if pw != pw2:
            sys.exit("오류: 두 비밀번호가 일치하지 않습니다.")
    return pw


def bump_sw_cache() -> None:
    if not SW_FILE.exists():
        return
    stamp = datetime.datetime.now().strftime("%Y%m%d%H%M%S")
    txt = SW_FILE.read_text(encoding="utf-8")
    new_txt = re.sub(r"const CACHE = 'pfc-pwa-[^']+';", f"const CACHE = 'pfc-pwa-{stamp}';", txt, count=1)
    SW_FILE.write_text(new_txt, encoding="utf-8")


def main() -> None:
    ap = argparse.ArgumentParser(description="보유종목 펀더멘털 점검 PWA 암호화 빌드")
    ap.add_argument("--data", type=Path, default=DEFAULT_DATA, help="원본 data.json 경로")
    ap.add_argument("--holdings", type=Path, default=DEFAULT_HOLDINGS, help="선택 holdings.json 경로")
    ap.add_argument("--out", type=Path, default=OUT_FILE, help="출력 암호화 파일 경로")
    ap.add_argument("--pass-env", default=None, help="비밀번호를 읽을 환경변수명 (생략 시 비밀번호 파일 또는 직접 입력)")
    ap.add_argument("--pass-file", type=Path, default=DEFAULT_PASS_FILE, help="로컬 전용 비밀번호 파일 경로 (chmod 600)")
    ap.add_argument("--if-changed", action="store_true", help="이전 빌드와 데이터 해시가 같으면 건너뜀")
    ap.add_argument("--no-sw-bump", action="store_true", help="sw.js 캐시 버전 갱신 건너뛰기")
    args = ap.parse_args()

    if not args.data.exists():
        sys.exit(f"오류: data.json을 찾지 못했습니다: {args.data}")

    d = json.loads(args.data.read_text(encoding="utf-8"))
    h = None
    try:
        if args.holdings and args.holdings.exists():
            h = json.loads(args.holdings.read_text(encoding="utf-8"))
    except PermissionError:
        print("안내: holdings.json 접근 권한이 없어 data.json만으로 빌드합니다.", file=sys.stderr)
    except Exception as e:
        print(f"안내: holdings.json 읽기 생략 ({e})", file=sys.stderr)

    payload = json.dumps({"d": d, "H": h}, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    payload_hash = hashlib.sha256(payload).hexdigest()
    if args.if_changed and args.out.exists() and HASH_FILE.exists():
        if HASH_FILE.read_text(encoding="utf-8").strip() == payload_hash:
            print("SKIP: 이전 빌드와 데이터가 동일합니다.")
            return

    pw = read_passphrase(args.pass_env, args.pass_file)
    enc = encrypt_payload(payload, pw)

    args.out.write_text(json.dumps(enc, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    if args.out.resolve() == OUT_FILE.resolve():
        HASH_FILE.write_text(payload_hash + "\n", encoding="utf-8")
        if not args.no_sw_bump:
            bump_sw_cache()

    print(
        f"암호화 완료: {args.out} ({args.out.stat().st_size:,} bytes, "
        f"원본 {len(payload):,} bytes → 압축·암호화, 종목 {len(d.get('companies', []))}곳, "
        f"holdings={'포함' if h else '미포함'})"
    )


if __name__ == "__main__":
    main()
