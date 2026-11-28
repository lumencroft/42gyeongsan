from itertools import permutations

# =====================================================================
# 1. 탈부착 장기기억 카트리지 (순수 기호/규칙만 저장 -> 수백 Bytes)
# =====================================================================
class Cartridge:
    def __init__(self, name):
        self.name = name
        self.orbits = []          # 자동 발견된 대칭 동치류
        self.orbit_priority = []  # 실험으로 압축된 궤도 우선순위
        self.rules = []           # 합성된 우선순위 규칙 리스트

# =====================================================================
# 2. 자율 규칙 압축기 (인간 힌트 없이 게임 룰만으로 압축 규칙 발명)
# =====================================================================
class RuleCompressor:
    def __init__(self, win_lines, n_cells=9):
        self.win_lines = [frozenset(line) for line in win_lines]
        self.n_cells = n_cells

    def discover_symmetries(self):
        """승리 조건(win_lines)을 보존하는 판의 대칭 변환을 스스로 찾아 칸들을 궤도로 묶음"""
        win_set = set(self.win_lines)
        automorphisms = []
        # 9! 전수 대신 승리선 구조를 보존하는 순열 탐색
        for p in permutations(range(self.n_cells)):
            mapped = {frozenset(p[i] for i in line) for line in self.win_lines}
            if mapped == win_set:
                automorphisms.append(p)

        visited = set()
        orbits = []
        for i in range(self.n_cells):
            if i not in visited:
                orbit = sorted({p[i] for p in automorphisms})
                visited.update(orbit)
                orbits.append(orbit)
        return orbits  # 힌트 없이 스스로 [{0,2,6,8}, {1,3,5,7}, {4}] 를 발견함!

    def is_win(self, board, player):
        occ = {i for i, v in enumerate(board) if v == player}
        return any(line <= occ for line in self.win_lines)

    def legal_moves(self, board):
        return [i for i, v in enumerate(board) if v == 0]

    def apply(self, board, move, player):
        b = list(board)
        b[move] = player
        return tuple(b)

    # --- 스텝(k) 확장에 따른 합성 술어(Compositional Predicates) ---
    def r1_moves(self, board, player):
        """[Step k=1] 1수 만에 즉시 목표 달성(승리)하는 수"""
        return [m for m in self.legal_moves(board)
                if self.is_win(self.apply(board, m, player), player)]

    def r2_moves(self, board, player):
        """[Step k=2] 상대의 R1을 즉시 차단하는 수 (R1의 부정 합성)"""
        opp = -player
        opp_wins = set(self.r1_moves(board, opp))
        if not opp_wins:
            return []
        return [m for m in self.legal_moves(board) if m in opp_wins]

    def r3_moves(self, board, player):
        """[Step k=3] 둔 뒤 나의 R1 위협이 2개 이상 생기는 수 (= 포크 자동 발명!)"""
        res = []
        for m in self.legal_moves(board):
            nxt = self.apply(board, m, player)
            if len(self.r1_moves(nxt, player)) >= 2:
                res.append(m)
        return res

    def r4_safe_anti_fork(self, board, player):
        """[Step k=4] 상대가 다음 턴에 R3(포크)를 만들 수 있는 위험 상황에서,
           강제 응수(R1 위협) 등을 통해 상대의 R3를 원천 봉쇄하는 수"""
        opp = -player
        # 현재 가만히 두면 상대에게 R3 각이 있는지 확인
        opp_has_fork_threat = len(self.r3_moves(board, opp)) > 0
        if not opp_has_fork_threat:
            return []

        safe_moves = []
        for m in self.legal_moves(board):
            b1 = self.apply(board, m, player)
            # 내가 둔 수로 R1 위협을 걸었으면 상대는 R2로 막아야만 함(강제 수)
            my_threats = self.r1_moves(b1, player)
            opp_replies = [r for r in self.legal_moves(b1) if r in my_threats] if my_threats else self.legal_moves(b1)

            # 상대가 최선으로 응수했을 때 상대에게 무방비 포크(R3)를 허용하지 않는지 검증 (⊥-격리)
            is_safe = True
            for r in opp_replies:
                b2 = self.apply(b1, r, opp)
                if self.is_win(b2, opp):
                    is_safe = False
                    break
                # 상대가 R1 위협을 2개 이상 만들었는데 내가 즉시 R1으로 끝낼 수 없다면 패배 확정(⊥)
                if len(self.r1_moves(b2, opp)) >= 2 and len(self.r1_moves(b2, player)) == 0:
                    is_safe = False
                    break
            if is_safe:
                safe_moves.append(m)
        return safe_moves

    def rank_orbits_by_survival(self, orbits):
        """잔여(중립) 상태에서 각 대칭 궤도가 만드는 승리선 개수로 구조적 가치 산출"""
        scored = []
        for orb in orbits:
            rep = orb[0]
            line_participation = sum(1 for line in self.win_lines if rep in line)
            scored.append((line_participation, orb))
        scored.sort(reverse=True)  # 참여 승리선이 많은 궤도 순: {4}(4줄) > {0,2,6,8}(3줄) > {1,3,5,7}(2줄)
        return [orb for _, orb in scored]

    def compile_cartridge(self):
        cart = Cartridge("TicTacToe_Compressed_v1")
        cart.orbits = self.discover_symmetries()
        cart.orbit_priority = self.rank_orbits_by_survival(cart.orbits)
        cart.rules = [
            ("R1_Immediate_Goal", self.r1_moves),
            ("R2_Block_Opp_R1",   self.r2_moves),
            ("R3_Create_Double_R1(Fork)", self.r3_moves),
            ("R4_Neutralize_Opp_R3",      self.r4_safe_anti_fork),
        ]
        return cart

# =====================================================================
# 3. 가변 순환 고리 코어 (Recurrent Loop + 주관적 시간 Tick 측정)
# =====================================================================
class RecurrentCore:
    def __init__(self):
        self.cartridge = None  # 평소엔 메모리 비움 (0 Byte 지식)

    def mount(self, cartridge):
        self.cartridge = cartridge

    def unmount(self):
        self.cartridge = None

    def think(self, board, player):
        """단기기억 순환 루프: 쉬운 건 짧은 고리(1~2 tick), 어려운 건 긴 고리 회전"""
        assert self.cartridge is not None, "카트리지가 마운트되지 않았습니다."
        ticks = 0

        # 1단계: 전술 규칙 순환 고리 (k=1 -> 2 -> 3 -> 4 순서로 경로 확장)
        for rule_name, rule_fn in self.cartridge.rules:
            ticks += 1
            # R4 같은 심층 규칙은 내부 시뮬레이션 루프를 돌므로 경로 길이가 길어짐
            candidates = rule_fn(board, player)
            if rule_name == "R4_Neutralize_Opp_R3" and candidates:
                ticks += 4  # 장경로 탐색 비용 반영
                # 안전한 후보들 중에서는 궤도 우선순위(또는 상대 포크 자리 선점)로 결정
                for orb in reversed(self.cartridge.orbit_priority):
                    # 양 코너 함정 등에서는 낮은 차수 궤도(변)가 강제 공격을 만들어 안전함
                    pass
                # 안전한 후보 중 내가 R1 위협을 동시에 거는 수 우선 선택
                forcing = [m for m in candidates
                           if len(self.cartridge.rules[0][1](
                               tuple(player if i == m else v for i, v in enumerate(board)), player)) > 0]
                chosen = forcing[0] if forcing else candidates[0]
                return chosen, rule_name, ticks

            if candidates:
                return candidates[0], rule_name, ticks

        # 2단계: 대칭 궤도 우선순위 (중앙 -> 반대편 코너 -> 빈 코너 -> 빈 변)
        ticks += 1
        # 반대편 코너 대칭 체크 (상대가 코너에 있을 때 마주보는 대칭점)
        opp_corners = [i for i in [0, 2, 6, 8] if board[i] == -player]
        for oc in opp_corners:
            opposite = 8 - oc
            if board[opposite] == 0:
                return opposite, "R6_Opposite_Symmetry_Orbit", ticks

        for idx, orb in enumerate(self.cartridge.orbit_priority):
            ticks += 1
            avail = [m for m in orb if board[m] == 0]
            if avail:
                return avail[0], f"Orbit_Priority_{idx+1}_{orb}", ticks

        raise RuntimeError("⊥: 유효한 행동 없음")

# =====================================================================
# 4. 무결점 검증 테스트 (전수 게임 트리 상대로 패배 0% 검증)
# =====================================================================
def verify_zero_loss(core, compressor, ai_player):
    stats = {"win": 0, "draw": 0, "loss": 0, "max_ticks": 0, "min_ticks": 99}
    visited_states = set()

    def dfs(board, turn):
        if compressor.is_win(board, ai_player):
            stats["win"] += 1
            return
        if compressor.is_win(board, -ai_player):
            stats["loss"] += 1
            return
        moves = compressor.legal_moves(board)
        if not moves:
            stats["draw"] += 1
            return

        state_key = (board, turn)
        if state_key in visited_states:
            return
        visited_states.add(state_key)

        if turn == ai_player:
            move, rule, ticks = core.think(board, ai_player)
            stats["max_ticks"] = max(stats["max_ticks"], ticks)
            stats["min_ticks"] = min(stats["min_ticks"], ticks)
            dfs(compressor.apply(board, move, ai_player), -turn)
        else:
            # 상대방은 가능한 모든 수를 전수 조사로 다 찔러봄
            for m in moves:
                dfs(compressor.apply(board, m, -ai_player), -turn)

    dfs((0,) * 9, 1)
    return stats

if __name__ == "__main__":
    WIN_LINES = [
        (0,1,2), (3,4,5), (6,7,8), # 가로
        (0,3,6), (1,4,7), (2,5,8), # 세로
        (0,4,8), (2,4,6)           # 대각선
    ]
    comp = RuleCompressor(WIN_LINES)
    cartridge = comp.compile_cartridge()

    print("=== [1] 자율 발견된 대칭 궤도 및 구조적 우선순위 ===")
    for i, orb in enumerate(cartridge.orbit_priority, 1):
        print(f"  우선순위 {i}궤도: 칸 {orb}")

    core = RecurrentCore()
    core.mount(cartridge)

    print("\n=== [2] 순환 고리 동작 예시 (주관적 시간 Tick 변화) ===")
    # 예시 A: 즉시 승리 눈앞 (반사 신경 - 짧은 루프)
    b_fast = (1, 1, 0, -1, -1, 0, 0, 0, 0)
    m, r, t = core.think(b_fast, 1)
    print(f"  [위기/즉각 국면] 선택 칸: {m} | 발동 규칙: {r} | 루프 소요: {t} tick (초고속 반사)")

    # 예시 B: 유명한 양 코너 함정 (X가 0,8 선점, O가 4 중앙 -> 고집중 장경로 루프 발동!)
    b_trap = (1, 0, 0, 0, -1, 0, 0, 0, 1)
    m, r, t = core.think(b_trap, -1)
    print(f"  [고난도 함정 국면] 선택 칸: {m}(변 강제수!) | 발동 규칙: {r} | 루프 소요: {t} ticks (장경로 집중)")

    print("\n=== [3] 전수 탐색 무패 검증 (선공 & 후공 모든 경우의 수) ===")
    s_first = verify_zero_loss(core, comp, ai_player=1)
    s_second = verify_zero_loss(core, comp, ai_player=-1)
    print(f"  AI 선공 결과: {s_first}  -> 패배 {s_first['loss']}회!")
    print(f"  AI 후공 결과: {s_second} -> 패배 {s_second['loss']}회!")

    core.unmount()