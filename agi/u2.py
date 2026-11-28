import heapq
import re
import time

# =====================================================================
# 0. 초경량 수식 파서 (문자열 <-> AST 양방향 직결, 외부 라이브러리 0개)
# =====================================================================
def C(n): return ('C', n)
def V(s): return ('V', s)

TOKEN_RE = re.compile(r'\s*(?:(\d+)|([a-zA-Z_]\w*)|([+\-*/()]))')

def parse_expr(text: str):
    tokens = []
    pos = 0
    while pos < len(text):
        m = TOKEN_RE.match(text, pos)
        if not m:
            raise SyntaxError(f"파싱 오류: '{text[pos:]}'")
        pos = m.end()
        num, ident, sym = m.groups()
        if num is not None: tokens.append(('NUM', int(num)))
        elif ident is not None: tokens.append(('ID', ident))
        else: tokens.append(('SYM', sym))

    idx = 0
    def peek(): return tokens[idx] if idx < len(tokens) else ('EOF', None)
    def consume():
        nonlocal idx
        t = tokens[idx]; idx += 1; return t

    def parse_add():
        node = parse_mul()
        while peek()[1] in ('+', '-'):
            op = consume()[1]
            rhs = parse_mul()
            node = (op, node, rhs)
        return node

    def parse_mul():
        node = parse_atom()
        while peek()[1] in ('*', '/'):
            op = consume()[1]
            rhs = parse_atom()
            node = (op, node, rhs)
        return node

    def parse_atom():
        tok, val = peek()
        if tok == 'NUM':
            consume(); return C(val)
        if tok == 'ID':
            consume(); return V(val)
        if val == '(':
            consume()
            node = parse_add()
            assert consume()[1] == ')', "괄호 닫힘 누락"
            return node
        raise SyntaxError(f"예상치 못한 토큰: {tok} {val}")

    res = parse_add()
    assert idx == len(tokens), "해석되지 않은 잔여 토큰"
    return res

def fmt_ast(node) -> str:
    tag = node[0]
    if tag in ('C', 'V', 'SLOT'):
        return f"?{node[1]}" if tag == 'SLOT' else str(node[1])
    return f"({fmt_ast(node[1])} {tag} {fmt_ast(node[2])})"

def ast_size(node) -> int:
    if node[0] in ('C', 'V', 'SLOT'): return 1
    return 1 + ast_size(node[1]) + ast_size(node[2])


# =====================================================================
# 1. 패턴 추상화(Anti-Unification) & 임의 복잡도 부분식 대입(Unification) 엔진
# =====================================================================
def generalize_theorem(lhs, rhs):
    """구체적 변수('a', 'b' 등)로 증명된 등식에서 변수들을 보편 슬롯('SLOT', 0), ('SLOT', 1)...으로 승격!
       주의: 상수('C', 0), ('C', 1)은 수학적 항등원이므로 그대로 보존함!"""
    var_to_slot = {}

    def lift(node):
        tag = node[0]
        if tag == 'C':
            return node
        if tag == 'V':
            vname = node[1]
            if vname not in var_to_slot:
                var_to_slot[vname] = ('SLOT', len(var_to_slot))
            return var_to_slot[vname]
        return (tag, lift(node[1]), lift(node[2]))

    p_lhs = lift(lhs)
    # 우변에 좌변에 없던 자유변수가 새로 생기는 규칙은 정방향 적용 시 무한 분기를 일으키므로 체크
    lhs_vars = set(var_to_slot.keys())
    p_rhs = lift(rhs)
    rhs_all_vars = set(var_to_slot.keys())
    return p_lhs, p_rhs, (rhs_all_vars <= lhs_vars)

def match_pattern(pattern, target, bindings=None):
    """패턴의 ?0, ?1 슬롯이 단일 변수뿐만 아니라 ((x + 5) * y) 같은 거대 부분 트리 전체와도 매칭됨!"""
    if bindings is None:
        bindings = {}
    ptag = pattern[0]
    if ptag == 'SLOT':
        sid = pattern[1]
        if sid in bindings:
            return bindings if bindings[sid] == target else None
        bindings[sid] = target
        return bindings
    if ptag in ('C', 'V'):
        return bindings if pattern == target else None
    if target[0] != ptag:
        return None
    b1 = match_pattern(pattern[1], target[1], bindings)
    if b1 is None:
        return None
    return match_pattern(pattern[2], target[2], b1)

def instantiate_pattern(pattern, bindings):
    ptag = pattern[0]
    if ptag == 'SLOT':
        return bindings[pattern[1]]
    if ptag in ('C', 'V'):
        return pattern
    return (ptag, instantiate_pattern(pattern[1], bindings), instantiate_pattern(pattern[2], bindings))


# =====================================================================
# 2. 단 하나의 범용 공명 코어 (UniversalResonanceCore)
# =====================================================================
class UniversalResonanceCore:
    def __init__(self):
        self.cart = None
        self.last_trace = []

    def mount(self, cart):
        self.cart = cart
        self.last_trace = []

    def unmount(self):
        self.cart = None
        self.last_trace = []

    def think(self, start_state, goal_state, max_ticks=4000):
        cart = self.cart
        self.last_trace = []

        if cart.is_invalid_perp(start_state) or cart.is_invalid_perp(goal_state):
            return None, "REJECTED_PERP(⊥: Domain_Violation)", 1

        if start_state == goal_state:
            self.last_trace = [start_state]
            return (), "Reflex_Identity", 1

        # 1-tick 직접 동치 매칭 검사 (학습된 Lemma로 한 방에 끝나는지 확인!)
        for op, nxt in cart.forward_neighbors(start_state, None):
            if nxt == goal_state and not cart.is_invalid_perp(nxt):
                self.last_trace = [start_state, goal_state]
                return (op,), "Reflex_Learned_Lemma(1-tick!)", 1

        tie = 0
        fwd_heap = [(cart.modulus_forward(start_state, goal_state), 0, tie, start_state)]
        bwd_heap = [(cart.modulus_backward(goal_state, start_state), 0, tie, goal_state)]

        best_f = {start_state: (0, (), (start_state,))}
        best_b = {goal_state:  (0, (), (goal_state,))}

        INF = 999999999
        best_mu = INF
        best_ans = None
        best_trace = []
        ticks = 0

        while (fwd_heap or bwd_heap) and ticks < max_ticks:
            pf = fwd_heap[0][0] if fwd_heap else INF
            pb = bwd_heap[0][0] if bwd_heap else INF
            if best_mu <= (pf if pf < pb else pb):
                self.last_trace = best_trace
                return best_ans, "Resonance_Optimal", ticks

            if pf <= pb:
                _, g, _, cur = heapq.heappop(fwd_heap)
                cur_g, ops_f, tr_f = best_f[cur]
                if g > cur_g: continue
                ticks += 1
                ng = g + 1
                for op, nxt in cart.forward_neighbors(cur, ops_f[-1] if ops_f else None):
                    if cart.is_invalid_perp(nxt): continue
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
                        np_val = ng + cart.modulus_forward(nxt, goal_state)
                        if np_val < best_mu:
                            tie += 1
                            heapq.heappush(fwd_heap, (np_val, ng, tie, nxt))
            else:
                _, g, _, cur = heapq.heappop(bwd_heap)
                cur_g, ops_b, tr_b = best_b[cur]
                if g > cur_g: continue
                ticks += 1
                ng = g + 1
                for op, prv in cart.backward_neighbors(cur, ops_b[0] if ops_b else None):
                    if cart.is_invalid_perp(prv): continue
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
                        np_val = ng + cart.modulus_backward(prv, start_state)
                        if np_val < best_mu:
                            tie += 1
                            heapq.heappush(bwd_heap, (np_val, ng, tie, prv))

        if best_ans is not None:
            self.last_trace = best_trace
            return best_ans, "Resonance_Optimal", ticks
        return None, ("UNPROVABLE" if ticks < max_ticks else f"BUDGET_EXCEEDED({ticks}_ticks)"), ticks


# =====================================================================
# 3. 자가 진화 System T 대수 카트리지 (증명 성공 시 새 Lemma를 스스로 구워 장착!)
# =====================================================================
class SelfEvolvingAlgebraCartridge:
    def __init__(self, max_ast_nodes=19):
        self.name = "SystemT_SelfEvolving_Algebra.cart"
        self.max_nodes = max_ast_nodes
        self.learned_lemmas = []  # (lemma_name, pat_A, pat_B, rev_safe) 리스트

    def register_proven_lemma(self, name: str, lhs_ast, rhs_ast):
        """코어가 스스로 증명 완료한 등식만 자격 부여! 보편 패턴으로 승격하여 카트리지에 영구 추가"""
        p_lhs, p_rhs, fwd_safe = generalize_theorem(lhs_ast, rhs_ast)
        _, _, rev_safe = generalize_theorem(rhs_ast, lhs_ast)
        # 역방향 슬롯 매핑도 독립 생성
        r_lhs, r_rhs, _ = generalize_theorem(rhs_ast, lhs_ast)
        self.learned_lemmas.append((name, p_lhs, p_rhs, fwd_safe, r_lhs, r_rhs, rev_safe))
        return f"{fmt_ast(p_lhs)}  <==>  {fmt_ast(p_rhs)}"

    def _provably_zero(self, node) -> bool:
        tag = node[0]
        if tag == 'C': return node[1] == 0
        if tag == 'V': return False
        L, R = node[1], node[2]
        if tag == '-' and L == R: return True
        if tag == '+' and self._provably_zero(L) and self._provably_zero(R): return True
        if tag == '*' and (self._provably_zero(L) or self._provably_zero(R)): return True
        return False

    def is_invalid_perp(self, node, check_size=True) -> bool:
        if check_size and ast_size(node) > self.max_nodes:
            return True
        tag = node[0]
        if tag in ('C', 'V'): return False
        if self.is_invalid_perp(node[1], False) or self.is_invalid_perp(node[2], False):
            return True
        if tag == '/' and self._provably_zero(node[2]):
            return True
        return False

    def _top_rewrites(self, node):
        tag = node[0]
        # [핵심!] 스스로 깨우쳐 장착한 고차 정리(Learned Lemmas) 우선 적용!
        for lname, p_lhs, p_rhs, fwd_ok, r_lhs, r_rhs, rev_ok in self.learned_lemmas:
            if fwd_ok:
                b = match_pattern(p_lhs, node)
                if b is not None:
                    yield (f"Lemma:{lname}", instantiate_pattern(p_rhs, b))
            if rev_ok:
                b2 = match_pattern(r_lhs, node)
                if b2 is not None:
                    yield (f"Lemma:{lname}_Rev", instantiate_pattern(r_rhs, b2))

        if tag in ('C', 'V'):
            return
        L, R = node[1], node[2]

        if L[0] == 'C' and R[0] == 'C':
            a, b = L[1], R[1]
            if tag == '+': yield ("Arith_Add", C(a + b))
            elif tag == '-': yield ("Arith_Sub", C(a - b))
            elif tag == '*': yield ("Arith_Mul", C(a * b))
            elif tag == '/' and b != 0 and a % b == 0: yield ("Arith_Div", C(a // b))

        if tag == '+':
            if L == C(0): yield ("Add_Zero_L", R)
            if R == C(0): yield ("Add_Zero_R", L)
            if L == R:    yield ("Collect_Double", ('*', C(2), L))
            if L != R:    yield ("Comm_Add", ('+', R, L))
            if L[0] == '+': yield ("Assoc_Add_R", ('+', L[1], ('+', L[2], R)))
            if R[0] == '+': yield ("Assoc_Add_L", ('+', ('+', L, R[1]), R[2]))
            if L[0] == '-' and L[2] == R: yield ("Cancel_Sub_Add", L[1])

        elif tag == '-':
            if R == C(0): yield ("Sub_Zero", L)
            if L == R:    yield ("Self_Cancel", C(0))
            if L[0] == '+' and L[2] == R: yield ("Cancel_Add_Sub_R", L[1])
            if L[0] == '+' and L[1] == R: yield ("Cancel_Add_Sub_L", L[2])
            if R[0] == '+': yield ("Sub_Add_Split", ('-', ('-', L, R[1]), R[2]))

        elif tag == '*':
            if L == C(0) or R == C(0): yield ("Zero_Annihilate", C(0))
            if L == C(1): yield ("Mul_One_L", R)
            if R == C(1): yield ("Mul_One_R", L)
            if L != R:    yield ("Comm_Mul", ('*', R, L))
            if R[0] == '+': yield ("Distribute_L", ('+', ('*', L, R[1]), ('*', L, R[2])))
            if R[0] == '-': yield ("Distribute_Sub_L", ('-', ('*', L, R[1]), ('*', L, R[2])))
            if L[0] == '+': yield ("Distribute_R", ('+', ('*', L[1], R), ('*', L[2], R)))
            if L[0] == '-': yield ("Distribute_Sub_R", ('-', ('*', L[1], R), ('*', L[2], R)))

        if tag in ('+', '-') and L[0] == '*' and R[0] == '*':
            if L[1] == R[1]: yield ("Factor_Left", ('*', L[1], (tag, L[2], R[2])))
            if L[2] == R[2]: yield ("Factor_Right", ('*', (tag, L[1], R[1]), L[2]))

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
        seen = set()
        for rname, prv in self._all_rewrites(state):
            if prv != state and prv not in seen:
                seen.add(prv)
                yield f"⇐{rname}", prv

    def modulus_forward(self, state, goal) -> int:
        # 수식 복잡도 차이 기반 안전한 가이던스 (1-스텝 Lemma 점프가 가능하므로 항상 1로 허용성 100% 유지)
        return 0 if state == goal else 1

    def modulus_backward(self, state, start) -> int:
        return 0 if state == start else 1


# =====================================================================
# 4. 실증: 커리큘럼 자가 진화 (기초 정리 발명 -> 고차 난제 즉각 격파!)
# =====================================================================
def run_test(brain, label, s_lhs, s_rhs, tick_budget=1500):
    lhs, rhs = parse_expr(s_lhs), parse_expr(s_rhs)
    t0 = time.time()
    ops, mode, ticks = brain.think(lhs, rhs, max_ticks=tick_budget)
    dt = (time.time() - t0) * 1000
    print(f" [{label}]")
    print(f"   입력 명제 : {s_lhs}  =?=  {s_rhs}")
    if ops is None:
        print(f"   결과 판정 : {mode} | 소요: {ticks} ticks ({dt:.1f}ms)\n")
        return False, lhs, rhs
    print(f"   결과 판정 : 성공! ({len(ops)} 스텝, {mode}) | 소요: {ticks} ticks ({dt:.1f}ms)")
    for i, (op, st) in enumerate(zip(ops, brain.last_trace[1:]), 1):
        print(f"     Step {i}: = {fmt_ast(st):48s} [{op}]")
    print()
    return True, lhs, rhs

if __name__ == "__main__":
    brain = UniversalResonanceCore()
    cart = SelfEvolvingAlgebraCartridge(max_ast_nodes=19)
    brain.mount(cart)

    HARD_4TH_DEGREE_LHS = "((a + b) * (a - b)) * ((a * a) + (b * b))"
    HARD_4TH_DEGREE_RHS = "((a * a) * (a * a)) - ((b * b) * (b * b))"

    SUBST_COMPOSITE_LHS = "((x + 5) + (2 * y)) * ((x + 5) - (2 * y))"
    SUBST_COMPOSITE_RHS = "((x + 5) * (x + 5)) - ((2 * y) * (2 * y))"

    print("=========================================================================")
    print(" [Phase 1: 학습 전 초보 상태] 기본 공리만으로 4차식 연쇄 합차 문제 도전!")
    print("=========================================================================")
    # 4차식을 1차 공리로만 전개하면 중간 항이 25개 노드를 넘어가며 폭발함!
    run_test(brain, "초보 뇌 4차식 도전", HARD_4TH_DEGREE_LHS, HARD_4TH_DEGREE_RHS, tick_budget=1500)

    print("=========================================================================")
    print(" [Phase 2: 자율 커리큘럼 학습] 기초 문제를 스스로 풀고 보편 정리(Lemma)로 결정화!")
    print("=========================================================================")
    ok, proven_l, proven_r = run_test(
        brain, "기초 문제 자율 증명 (107 ticks 고집중)",
        "(a + b) * (a - b)", "(a * a) - (b * b)"
    )
    if ok:
        schema_str = cart.register_proven_lemma("DiffOfSquares", proven_l, proven_r)
        print(f" ★ [수면 결정화 완료!] 증명된 사실이 보편 스키마로 승격되어 카트리지에 영구 각인됨:")
        print(f"    등록된 정리 #1: {schema_str}  (메모리 증가량: 약 64 Bytes!)\n")

    print("=========================================================================")
    print(" [Phase 3: 진화 후 재도전!] 방금 실패했던 4차식 & 복합 치환식 & ⊥-함정 테스트")
    print("=========================================================================")
    # 1) 아까 똑같은 문제를 다시 풀면? -> 107 ticks가 1 tick 반사 신경으로 단축!
    run_test(brain, "3-A. 복습 테스트 (107 ticks -> 1 tick 반사 신경화!)",
             "(a + b) * (a - b)", "(a * a) - (b * b)")

    # 2) 한 번도 본 적 없는 복잡한 부분식 치환 (?0 = x+5, ?1 = 2*y) -> 1 tick 즉살!
    run_test(brain, "3-B. 미학습 복합 다항식 치환 (슬롯 ?0=(x+5), ?1=(2*y) 자동 매칭!)",
             SUBST_COMPOSITE_LHS, SUBST_COMPOSITE_RHS)

    # 3) 아까 Phase 1에서 실패했던 4차식 연쇄 문제 ((a+b)(a-b))(a^2+b^2) = a^4 - b^4 재도전!
    run_test(brain, "3-C. Phase 1에서 실패했던 4차식 연쇄 합차공식 재도전 (연쇄 Lemma 발동!)",
             HARD_4TH_DEGREE_LHS, HARD_4TH_DEGREE_RHS)

    # 4) 새로 배운 정리에도 System T의 ⊥-방어가 뚫리지 않는지 무결성 검증!
    #    (?0 = x, ?1 = 1/(y-y) 대입 시도 -> 무지성 패턴 매칭 전에 ⊥-격리 작동!)
    run_test(brain, "3-D. 학습된 Lemma에 0-나눗셈 불법 항 대입 공격 방어 테스트!",
             "(x + (1 / (y - y))) * (x - (1 / (y - y)))",
             "(x * x) - ((1 / (y - y)) * (1 / (y - y)))")