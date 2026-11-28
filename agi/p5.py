import heapq
from collections import deque
from itertools import permutations
import time

# =====================================================================
# 1. Push_Swap 환경 & System T 대수적 ⊥-격리
# =====================================================================
OPS = ("sa", "sb", "ss", "pa", "pb", "ra", "rb", "rr", "rra", "rrb", "rrr")
INV_OP = {
    "sa": "sa", "sb": "sb", "ss": "ss", "pa": "pb", "pb": "pa",
    "ra": "rra", "rra": "ra", "rb": "rrb", "rrb": "rb", "rr": "rrr", "rrr": "rr"
}
PERP_AFTER = {
    "sa":  {"sa", "sb", "ss"}, "sb":  {"sa", "sb", "ss"}, "ss":  {"sa", "sb", "ss"},
    "pa":  {"pb"},             "pb":  {"pa"},
    "ra":  {"rra", "rb", "rrr"}, "rb":  {"rrb", "ra", "rrr"}, "rr":  {"rrr", "rra", "rrb"},
    "rra": {"ra", "rrb", "rr"},  "rrb": {"rb", "rra", "rr"},  "rrr": {"rr", "ra", "rb"},
}

def valid_ops(lenA, lenB, prev_op=None):
    for op in OPS:
        if prev_op and op in PERP_AFTER[prev_op]: continue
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

def build_exact_oracle(N):
    goal = (tuple(range(N)), ())
    dist = {goal: 0}
    q = deque([goal])
    while q:
        s = q.popleft()
        d = dist[s]
        A, B = s
        for op in OPS:
            inv = INV_OP[op]
            la, lb = len(A), len(B)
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
# 2. 초경량 계층적 위상 렌즈 카트리지 (120B + 720B = 총 840 Bytes!)
# =====================================================================
def excess_cyclic_descents(A):
    k = len(A)
    if k <= 1: return 0
    return sum(1 for i in range(k) if A[i] > A[(i + 1) % k]) - 1

def exact_rotation_ops(A):
    n = len(A)
    idx0 = A.index(0)
    if idx0 == 0: return ()
    return ("ra",) * idx0 if idx0 <= n - idx0 else ("rra",) * (n - idx0)

class QuotientCartridge:
    def __init__(self, oracle_n4, oracle_n5):
        self.name = "v5_Hierarchical_Quotient_840B"
        self.d4 = oracle_n4  # 120 states (120 Bytes)
        self.d5 = oracle_n5  # 720 states (720 Bytes)
        self.lut_cache = {}

    def _get_luts(self, N):
        if N not in self.lut_cache:
            luts5, luts4 = [], []
            if N >= 5:
                # 5원소 연속 원형 창 + 전역 균등 스트라이드 창
                subsets5 = [sorted((s + k) % N for k in range(5)) for s in range(N)]
                if N >= 6:
                    spread = sorted({0, N // 4, N // 2, (3 * N) // 4, N - 1})
                    if len(spread) == 5:
                        subsets5.append(spread)
                for sub in subsets5:
                    lut = [-1] * N
                    for idx, v in enumerate(sub): lut[v] = idx
                    luts5.append(tuple(lut))
            elif N == 4:
                luts4.append((0, 1, 2, 3))
            self.lut_cache[N] = (luts4, luts5)
        return self.lut_cache[N]

    def modulus_fn(self, A, B):
        la, lb = len(A), len(B)
        N = la + lb
        if lb == 0 and excess_cyclic_descents(A) == 0:
            return min(A.index(0), la - A.index(0))
        h = excess_cyclic_descents(A) + lb
        if N < 4:
            return h
        if N == 4:
            return self.d4[(A, B)]
        if N == 5:
            return self.d5[(A, B)]

        _, luts5 = self._get_luts(N)
        d5_tbl = self.d5
        for lut in luts5:
            pA = tuple(r for x in A if (r := lut[x]) >= 0)
            pB = tuple(r for x in B if (r := lut[x]) >= 0)
            cand = d5_tbl[(pA, pB)] + (lb - len(pB))
            if cand > h:
                h = cand
        return h

    def shortcut_fn(self, A, B):
        if not B:
            ea = excess_cyclic_descents(A)
            if ea == 0:
                return exact_rotation_ops(A)
            if ea <= 2 and len(A) >= 2:
                A_sw = (A[1], A[0]) + A[2:]
                if excess_cyclic_descents(A_sw) == 0:
                    rot = exact_rotation_ops(A_sw)
                    if len(rot) <= 1:
                        return ("sa",) + rot
        return None

# =====================================================================
# 3. 양방향 공명 순환 고리 코어 (Bottom-Up 감각 <-> Top-Down 목표 공명)
# =====================================================================
class ResonanceRecurrentCore:
    def __init__(self):
        self.cart = None

    def mount(self, cart):
        self.cart = cart

    def unmount(self):
        self.cart = None

    def think(self, init_A):
        N = len(init_A)
        goal_A = tuple(range(N))
        if init_A == goal_A:
            return (), "Reflex_Identity", 1

        # [1-tick 반사 고리]
        direct = self.cart.shortcut_fn(init_A, ())
        if direct is not None:
            return direct, "Reflex_Certified", 1

        # 시작 상태 재라벨링 사상 sigma: init_A[i] -> i (역방향 하한선 대칭용)
        rank_init = [0] * N
        for idx, val in enumerate(init_A):
            rank_init[val] = idx
        rank_init = tuple(rank_init)

        mod = self.cart.modulus_fn
        start_s = (init_A, ())
        goal_s = (goal_A, ())

        hf0 = mod(init_A, ())
        hb0 = mod(rank_init, ())

        # MM 중간점 수렴 우선순위: p = max(g + h, 2*g + 1)
        tie = 0
        fwd_heap = [(max(hf0, 1), 0, tie, init_A, ())]
        bwd_heap = [(max(hb0, 1), 0, tie, goal_A, ())]

        best_f = {start_s: (0, ())}
        best_b = {goal_s:  (0, ())}

        best_mu = 999999
        best_ans = None
        ticks = 0

        while fwd_heap and bwd_heap:
            # [수학적 최적 종결 정리] 양쪽 최소 우선순위가 현재 찾은 만남 경로 이상이면 탐색 즉시 종료!
            pf_min = fwd_heap[0][0]
            pb_min = bwd_heap[0][0]
            if best_mu <= (pf_min if pf_min < pb_min else pb_min):
                return best_ans, "Resonance_Optimal", ticks

            # 우선순위가 더 낮은(중간점에 덜 도달한) 파동을 한 스텝 진전
            if pf_min <= pb_min:
                p, g, _, A, B = heapq.heappop(fwd_heap)
                cur_g, ops_f = best_f[(A, B)]
                if g > cur_g:
                    continue
                ticks += 1

                prev_op = ops_f[-1] if ops_f else None
                ng = g + 1
                for op in valid_ops(len(A), len(B), prev_op):
                    nA, nB = step_env(A, B, op)
                    ns = (nA, nB)
                    old = best_f.get(ns)
                    if old is None or ng < old[0]:
                        n_ops = ops_f + (op,)
                        best_f[ns] = (ng, n_ops)
                        # 반대편 하향식 파동과 공명(충돌) 검사!
                        b_hit = best_b.get(ns)
                        if b_hit is not None and ng + b_hit[0] < best_mu:
                            best_mu = ng + b_hit[0]
                            best_ans = n_ops + b_hit[1]
                        nh = mod(nA, nB)
                        np_val = ng + nh
                        if 2 * ng + 1 > np_val:
                            np_val = 2 * ng + 1
                        if np_val < best_mu:
                            tie += 1
                            heapq.heappush(fwd_heap, (np_val, ng, tie, nA, nB))
            else:
                p, g, _, A, B = heapq.heappop(bwd_heap)
                cur_g, ops_b = best_b[(A, B)]
                if g > cur_g:
                    continue
                ticks += 1

                first_after = ops_b[0] if ops_b else None
                ng = g + 1
                # (pA, pB) --op--> (A, B) 역추적: inv_op를 (A, B)에 적용
                for inv_op in valid_ops(len(A), len(B), None):
                    op = INV_OP[inv_op]
                    if first_after and first_after in PERP_AFTER[op]:
                        continue
                    pA, pB = step_env(A, B, inv_op)
                    ps = (pA, pB)
                    old = best_b.get(ps)
                    if old is None or ng < old[0]:
                        n_ops = (op,) + ops_b
                        best_b[ps] = (ng, n_ops)
                        # 반대편 상향식 파동과 공명(충돌) 검사!
                        f_hit = best_f.get(ps)
                        if f_hit is not None and f_hit[0] + ng < best_mu:
                            best_mu = f_hit[0] + ng
                            best_ans = f_hit[1] + n_ops
                        # 재라벨링 대칭 하한선 h_B 계산
                        rA = tuple(rank_init[x] for x in pA)
                        rB = tuple(rank_init[x] for x in pB)
                        nh = mod(rA, rB)
                        np_val = ng + nh
                        if 2 * ng + 1 > np_val:
                            np_val = 2 * ng + 1
                        if np_val < best_mu:
                            tie += 1
                            heapq.heappush(bwd_heap, (np_val, ng, tie, pA, pB))

        return best_ans, "Resonance_Optimal", ticks

# =====================================================================
# 4. 전수 무결성 검증 (N=6 720개 + 미학습 N=7 5,040개 전수!) & N=8 돌파!
# =====================================================================
def full_verify(core, N, oracle):
    perms = list(permutations(range(N)))
    subopt, invalid = 0, 0
    ticks_sum, max_t = 0, 0
    t0 = time.time()
    for p in perms:
        ops, _, t = core.think(p)
        a, b = p, ()
        for op in ops:
            a, b = step_env(a, b, op)
        if (a, b) != (tuple(range(N)), ()):
            invalid += 1
        if len(ops) != oracle[(p, ())]:
            subopt += 1
        ticks_sum += t
        if t > max_t:
            max_t = t
    return subopt, invalid, ticks_sum / len(perms), max_t, time.time() - t0

if __name__ == "__main__":
    print("오라클 준비 중 (카트리지용 N=4,5 [840 Bytes] / 채점용 N=6,7)...")
    orc4 = build_exact_oracle(4)
    orc5 = build_exact_oracle(5)
    orc6 = build_exact_oracle(6)
    orc7 = build_exact_oracle(7)

    cart = QuotientCartridge(orc4, orc5)
    core = ResonanceRecurrentCore()
    core.mount(cart)

    print(f"\n=== [1] 카트리지 장착 완료: 총 상태 수 {len(orc4)+len(orc5)}개 (840 Bytes!) ===")
    for N, orc in ((6, orc6), (7, orc7)):
        subopt, inv, avg_t, max_t, dt = full_verify(core, N, orc)
        print(f"  [미학습 N={N} 전수 {len(list(permutations(range(N)))):4d}개] ({dt:.2f}s) | "
              f"비최적(낭비): {subopt}회! | 무효해: {inv} | 평균 {avg_t:5.1f} ticks (최대 {max_t} ticks)")

    print("\n=== [2] 극한 역순 벤치마크 (클로드 p3: 18,589 ticks -> p4: 8,682 ticks -> p5 공명 고리) ===")
    for sample, orc in [
        ((6, 5, 4, 3, 2, 1, 0), orc7),
        ((7, 6, 5, 4, 3, 2, 1, 0), None),  # 미지의 N=8 완전 역순 (40,320 순열 공간)!
    ]:
        t0 = time.time()
        ops, rule, ticks = core.think(sample)
        dt = (time.time() - t0) * 1000
        a, b = sample, ()
        for op in ops:
            a, b = step_env(a, b, op)
        ok = ((a, b) == (tuple(range(len(sample))), ()))
        opt_str = f"최적 {orc[(sample, ())]}" if orc else "전역 최소 확정"
        print(f"  N={len(sample)} 역순 {sample}\n"
              f"    -> {len(ops)}회 ({opt_str}) {ops}\n"
              f"    -> 소요: {ticks} ticks ({dt:.1f}ms) | 물리검증={ok}")

    core.unmount()