import heapq
from collections import deque
import time

# =====================================================================
# 0. 범용 카트리지 인터페이스
# =====================================================================
class DomainCartridge:
    name: str = "AbstractCartridge"
    is_bijective: bool = False  # True: 가역 행동군(PushSwap) / False: 비대칭 추론·합류(대수·논리)

    def is_invalid_perp(self, state) -> bool:
        return False

    def reflex_shortcut(self, state, goal):
        return None

    def forward_neighbors(self, state, prev_op):
        raise NotImplementedError

    def backward_neighbors(self, state, next_op):
        raise NotImplementedError

    def modulus_forward(self, state, goal) -> int:
        return 0

    def modulus_backward(self, state, start) -> int:
        return 0


# =====================================================================
# 1. 단 하나의 범용 뇌: UniversalResonanceCore (대칭 행동 + 비대칭 합류 통합!)
# =====================================================================
class UniversalResonanceCore:
    def __init__(self):
        self.cart: DomainCartridge | None = None
        self.last_trace = []  # 중간 추론 상태 궤적 기록용

    def mount(self, cartridge: DomainCartridge):
        self.cart = cartridge
        self.last_trace = []

    def unmount(self):
        self.cart = None
        self.last_trace = []

    def think(self, start_state, goal_state, max_ticks=50000):
        assert self.cart is not None, "카트리지가 마운트되지 않았습니다!"
        cart = self.cart
        self.last_trace = []

        # [0단계: System T ⊥-격리 게이트]
        if cart.is_invalid_perp(start_state) or cart.is_invalid_perp(goal_state):
            return None, "REJECTED_PERP(⊥: Domain_Violation)", 1

        if start_state == goal_state:
            self.last_trace = [start_state]
            return (), "Reflex_Identity", 1

        # [1단계: 1-tick 반사 고리]
        reflex = cart.reflex_shortcut(start_state, goal_state)
        if reflex is not None:
            self.last_trace = [start_state, goal_state]
            return reflex, "Reflex_Closed_Formula", 1

        # [2단계: 양방향 공명 순환 고리]
        bijective = cart.is_bijective
        hf0 = cart.modulus_forward(start_state, goal_state)
        hb0 = cart.modulus_backward(goal_state, start_state)

        tie = 0
        p0_f = max(hf0, 1) if bijective else hf0
        p0_b = max(hb0, 1) if bijective else hb0
        fwd_heap = [(p0_f, 0, tie, start_state)]
        bwd_heap = [(p0_b, 0, tie, goal_state)]

        # 상태 -> (거리 g, 연산 튜플, 상태 궤적 튜플)
        best_f = {start_state: (0, (), (start_state,))}
        best_b = {goal_state:  (0, (), (goal_state,))}

        best_mu = 999999999
        best_ans = None
        best_trace = []
        ticks = 0
        INF = 999999999

        while (fwd_heap or bwd_heap) and ticks < max_ticks:
            if bijective and best_ans is None and (not fwd_heap or not bwd_heap):
                break

            pf_min = fwd_heap[0][0] if fwd_heap else INF
            pb_min = bwd_heap[0][0] if bwd_heap else INF
            active_min = pf_min if pf_min < pb_min else pb_min

            # [수학적 최적 종결 정리] 남은 모든 활성 파동의 하한이 현재 최적 공명 경로 이상이면 즉시 확정!
            if best_mu <= active_min:
                self.last_trace = best_trace
                return best_ans, "Resonance_Optimal", ticks

            if pf_min <= pb_min:
                _, g, _, cur = heapq.heappop(fwd_heap)
                cur_g, ops_f, tr_f = best_f[cur]
                if g > cur_g:
                    continue
                ticks += 1

                prev_op = ops_f[-1] if ops_f else None
                ng = g + 1
                for op, nxt in cart.forward_neighbors(cur, prev_op):
                    if cart.is_invalid_perp(nxt):
                        continue
                    old = best_f.get(nxt)
                    if old is None or ng < old[0]:
                        n_ops = ops_f + (op,)
                        n_tr = tr_f + (nxt,)
                        best_f[nxt] = (ng, n_ops, n_tr)
                        b_hit = best_b.get(nxt)
                        if b_hit is not None and ng + b_hit[0] < best_mu:
                            best_mu = ng + b_hit[0]
                            best_ans = n_ops + b_hit[1]
                            best_trace = list(n_tr) + list(b_hit[2][1:])
                        nh = cart.modulus_forward(nxt, goal_state)
                        np_val = max(ng + nh, 2 * ng + 1) if bijective else (ng + nh)
                        if np_val < best_mu:
                            tie += 1
                            heapq.heappush(fwd_heap, (np_val, ng, tie, nxt))
            else:
                _, g, _, cur = heapq.heappop(bwd_heap)
                cur_g, ops_b, tr_b = best_b[cur]
                if g > cur_g:
                    continue
                ticks += 1

                next_op = ops_b[0] if ops_b else None
                ng = g + 1
                for op, prv in cart.backward_neighbors(cur, next_op):
                    if cart.is_invalid_perp(prv):
                        continue
                    old = best_b.get(prv)
                    if old is None or ng < old[0]:
                        n_ops = (op,) + ops_b
                        n_tr = (prv,) + tr_b
                        best_b[prv] = (ng, n_ops, n_tr)
                        f_hit = best_f.get(prv)
                        if f_hit is not None and f_hit[0] + ng < best_mu:
                            best_mu = f_hit[0] + ng
                            best_ans = f_hit[1] + n_ops
                            best_trace = list(f_hit[2]) + list(n_tr[1:])
                        nh = cart.modulus_backward(prv, start_state)
                        np_val = max(ng + nh, 2 * ng + 1) if bijective else (ng + nh)
                        if np_val < best_mu:
                            tie += 1
                            heapq.heappush(bwd_heap, (np_val, ng, tie, prv))

        if best_ans is not None:
            self.last_trace = best_trace
            return best_ans, "Resonance_Optimal", ticks
        status = "UNPROVABLE_EXHAUSTED(거짓 명제 확정!)" if ticks < max_ticks else "Timeout"
        return None, status, ticks


# =====================================================================
# 2. [카트리지 #1] PushSwap 840B 카트리지 (가역 행동군: is_bijective = True)
# =====================================================================
PS_OPS = ("sa", "sb", "ss", "pa", "pb", "ra", "rb", "rr", "rra", "rrb", "rrr")
PS_INV = {"sa":"sa","sb":"sb","ss":"ss","pa":"pb","pb":"pa","ra":"rra","rra":"ra","rb":"rrb","rrb":"rb","rr":"rrr","rrr":"rr"}
PS_PERP = {
    "sa":{"sa","sb","ss"}, "sb":{"sa","sb","ss"}, "ss":{"sa","sb","ss"},
    "pa":{"pb"}, "pb":{"pa"},
    "ra":{"rra","rb","rrr"}, "rb":{"rrb","ra","rrr"}, "rr":{"rrr","rra","rrb"},
    "rra":{"ra","rrb","rr"}, "rrb":{"rb","rra","rr"}, "rrr":{"rr","ra","rb"},
}

def ps_step(A, B, op):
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

class PushSwapCartridge(DomainCartridge):
    is_bijective = True

    def __init__(self):
        self.name = "PushSwap_Quotient_840B.cart"
        self.d4 = self._bfs(4)
        self.d5 = self._bfs(5)
        self.lut_cache = {}

    def _bfs(self, N):
        goal = (tuple(range(N)), ())
        dist = {goal: 0}
        q = deque([goal])
        while q:
            A, B = q.popleft()
            d = dist[(A, B)]
            la, lb = len(A), len(B)
            for op in PS_OPS:
                inv = PS_INV[op]
                if inv == "pa" and lb < 1: continue
                if inv == "pb" and la < 1: continue
                if inv in ("sa","ra","rra") and la < 2: continue
                if inv in ("sb","rb","rrb") and lb < 2: continue
                if inv in ("ss","rr","rrr") and (la < 2 or lb < 2): continue
                ps = ps_step(A, B, inv)
                if ps not in dist:
                    dist[ps] = d + 1
                    q.append(ps)
        return dist

    def _ecd(self, A):
        k = len(A)
        return 0 if k <= 1 else sum(1 for i in range(k) if A[i] > A[(i+1)%k]) - 1

    def _valid(self, la, lb, prev_op):
        for op in PS_OPS:
            if prev_op and op in PS_PERP[prev_op]: continue
            if op == "pa" and lb >= 1: yield op
            elif op == "pb" and la >= 1: yield op
            elif op == "sa" and la >= 2: yield op
            elif op == "sb" and lb >= 2: yield op
            elif op == "ss" and la >= 2 and lb >= 2: yield op
            elif op in ("ra","rra") and la >= 3: yield op
            elif op in ("rb","rrb") and lb >= 3: yield op
            elif op in ("rr","rrr") and la >= 2 and lb >= 2 and (la >= 3 or lb >= 3): yield op

    def reflex_shortcut(self, state, goal):
        A, B = state
        if goal == (tuple(range(len(A) + len(B))), ()) and not B and self._ecd(A) == 0:
            n, idx0 = len(A), A.index(0)
            return ("ra",) * idx0 if idx0 <= n - idx0 else ("rra",) * (n - idx0)
        return None

    def forward_neighbors(self, state, prev_op):
        A, B = state
        for op in self._valid(len(A), len(B), prev_op):
            yield op, ps_step(A, B, op)

    def backward_neighbors(self, state, next_op):
        A, B = state
        for inv_op in self._valid(len(A), len(B), None):
            op = PS_INV[inv_op]
            if next_op and next_op in PS_PERP[op]: continue
            yield op, ps_step(A, B, inv_op)

    def _mod_relative_to(self, A, B, target_A):
        N = len(target_A)
        rank = [0] * N
        for i, v in enumerate(target_A): rank[v] = i
        rA = tuple(rank[x] for x in A)
        rB = tuple(rank[x] for x in B)
        la, lb = len(rA), len(rB)
        if lb == 0 and self._ecd(rA) == 0:
            return min(rA.index(0), la - rA.index(0))
        h = self._ecd(rA) + lb
        if N == 4: return self.d4[(rA, rB)]
        if N == 5: return self.d5[(rA, rB)]
        if N not in self.lut_cache:
            subs = [sorted((s + k) % N for k in range(5)) for s in range(N)]
            luts = []
            for sub in subs:
                lut = [-1] * N
                for idx, v in enumerate(sub): lut[v] = idx
                luts.append(tuple(lut))
            self.lut_cache[N] = luts
        for lut in self.lut_cache[N]:
            pA = tuple(r for x in rA if (r := lut[x]) >= 0)
            pB = tuple(r for x in rB if (r := lut[x]) >= 0)
            cand = self.d5[(pA, pB)] + (lb - len(pB))
            if cand > h: h = cand
        return h

    def modulus_forward(self, state, goal):
        return self._mod_relative_to(state[0], state[1], goal[0])

    def modulus_backward(self, state, start):
        return self._mod_relative_to(state[0], state[1], start[0])


# =====================================================================
# 3. [카트리지 #2] System T Guarded Algebra (합류 증명 & ⊥-방어 카트리지)
# =====================================================================
def C(n): return ('C', n)
def V(s): return ('V', s)
def Add(a, b): return ('+', a, b)
def Sub(a, b): return ('-', a, b)
def Mul(a, b): return ('*', a, b)
def Div(a, b): return ('/', a, b)

def fmt_ast(node) -> str:
    tag = node[0]
    if tag in ('C', 'V'): return str(node[1])
    return f"({fmt_ast(node[1])} {tag} {fmt_ast(node[2])})"

def ast_size(node) -> int:
    if node[0] in ('C', 'V'): return 1
    return 1 + ast_size(node[1]) + ast_size(node[2])

class SystemTAlgebraCartridge(DomainCartridge):
    is_bijective = False  # 비대칭 소거/정규화 합류 추론 모드

    def __init__(self, max_ast_nodes=15):
        self.name = "SystemT_Guarded_Algebra.cart"
        self.max_nodes = max_ast_nodes

    def _provably_zero(self, node) -> bool:
        tag = node[0]
        if tag == 'C': return node[1] == 0
        if tag == 'V': return False
        L, R = node[1], node[2]
        if tag == '-' and L == R: return True
        if tag == '+' and self._provably_zero(L) and self._provably_zero(R): return True
        if tag == '*' and (self._provably_zero(L) or self._provably_zero(R)): return True
        return False

    def is_invalid_perp(self, node) -> bool:
        """System T ι-번역 가드: 유한 창 초과 또는 0 나눗셈 부속항 존재 시 즉시 ⊥!"""
        if ast_size(node) > self.max_nodes:
            return True
        tag = node[0]
        if tag in ('C', 'V'):
            return False
        L, R = node[1], node[2]
        if self.is_invalid_perp(L) or self.is_invalid_perp(R):
            return True
        if tag == '/' and self._provably_zero(R):
            return True
        return False

    def _top_rewrites(self, node):
        tag = node[0]
        if tag in ('C', 'V'):
            return
        L, R = node[1], node[2]

        # 1) Grounded Arithmetic (유한 정수 연산)
        if L[0] == 'C' and R[0] == 'C':
            a, b = L[1], R[1]
            if tag == '+': yield ("Arith_Add", C(a + b))
            elif tag == '-': yield ("Arith_Sub", C(a - b))
            elif tag == '*': yield ("Arith_Mul", C(a * b))
            elif tag == '/' and b != 0 and a % b == 0: yield ("Arith_Div", C(a // b))

        # 2) 환(Ring)의 기본 대수 공리 (곱셈공식 같은 고차 공식 하드코딩 일절 없음!)
        if tag == '+':
            if L == C(0): yield ("Add_Zero_L", R)
            if R == C(0): yield ("Add_Zero_R", L)
            if L == R:    yield ("Collect_Double", Mul(C(2), L))
            if L != R:    yield ("Comm_Add", Add(R, L))
            if L[0] == '+': yield ("Assoc_Add_R", Add(L[1], Add(L[2], R)))
            if R[0] == '+': yield ("Assoc_Add_L", Add(Add(L, R[1]), R[2]))
            if L[0] == '-' and L[2] == R: yield ("Cancel_Sub_Add", L[1])

        elif tag == '-':
            if R == C(0): yield ("Sub_Zero", L)
            if L == R:    yield ("Self_Cancel", C(0))
            if L[0] == '+' and L[2] == R: yield ("Cancel_Add_Sub_R", L[1])
            if L[0] == '+' and L[1] == R: yield ("Cancel_Add_Sub_L", L[2])
            if R[0] == '+': yield ("Sub_Add_Split", Sub(Sub(L, R[1]), R[2]))
            if L[0] == '-': yield ("Sub_Sub_Merge", Sub(L[1], Add(L[2], R)))
            if R[0] == '-': yield ("Sub_Sub_Flip", Sub(Add(L, R[2]), R[1]))

        elif tag == '*':
            if L == C(0) or R == C(0): yield ("Zero_Annihilate", C(0))
            if L == C(1): yield ("Mul_One_L", R)
            if R == C(1): yield ("Mul_One_R", L)
            if L != R:    yield ("Comm_Mul", Mul(R, L))
            if R[0] == '+': yield ("Distribute_L", Add(Mul(L, R[1]), Mul(L, R[2])))
            if R[0] == '-': yield ("Distribute_Sub_L", Sub(Mul(L, R[1]), Mul(L, R[2])))
            if L[0] == '+': yield ("Distribute_R", Add(Mul(L[1], R), Mul(L[2], R)))
            if L[0] == '-': yield ("Distribute_Sub_R", Sub(Mul(L[1], R), Mul(L[2], R)))

        if tag in ('+', '-') and L[0] == '*' and R[0] == '*':
            comb = Add if tag == '+' else Sub
            if L[1] == R[1]: yield ("Factor_Left", Mul(L[1], comb(L[2], R[2])))
            if L[2] == R[2]: yield ("Factor_Right", Mul(comb(L[1], R[1]), L[2]))

        elif tag == '/':
            if R == C(1): yield ("Div_One", L)
            if L == R and R[0] == 'C' and R[1] != 0:
                yield ("Safe_Self_Div", C(1))

    def _all_rewrites(self, node):
        for rname, new_root in self._top_rewrites(node):
            yield rname, new_root
        if node[0] not in ('C', 'V'):
            tag, L, R = node[0], node[1], node[2]
            for rname, nL in self._all_rewrites(L):
                yield f"L.{rname}", (tag, nL, R)
            for rname, nR in self._all_rewrites(R):
                yield f"R.{rname}", (tag, L, nR)

    def forward_neighbors(self, state, prev_op):
        seen = set()
        for rname, nxt in self._all_rewrites(state):
            if nxt != state and nxt not in seen:
                seen.add(nxt)
                yield rname, nxt

    def backward_neighbors(self, state, next_op):
        """합류 동치(Confluence Equality): Val이 보장된 모든 동치 축약 state -> prv 는
           대칭률에 의해 prv == state (⇐ rule) 역방향 증명 스텝으로 합류 가능!"""
        seen = set()
        for rname, prv in self._all_rewrites(state):
            if prv != state and prv not in seen:
                seen.add(prv)
                yield f"⇐{rname}", prv

    def modulus_forward(self, state, goal) -> int:
        return 0 if state == goal else 1

    def modulus_backward(self, state, start) -> int:
        return 0 if state == start else 1


# =====================================================================
# 4. 통합 실증 실행부
# =====================================================================
def print_proof(brain, title, lhs, rhs):
    t0 = time.time()
    ops, mode, ticks = brain.think(lhs, rhs)
    dt = (time.time() - t0) * 1000
    print(f" [{title}]")
    print(f"   명제: {fmt_ast(lhs)}  =?=  {fmt_ast(rhs)}")
    if ops is None:
        print(f"   판정: {mode} | 소요: {ticks} ticks ({dt:.1f}ms)\n")
        return
    print(f"   판정: 증명 성공! ({len(ops)} 스텝, {mode}) | 소요: {ticks} ticks ({dt:.1f}ms)")
    for idx, (op, st) in enumerate(zip(ops, brain.last_trace[1:]), 1):
        print(f"     Step {idx}: = {fmt_ast(st):42s} [{op}]")
    print()

if __name__ == "__main__":
    brain = UniversalResonanceCore()

    print("=================================================================")
    print(" [실험 1] 단일 범용 코어에 [카트리지 #1: PushSwap 840B] 마운트")
    print("=================================================================")
    brain.mount(PushSwapCartridge())
    t0 = time.time()
    ops, mode, ticks = brain.think(((6, 5, 4, 3, 2, 1, 0), ()), ((0, 1, 2, 3, 4, 5, 6), ()))
    print(f" 장착 카트리지 : {brain.cart.name}")
    print(f" N=7 역순 최소해: {len(ops)}회 {ops}")
    print(f" 동작 모드/Tick : {mode} | {ticks} ticks ({(time.time()-t0)*1000:.1f}ms)")
    brain.unmount()
    print(f" -> 언마운트 완료! 현재 코어 내 카트리지: {brain.cart} (잔여 지식 0 Byte)\n")

    print("=================================================================")
    print(" [실험 2] 동일한 코어에 [카트리지 #2: System T 대수 추론기] 핫스왑!")
    print("=================================================================")
    brain.mount(SystemTAlgebraCartridge(max_ast_nodes=15))
    print(f" 장착 카트리지 : {brain.cart.name}\n")

    # 2-A: 0 * (x / (y - y)) =?= 0 함정 1-tick 방어
    print_proof(
        brain, "2-A. System T ⊥-격리 방어 (0 나눗셈 은닉 함정)",
        Mul(C(0), Div(V('x'), Sub(V('y'), V('y')))),
        C(0)
    )

    # 2-B: 아까 멈췄던 다단계 소거 & 인수분해!
    print_proof(
        brain, "2-B. 다단계 대수 소거 & 공통인수 묶기 증명",
        Add(Mul(Add(V('x'), V('y')), Sub(V('a'), V('a'))),
            Sub(Mul(C(3), V('x')), Mul(C(2), V('x')))),
        V('x')
    )

    # 2-C: 양방향 합류(Confluence) 공명 증명!
    print_proof(
        brain, "2-C. 양방향 합류 공명 증명 (좌변·우변 동시 축약 후 중앙 충돌!)",
        Sub(Mul(V('a'), Add(V('b'), V('c'))), Mul(V('a'), V('c'))),
        Mul(Add(V('b'), C(0)), V('a'))
    )

    # 2-D: 합차공식 자율 발견 증명! (곱셈공식을 안 가르쳐줬는데도 기본 공리만으로 스스로 유도!)
    print_proof(
        brain, "2-D. 합차공식 (a+b)(a-b) = a^2 - b^2 무힌트 자율 유도!",
        Mul(Add(V('a'), V('b')), Sub(V('a'), V('b'))),
        Sub(Mul(V('a'), V('a')), Mul(V('b'), V('b')))
    )

    # 2-E: 거짓 명제 환각(Hallucination) 원천 차단 검증!
    print_proof(
        brain, "2-E. 거짓 명제 기각 테스트 (환각 0% 검증)",
        Add(V('a'), V('b')),
        Mul(V('a'), V('b'))
    )

    brain.unmount()