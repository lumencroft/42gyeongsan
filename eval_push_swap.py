#!/usr/bin/env python3
"""push_swap 평가표 자동 검사기 (파이썬 표준 라이브러리만 사용)

  python3 eval_push_swap.py [레포 경로 | git URL] [--subdir 폴더]
                            [--checker ./checker_linux] [--quick]

원본은 건드리지 않고 임시 폴더에 복사(또는 clone)해서 검사합니다.
norminette, valgrind가 없으면 해당 항목은 SKIP 됩니다.
"""
import argparse
import itertools
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
from collections import Counter, deque

OPS = "sa sb ss pa pb ra rb rr rra rrb rrr".split()
FLAGS = ["--simple", "--medium", "--complex", "--adaptive"]
COLOR = {"PASS": "32", "FAIL": "31", "WARN": "33", "SKIP": "90"}
count = Counter()
failed, crashes = [], []
current = ""


# ---------------------------------------------------------------- 공통 도구
def section(title):
    global current
    current = title
    print(f"\n== {title} ==")


def report(kind, name, note=""):
    count[kind] += 1
    tag = f"\033[{COLOR[kind]}m{kind}\033[0m" if sys.stdout.isatty() else kind
    print(f"  [{tag}] {name}" + (f"  ({note})" if note else ""))
    if kind == "FAIL":
        failed.append(f"{current}: {name}")


def check(ok, name, why="", info="", bad="FAIL"):
    report("PASS" if ok else bad, name, info if ok else (why or info))
    return ok


def run(cmd, stdin="", cwd=None, timeout=20, env=None):
    try:
        p = subprocess.run(cmd, input=stdin.encode(), cwd=cwd, env=env,
                           capture_output=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return "timeout", "", ""
    return (p.returncode, p.stdout.decode(errors="replace"),
            p.stderr.decode(errors="replace"))


def prog(path, args, stdin=""):
    """검사 대상 실행. 시그널 종료(segfault 등)와 시간 초과를 따로 기록"""
    rc, out, err = run([path] + [str(a) for a in args], stdin)
    if rc == "timeout" or rc < 0:
        crashes.append(f"{os.path.basename(path)} {' '.join(map(str, args))[:60]} → {rc}")
    return rc, out, err


def simulate(nums, text):
    """명령어를 직접 적용. 없는 명령어면 None, 아니면 정렬 완료 여부"""
    a, b = deque(nums), deque()
    lines = text.split("\n")
    if lines[-1] == "":
        lines.pop()
    for op in lines:
        if op not in OPS:
            return None
        if op in ("sa", "ss") and len(a) > 1:
            a[0], a[1] = a[1], a[0]
        if op in ("sb", "ss") and len(b) > 1:
            b[0], b[1] = b[1], b[0]
        if op == "pa" and b:
            a.appendleft(b.popleft())
        if op == "pb" and a:
            b.appendleft(a.popleft())
        if op in ("ra", "rr"):
            a.rotate(-1)
        if op in ("rb", "rr"):
            b.rotate(-1)
        if op in ("rra", "rrr"):
            a.rotate(1)
        if op in ("rrb", "rrr"):
            b.rotate(1)
    return not b and list(a) == sorted(nums)


def disorder(nums):
    pairs = list(itertools.combinations(nums, 2))
    return 100.0 * sum(x > y for x, y in pairs) / len(pairs) if pairs else 0.0


class Target:
    def __init__(self, repo, official):
        self.repo = repo
        self.ps = os.path.join(repo, "push_swap")
        self.chk = os.path.join(repo, "checker")
        self.official = official

    def sorts(self, flags, nums):
        """(정렬 성공 여부, 명령어 수)"""
        rc, out, err = prog(self.ps, flags + nums)
        ok = rc == 0 and err == "" and simulate(nums, out) is True
        if ok and self.official and nums:
            ok = prog(self.official, nums, out)[1] == "OK\n"
        return ok, len(out.splitlines())


# ---------------------------------------------------------------- 저장소, README, Norm
def check_repo(src):
    section("저장소 / 그룹")
    if run(["git", "-C", src, "rev-parse"])[0] != 0:
        report("SKIP", "git 저장소가 아니라서 기여자를 확인할 수 없음")
        return
    dirty = run(["git", "-C", src, "status", "--porcelain", "--", "."])[1].strip()
    check(not dirty, "커밋 안 된 파일 없음", why=dirty.replace("\n", ", ")[:200], bad="WARN")
    log = run(["git", "-C", src, "shortlog", "-sne", "HEAD", "--", "."])[1].strip()
    authors = [line.split("\t", 1)[-1] for line in log.splitlines()]
    check(len(authors) == 2, "커밋 작성자가 2명",
          why="직접 확인: " + ", ".join(authors), info=", ".join(authors), bad="WARN")


def check_readme(repo):
    section("README.md")
    path = os.path.join(repo, "README.md")
    if not check(os.path.isfile(path), "루트에 README.md 존재"):
        return
    lines = open(path, encoding="utf-8-sig", errors="replace").read().split("\n")
    m = re.fullmatch(r"([*_])This project has been created as part of the 42 "
                     r"curriculum by ([^,\s*]+), ([^,\s*]+?)\.?\1", lines[0].strip())
    check(bool(m), "첫 줄: 기울임 + 'This activity ... by <login1>, <login2>'",
          why=f"현재: {lines[0][:90]}")
    heads, fence = [], False
    for i, line in enumerate(lines):
        if line.startswith("```"):
            fence = not fence
        elif not fence and re.match(r"#{1,6}\s", line):
            heads.append((i, len(line) - len(line.lstrip("#")), line.lstrip("# ")))

    def body(pattern):
        for k, (i, level, title) in enumerate(heads):
            if re.search(pattern, title, re.I):
                end = next((j for j, lv, _ in heads[k + 1:] if lv <= level), len(lines))
                return "\n".join(lines[i + 1:end]).strip()
        return ""

    for name in ("Description", "Instructions", "Resources"):
        check(bool(body(name)), f"'{name}' 섹션")
    check(bool(re.search(r"\bAI\b", body("Resources"))), "Resources 안에 AI 사용 설명")
    text = "\n".join(lines)
    for name, pat in (("Simple O(n²)", r"O\(n(²|\^2)\)"),
                      ("Medium O(n√n)", r"O\(n\s*(√n|sqrt\(n\))\)"),
                      ("Complex O(n log n)", r"O\(n\s*log\s*n\)"),
                      ("Adaptive", r"adaptive")):
        check(bool(re.search(pat, text, re.I)), f"알고리즘 설명: {name}")
    contrib = body(r"기여|contribut")
    by = re.search(r"curriculum by (.+)", lines[0])
    logins = re.findall(r"[A-Za-z0-9_-]+", by.group(1)) if by else []
    check(len(logins) == 2 and all(x in contrib for x in logins),
          "기여 섹션에 두 login 모두 기재", why="섹션이 없거나 첫 줄 login과 불일치")


def check_norm(repo):
    section("Norminette")
    if not shutil.which("norminette"):
        report("SKIP", "norminette 없음 (pip install norminette)")
        return
    rc, out, _ = run(["norminette"], cwd=repo, timeout=120)
    out = re.sub(r"\x1b\[[\d;]*m", "", out)
    bad = [" ".join(x.split()) for x in out.splitlines() if not x.endswith("OK!")]
    check(rc == 0, "Norm 오류 없음 (오류면 평가 중단)", why=" / ".join(bad[:4])[:300])


# ---------------------------------------------------------------- Makefile
def built(repo):
    found = {}
    for root, _, files in os.walk(repo):
        for f in files:
            if f.endswith((".o", ".a")) or f in ("push_swap", "checker"):
                p = os.path.join(root, f)
                found[p] = os.stat(p).st_mtime_ns
    return found


def check_makefile(t):
    section("Makefile / 컴파일")
    path = os.path.join(t.repo, "Makefile")
    if not check(os.path.isfile(path), "Makefile 존재"):
        return False

    def make(*a):
        return run(["make"] + list(a), cwd=t.repo, timeout=120)

    text = open(path, errors="replace").read()
    check(bool(re.search(r"^NAME\s*[:?]?=", text, re.M)), "NAME 변수")
    for rule in ("all", "clean", "fclean", "re"):
        check(make("-n", rule)[0] == 0, f"'{rule}' 규칙")
    cmds = [x for x in make("-n", "all")[1].splitlines() if re.search(r"\s-c\s", x)]
    check(bool(cmds) and all(f in x for x in cmds for f in ("-Wall", "-Wextra", "-Werror")),
          "-Wall -Wextra -Werror로 컴파일")
    rc, _, err = make()
    if not check(rc == 0 and os.path.isfile(t.ps), "make → push_swap 생성", why=err[-300:]):
        return False
    before = built(t.repo)
    make()
    check(built(t.repo) == before, "relink 없음")
    check(make("clean")[0] == 0 and os.path.isfile(t.ps)
          and not any(p.endswith(".o") for p in built(t.repo)), "make clean: .o만 삭제")
    check(make("fclean")[0] == 0 and not built(t.repo), "make fclean: 전부 삭제")
    check(make("re")[0] == 0 and os.path.isfile(t.ps), "make re")
    return os.path.isfile(t.ps)


# ---------------------------------------------------------------- 필수 파트 동작
def is_error(result):
    rc, out, err = result
    return rc != "timeout" and rc >= 0 and out == "" and err == "Error\n"


def check_errors(t):
    section("에러 처리")
    for name, args in (("숫자가 아닌 인자", [1, "a", 3]), ("중복", [1, 2, 2]),
                       ("INT_MAX 초과", [1, 2147483648])):
        check(is_error(prog(t.ps, args)), f"{name} → stderr에 Error")
    rc, out, err = prog(t.ps, [])
    check(out == "" and err == "" and rc == 0, "인자 없음 → 아무것도 출력 안 함")
    odd = [[""], ["   "], ["1a"], ["-"], ["+"], ["--5"], ["+-3"], [1, -2147483649],
           ["9" * 20], [1, "+1"], [0, "-0"], ["--foo", 1], ["--simple", "--medium", 1],
           [3, "a 2"], [1, "", 2]]
    missed = [a for a in odd if not is_error(prog(t.ps, a))]
    check(not missed, f"평가표 밖 까다로운 입력 {len(odd)}개 → Error",
          why=f"Error가 아닌 입력: {missed}", bad="WARN")
    check(t.sorts([], [2147483647, -2147483648, 0])[0], "INT_MIN / INT_MAX 정상 처리")
    rc, out, err = prog(t.ps, ["3 2 1"])
    check(err == "" and simulate([3, 2, 1], out) is True, '"3 2 1" 한 인자로 입력')


def check_behavior(t):
    section("전략 옵션")
    for flag in FLAGS:
        check(t.sorts([flag], [5, 4, 3, 2, 1])[0], f"{flag} 5 4 3 2 1 정렬")
    same = True
    for n in (5, 50, 100):
        for _ in range(5):
            nums = random.sample(range(1000), n)
            same &= prog(t.ps, nums)[1] == prog(t.ps, ["--adaptive"] + nums)[1]
    check(same, "옵션 없음 == --adaptive")

    section("이미 정렬된 입력")
    for nums in ([42], [2, 3], [0, 1, 2, 3], list(range(10))):
        rc, out, err = prog(t.ps, nums)
        check(rc == 0 and out == "" and err == "", f"{' '.join(map(str, nums))} → 출력 없음")

    for n, good, ok in ((3, 3, 5), (5, 12, 15)):
        section(f"작은 입력 {n}개 (모든 순열)")
        res = [t.sorts([], list(p)) for p in itertools.permutations(range(1, n + 1))]
        worst = max(c for _, c in res)
        check(all(s for s, _ in res), f"{len(res)}개 순열 모두 OK")
        check(worst <= ok, f"명령어 수 {ok}개 이하", why=f"최대 {worst}",
              info=f"최대 {worst}, " + ("good" if worst <= good else "acceptable"))


def check_bench(t):
    section("--bench / 무질서도")
    nums = [5, 4, 3, 2, 1]
    out = prog(t.ps, ["--bench", "--simple"] + nums)[1]
    check(out == prog(t.ps, ["--simple"] + nums)[1] and simulate(nums, out) is True,
          "stdout에는 명령어만 출력")
    err = prog(t.ps, ["--bench", "--simple"] + nums)[2]
    check(bool(re.search(r"disorder:\s*[\d.]+\s*%", err)), "disorder % 출력")
    check(bool(re.search(r"strategy:.*Simple.*O\(", err)), "전략 이름과 복잡도 출력")
    total = re.search(r"total_ops:\s*(\d+)", err)
    check(bool(total) and int(total.group(1)) == len(out.split()), "total_ops가 실제와 일치")
    shown = {k: int(v) for k, v in re.findall(r"\b([a-z]{2,3}):\s*(\d+)", err)}
    real = Counter(out.split())
    check(all(shown.get(op) == real[op] for op in OPS), "명령어별 횟수가 실제와 일치")

    near = list(range(100))
    for i in range(0, 20, 2):
        near[i], near[i + 1] = near[i + 1], near[i]
    half = list(range(20, 100)) + list(range(20))
    cases = [("정렬됨", [1, 2, 3, 4, 5]), ("역순", [5, 4, 3, 2, 1]), ("거의 정렬", near),
             ("중간", half), ("무작위", random.sample(range(1000), 100))]
    for name, nums in cases:
        err = prog(t.ps, ["--bench"] + nums)[2]
        m = re.search(r"disorder:\s*([\d.]+)", err)
        d = disorder(nums)
        check(bool(m) and abs(float(m.group(1)) - d) < 0.011, f"{name}: disorder {d:.2f}%",
              why=f"출력: {m.group(1) if m else '없음'}")
        if d == 0:
            continue
        want = "O(n^2)" if d < 20 else "O(n√n)" if d < 50 else "O(nlogn)"
        line = next((x for x in err.splitlines() if "strategy:" in x), "")
        flat = line.replace(" ", "").replace("²", "^2").replace("sqrt(n)", "√n")
        check(want in flat, f"{name}: adaptive 복잡도 표시가 d와 일치 ({want})", why=line)


def check_performance(t, quick):
    section("100개 (1~500 중)")
    res = [t.sorts([], random.sample(range(1, 501), 100)) for _ in range(20 if quick else 200)]
    grade(res, (700, 1500, 2000))

    section("50개: 전략별 비교")
    totals = Counter()
    ok = True
    for _ in range(10):
        nums = random.sample(range(1, 201), 50)
        for flag in FLAGS[:3]:
            sorted_ok, c = t.sorts([flag], nums)
            ok &= sorted_ok
            totals[flag] += c
    check(ok, "simple / medium / complex 모두 OK")
    avg = ", ".join(f"{f[2:]} {totals[f] // 10}" for f in FLAGS[:3])
    check(totals["--complex"] < totals["--simple"], "complex가 simple보다 적음",
          why="평균 " + avg, info="평균 " + avg)

    section("500개 (1~1000 중)")
    res = [t.sorts([], random.sample(range(1, 1001), 500)) for _ in range(3 if quick else 30)]
    grade(res, (5500, 8000, 12000))


def grade(res, limits):
    excellent, good, ok = limits
    worst = max(c for _, c in res)
    avg = sum(c for _, c in res) // len(res)
    level = "excellent" if worst < excellent else "good" if worst < good else "pass"
    check(all(s for s, _ in res), f"{len(res)}회 모두 OK")
    check(worst < ok, f"명령어 수 {ok} 미만", why=f"최대 {worst}",
          info=f"최대 {worst}, 평균 {avg} → {level} / excellent < {excellent}, good < {good}")


# ---------------------------------------------------------------- 메모리
def memory_cases(t, has_checker):
    nums = random.sample(range(1000), 100)
    args = [[], [1, "a"], [1, 2, 2], [1, 2147483648], [""], ["--bench"], [42],
            ["--bench", 3, 2, 1]] + [[f] + nums for f in FLAGS]
    cases = [(t.ps, a, "") for a in args]
    if has_checker:
        cases += [(t.chk, a, s) for a, s in (([], ""), ([1, "a"], ""), ([1, 1], ""),
                                             ([2, 1], "sa\n"), ([2, 1], ""), ([2, 1], "xx\n"))]
    return [([p] + [str(x) for x in a], s) for p, a, s in cases]


def check_valgrind(t, has_checker):
    section("메모리 누수 (valgrind)")
    if not shutil.which("valgrind"):
        report("SKIP", "valgrind 없음")
        return
    vg = ["valgrind", "-q", "--leak-check=full", "--show-leak-kinds=all",
          "--errors-for-leak-kinds=all", "--error-exitcode=99"]
    cases = memory_cases(t, has_checker)
    bad = []
    for cmd, stdin in cases:
        if run(vg + cmd, stdin, timeout=60)[0] == 99:
            bad.append(os.path.basename(cmd[0]) + " " + " ".join(cmd[1:])[:30])
    check(not bad, f"{len(cases)}개 실행에서 누수/메모리 오류 없음", why="; ".join(bad[:5]))


def check_sanitizer(t, tmp, has_checker):
    section("메모리 오류 (ASan / UBSan)")
    repo = os.path.join(tmp, "asan")
    shutil.copytree(t.repo, repo)
    flags = "CFLAGS=-Wall -Wextra -Werror -g -fsanitize=address,undefined"
    rc = run(["make", "re", flags], cwd=repo, timeout=120)[0]
    if rc == 0 and has_checker:
        rc = run(["make", "bonus", flags], cwd=repo, timeout=120)[0]
    if rc != 0:
        report("SKIP", "sanitizer 빌드 실패")
        return
    bad = []
    for cmd, stdin in memory_cases(Target(repo, None), has_checker):
        err = run(cmd, stdin, timeout=60)[2]
        if "Sanitizer" in err or "runtime error" in err:
            bad.append(os.path.basename(cmd[0]) + " " + " ".join(cmd[1:])[:30])
    check(not bad, "범위 밖 접근, 정의되지 않은 동작 없음", why="; ".join(bad[:5]))


# ---------------------------------------------------------------- 보너스, 라이브 코딩
def check_bonus(t):
    section("보너스: checker")
    if run(["make", "-n", "bonus"], cwd=t.repo)[0] != 0:
        report("SKIP", "bonus 규칙 없음")
        return False
    rc, _, err = run(["make", "bonus"], cwd=t.repo, timeout=120)
    if not check(rc == 0 and os.path.isfile(t.chk), "make bonus", why=err[-300:]):
        return False
    before = built(t.repo)
    run(["make", "bonus"], cwd=t.repo)
    check(built(t.repo) == before, "bonus relink 없음")
    for name, args in (("숫자가 아닌 인자", [1, "a"]), ("중복", [1, 1]),
                       ("INT_MAX 초과", [2147483648])):
        check(is_error(prog(t.chk, args)), f"{name} → Error")
    rc, out, err = prog(t.chk, [])
    check(out == "" and err == "", "인자 없음 → 출력 없음")
    bad = ["xx\n", "sa \n", " sa\n", "  ra  \n", "SA\n", "\n", "s\n", "rrrr\n", "sa\nfoo\n"]
    missed = [x for x in bad if not is_error(prog(t.chk, [3, 2, 1], x))]
    check(not missed, "없는 명령어, 앞뒤 공백 → Error", why=repr(missed))
    check(is_error(prog(t.chk, [2, 1], "sa")), "개행 없는 마지막 줄 → Error", bad="WARN")

    for name, nums, ops, want in (
            ("평가표 KO 예시", [0, 9, 1, 8, 2, 7, 3, 6, 4, 5], "sa pb rrr", "KO"),
            ("평가표 OK 예시 1", [0, 1, 2], "", "OK"),
            ("평가표 OK 예시 2", [0, 9, 1, 8, 2], "pb ra pb ra sa ra pa pa", "OK")):
        got = prog(t.chk, nums, "".join(x + "\n" for x in ops.split()))[1]
        check(got == want + "\n", f"{name} → {want}", why=repr(got))
    wrong = []
    for i in range(600):
        nums = random.sample(range(-50, 50), random.randint(1, 10))
        if i % 3 == 0:
            text = "".join(random.choice(OPS) + "\n" for _ in range(random.randint(0, 40)))
        else:
            text = prog(t.ps, nums)[1]
            if i % 3 == 2:
                text = "".join(text.splitlines(True)[:-1])
        want = "OK\n" if simulate(nums, text) else "KO\n"
        if prog(t.chk, nums, text)[1] != want:
            wrong.append((nums, text.split()))
    check(not wrong, "무작위 600건: 직접 시뮬레이션한 결과와 일치", why=str(wrong[:1])[:200])
    return True


def check_count_only(t):
    section("라이브 코딩 연습: --count-only")
    if is_error(prog(t.ps, ["--count-only", 3, 2, 1])):
        report("SKIP", "아직 구현 안 됨 (연습으로 넣으면 여기서 자동 검사)")
        return
    bad = ""
    for nums in ([3, 2, 1], [5, 4, 3, 2, 1], random.sample(range(500), 100)):
        for flags in [[]] + [[f] for f in FLAGS]:
            want = f"{len(prog(t.ps, flags + nums)[1].split())}\n"
            cmd = flags + ["--count-only"] + nums
            got = prog(t.ps, cmd)[1]
            if got != want and not bad:
                shown = " ".join(str(x) for x in cmd[:7])
                bad = f"./push_swap {shown} ... 기대 {want!r}, 실제 {got!r}"
    check(not bad, "명령어 대신 개수만 출력 (전략 옵션과 함께 써도 동작)", why=bad)


MANUAL = """
== 직접 해야 하는 항목 (자동 검사 불가) ==
  [ ] 두 사람 모두 디펜스에 참석
  [ ] 둘 다 코드 전체를 설명할 수 있음 (상대가 맡은 부분 포함)
  [ ] simple / medium / complex / adaptive 동작 원리 설명
  [ ] README의 기여 내용이 실제와 일치
  [ ] 10분 안에 --count-only 추가하고 시연
  [ ] 제출 레포를 빈 폴더에 git clone 해서 확인 (URL을 인자로 주면 자동)"""


def main():
    ap = argparse.ArgumentParser(description="push_swap 평가표 자동 검사")
    ap.add_argument("target", nargs="?", default=".", help="레포 경로 또는 git URL")
    ap.add_argument("--subdir", default="", help="레포 안의 과제 폴더")
    ap.add_argument("--checker", help="42 제공 checker (교차 검증용)")
    ap.add_argument("--quick", action="store_true", help="반복 횟수를 줄임")
    args = ap.parse_args()

    with tempfile.TemporaryDirectory() as tmp:
        repo = os.path.join(tmp, "repo")
        if re.match(r"(https?://|git@|ssh://)", args.target) or args.target.endswith(".git"):
            rc, _, err = run(["git", "clone", "-q", args.target, repo], timeout=180)
            if rc != 0:
                sys.exit("git clone 실패: " + err)
            src = os.path.join(repo, args.subdir)
            repo = src
        else:
            src = os.path.abspath(os.path.join(args.target, args.subdir))
            if not os.path.isdir(src):
                sys.exit("폴더가 없습니다: " + src)

            def ignore(d, names):
                return [n for n in names if n == ".git" or (
                    os.path.isfile(os.path.join(d, n))
                    and (n.endswith((".o", ".a")) or n in ("push_swap", "checker")))]

            shutil.copytree(src, repo, ignore=ignore)

        official = None
        found = args.checker or next((p for p in (os.path.join(src, "checker_linux"),
                                                  "checker_linux") if os.path.isfile(p)), None)
        if found:
            official = shutil.copy(found, os.path.join(tmp, "official_checker"))
            os.chmod(official, 0o755)
            if run([official, "2", "1"], "sa\n")[1] != "OK\n":
                print(f"주의: {found} 를 실행할 수 없어 교차 검증을 건너뜁니다")
                official = None

        t = Target(repo, official)
        check_repo(src)
        check_readme(repo)
        check_norm(repo)
        if check_makefile(t):
            check_errors(t)
            check_behavior(t)
            check_bench(t)
            check_performance(t, args.quick)
            has_checker = check_bonus(t)
            check_valgrind(t, has_checker)
            check_sanitizer(t, tmp, has_checker)
            check_count_only(t)
            section("비정상 종료")
            check(not crashes, "segfault / 시간 초과 없음", why="; ".join(crashes[:5]))

    print(MANUAL)
    print("\n== 결과 ==  " + "  ".join(f"{k} {count[k]}" for k in COLOR))
    for name in failed:
        print("  FAIL:", name)
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()