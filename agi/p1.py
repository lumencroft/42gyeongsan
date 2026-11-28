import heapq
from collections import deque
from itertools import permutations
import time

# =====================================================================
# 1. Push_Swap 환경 & System T의 대수적 ⊥-격리(Perp-Isolation) 엔진
# =====================================================================
OPS = ("sa", "sb", "ss", "pa", "pb", "ra", "rb", "rr", "rra", "rrb", "rrr")

# 직전 연산과 결합했을 때 항등원(무효)이 되거나 더 짧은 단일 연산으로 대체되는 모순 쌍(⊥)
PERP_AFTER = {
    "sa":  {"sa", "sb", "ss"},
    "sb":  {"sa", "sb", "ss"},
    "ss":  {"sa", "sb", "ss"},
    "pa":  {"pb"},
    "pb":  {"pa"},
    "ra":  {"rra", "rb", "rrr"},
    "rb":  {"rrb", "ra", "rrr"},
    "rr":  {"rrr", "rra", "rrb"},
    "rra": {"ra", "rrb", "rr"},
    "rrb": {"rb", "rra", "rr"},
    "rrr": {"rr", "ra", "rb"},
}

def valid_ops(lenA, lenB, prev_op=None):
    """도메인 위반 및 대수적 중복 별칭(크기 2에서의 회전 등)을 원천 ⊥-격리"""
    for op in OPS:
        if prev_op and op in PERP_AFTER[prev_op]:
            continue
        if op == "pa" and lenB >= 1: yield op
        elif op == "pb" and lenA >= 1: yield op
        elif op == "sa" and lenA >= 2: yield op
        elif op == "sb" and lenB >= 2: yield op
        elif op == "ss" and lenA >= 2 and lenB >= 2: yield op
        elif op in ("ra", "rra") and lenA >= 3: yield op   # lenA==2일 땐 sa와 동치이므로 ⊥
        elif op in ("rb", "rrb") and lenB >= 3: yield op   # lenB==2일 땐 sb와 동치이므로 ⊥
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

# =====================================================================
# 2. 검증용 오라클 (목표 상태에서 역방향 전수 BFS로 절대 최소 횟수 산출)
# =====================================================================
INV_OP = {
    "sa": "sa", "sb": "sb", "ss": "ss", "pa": "pb", "pb": "pa",
    "ra": "rra", "rra": "ra", "rb": "rrb", "rrb": "rb", "rr": "rrr", "rrr": "rr"
}

def build_exact_oracle(N):
    """오직 정답 검증(채점) 및 N=3,4 소규모 법칙 발견에만 쓰이는 절대 최소 거리표"""
    goal = (tuple(range(N)), ())
    dist = {goal: 0}
    q = deque([goal])
    while q:
         s = q.popleft()
         d = dist[s]
         A, B = s
         for op in OPS:
             # op의 역연산이 현재 상태에서 유효하면 이전 상태 복원
             inv = INV_OP[op]
             lenA, lenB = len(A), len(B)
             if inv == "pa" and lenB < 1: continue
             if inv == "pb" and lenA < 1: continue
             if inv in ("sa", "ra", "rra") and lenA < 2: continue
             if inv in ("sb", "rb", "rrb") and lenB < 2: continue
             if inv in ("ss", "rr", "rrr") and (lenA < 2 or lenB < 2): continue
             prev_s = step_env(A, B, inv)
             if prev_s not in dist:
                 dist[prev_s] = d + 1
                 q.append(prev_s)
    return dist

# =====================================================================
# 3. 자율 규칙 압축기 (N=3, 4만 보고 일반식 & 모듈러스 법칙 증류)
# =====================================================================
def excess_cyclic_descents(stack):
    """스택을 원형 고리로 보았을 때 정렬 기준을 깨는 초과 단절 개수 E(S)"""
    k = len(stack)
    if k <= 1:
        return 0
    descents = sum(1 for i in range(k) if stack[i] > stack[(i + 1) % k])
    return descents - 1  # 정렬된 원형 순열은 항상 descents == 1 이므로 0이 됨

def exact_rotation_ops(A):
    """E(A)==0 이고 B==() 일 때, 1 tick 만에 끝내는 닫힌 일반식"""
    n = len(A)
    idx0 = A.index(0)
    if idx0 == 0:
        return ()
    if idx0 <= n - idx0:
        return ("ra",) * idx0
    return ("rra",) * (n - idx0)

class PushSwapCartridge:
    def __init__(self):
        self.name = "PushSwap_Invariant_v1"
        self.modulus_fn = None
        self.reflex_fn = None
        self.op_priority = {}

class InvariantCompressor:
    def distill_from_small_n(self, train_ns=(3, 4)):
        """N=3, 4의 전이 구조만 검사하여 스케일 불변 모듈러스와 반사 규칙을 스스로 검증·압축"""
        candidate_modulus = lambda A, B: (
            min(A.index(0), len(A) - A.index(0))
            if (len(B) == 0 and excess_cyclic_descents(A) == 0)
            else excess_cyclic_descents(A) + len(B)
        )

        # [검증] N=3, 4의 모든 상태에서 후보 모듈러스가 절대 최소해를 단 1번도 과대평가하지 않는지 확인
        violations = 0
        op_gain_counts = {op: 0 for op in OPS}

        for n in train_ns:
            oracle = build_exact_oracle(n)
            for (A, B), true_d in oracle.items():
                if candidate_modulus(A, B) > true_d:
                    violations += 1
                if true_d > 0:
                    for op in valid_ops(len(A), len(B)):
                        nA, nB = step_env(A, B, op)
                        if oracle[(nA, nB)] == true_d - 1:
                            op_gain_counts[op] += 1

        assert violations == 0, "후보 모듈러스 기각(⊥)"

        cart = PushSwapCartridge()
        cart.modulus_fn = candidate_modulus
        # N=3, 4에서 실제로 최단 경로에 자주 기여한 연산 순으로 우선순위 압축
        cart.op_priority = {op: -op_gain_counts[op] for op in OPS}

        def reflex_rule(A, B):
            # R1: 원형 정렬 궤도 진입 즉시 닫힌 공식으로 종결!
            if len(B) == 0 and excess_cyclic_descents(A) == 0:
                return exact_rotation_ops(A), "R1_Closed_Cyclic_Formula"
            # R2: N<=3 이고 E(A)==1 이면 sa 한 번으로 즉시 R1 궤도 진입!
            if len(B) == 0 and len(A) == 3 and excess_cyclic_descents(A) == 1:
                A1, B1 = step_env(A, B, "sa")
                return ("sa",) + exact_rotation_ops(A1), "R2_N3_OneSwap_Formula"
            return None

        cart.reflex_fn = reflex_rule
        return cart, violations

# =====================================================================
# 4. 가변 순환 고리 코어 (초경량 카트리지 장착 -> 미지의 N=5, N=6 해결)
# =====================================================================
class RecurrentPushSwapCore:
    def __init__(self):
        self.cart = None

    def mount(self, cartridge):
        self.cart = cartridge

    def unmount(self):
        self.cart = None

    def think(self, init_A):
        """단기기억 작업 버퍼 안에서 모듈러스 하한선으로 순환 고리를 돌려 절대 최소 루트 확정"""
        N = len(init_A)
        goal = (tuple(range(N)), ())
        init_B = ()

        # [짧은 반사 고리: 1 tick] 일반식으로 즉시 풀리는 상태면 루프 없이 바로 반환!
        reflex = self.cart.reflex_fn(init_A, init_B)
        if reflex is not None:
            ops, rule_name = reflex
            return ops, rule_name, 1

        # [장경로 집중 고리] 단기기억(best_g) + 모듈러스 하한(f = g + h) 기반 가변 순환 루프
        ticks = 0
        tie_id = 0
        h0 = self.cart.modulus_fn(init_A, init_B)
        # heap 원소: (예상 총 최소비용 f, 현재 스텝 g, 연산 우선순위 점수, tie_id, A, B, ops)
        heap = [(h0, 0, 0, tie_id, init_A, init_B, ())]
        best_g = {(init_A, init_B): 0}

        while heap:
            f, g, _, _, A, B, ops = heapq.heappop(heap)
            ticks += 1

            if (A, B) == goal:
                return ops, "Recurrent_Loop_Optimal", ticks

            if g > best_g.get((A, B), 9999):
                continue

            # 루프 도중 R1(원형 정렬 궤도)에 닿으면 남은 회전은 1번에 닫힌 공식으로 점프!
            if len(B) == 0 and excess_cyclic_descents(A) == 0:
                rot = exact_rotation_ops(A)
                total_g = g + len(rot)
                if total_g < best_g.get(goal, 9999):
                    best_g[goal] = total_g
                    tie_id += 1
                    heapq.heappush(heap, (total_g, total_g, -999, tie_id, goal[0], goal[1], ops + rot))
                continue

            prev_op = ops[-1] if ops else None
            for op in valid_ops(len(A), len(B), prev_op):
                nA, nB = step_env(A, B, op)
                ng = g + 1
                if ng < best_g.get((nA, nB), 9999):
                    best_g[(nA, nB)] = ng
                    nh = self.cart.modulus_fn(nA, nB)
                    tie_id += 1
                    prio = self.cart.op_priority[op]
                    heapq.heappush(heap, (ng + nh, ng, prio, tie_id, nA, nB, ops + (op,)))

        raise RuntimeError("⊥: 도달 불가")

# =====================================================================
# 5. 스케일 확장 검증: N=3,4 학습 -> 미학습 N=5(120개), N=6(720개) 전수 검증!
# =====================================================================
if __name__ == "__main__":
    t0 = time.time()
    compressor = InvariantCompressor()
    cart, viol = compressor.distill_from_small_n(train_ns=(3, 4))
    print(f"=== [1] N=3, 4 기반 자율 불변량 압축 완료 (모듈러스 위반: {viol}회) ===")

    core = RecurrentPushSwapCore()
    core.mount(cart)

    print("\n=== [2] 순환 고리 주관적 시간(Tick) 동작 비교 (미학습 N=5) ===")
    easy_case = (2, 3, 4, 0, 1)   # 원형 정렬 궤도 (눈앞의 답)
    ops1, r1, t1 = core.think(easy_case)
    print(f"  입력 {easy_case} -> 명령어 {ops1} ({len(ops1)}회) | 규칙: {r1} | 소요: {t1} tick (반사)")

    hard_case = (4, 3, 2, 1, 0)   # 완전 역순 꼬임 (고난도 퍼즐)
    ops2, r2, t2 = core.think(hard_case)
    print(f"  입력 {hard_case} -> 명령어 {ops2} ({len(ops2)}회) | 규칙: {r2} | 소요: {t2} ticks (고집중)")

    print("\n=== [3] 전수 최소성 검증 (미학습 N=5 및 N=6 포함!) ===")
    for N in (3, 4, 5, 6):
        oracle = build_exact_oracle(N)
        perms = list(permutations(range(N)))
        suboptimal_count = 0
        wrong_sort_count = 0
        max_ops = 0
        total_ops = 0
        min_ticks, max_ticks, sum_ticks = 999999, 0, 0

        for p in perms:
            ops, _, ticks = core.think(p)
            # 실제로 정렬되는지 물리 검증
            a, b = p, ()
            for op in ops:
                a, b = step_env(a, b, op)
            if (a, b) != (tuple(range(N)), ()):
                wrong_sort_count += 1

            true_min = oracle[(p, ())]
            if len(ops) != true_min:
                suboptimal_count += 1

            max_ops = max(max_ops, len(ops))
            total_ops += len(ops)
            min_ticks = min(min_ticks, ticks)
            max_ticks = max(max_ticks, ticks)
            sum_ticks += ticks

        tag = "(훈련 영역)" if N <= 4 else "(미학습 제로샷 확장!)"
        print(
            f"  N={N} {tag:16s} | 순열 {len(perms):3d}개 전수 | "
            f"오답: {wrong_sort_count} | 최소해 초과(낭비): {suboptimal_count}회! | "
            f"평균/최대 명령어: {total_ops/len(perms):.2f}/{max_ops}회 | "
            f"루프 Ticks(최소/평균/최대): {min_ticks} / {sum_ticks/len(perms):.1f} / {max_ticks}"
        )

    core.unmount()
    print(f"\n총 실행 시간: {time.time() - t0:.2f}초 (카트리지 언마운트 완료, 잔여 지식 메모리 0 Byte)")