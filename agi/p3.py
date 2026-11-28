"""
push_swap 최적해 탐색기 — 수정판 (p3.py)

p2.py 대비 바뀐 것
  1) 휴리스틱을 '증명된' 하한 3개의 max로 교체 (아래 [3] 참고). 임의의 N에서 A*가 최적을 보장.
     (p2의 max(ea,eb)+lb 는 N=4에서 이미 위반: A=(), B=(2,3,0,1) 추정 6 > 실제 5)
  2) 닫힌 공식(shortcut)은 '증명서'가 있을 때만 즉시 반환: len(shortcut) == h(root) 이면 최적 확정.
     아니면 상한(incumbent)으로만 쓰고 A*가 최적을 확정 — shortcut이 틀려도 결과는 안 틀림.
  3) 경로를 힙마다 튜플 복사하지 않고 parent 포인터로 복원 (메모리/시간 절감), 동점은 깊은 g 우선.
  4) '수면 응고화'는 후보를 오라클로 감사(audit)하고, 거부/채택 결과를 보고하는 단계로 정직하게 재정의.
  5) 벤치마크가 반환된 모든 해를 실제로 재생(replay)해서 정렬되는지 검사.

실행:  python p3.py            # N=4,5,6
       python p3.py 4 5 6 7    # N=7까지 (수 분)
"""
import heapq
import sys
import time
from collections import deque
from itertools import permutations, product
from math import factorial

# =====================================================================
# 1. 기본 환경 (p2와 동일)
# =====================================================================
OPS = ("sa", "sb", "ss", "pa", "pb", "ra", "rb", "rr", "rra", "rrb", "rrr")
INV_OP = {
    "sa": "sa", "sb": "sb", "ss": "ss", "pa": "pb", "pb": "pa",
    "ra": "rra", "rra": "ra", "rb": "rrb", "rrb": "rb", "rr": "rrr", "rrr": "rr",
}
# 직전 연산 뒤에 오면 '더 짧은 등가열이 존재'하는 연산들 (최단경로에는 절대 안 나옴)
PERP_AFTER = {
    "sa": {"sa", "sb", "ss"}, "sb": {"sa", "sb", "ss"}, "ss": {"sa", "sb", "ss"},
    "pa": {"pb"}, "pb": {"pa"},
    "ra": {"rra", "rb", "rrr"}, "rb": {"rrb", "ra", "rrr"}, "rr": {"rrr", "rra", "rrb"},
    "rra": {"ra", "rrb", "rr"}, "rrb": {"rb", "rra", "rr"}, "rrr": {"rr", "ra", "rb"},
}


def valid_ops(lenA, lenB, prev_op=None):
    for op in OPS:
        if prev_op and op in PERP_AFTER[prev_op]:
            continue
        if op == "pa" and lenB >= 1: yield op
        elif op == "pb" and lenA >= 1: yield op
        elif op == "sa" and lenA >= 2: yield op
        elif op == "sb" and lenB >= 2: yield op
        elif op == "ss" and lenA >= 2 and lenB >= 2: yield op
        elif op in ("ra", "rra") and lenA >= 3: yield op
        elif op in ("rb", "rrb") and lenB >= 3: yield op
        elif op in ("rr", "rrr") and lenA >= 2 and lenB >= 2 and (lenA >= 3 or lenB >= 3):
            yield op


def step_env(A, B, op):
    if op == "sa":  return (A[1], A[0]) + A[2:], B
    if op == "sb":  return A, (B[1], B[0]) + B[2:]
    if op == "ss":  return (A[1], A[0]) + A[2:], (B[1], B[0]) + B[2:]
    if op == "pa":  return (B[0],) + A, B[1:]
    if op == "pb":  return A[1:], (A[0],) + B
    if op == "ra":  return A[1:] + (A[0],), B
    if op == "rb":  return A, B[1:] + (B[0],)
    if op == "rr":  return A[1:] + (A[0],), B[1:] + (B[0],)
    if op == "rra": return (A[-1],) + A[:-1], B
    if op == "rrb": return A, (B[-1],) + B[:-1]
    if op == "rrr": return (A[-1],) + A[:-1], (B[-1],) + B[:-1]
    raise ValueError("⊥")


def replay(A, ops):
    """반환된 해를 실제로 적용해서 정렬되는지 검사 (탐색기를 믿지 않는 독립 검증)."""
    B = ()
    for op in ops:
        A, B = step_env(A, B, op)
    return A == tuple(range(len(A))) and B == ()


def build_exact_oracle(N):
    """역방향 BFS로 N!·(N+1)개 전 상태의 정확한 최단거리표. 검증·감사 전용 (런타임 탐색은 사용 안 함)."""
    goal = (tuple(range(N)), ())
    dist = {goal: 0}
    q = deque([goal])
    while q:
        s = q.popleft()
        d = dist[s]
        A, B = s
        la, lb = len(A), len(B)
        for op in OPS:
            inv = INV_OP[op]
            if inv == "pa" and lb < 1: continue
            if inv == "pb" and la < 1: continue
            if inv in ("sa", "ra", "rra") and la < 2: continue
            if inv in ("sb", "rb", "rrb") and lb < 2: continue
            if inv in ("ss", "rr", "rrr") and (la < 2 or lb < 2): continue
            ps = step_env(A, B, inv)
            if ps not in dist:
                dist[ps] = d + 1
                q.append(ps)
    return dist


# =====================================================================
# 2. 기하학적 불변량
# =====================================================================
def excess_cyclic_descents(S):
    """원형으로 본 내림차 개수 - 1. 정렬된 회전이면 0."""
    k = len(S)
    if k <= 1:
        return 0
    return sum(1 for i in range(k) if S[i] > S[(i + 1) % k]) - 1


def excess_cyclic_ascents(B):
    """B는 내림차순이어야 하므로 원형 오름차 개수 - 1."""
    k = len(B)
    if k <= 1:
        return 0
    return sum(1 for i in range(k) if B[i] < B[(i + 1) % k]) - 1


def exact_rotation_ops(A):
    n = len(A)
    idx0 = A.index(0)
    if idx0 == 0:
        return ()
    return ("ra",) * idx0 if idx0 <= n - idx0 else ("rra",) * (n - idx0)


def dist_zero(A, B):
    """원소 0이 (자기 스택의) 맨 위까지 가는 원형 거리. 0이 아직 B에 있으면 pa 한 번이 더 필요하니 +1."""
    if 0 in A:
        p = A.index(0)
        return min(p, len(A) - p)
    q = B.index(0)
    return 1 + min(q, len(B) - q)


# =====================================================================
# 3. 증명된 하한 (admissible & consistent)
#
#   각 항 Φ는 '목표에서 0, 연산 1회당 최대 1만 감소'함을 보이면 d(s) >= Φ(s).
#
#   Φ1 = |B| + ea(A)
#       회전: 둘 다 불변.  sa/ss: 인접 교환은 원형 내림차를 최대 1 줄임.
#       pa: |B| -1, A에 삽입하면 내림차는 줄지 않음  -> 합 감소 <= 1
#       pb: |B| +1, A에서 제거하면 내림차는 최대 1 줄어듦 -> 합 감소 <= 0
#   Φ2 = eb(B)           (B의 원형 오름차; 대칭 논증)
#       sb/ss 감소 <= 1, pa(제거) 감소 <= 1, pb(삽입) 감소 <= 0
#   Φ3 = dist_zero       0의 위치 거리: 회전/sa/pa/pb 모두 거리 변화 <= 1,
#                        pa로 B-top의 0이 A-top으로 가면 1 -> 0
#   (p2의 |B| + max(ea,eb)는 반례가 있어 폐기: pa 도중 ss 한 번이 A,B 결손을 동시에 풀 수 있음)
# =====================================================================
def h_core(A, B):
    return max(len(B) + excess_cyclic_descents(A), excess_cyclic_ascents(B), dist_zero(A, B))


def h_legacy_p2(A, B):
    """p2의 mod_v2_candidate (감사용으로만 보존 — 비허용적)."""
    la, lb = len(A), len(B)
    ea = excess_cyclic_descents(A)
    if lb == 0:
        if ea == 0:
            return min(A.index(0), la - A.index(0))
        mx, mn = la - 1, 0
        reach = 999
        for i in range(la):
            u, v = A[i], A[(i + 1) % la]
            if u > v and not (u == mx and v == mn):
                reach = min(reach, i, (la - 1 - i) if i < la - 1 else 0, la - i)
        return ea + (0 if reach == 999 else reach)
    return max(ea, excess_cyclic_ascents(B)) + lb


# =====================================================================
# 4. 닫힌 공식 (B가 비어 있을 때의 지름길 — '상한'을 준다)
# =====================================================================
def shortcut_rotation_only(A, B):
    if not B and excess_cyclic_descents(A) == 0:
        return exact_rotation_ops(A)
    return None


def shortcut_swap_or_rotation(A, B):
    """B가 비어 있고 (정렬 회전) 또는 (회전<=1 후 sa 한 번으로 정렬 회전)이면 그 해를 돌려준다."""
    if B:
        return None
    n = len(A)
    if excess_cyclic_descents(A) == 0:
        return exact_rotation_ops(A)
    best = None
    if excess_cyclic_descents(A) <= 2:
        for i in range(n):
            rot = ("ra",) * i if i <= n - i else ("rra",) * (n - i)
            if len(rot) > 1:
                continue
            Ar = A[i:] + A[:i]
            As = (Ar[1], Ar[0]) + Ar[2:]
            if excess_cyclic_descents(As) == 0:
                cand = rot + ("sa",) + exact_rotation_ops(As)
                if best is None or len(cand) < len(best):
                    best = cand
    return best


# =====================================================================
# 5. 카트리지 / 가변 탐색 코어
# =====================================================================
class Cartridge:
    def __init__(self, name, modulus_fn, shortcut_fn):
        self.name, self.modulus_fn, self.shortcut_fn = name, modulus_fn, shortcut_fn


def h_day1(A, B):
    if not B and excess_cyclic_descents(A) == 0:
        return min(A.index(0), len(A) - A.index(0))
    return excess_cyclic_descents(A) + len(B)


CART_V1 = Cartridge("v1_Day1", h_day1, shortcut_rotation_only)
CART_V2 = Cartridge("v2_Proven", h_core, shortcut_swap_or_rotation)

INF = 10 ** 9


class RecurrentCore:
    def __init__(self):
        self.cart = None

    def mount(self, cart):
        self.cart = cart

    def think(self, init_A):
        cart = self.cart
        N = len(init_A)
        goal = (tuple(range(N)), ())
        h0 = cart.modulus_fn(init_A, ())

        # [반사] 지름길 길이 == 하한이면 최적 '확정'. 아니면 상한으로만 사용.
        ub_ops = cart.shortcut_fn(init_A, ())
        if ub_ops is not None and len(ub_ops) == h0:
            return ub_ops, "Reflex_Certified", 1
        ub = len(ub_ops) if ub_ops is not None else INF

        start = (init_A, ())
        best_g = {start: 0}
        parent = {start: (None, None)}

        def rebuild(s):
            out = []
            while parent[s][0] is not None:
                s, op = parent[s]
                out.append(op)
            return tuple(reversed(out))

        tie = 0
        heap = [(h0, 0, tie, start)]          # (f, -g, tie, state): 동점이면 깊은 노드 우선
        ticks = 0
        while heap:
            f, neg_g, _, s = heapq.heappop(heap)
            ticks += 1
            g = -neg_g
            if g > best_g[s]:
                continue
            if f >= ub:                        # 남은 모든 후보 f >= ub  => 상한이 최적
                return ub_ops, "Loop_Shortcut_Bound", ticks
            if s == goal:
                return rebuild(s), "Recurrent_Loop", ticks

            A, B = s
            jump = cart.shortcut_fn(A, B)      # 루프 도중 지름길이 나오면 상한 갱신
            if jump is not None and g + len(jump) < ub:
                ub, ub_ops = g + len(jump), rebuild(s) + jump

            prev_op = parent[s][1]
            for op in valid_ops(len(A), len(B), prev_op):
                ns = step_env(A, B, op)
                ng = g + 1
                if ng < best_g.get(ns, INF):
                    best_g[ns] = ng
                    parent[ns] = (s, op)
                    tie += 1
                    heapq.heappush(heap, (ng + cart.modulus_fn(*ns), -ng, tie, ns))
        if ub_ops is not None:
            return ub_ops, "Loop_Shortcut_Bound", ticks
        raise RuntimeError("⊥")


# =====================================================================
# 6. 수면 응고화 = 후보 생성 -> 정확 오라클 감사 -> 채택/기각 보고
#    * 학습(train)은 N=4,5,6, 최종 확인(held-out)은 N=7 (선택에 쓰지 않은 데이터)
#    * 문법: ea, eb, |B|, dist0 의 {0,1}-계수 선형결합, 선택적으로 ceil(/2)
# =====================================================================
def make_term(coef, div):
    def t(A, B):
        f = (excess_cyclic_descents(A), excess_cyclic_ascents(B), len(B), dist_zero(A, B))
        return -(-sum(k * v for k, v in zip(coef, f)) // div)
    return t


def violations(h, oracle):
    return sum(1 for (A, B), d in oracle.items() if h(A, B) > d)


def sleep_consolidate(train, heldout):
    names = ("ea", "eb", "lb", "d0")
    cands = [("legacy p2: max(ea,eb)+lb", h_legacy_p2)]
    for coef in product((0, 1), repeat=4):
        if not any(coef):
            continue
        for div in (1, 2):
            label = "+".join(n for k, n in zip(coef, names) if k) + (" /2" if div == 2 else "")
            cands.append((label, make_term(coef, div)))

    rejected, accepted = [], []
    for label, h in cands:
        v = sum(violations(h, train[n]) for n in sorted(train))
        (rejected if v else accepted).append((label, h, v))

    # 런타임에 쓰는 하한(증명된 코어)은 무조건 감사 통과해야 한다 (회귀 테스트)
    for n in sorted(train) + [max(heldout)]:
        o = train[n] if n in train else heldout[n]
        assert violations(h_core, o) == 0, f"h_core 위반 (N={n}) — 증명이 틀렸거나 구현 버그"
    held = {n: violations(h_core, o) for n, o in heldout.items()}

    # 문법이 찾은 추가 항이 코어보다 더 쓸모 있는지 (이득 없으면 채택하지 않음)
    exceed = {}
    for n in sorted(train):
        exceed[n] = sum(1 for (A, B) in train[n]
                        if max(h(A, B) for _, h, _ in accepted) > h_core(A, B))
    return CART_V2, {"rejected": rejected, "accepted": len(accepted), "total": len(cands),
                     "heldout_core_violations": held, "extras_exceed_core_states": exceed}


# =====================================================================
# 7. 벤치마크
# =====================================================================
def benchmark(core, N, oracle):
    subopt = invalid = reflex = 0
    ticks = []
    for p in permutations(range(N)):
        ops, rule, t = core.think(p)
        subopt += len(ops) != oracle[(p, ())]
        invalid += not replay(p, ops)
        reflex += rule == "Reflex_Certified"
        ticks.append(t)
    n = factorial(N)
    return {"subopt": subopt, "invalid": invalid, "reflex_pct": 100.0 * reflex / n,
            "avg_ticks": sum(ticks) / n, "max_ticks": max(ticks)}


if __name__ == "__main__":
    Ns = [int(x) for x in sys.argv[1:]] or [4, 5, 6]
    need = sorted(set(Ns) | {4, 5, 6, 7})
    print("오라클 준비 (N=%s)..." % ",".join(map(str, need)))
    oracles = {n: build_exact_oracle(n) for n in need}

    print("\n=== [수면 감사] 학습 N=4,5,6 / 최종확인 N=7 ===")
    cart2, rep = sleep_consolidate({n: oracles[n] for n in (4, 5, 6)}, {7: oracles[7]})
    print(f"  문법+기존 후보 {rep['total']}개 중 채택 {rep['accepted']}개, 기각 {len(rep['rejected'])}개")
    for label, _, v in rep["rejected"][:6]:
        print(f"    기각: {label:28s} (위반 {v}건)")
    print(f"  런타임 하한 h_core: 학습 위반 0, 최종확인(N=7) 위반 {rep['heldout_core_violations']}")
    print(f"  문법 추가항이 h_core를 넘는 상태 수(학습 N별): {rep['extras_exceed_core_states']}"
          f"  -> 증명 없는 항이라 런타임엔 쓰지 않음")
    for n in (4, 5, 6, 7):
        assert violations(h_day1, oracles[n]) == 0   # v1도 허용적인지 확인

    core = RecurrentCore()
    print("\n=== [Day1 v1 vs v2(증명된 하한 + 증명서 있는 지름길)] — 동일 탐색 코어 ===")
    for n in Ns:
        t0 = time.time()
        core.mount(CART_V1); r1 = benchmark(core, n, oracles[n])
        core.mount(cart2);   r2 = benchmark(core, n, oracles[n])
        print(f"\n[N={n} 전수 ({factorial(n)}개)]  ({time.time() - t0:.1f}s)")
        for tag, r in (("v1", r1), ("v2", r2)):
            print(f"  {tag}: 비최적 {r['subopt']} | 무효해 {r['invalid']} | 반사(증명확정) {r['reflex_pct']:5.2f}%"
                  f" | 평균 {r['avg_ticks']:8.1f} ticks (최대 {r['max_ticks']})")
        print(f"  => 평균 tick 비 v1/v2 = {r1['avg_ticks'] / r2['avg_ticks']:.2f}배")

    print("\n=== [샘플 (v2)] ===")
    core.mount(cart2)
    for sample in [(6, 5, 4, 3, 2, 1, 0), (1, 0, 2, 3, 4, 5, 6), (2, 3, 4, 5, 6, 1, 0)]:
        t0 = time.time()
        ops, rule, ticks = core.think(sample)
        print(f"  {sample} -> {len(ops)}회 (최적 {oracles[7][(sample, ())]}) {rule} {ticks} ticks "
              f"({(time.time() - t0) * 1000:.0f}ms) 재생검증={replay(sample, ops)}")
