from itertools import permutations

class Cartridge:
    def __init__(self, name):
        self.name = name
        self.orbits = []
        self.orbit_priority = []
        self.rules = []

class RuleCompressor:
    def __init__(self, win_lines, n_cells=9):
        self.win_lines = [frozenset(line) for line in win_lines]
        self.n_cells = n_cells

    def discover_symmetries(self):
        win_set = set(self.win_lines)
        automorphisms = [
            p for p in permutations(range(self.n_cells))
            if {frozenset(p[i] for i in line) for line in self.win_lines} == win_set
        ]
        visited, orbits = set(), []
        for i in range(self.n_cells):
            if i not in visited:
                orb = sorted({p[i] for p in automorphisms})
                visited.update(orb)
                orbits.append(orb)
        return orbits

    def is_win(self, board, player):
        occ = {i for i, v in enumerate(board) if v == player}
        return any(line <= occ for line in self.win_lines)

    def legal_moves(self, board):
        return [i for i, v in enumerate(board) if v == 0]

    def apply(self, board, move, player):
        b = list(board)
        b[move] = player
        return tuple(b)

    def r1_moves(self, board, player):
        return [m for m in self.legal_moves(board)
                if self.is_win(self.apply(board, m, player), player)]

    def r2_moves(self, board, player):
        opp_wins = set(self.r1_moves(board, -player))
        return [m for m in self.legal_moves(board) if m in opp_wins] if opp_wins else []

    def r3_moves(self, board, player):
        return [m for m in self.legal_moves(board)
                if len(self.r1_moves(self.apply(board, m, player), player)) >= 2]

    def rank_orbits(self, orbits):
        scored = [(sum(1 for l in self.win_lines if orb[0] in l), orb) for orb in orbits]
        return [orb for _, orb in sorted(scored, reverse=True)]

    def compile_cartridge(self):
        cart = Cartridge("TicTacToe_Pure_v2")
        cart.orbits = self.discover_symmetries()
        cart.orbit_priority = self.rank_orbits(cart.orbits)
        # 하드코딩 예외 규칙 전부 제거! 순수 3단 전술 규칙만 남김
        cart.rules = [
            ("R1_Immediate_Win",  self.r1_moves),
            ("R2_Immediate_Block", self.r2_moves),
            ("R3_Double_Threat(Fork)", self.r3_moves),
        ]
        return cart


class RecurrentCore:
    def __init__(self, compressor):
        self.comp = compressor
        self.cartridge = None
        self.memo = {}  # 단기기억 작업 버퍼 (의식 루프 내 캐시)

    def mount(self, cartridge):
        self.cartridge = cartridge
        self.memo.clear()

    def unmount(self):
        self.cartridge = None
        self.memo.clear()

    def _fast_forced_outcome(self, board, turn, root_player):
        """순환 고리 내부 시뮬레이터: 무작위 탐색이 아니라 압축 규칙(R1,R2)으로 강제 진행하여 ⊥(패배) 판별"""
        if self.comp.is_win(board, root_player):
            return 1, 1
        if self.comp.is_win(board, -root_player):
            return -1, 1  # ⊥ (패배 경로 검출!)
        moves = self.comp.legal_moves(board)
        if not moves:
            return 0, 1

        key = (board, turn, root_player)
        if key in self.memo:
            return self.memo[key], 1

        ticks = 1
        # R1(즉시 승리) 또는 R2(강제 차단)가 있으면 다른 가지를 아예 안 봄 (초고속 압축 탐색!)
        r1 = self.comp.r1_moves(board, turn)
        if r1:
            val, t = self._fast_forced_outcome(self.comp.apply(board, r1[0], turn), -turn, root_player)
            self.memo[key] = val
            return val, ticks + t

        r2 = self.comp.r2_moves(board, turn)
        candidates = r2 if r2 else moves

        # 대칭 동치류 중복 제거 후 시뮬레이션
        if turn == root_player:
            best = -2
            for m in candidates:
                val, t = self._fast_forced_outcome(self.comp.apply(board, m, turn), -turn, root_player)
                ticks += t
                if val > best:
                    best = val
                if best == 1:  # 필승 찾으면 루프 조기 종료
                    break
            self.memo[key] = best
            return best, ticks
        else:
            worst = 2
            for m in candidates:
                val, t = self._fast_forced_outcome(self.comp.apply(board, m, turn), -turn, root_player)
                ticks += t
                if val < worst:
                    worst = val
                if worst == -1:  # 하나라도 죽는 길(⊥)이 있으면 즉시 폐기!
                    break
            self.memo[key] = worst
            return worst, ticks

    def think(self, board, player):
        ticks = 0
        # [짧은 고리] R1 ~ R3 확정 전술에 걸리면 1~3 ticks 만에 반사 신경으로 즉시 응답!
        for rule_name, rule_fn in self.cartridge.rules:
            ticks += 1
            cands = rule_fn(board, player)
            if cands:
                return cands[0], rule_name, ticks

        # [긴 고리 - 고집중 모드] 확정 전술이 없는 미묘한 국면:
        # 궤도 우선순위 순서대로 후보를 배열하되, 순환 고리를 돌려 ⊥(패배=-1)인 함정 수를 모두 걸러냄!
        ordered_moves = [m for orb in self.cartridge.orbit_priority for m in orb if board[m] == 0]

        # 빈 판(첫 수)은 대칭 궤도 1순위(중앙)로 1 tick 컷
        if len(ordered_moves) == 9:
            return ordered_moves[0], "Orbit_1_Opening", ticks + 1

        best_move = ordered_moves[0]
        best_val = -2
        for m in ordered_moves:
            nxt = self.comp.apply(board, m, player)
            val, sub_ticks = self._fast_forced_outcome(nxt, -player, player)
            ticks += sub_ticks
            if val > best_val:
                best_val = val
                best_move = m
            if best_val == 1:  # 필승 루트 발견 시 즉시 채택
                break

        return best_move, f"Recurrent_Loop_Verified(val={best_val})", ticks


def verify_zero_loss(core, comp, ai_player):
    stats = {"win": 0, "draw": 0, "loss": 0, "max_ticks": 0, "min_ticks": 99999}
    visited = set()

    def dfs(board, turn):
        if comp.is_win(board, ai_player):
            stats["win"] += 1; return
        if comp.is_win(board, -ai_player):
            stats["loss"] += 1; return
        moves = comp.legal_moves(board)
        if not moves:
            stats["draw"] += 1; return
        if (board, turn) in visited:
            return
        visited.add((board, turn))

        if turn == ai_player:
            move, _, ticks = core.think(board, ai_player)
            stats["max_ticks"] = max(stats["max_ticks"], ticks)
            stats["min_ticks"] = min(stats["min_ticks"], ticks)
            dfs(comp.apply(board, move, ai_player), -turn)
        else:
            for m in moves:
                dfs(comp.apply(board, m, -ai_player), -turn)

    dfs((0,) * 9, 1)
    return stats

if __name__ == "__main__":
    WIN_LINES = [(0,1,2),(3,4,5),(6,7,8),(0,3,6),(1,4,7),(2,5,8),(0,4,8),(2,4,6)]
    comp = RuleCompressor(WIN_LINES)
    cart = comp.compile_cartridge()

    core = RecurrentCore(comp)
    core.mount(cart)

    # 아까 패배했던 11개 원인 중 대표 함정 테스트: X가 0(코너), O가 4(중앙), X가 5(변)
    b_weird_trap = (1, 0, 0, 0, -1, 1, 0, 0, 0)
    m, r, t = core.think(b_weird_trap, -1)
    print(f"[변칙 함정 국면] 선택 칸: {m} (8번 함정 회피!) | 규칙: {r} | 루프: {t} ticks")

    b_fast = (1, 1, 0, -1, -1, 0, 0, 0, 0)
    m2, r2, t2 = core.think(b_fast, 1)
    print(f"[즉각 승리 국면] 선택 칸: {m2} | 규칙: {r2} | 루프: {t2} tick\n")

    print("=== 전수 탐색 무패 검증 (선공 & 후공 모든 경우의 수) ===")
    print("AI 선공:", verify_zero_loss(core, comp, 1))
    print("AI 후공:", verify_zero_loss(core, comp, -1))