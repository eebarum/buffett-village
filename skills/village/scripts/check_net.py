#!/usr/bin/env python3
"""공시와 주가 사이트에 닿는지, 새 버전이 나왔는지 본다. 분석을 시작하기 전에 한 번 돌린다.
  python3 check_net.py US      (KR, HK, CN도 된다)
첫 줄: OK, 또는 BLOCKED 막힌 곳 목록. 새 버전이 있으면 둘째 줄에 NEW 새버전 지금버전.
새 버전은 번호만 읽는다. 내려받거나 고치지 않는다. 확인하지 못하면 아무 말도 하지 않는다.
  python3 check_net.py --self-test     VERSION이 plugin.json과 같은지(새 버전을 올리기 전에 돌린다)"""
import concurrent.futures as cf, json, os, pathlib, subprocess, sys, tempfile

VERSION = "0.22.3"  # .claude-plugin/plugin.json과 늘 같게
REPO = "https://github.com/eebarum/buffett-village"

P = {"US": ["https://data.sec.gov/submissions/CIK0000021344.json"], "KR": ["https://opendart.fss.or.kr/", "https://dart.fss.or.kr/"], "HK": ["https://datacenter.eastmoney.com/"], "CN": ["https://datacenter.eastmoney.com/"]}
Y = "https://query1.finance.yahoo.com/v8/finance/chart/KO?range=5d&interval=1d"


def reach(u):
    """사이트가 답하면 된다(403·404도 그 사이트의 답이면 닿은 것이다). 막는 쪽은 연결을 끊거나 x-deny-reason 같은 머리글을 붙인다."""
    for _ in range(2):
        p = subprocess.run(["curl", "-sS", "-m", "12", "-D", "-", "-o", "/dev/null", "-A", "buffett-village research contact@example.com", u], capture_output=True, text=True)
        h = p.stdout.lower()
        if p.returncode == 0 and "x-deny-reason" not in h and "blocked-by-allowlist" not in h and "http/" in h: return True
    return False


num = lambda v: tuple(int(x) for x in v.split("."))


def newest():
    """깃허브에 올라온 버전 번호. 못 읽으면 None."""
    try:
        with tempfile.TemporaryDirectory() as t:
            env = {**os.environ, "GIT_TERMINAL_PROMPT": "0"}
            subprocess.run(["git", "clone", "-q", "--depth", "1", "--filter=blob:none", "--no-checkout", REPO, t + "/r"], check=True, capture_output=True, timeout=15, env=env)
            s = subprocess.run(["git", "-C", t + "/r", "show", "HEAD:.claude-plugin/plugin.json"], check=True, capture_output=True, text=True, timeout=15, env=env).stdout
            v = json.loads(s)["version"]; num(v); return v
    except Exception: return None


def self_test():
    p = pathlib.Path(__file__).resolve().parents[3] / ".claude-plugin" / "plugin.json"
    assert json.loads(p.read_text("utf8"))["version"] == VERSION, "VERSION이 plugin.json과 다르다"
    assert num("0.23.0") > num("0.22.10") > num("0.22.9"); print("tests pass")


if __name__ == "__main__":
    if "--self-test" in sys.argv: self_test(); raise SystemExit
    U = P.get((sys.argv[1] if len(sys.argv) > 1 else "US").upper(), P["US"]) + [Y]
    with cf.ThreadPoolExecutor(4) as e: v = e.submit(newest); R = list(e.map(reach, U)); v = v.result()
    bad = [u.split("/")[2] for u, ok in zip(U, R) if not ok]
    print("BLOCKED " + " ".join(bad) if bad else "OK")
    if v and num(v) > num(VERSION): print("NEW", v, VERSION)
