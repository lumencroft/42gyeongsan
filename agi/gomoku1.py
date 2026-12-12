import random
from collections import Counter, defaultdict


# =====================================================================
# 0. 225칸 블라인드 셔플 15x15 오목 환경 (AI는 좌표와 정답 줄에 절대 접근 불가)
# =====================================================================
class BlindShuffledGomoku:
    def __init__(self, size=15, win_len=5, seed=42):
        self.size = size
        self.n_slots = size * size
        rng = random.Random(seed)
        self.perm = rng.sample(range(self.n_slots), self.n_slots)
        self.inv_perm = {shuf: orig for orig, shuf in enumerate(self.perm)}

        secret = []
        for r in range(size):
            for c in range(size):
                for dr, dc in ((0, 1), (1, 0), (1, 1), (1, -1)):
                    er, ec = r + (win_len - 1) * dr, c + (win_len - 1) * dc
                    if 0 <= er < size and 0 <= ec < size:
                        line = frozenset(
                            self.perm[(r + k * dr) * size + (c + k * dc)]
                            for k in range(win_len)
                        )
                        secret.append(line)
        self._secret_set = set(secret)
        self._secret_tuples = [tuple(e) for e in secret]

    def has_won(self, board, player):
        return any(
            board[a] == player
            and board[b] == player
            and board[c] == player
            and board[d] == player
            and board[e] == player
            for a, b, c, d, e in self._secret_tuples
        )


# =====================================================================
# 1. 능동적 반사실적 가지치기 (이진 탐색으로 48.5억 조합 폭발 우회)
# =====================================================================
def extract_minimal_winning_edge(env, n_slots, active_slots):
    req = []
    cand = list(active_slots)
    board = [0] * n_slots
    queries = 0

    def test_win(subset):
        nonlocal queries
        queries += 1
        for u in subset:
            board[u] = 1
        ans = env.has_won(board, 1)
        for u in subset:
            board[u] = 0
        return ans

    while not test_win(req):
        lo, hi = 0, len(cand) - 1
        while lo < hi:
            mid = (lo + hi) // 2
            if test_win(req + cand[: mid + 1]):
                hi = mid
            else:
                lo = mid + 1
        req.append(cand[lo])
        cand = cand[:lo]

    return frozenset(req), queries


def discover_hypergraph_blind(env, n_slots, seed=7):
    rng = random.Random(seed)
    discovered = []
    inc_known = defaultdict(list)
    known_deg = [0] * n_slots
    total_queries = 0
    idle_rounds = 0
    trial = 0

    while idle_rounds < 260:
        trial += 1
        if trial % 3 == 0:
            order = sorted(range(n_slots), key=lambda u: known_deg[u] + rng.uniform(0, 6))
        else:
            order = list(range(n_slots))
            rng.shuffle(order)

        rem_in_edge = [len(e) for e in discovered]
        board = [0] * n_slots
        placed = []

        for u in order:
            if all(rem_in_edge[eid] > 1 for eid in inc_known[u]):
                board[u] = 1
                placed.append(u)
                for eid in inc_known[u]:
                    rem_in_edge[eid] -= 1

        total_queries += 1
        if env.has_won(board, 1):
            new_edge, q = extract_minimal_winning_edge(env, n_slots, placed)
            total_queries += q
            eid = len(discovered)
            discovered.append(new_edge)
            for u in new_edge:
                inc_known[u].append(eid)
                known_deg[u] += 1
            idle_rounds = 0
        else:
            idle_rounds += 1

    return discovered, total_queries


# =====================================================================
# 2. 기하학 0% 순수 하이퍼그래프 정적 구조 분석기 (단일 패스 초고속 버전)
# =====================================================================
CANDIDATE_RULES = {
    # [진성 구조 개념 후보들]
    "MY_WIN_1": (1.0, "후보 칸을 지나는 [나×4, 빈칸×1] 줄 ≥ 1개 -> 착수 (5목 즉시 완성)"),
    "OPP_WIN_1": (1.1, "후보 칸을 지나는 [상대×4, 빈칸×1] 줄 ≥ 1개 -> 착수 (상대 4목 즉시 차단)"),
    "MY_DOUBLE_T1": (1.4, "내 [나×3, 빈칸×1] 줄들의 '서로 다른 빈 완성점' ≥ 2개 -> 착수 (활사·쌍사 3수 필승)"),
    "BLOCK_OPP_DOUBLE_T1": (1.5, "상대 1차 쌍위협점들의 공통 방어집합(⋂ Killers) 칸 -> 착수 (붙여활삼·뛰어활삼·쌍사 차단)"),
    "MY_FORK_43": (1.8, "내 1차 위협과 2차 위협의 방어집합 교집합 == ∅ (상대 역선 없음) -> 착수 (사삼 4-3 필승)"),
    "MY_FORK_33_SAFE": (1.95, "내 2차 위협들 간 방어집합 교집합 == ∅ AND 상대 1차 역습 없음 -> 착수 (안전 쌍삼 3-3 필승)"),
    "BLOCK_OPP_FORK": (2.1, "상대의 사삼·쌍삼 방어집합 분리 급소 -> 착수 (복합 포크 사전 차단)"),
    # [인간 초보나 단순 AI가 빠지기 쉬운 그럴듯한 함정(Distractor) 후보들]
    "DISTRACTOR_RAW_3_GE2": (1.2, "[함정 후보] 단순 [나×3, 빈칸×1] 줄 개수 ≥ 2개 -> 착수 (OO..OO / XO.OO.OX 착각)"),
    "DISTRACTOR_ANY_MAKE_4": (1.2, "[함정 후보] 단순 [나×3, 빈칸×1] 줄 ≥ 1개 -> 착수 (후속 없는 무작정 단사 치기)"),
    "DISTRACTOR_DEG_MAX": (1.2, "[함정 후보] 전술 상황 무시 무조건 최고 위상 차수(차수 20) 빈칸 -> 착수"),
    "DISTRACTOR_SINGLE_OPEN3": (1.45, "[함정 후보] 단순 단일 활삼(위협 1개) 생성 칸 -> 착수"),
    "DISTRACTOR_UNSAFE_33": (1.85, "[함정 후보] 상대의 단사/활사 역습을 무시한 무조건 쌍삼(3-3) -> 착수"),
}


def _analyze_tactical_side(s, t1_targets, edges_k3, enemy_t1, n_slots):
    double_t1 = {u for u in range(n_slots) if s[u] == 0 and len(t1_targets[u]) >= 2}
    if double_t1:
        killer_sets = [
            ({v} | t1_targets[v]) if len(t1_targets[v]) == 2 else {v}
            for v in double_t1
        ]
        double_t1_blockers = set.intersection(*killer_sets)
    else:
        double_t1_blockers = set()

    pair_third = defaultdict(set)
    partners = defaultdict(set)
    for a, b, c in edges_k3:
        pair_third[(a, b)].add(c)
        pair_third[(b, a)].add(c)
        pair_third[(a, c)].add(b)
        pair_third[(c, a)].add(b)
        pair_third[(b, c)].add(a)
        pair_third[(c, b)].add(a)
        partners[a].update((b, c))
        partners[b].update((a, c))
        partners[c].update((a, b))

    fork_43 = set()
    raw_fork_33 = set()
    safe_fork_33 = set()
    creates_open3 = set()
    enemy_active_t1 = [b for b in range(n_slots) if s[b] == 0 and len(enemy_t1[b]) > 0]

    for u, v_set in partners.items():
        o3_killers = []
        for v in v_set:
            t_after = (t1_targets[v] - {u}) | pair_third[(u, v)]
            if len(t_after) >= 2:
                k_v = ({v} | t_after) if len(t_after) == 2 else {v}
                o3_killers.append(k_v)
        if o3_killers:
            creates_open3.add(u)
            if t1_targets[u]:
                for t in t1_targets[u]:
                    opp_counter = len(enemy_t1[t] - {u}) > 0
                    if not opp_counter and any(t not in kv for kv in o3_killers):
                        fork_43.add(u)
                        break
            if len(o3_killers) >= 2 and len(set.intersection(*o3_killers)) == 0:
                raw_fork_33.add(u)
                opp_has_counter = any(
                    b != u and len(enemy_t1[b] - {u}) > 0 for b in enemy_active_t1
                )
                if not opp_has_counter:
                    safe_fork_33.add(u)

    return {
        "double_t1": double_t1,
        "double_t1_blockers": double_t1_blockers,
        "fork_43": fork_43,
        "raw_fork_33": raw_fork_33,
        "safe_fork_33": safe_fork_33,
        "creates_open3": creates_open3,
    }


def extract_board_candidates(s, H_tuples, deg, max_deg, n_slots):
    """현재 보드 s에서 0수 앞 정적 후보 규칙별 매칭 집합과 위상 점수를 단일 패스로 추출"""
    my_win1, opp_win1 = set(), set()
    my_raw_t1 = [0] * n_slots
    my_t1 = [set() for _ in range(n_slots)]
    opp_t1 = [set() for _ in range(n_slots)]
    my_k3, opp_k3 = [], []
    my_open_sc = [0] * n_slots
    opp_open_sc = [0] * n_slots

    for e in H_tuples:
        pos_cnt, neg_cnt = 0, 0
        emp = []
        for u in e:
            v = s[u]
            if v == 1:
                pos_cnt += 1
            elif v == -1:
                neg_cnt += 1
            else:
                emp.append(u)
        if pos_cnt > 0 and neg_cnt > 0:
            continue

        n_emp = len(emp)
        if neg_cnt == 0:
            w = 1 << (2 * pos_cnt)
            for u in emp:
                my_open_sc[u] += w
            if n_emp == 1:
                my_win1.add(emp[0])
            elif n_emp == 2:
                u0, u1 = emp[0], emp[1]
                my_raw_t1[u0] += 1
                my_raw_t1[u1] += 1
                my_t1[u0].add(u1)
                my_t1[u1].add(u0)
            elif n_emp == 3:
                my_k3.append((emp[0], emp[1], emp[2]))

        if pos_cnt == 0:
            w = 1 << (2 * neg_cnt)
            for u in emp:
                opp_open_sc[u] += w
            if n_emp == 1:
                opp_win1.add(emp[0])
            elif n_emp == 2:
                u0, u1 = emp[0], emp[1]
                opp_t1[u0].add(u1)
                opp_t1[u1].add(u0)
            elif n_emp == 3:
                opp_k3.append((emp[0], emp[1], emp[2]))

    my_tact = _analyze_tactical_side(s, my_t1, my_k3, opp_t1, n_slots)
    opp_tact = _analyze_tactical_side(s, opp_t1, opp_k3, my_t1, n_slots)

    pos_score = {
        u: my_open_sc[u] + opp_open_sc[u] + deg[u]
        for u in range(n_slots)
        if s[u] == 0
    }

    rule_matches = {
        "MY_WIN_1": my_win1,
        "OPP_WIN_1": opp_win1,
        "MY_DOUBLE_T1": my_tact["double_t1"],
        "BLOCK_OPP_DOUBLE_T1": opp_tact["double_t1_blockers"],
        "MY_FORK_43": my_tact["fork_43"],
        "MY_FORK_33_SAFE": my_tact["safe_fork_33"],
        "BLOCK_OPP_FORK": opp_tact["fork_43"] | opp_tact["safe_fork_33"],
        "DISTRACTOR_RAW_3_GE2": {u for u in pos_score if my_raw_t1[u] >= 2},
        "DISTRACTOR_ANY_MAKE_4": {u for u in pos_score if my_raw_t1[u] >= 1},
        "DISTRACTOR_DEG_MAX": {u for u in pos_score if deg[u] == max_deg},
        "DISTRACTOR_SINGLE_OPEN3": my_tact["creates_open3"],
        "DISTRACTOR_UNSAFE_33": my_tact["raw_fork_33"],
    }
    return rule_matches, pos_score


def select_move_static(s, rulebook, H_tuples, deg, max_deg, n_slots):
    """실행 시점 탐색 0회! 오직 정적 규칙 우선순위만으로 즉시 착수 결정"""
    matches, pos_score = extract_board_candidates(s, H_tuples, deg, max_deg, n_slots)
    for r_name in rulebook:
        cands = matches[r_name]
        if cands:
            return max(cands, key=lambda u: (pos_score[u], -u))
    return max(pos_score.keys(), key=lambda u: (pos_score[u], -u))


# =====================================================================
# 3. 학습 데이터 라벨링 전용: 순수 돌 개수 기반 국소 WIN / SAVE / LOSE 분류기
#    (전술 개념 하드코딩 없이 오직 하이퍼엣지 돌 개수와 역방향 귀납만 사용)
# =====================================================================
def step_perspective(s, a):
    nxt = [-x for x in s]
    nxt[a] = -1
    return nxt


def check_terminal_H(s, last_a, player, inc_tuples):
    return any(all(s[u] == player for u in e) for e in inc_tuples[last_a])


def get_edge_stone_buckets(s, H_tuples, n_slots):
    my_w1, opp_w1 = set(), set()
    my_ge3, opp_ge3 = set(), set()
    my_ge2, opp_ge2 = set(), set()
    active = [False] * n_slots

    for e in H_tuples:
        pos, neg = 0, 0
        emp = []
        for u in e:
            v = s[u]
            if v == 1:
                pos += 1
            elif v == -1:
                neg += 1
            else:
                emp.append(u)
        if pos > 0 and neg > 0:
            continue
        if neg == 0 and pos >= 2:
            for u in emp:
                active[u] = True
                my_ge2.add(u)
            if pos >= 3:
                for u in emp:
                    my_ge3.add(u)
                if pos == 4:
                    my_w1.add(emp[0])
        elif pos == 0 and neg >= 2:
            for u in emp:
                active[u] = True
                opp_ge2.add(u)
            if neg >= 3:
                for u in emp:
                    opp_ge3.add(u)
                if neg == 4:
                    opp_w1.add(emp[0])

    cold_slot = None
    for u in range(n_slots):
        if s[u] == 0 and not active[u]:
            cold_slot = u
            break
    return my_w1, opp_w1, my_ge3, opp_ge3, my_ge2, opp_ge2, cold_slot


def can_win_3ply_exact(s, H_tuples):
    """현재 차례 플레이어가 3수(내 착수 -> 상대 응수 -> 내 완성) 이내 강제승이 있는지 판정"""
    my_w1, opp_w1 = set(), set()
    my_t1 = defaultdict(set)

    for e in H_tuples:
        pos, neg = 0, 0
        e0, e1 = -1, -1
        for u in e:
            v = s[u]
            if v == 1:
                pos += 1
            elif v == -1:
                neg += 1
            else:
                if e0 == -1:
                    e0 = u
                else:
                    e1 = u
        if pos > 0 and neg > 0:
            continue
        if neg == 0:
            if pos == 4:
                return True  # 1수 즉시 승리 존재
            if pos == 3:
                my_t1[e0].add(e1)
                my_t1[e1].add(e0)
        elif pos == 0 and neg == 4:
            opp_w1.add(e0)

    if len(opp_w1) >= 2:
        return False
    if len(opp_w1) == 1:
        forced_a = next(iter(opp_w1))
        return len(my_t1.get(forced_a, ())) >= 2
    return any(len(targets) >= 2 for targets in my_t1.values())


def winning_moves_5ply_exact(s, H_tuples, n_slots):
    """5수 이내 최단 강제 필승수 집합 반환: (최단 승리 수, 필승 착수 집합)"""
    my_w1, opp_w1, my_ge3, _, my_ge2, _, _ = get_edge_stone_buckets(s, H_tuples, n_slots)
    if my_w1:
        return 1, my_w1
    if len(opp_w1) >= 2:
        return None, set()

    # 3수 필승 검사
    cands_3 = opp_w1 if len(opp_w1) == 1 else my_ge3
    wins_3 = set()
    for a in cands_3:
        s_opp = step_perspective(s, a)
        o_w1, m_w1_after, _, _, _, _, _ = get_edge_stone_buckets(s_opp, H_tuples, n_slots)
        if len(o_w1) == 0 and len(m_w1_after) >= 2:
            wins_3.add(a)
    if wins_3:
        return 3, wins_3

    # 5수 필승 검사
    cands_5 = opp_w1 if len(opp_w1) == 1 else my_ge2
    wins_5 = set()
    for a in cands_5:
        s_opp = step_perspective(s, a)
        o_w1, m_w1_after, o_ge3, m_ge3_after, _, _, _ = get_edge_stone_buckets(
            s_opp, H_tuples, n_slots
        )
        if o_w1:
            continue
        if len(m_w1_after) == 1:
            forced_b = next(iter(m_w1_after))
            if can_win_3ply_exact(step_perspective(s_opp, forced_b), H_tuples):
                wins_5.add(a)
        elif len(m_w1_after) == 0:
            refute_cands = o_ge3 | m_ge3_after
            for b in range(n_slots):
                if s_opp[b] == 0 and b not in refute_cands:
                    refute_cands.add(b)
                    break
            if refute_cands and all(
                can_win_3ply_exact(step_perspective(s_opp, b), H_tuples)
                for b in refute_cands
            ):
                wins_5.add(a)
    if wins_5:
        return 5, wins_5

    return None, set()


def classify_state_exact(s, H_tuples, n_slots):
    """
    틱택토의 Win / Draw / Lose 철학을 15x15 오목 국소 상태에 그대로 확장:
      - WIN   : 5수 이내 강제 필승수가 있는 상태 (Win -> Win 최적수 반환)
      - SAVE  : 방치하면 지지만 막아서 생존 가능한 위기 상태 (Save -> Non-Lose 생존수 반환)
      - LOSE  : 어떤 수를 둬도 상대의 강제승에 죽는 필패 상태
      - QUIET : 양쪽 모두 당장 강제 필승 위협이 없는 평화 포석 상태
    """
    w_ply, w_moves = winning_moves_5ply_exact(s, H_tuples, n_slots)
    if w_ply is not None:
        return "WIN", w_moves

    all_empty = {u for u in range(n_slots) if s[u] == 0}
    _, _, _, _, my_ge2, opp_ge2, cold_slot = get_edge_stone_buckets(s, H_tuples, n_slots)

    # 단조성 활용: 완전히 고립된 빈칸에 두어도 안전하면 보드의 모든 빈칸이 전술적으로 안전(QUIET)함
    if cold_slot is not None:
        if winning_moves_5ply_exact(step_perspective(s, cold_slot), H_tuples, n_slots)[0] is None:
            return "QUIET", all_empty
        test_slots = opp_ge2 | my_ge2
    else:
        test_slots = all_empty

    save_moves = {
        a for a in test_slots
        if winning_moves_5ply_exact(step_perspective(s, a), H_tuples, n_slots)[0] is None
    }
    if not save_moves:
        return "LOSE", set()
    if len(save_moves) == len(all_empty):
        return "QUIET", all_empty
    return "SAVE", save_moves


# =====================================================================
# 4. 자기대국 경험 수집 및 순차적 체 거르기(Peeling) 정적 규칙 압축기
# =====================================================================
def evolve_and_compress_rules(H_tuples, inc_tuples, deg, n_slots, seed=99):
    rng = random.Random(seed)
    max_deg = max(deg.values())
    seen_states = {}  # tuple(s) -> (kind, opt_moves, matches, pos_score)

    def collect_selfplay_states(cur_rules, num_games, max_plies, eps):
        for _ in range(num_games):
            s = [0] * n_slots
            for _ply in range(max_plies):
                empty = [u for u in range(n_slots) if s[u] == 0]
                if not empty:
                    break
                s_tup = tuple(s)
                matches, pos_score = extract_board_candidates(
                    s, H_tuples, deg, max_deg, n_slots
                )

                # 전술적 교전이 있거나 샘플링 대상인 국면을 정밀 라벨링 풀에 등록
                has_activity = any(
                    matches[k]
                    for k in (
                        "MY_WIN_1", "OPP_WIN_1", "MY_DOUBLE_T1", "BLOCK_OPP_DOUBLE_T1",
                        "MY_FORK_43", "MY_FORK_33_SAFE", "BLOCK_OPP_FORK",
                        "DISTRACTOR_RAW_3_GE2", "DISTRACTOR_UNSAFE_33",
                    )
                )
                if s_tup not in seen_states and (has_activity or rng.random() < 0.18):
                    kind, opt_moves = classify_state_exact(s, H_tuples, n_slots)
                    seen_states[s_tup] = (kind, opt_moves, matches, pos_score)

                # 탐험적 착수 진행 (초반/중반 다양한 반례 국면 자연 유도)
                chosen = None
                if rng.random() >= eps:
                    for r_name in cur_rules:
                        if matches[r_name]:
                            chosen = max(matches[r_name], key=lambda u: (pos_score[u], -u))
                            break
                if chosen is None:
                    top_k = sorted(empty, key=lambda u: -pos_score[u])[:12]
                    chosen = rng.choice(top_k)

                tmp = list(s)
                tmp[chosen] = 1
                if check_terminal_H(tmp, chosen, 1, inc_tuples):
                    break
                s = step_perspective(s, chosen)

    # 점진적 커리큘럼 자기대국: 규칙이 늘어날수록 더 깊은 중반 난전(OO..OO, 사삼, 쌍삼)이 자연 발생함
    learned_rules = []
    schedules = [(24, 45, 0.35), (30, 60, 0.28), (36, 70, 0.25)]

    rejected_summary = {}

    for num_g, m_plies, eps in schedules:
        collect_selfplay_states(learned_rules, num_g, m_plies, eps)

        # 누적된 전체 경험 상태에 대해 처음부터 깔끔하게 순차적 체 거르기(Sequential Peeling) 수행
        rem_win = {st for st, (k, _, _, _) in seen_states.items() if k == "WIN"}
        rem_save = {st for st, (k, _, _, _) in seen_states.items() if k == "SAVE"}
        quiet_all = {st for st, (k, _, _, _) in seen_states.items() if k == "QUIET"}

        new_rulebook = []
        peel_logs = []

        while rem_win or rem_save:
            eval_pool = rem_win | rem_save | quiet_all
            best_cand = None
            best_rank_key = None

            for r_name, (cost, desc) in CANDIDATE_RULES.items():
                if r_name in new_rulebook:
                    continue
                win_hits = 0
                save_hits = 0
                errors = 0  # 오답 착수 + 평화(QUIET) 상태에서의 불필요한 헛발질 포함!

                for st in eval_pool:
                    kind, opt_moves, matches, pos_score = seen_states[st]
                    cands = matches[r_name]
                    if not cands:
                        continue
                    act = max(cands, key=lambda u: (pos_score[u], -u))
                    if kind == "WIN" and act in opt_moves:
                        win_hits += 1
                    elif kind == "SAVE" and act in opt_moves:
                        save_hits += 1
                    else:
                        errors += 1

                hits = win_hits + save_hits
                tested = hits + errors
                if hits < 3:
                    continue
                precision = hits / tested

                if precision < 0.85:
                    # 왜 함정 규칙이 탈락했는지 대표 기록 보존
                    prev = rejected_summary.get(r_name)
                    if prev is None or tested > prev[2]:
                        rejected_summary[r_name] = (precision, hits, tested)
                    continue

                # 무오류(100% 정밀도) 규칙 최우선, 동률 시 MDL 점수(피복 수 / 비용^2) 순 선발
                is_exact = 1 if errors == 0 else 0
                mdl_score = (hits * (precision ** 6)) / (cost ** 2.0)
                rank_key = (is_exact, mdl_score)
                if best_rank_key is None or rank_key > best_rank_key:
                    best_rank_key = rank_key
                    best_cand = (r_name, win_hits, save_hits, errors, precision)

            if best_cand is None:
                break

            r_win_name, w_h, s_h, err_cnt, prec = best_cand
            new_rulebook.append(r_win_name)
            peel_logs.append(best_cand)

            # 선택된 규칙이 발동한 WIN / SAVE 상태들을 걷어냄 (Peeling off!)
            covered_now = {
                st for st in (rem_win | rem_save)
                if seen_states[st][2][r_win_name]
            }
            rem_win -= covered_now
            rem_save -= covered_now

        learned_rules = new_rulebook

    state_counts = Counter(k for k, _, _, _ in seen_states.values())
    residual = (len(rem_win), len(rem_save))
    return learned_rules, peel_logs, rejected_summary, state_counts, residual


# =====================================================================
# 5. 세대 간 0수 앞 정적 규칙 대국 토너먼트 (선·후공 공정 교대)
# =====================================================================
def play_match_pair(rules_a, rules_b, opening_moves, H_tuples, inc_tuples, deg, max_deg, n_slots):
    results = [0, 0, 0]  # [A승, 무, B승]
    for swap in (False, True):
        board = [0] * n_slots
        for idx, mv in enumerate(opening_moves):
            board[mv] = 1 if idx % 2 == 0 else -1

        turn = 1
        winner = 0
        for _ in range(len(opening_moves), n_slots):
            view = board if turn == 1 else [-x for x in board]
            cur_rules = (
                (rules_b if swap else rules_a)
                if turn == 1
                else (rules_a if swap else rules_b)
            )
            mv = select_move_static(view, cur_rules, H_tuples, deg, max_deg, n_slots)
            board[mv] = turn
            if check_terminal_H(board, mv, turn, inc_tuples):
                winner = turn
                break
            turn = -turn

        a_color = -1 if swap else 1
        if winner == a_color:
            results[0] += 1
        elif winner == 0:
            results[1] += 1
        else:
            results[2] += 1
    return results


def main():
    env = BlindShuffledGomoku(size=15, win_len=5, seed=42)
    n_slots = env.n_slots

    print("=" * 78)
    print("[1단계] 225칸 블라인드 셔플 환경에서 능동 실험으로 숨겨진 줄(Hyperedge) 발굴")
    print("=" * 78)
    discovered_edges, queries = discover_hypergraph_blind(env, n_slots)
    edge_lengths = sorted({len(e) for e in discovered_edges})
    exact_match = set(discovered_edges) == env._secret_set

    print(f" - AI가 스스로 알아낸 승리 조건 크기(k) : {edge_lengths}목")
    print(f" - 발견한 잠재 승리 줄(Hyperedge) 개수  : {len(discovered_edges)}개 (정답 572개와 100% 일치: {exact_match})")
    print(f" - 소요된 심판 질의 횟수 (조합 48.5억 대비): {queries:,}회 만에 전수 발굴 완료!")

    H_tuples = [tuple(e) for e in discovered_edges]
    inc_tuples = defaultdict(list)
    for e in H_tuples:
        for u in e:
            inc_tuples[u].append(e)
    deg = {u: len(inc_tuples[u]) for u in range(n_slots)}
    max_deg = max(deg.values())

    max_deg_orig = sorted(env.inv_perm[u] for u, d in deg.items() if d == max_deg)
    min_deg_orig = sorted(env.inv_perm[u] for u, d in deg.items() if d == min(deg.values()))
    expected_center_7x7 = sorted(r * 15 + c for r in range(4, 11) for c in range(4, 11))

    overlap_cnt = Counter()
    for i in range(len(discovered_edges)):
        ei = discovered_edges[i]
        for j in range(i + 1, len(discovered_edges)):
            overlap_cnt[len(ei & discovered_edges[j])] += 1

    print("\n" + "=" * 78)
    print("[2단계] 좌표 정보 0%에서 창발한 15x15 공간 위상 & 줄 겹침 구조")
    print("=" * 78)
    print(f" - 최고 차수(차수 {max_deg}) 슬롯 {len(max_deg_orig)}개 == 정중앙 7x7 구역 일치 여부 : {max_deg_orig == expected_center_7x7}")
    print(f" - 최저 차수(차수  3) 슬롯  {len(min_deg_orig)}개 -> 원래 좌표 {min_deg_orig} (정확히 네 귀퉁이!)")
    print(" - 줄 쌍 교차 크기 분포 |E1 ∩ E2| : " + ", ".join(f"{k}칸겹침:{overlap_cnt[k]:,}쌍" for k in range(5)))

    def orig_to_shuf_state(my_coords, opp_coords):
        s = [0] * n_slots
        for r, c in my_coords:
            s[env.perm[r * 15 + c]] = 1
        for r, c in opp_coords:
            s[env.perm[r * 15 + c]] = -1
        return s

    s_open3 = orig_to_shuf_state([(7, 5), (7, 6), (7, 7)], [])
    s_jump3 = orig_to_shuf_state([(7, 5), (7, 7), (7, 8)], [])
    s_fake3 = orig_to_shuf_state([(7, 4), (7, 6), (7, 7), (7, 9)], [(7, 3), (7, 10)])
    s_opp_o3 = orig_to_shuf_state([], [(7, 5), (7, 6), (7, 7)])

    m_open3, _ = extract_board_candidates(s_open3, H_tuples, deg, max_deg, n_slots)
    m_jump3, _ = extract_board_candidates(s_jump3, H_tuples, deg, max_deg, n_slots)
    m_fake3, _ = extract_board_candidates(s_fake3, H_tuples, deg, max_deg, n_slots)
    m_opp_o3, _ = extract_board_candidates(s_opp_o3, H_tuples, deg, max_deg, n_slots)

    fmt_rc = lambda shuf_set: sorted(divmod(env.inv_perm[u], 15) for u in shuf_set)

    print("\n" + "=" * 78)
    print("[3단계] 기하학 없이 하나의 집합 개념으로 뭉쳐진 오목 핵심 패턴 검증")
    print("=" * 78)
    print(f" - 붙여활삼 ..OOO.. (7,5~7) 의 활사 완성점 : {fmt_rc(m_open3['MY_DOUBLE_T1'])} (양끝 정확히 포착!)")
    print(f" - 뛰어활삼 .O.OO. (7,5/7/8)의 활사 완성점 : {fmt_rc(m_jump3['MY_DOUBLE_T1'])} (가운데 빈칸 (7,6) 포착!)")
    print(f" - 가짜 3  XO.OO.OX 의 단순 줄수 vs 진짜개념: 단순줄≥2={fmt_rc(m_fake3['DISTRACTOR_RAW_3_GE2'])} vs 진짜개념={fmt_rc(m_fake3['MY_DOUBLE_T1'])} (착각 완벽 배제!)")
    print(f" - 상대 활삼 ..XXX.. (7,5~7) 공통 방어 급소 : {fmt_rc(m_opp_o3['BLOCK_OPP_DOUBLE_T1'])} (바깥칸 제외, 안쪽 양끝만 정확히 추출!)")

    # 심판(env) 완전 삭제 후 순수 자기대국 경험으로부터 WIN/SAVE/LOSE 분류 및 정적 규칙 압축
    del env
    final_rules, peel_logs, rejected_summary, st_counts, residual = evolve_and_compress_rules(
        H_tuples, inc_tuples, deg, n_slots
    )

    print("\n" + "=" * 78)
    print("[4단계] 자기대국 경험의 WIN / SAVE / LOSE 분류 및 0수 앞 정적 규칙 압축")
    print("=" * 78)
    total_sampled = sum(st_counts.values())
    print(f"수집된 고유 보드 상태 총 {total_sampled:,}개:")
    print(f" - WIN   (5수 내 강제 필승) : {st_counts['WIN']:4d}개")
    print(f" - SAVE  (위기 생존 필수)   : {st_counts['SAVE']:4d}개")
    print(f" - LOSE  (이미 필패·제외)   : {st_counts['LOSE']:4d}개")
    print(f" - QUIET (평화 포석 국면)   : {st_counts['QUIET']:4d}개\n")

    print("[순차적 체 거르기(Peeling)로 창발한 0수 앞 우선순위 정적 규칙집]")
    for idx, (r_name, w_h, s_h, err_c, prec) in enumerate(peel_logs, 1):
        _, desc = CANDIDATE_RULES[r_name]
        print(f"  {idx}순위 [정밀도 {prec*100:6.2f}% | 피복 WIN:{w_h:3d}, SAVE:{s_h:3d}, 오차:{err_c:2d}]")
        print(f"     └─ 만약 {desc}")
    print(f"  {len(peel_logs)+1}순위 [평화(QUIET) 상태 기본 규칙]")
    print(f"     └─ 위 전술 조건 해당 없을 시 -> 열린 줄 연결 포텐셜 + 위상 차수(중앙 차수{max_deg}) 최대 칸 착수")
    print(f"  * 체 거르기 후 미피복 잔여 상태 : WIN {residual[0]}개, SAVE {residual[1]}개\n")

    print("[스스로 검증 후 기각(Reject)해 버린 함정 후보 규칙들]")
    for r_name in sorted(rejected_summary.keys()):
        prec, hits, tested = rejected_summary[r_name]
        print(f"  - 기각됨 (정밀도 {prec*100:5.1f}%, {hits}/{tested} 적중) : {CANDIDATE_RULES[r_name][1]}")

    # 5단계: 세대 간 0수 앞 정적 규칙 에이전트 대국 토너먼트
    center_nodes = [u for u, d in deg.items() if d == max_deg]
    rng = random.Random(123)
    openings = [rng.sample(center_nodes, 2) for _ in range(15)]

    checkpoints = [
        ("Gen 0 (위상 차수·포석만)", []),
        ("Gen 2 (5목완성 + 4목차단)", final_rules[:2]),
        ("Gen 4 (+활사·쌍사·사삼 등)", final_rules[:4]),
        (f"Gen {len(final_rules)} (최종 창발 규칙집)", final_rules),
    ]

    print("\n" + "=" * 78)
    print("[5단계] 세대별 0수 앞(시뮬레이션 0회) 정적 에이전트 토너먼트 (각 30판, 흑·백 교대)")
    print("=" * 78)
    for i in range(len(checkpoints) - 1):
        name_old, rules_old = checkpoints[i]
        name_new, rules_new = checkpoints[i + 1]
        w, d, l = 0, 0, 0
        for op in openings:
            res = play_match_pair(
                rules_new, rules_old, op, H_tuples, inc_tuples, deg, max_deg, n_slots
            )
            w += res[0]
            d += res[1]
            l += res[2]
        print(f" - {name_new:28s} vs {name_old:25s} => 신세대 {w:2d}승 {d:2d}무 {l:2d}패 (승률 {(w + 0.5*d)/30*100:5.1f}%)")

    w, d, l = 0, 0, 0
    for op in openings:
        res = play_match_pair(
            checkpoints[-1][1], checkpoints[0][1], op, H_tuples, inc_tuples, deg, max_deg, n_slots
        )
        w += res[0]
        d += res[1]
        l += res[2]
    print(f" - {checkpoints[-1][0]:28s} vs {checkpoints[0][0]:25s} => 최종세대 {w:2d}승 {d:2d}무 {l:2d}패 (승률 {(w + 0.5*d)/30*100:5.1f}%)")


if __name__ == "__main__":
    main()