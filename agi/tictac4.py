import random
from collections import Counter, defaultdict, deque


# =====================================================================
# 0. 블라인드 셔플 환경 (전이 그래프 추출 직후 메모리에서 삭제됨)
# =====================================================================
class BlindShuffledTicTacToe:
    def __init__(self, seed=42):
        rng = random.Random(seed)
        self.perm = rng.sample(range(9), 9)
        base_lines = [
            (0, 1, 2), (3, 4, 5), (6, 7, 8),
            (0, 3, 6), (1, 4, 7), (2, 5, 8),
            (0, 4, 8), (2, 4, 6),
        ]
        self._secret_lines = [
            frozenset(self.perm[i] for i in line) for line in base_lines
        ]

    def has_won(self, board, player):
        return any(
            all(board[idx] == player for idx in line)
            for line in self._secret_lines
        )


def build_anonymous_game_graph(env):
    """
    모든 도달 가능 상태의 익명 전이 그래프 생성
    상태 표현: 현재 둘 플레이어 시점 (1: 나, -1: 상대, 0: 빈칸)
    """
    memo = {}

    def solve(s):
        if s in memo:
            return memo[s][0]
        avs = {}
        outcomes = {}
        for a in range(9):
            if s[a] == 0:
                nxt = list(s)
                nxt[a] = 1
                if env.has_won(nxt, 1):
                    avs[a] = 1
                    outcomes[a] = "WIN"
                elif 0 not in nxt:
                    avs[a] = 0
                    outcomes[a] = "DRAW"
                else:
                    opp_s = tuple(-x for x in nxt)
                    opp_v = solve(opp_s)
                    avs[a] = -opp_v
                    # 상대의 모든 합법적 응수 후 도달하는 다음 내 턴 상태 기록
                    replies = []
                    for b in range(9):
                        if opp_s[b] == 0:
                            opp_nxt = list(opp_s)
                            opp_nxt[b] = 1
                            if env.has_won(opp_nxt, 1):
                                replies.append("LOSE")
                            elif 0 not in opp_nxt:
                                replies.append("DRAW")
                            else:
                                replies.append(tuple(-x for x in opp_nxt))
                    outcomes[a] = replies
        v = max(avs.values())
        memo[s] = (v, avs, outcomes)
        return v

    s0 = (0,) * 9
    solve(s0)

    states = list(memo.keys())
    s_to_id = {s: idx for idx, s in enumerate(states)}

    vals = [0] * len(states)
    empty_masks = [0] * len(states)
    opt_masks = [0] * len(states)      # Win->Win 또는 Draw->Draw 최적수 마스크
    nonlose_masks = [0] * len(states)  # 절대 지지 않는 수(가치 >= 0) 마스크
    transitions = [None] * len(states)

    for s, idx in s_to_id.items():
        v, avs, outcomes = memo[s]
        vals[idx] = v
        em, om, nlm = 0, 0, 0
        tr = {}
        for a, av in avs.items():
            bit = 1 << a
            em |= bit
            if av == v:
                om |= bit
            if av >= 0:
                nlm |= bit
            out = outcomes[a]
            if isinstance(out, list):
                tr[a] = tuple(s_to_id[x] if isinstance(x, tuple) else x for x in out)
            else:
                tr[a] = out
        empty_masks[idx] = em
        opt_masks[idx] = om
        nonlose_masks[idx] = nlm
        transitions[idx] = tr

    # 개막 루트: 선공 첫 수(빈 보드 1개) + 후공 첫 수(상대가 0~8에 첫 수를 둔 직후 9개 상태)
    p1_root = s_to_id[s0]
    p2_roots = []
    for b in range(9):
        s_p2 = [0] * 9
        s_p2[b] = -1
        p2_roots.append(s_to_id[tuple(s_p2)])
    roots = tuple([p1_root] + p2_roots)

    return states, vals, empty_masks, opt_masks, nonlose_masks, transitions, roots


# =====================================================================
# 1. 잠재 하이퍼그래프(8개 줄) 및 0수 앞 정적 관계 속성(Atom) 풀 생성
# =====================================================================
ALL_PATS = [(-1, -1), (-1, 0), (-1, 1), (0, 0), (0, 1), (1, 1)]


def discover_hyperedges(states, vals, empty_masks, opt_masks):
    tot3, ok3 = defaultdict(int), defaultdict(int)
    for idx, s in enumerate(states):
        if vals[idx] == -1:
            continue
        occ = [(i, s[i]) for i in range(9) if s[i] != 0]
        for a in range(9):
            if (empty_masks[idx] >> a) & 1:
                is_win_opt = (vals[idx] == 1) and bool((opt_masks[idx] >> a) & 1)
                for p1 in range(len(occ)):
                    i, vi = occ[p1]
                    for p2 in range(p1 + 1, len(occ)):
                        j, vj = occ[p2]
                        k3 = (i, vi, j, vj, a) if i < j else (j, vj, i, vi, a)
                        tot3[k3] += 1
                        if is_win_opt:
                            ok3[k3] += 1
    r3 = [k for k, t in tot3.items() if t > 0 and ok3[k] == t]
    H = sorted({frozenset([i, j, a]) for (i, _, j, _, a) in r3}, key=lambda x: tuple(sorted(x)))
    deg = {u: sum(u in e for e in H) for u in range(9)}
    inc = {u: [e for e in H if u in e] for u in range(9)}
    return H, inc, deg


def build_static_candidate_rules(states, empty_masks, H, inc, deg):
    """좌표 및 시뮬레이션 없이 범용 하이퍼그래프 위상/이웃 속성만으로 후보 규칙 풀 구축"""
    num_s = len(states)
    atom_defs = []

    # Tier 1 (비용 1.0): 1-Hop 줄 돌 구성
    for p in ALL_PATS:
        atom_defs.append((("L1_ge", p, 1), 1.0))
        atom_defs.append((("L1_ge", p, 2), 1.0))
        atom_defs.append((("L1_eq0", p), 1.05))

    # Tier 2 (비용 1.2): 후보 칸의 교차 차수 (Degree)
    for d in sorted(set(deg.values())):
        atom_defs.append((("deg_eq", d), 1.2))

    # Tier 3 (비용 1.3): 보드 내 2줄 교차 지점 존재 여부
    for p in [(-1, 0), (0, 1)]:
        atom_defs.append((("board_ix_ge1", p), 1.3))
        atom_defs.append((("board_ix_eq0", p), 1.3))
        atom_defs.append((("other_ix_eq0", p), 1.3))

    # Tier 4 (비용 1.6): 2-Hop 빈 이웃 칸의 외부 열린 줄 개수 조건
    for p in [(-1, 0), (0, 0), (0, 1)]:
        for q in [(-1, 0), (0, 1)]:
            atom_defs.append((("L2_nb_lt2", p, q), 1.6))
            atom_defs.append((("L2_nb_eq0", p, q), 1.65))
            atom_defs.append((("L2_nb_ge1", p, q), 1.65))

    atom_to_idx = {a: i for i, (a, _) in enumerate(atom_defs)}
    atom_masks = [[0] * num_s for _ in atom_defs]

    for s_id, s in enumerate(states):
        em = empty_masks[s_id]
        if em == 0:
            continue

        # 각 칸의 패턴별 줄 개수 사전 계산
        node_pat_cnt = [Counter() for _ in range(9)]
        for v in range(9):
            for e in inc[v]:
                p = tuple(sorted(s[u] for u in e if u != v))
                node_pat_cnt[v][p] += 1

        ix_nodes = {
            p: {v for v in range(9) if s[v] == 0 and node_pat_cnt[v][p] >= 2}
            for p in [(-1, 0), (0, 1)]
        }

        for a in range(9):
            if not ((em >> a) & 1):
                continue
            bit = 1 << a
            c_l1 = node_pat_cnt[a]

            for p in ALL_PATS:
                cnt = c_l1[p]
                if cnt >= 1:
                    atom_masks[atom_to_idx[("L1_ge", p, 1)]][s_id] |= bit
                if cnt >= 2:
                    atom_masks[atom_to_idx[("L1_ge", p, 2)]][s_id] |= bit
                if cnt == 0:
                    atom_masks[atom_to_idx[("L1_eq0", p)]][s_id] |= bit

            atom_masks[atom_to_idx[("deg_eq", deg[a])]][s_id] |= bit

            for p in [(-1, 0), (0, 1)]:
                if len(ix_nodes[p]) >= 1:
                    atom_masks[atom_to_idx[("board_ix_ge1", p)]][s_id] |= bit
                else:
                    atom_masks[atom_to_idx[("board_ix_eq0", p)]][s_id] |= bit
                if len(ix_nodes[p] - {a}) == 0:
                    atom_masks[atom_to_idx[("other_ix_eq0", p)]][s_id] |= bit

            for e in inc[a]:
                p = tuple(sorted(s[u] for u in e if u != a))
                if p not in ((-1, 0), (0, 0), (0, 1)):
                    continue
                empty_nbs = [u for u in e if u != a and s[u] == 0]
                if not empty_nbs:
                    continue
                for q in [(-1, 0), (0, 1)]:
                    ext_counts = []
                    for u in empty_nbs:
                        p_self = tuple(sorted(s[w] for w in e if w != u))
                        ext_c = node_pat_cnt[u][q] - (1 if p_self == q else 0)
                        ext_counts.append(ext_c)
                    if all(c < 2 for c in ext_counts):
                        atom_masks[atom_to_idx[("L2_nb_lt2", p, q)]][s_id] |= bit
                    if all(c == 0 for c in ext_counts):
                        atom_masks[atom_to_idx[("L2_nb_eq0", p, q)]][s_id] |= bit
                    if any(c >= 1 for c in ext_counts):
                        atom_masks[atom_to_idx[("L2_nb_ge1", p, q)]][s_id] |= bit

    # 실제로 최소 1번 이상 참이 되는 유효 단일 조건만 필터링
    active_1 = [
        (i, atom_defs[i][0], atom_defs[i][1], atom_masks[i])
        for i in range(len(atom_defs))
        if any(atom_masks[i])
    ]

    # 후보 규칙 풀: 모든 1-조건 규칙 + 유의미한 2-조건(AND) 규칙
    cand_rules = []
    for _, a1, c1, m1 in active_1:
        cand_rules.append(((a1,), 1.0 + c1, m1))

    for idx1 in range(len(active_1)):
        _, a1, c1, m1 = active_1[idx1]
        for idx2 in range(idx1 + 1, len(active_1)):
            _, a2, c2, m2 = active_1[idx2]
            if a1[0] == "deg_eq" and a2[0] == "deg_eq":
                continue
            comb = [x & y for x, y in zip(m1, m2)]
            if any(comb) and comb != m1 and comb != m2:
                cand_rules.append(((a1, a2), 1.0 + c1 + c2, comb))

    cand_rules.sort(key=lambda x: x[1])
    return cand_rules


# =====================================================================
# 2. 자기 유도 도달 공간(Reachable Space) 기반 닫힌 규칙 압축 탐색기
# =====================================================================
def eval_partial_rulebook(rule_list, valid_masks, empty_masks, transitions, roots):
    """
    개막 루트(선공+후공)에서 출발해 현재 규칙 리스트 rule_list를 따랐을 때:
    - 이미 결정된 상태에서는 동률 후보 전원(최악 타이브레이킹)이 valid한지 검사
    - 하나라도 실수가 나오면 즉시 None(기각) 반환
    - 실수가 없으면 (미결정 전체 상태 리스트, 최전선 미결정 리스트, 위험 미결정 집합) 반환
    """
    visited = set(roots)
    queue = deque(roots)
    undecided = []
    risky_undecided = set()

    # 최전선(조상이 모두 결정된 상태) 추적용
    frontier_visited = set(roots)
    frontier_q = deque(roots)
    frontier_undecided = []
    while frontier_q:
        s_id = frontier_q.popleft()
        matched = 0
        for _, _, r_masks in rule_list:
            m = r_masks[s_id]
            if m:
                matched = m
                break
        if matched:
            if matched & ~valid_masks[s_id]:
                return None
            for a in range(9):
                if (matched >> a) & 1:
                    out = transitions[s_id][a]
                    if isinstance(out, tuple):
                        for nxt in out:
                            if isinstance(nxt, int) and nxt not in frontier_visited:
                                frontier_visited.add(nxt)
                                frontier_q.append(nxt)
        else:
            frontier_undecided.append(s_id)

    while queue:
        s_id = queue.popleft()
        matched = 0
        for _, _, r_masks in rule_list:
            m = r_masks[s_id]
            if m:
                matched = m
                break

        if matched:
            if matched & ~valid_masks[s_id]:
                return None  # 도달 가능한 상태에서 오답 발생 -> 기각!
            expand_mask = matched
        else:
            undecided.append(s_id)
            if empty_masks[s_id] != valid_masks[s_id]:
                risky_undecided.add(s_id)
            expand_mask = valid_masks[s_id]

        for a in range(9):
            if (expand_mask >> a) & 1:
                out = transitions[s_id][a]
                if isinstance(out, tuple):
                    for nxt in out:
                        if isinstance(nxt, int) and nxt not in visited:
                            visited.add(nxt)
                            queue.append(nxt)

    return undecided, frontier_undecided, risky_undecided


def discover_closed_strategy(cand_rules, valid_masks, opt_masks, vals, empty_masks, transitions, roots, beam_width=14):
    init_eval = eval_partial_rulebook([], valid_masks, empty_masks, transitions, roots)
    # beam 원소: (누적 MDL 비용, 규칙 튜플, eval 결과)
    beam = [(0.0, (), init_eval)]
    solutions = []

    for depth in range(1, 10):
        next_beam_map = {}
        for cum_cost, r_tuple, (u_list, f_list, risky_set) in beam:
            if not risky_set:
                solutions.append((cum_cost, r_tuple))
                continue

            # 동치류 압축: 미결정 상태들(u_list)에서 동일한 매칭 행동을 보이는 후보 규칙은 최저 비용 1개만 평가
            rep_candidates = {}
            for r_item in cand_rules:
                r_atoms, r_cost, r_masks = r_item
                # 최전선(반드시 도달하는 미결정 상태)에서 즉시 실수하면 O(1) 기각
                bad_on_frontier = False
                for fs in f_list:
                    if r_masks[fs] & ~valid_masks[fs]:
                        bad_on_frontier = True
                        break
                if bad_on_frontier:
                    continue

                sig = tuple(r_masks[us] for us in u_list)
                if not any(sig):
                    continue  # 미결정 상태 어디에도 관여하지 않으면 스킵
                prev = rep_candidates.get(sig)
                if prev is None or r_cost < prev[1]:
                    rep_candidates[sig] = r_item

            for r_item in rep_candidates.values():
                r_atoms, r_cost, _ = r_item
                new_tuple = r_tuple + (r_item,)
                ev = eval_partial_rulebook(new_tuple, valid_masks, empty_masks, transitions, roots)
                if ev is None:
                    continue
                new_u, new_f, new_risky = ev
                if len(new_risky) >= len(risky_set):
                    continue

                new_cost = cum_cost + r_cost
                if not new_risky:
                    solutions.append((new_cost, new_tuple))
                else:
                    dedup_key = (frozenset(new_risky), len(new_u))
                    sc = len(new_risky) + 4.0 * new_cost
                    old = next_beam_map.get(dedup_key)
                    if old is None or sc < old[0]:
                        next_beam_map[dedup_key] = (sc, new_cost, new_tuple, ev)

        if solutions:
            break
        ranked = sorted(next_beam_map.values(), key=lambda x: x[0])[:beam_width]
        beam = [(nc, nt, ev) for _, nc, nt, ev in ranked]

    # 발견된 해 중 총 MDL 비용(규칙 수 및 조건 길이)이 가장 작은 해 선택
    solutions.sort(key=lambda x: (len(x[1]), x[0]))
    best_rules = list(solutions[0][1])

    # 사후 가지치기(Post-Pruning): 혹시라도 빼도 무결성이 유지되는 잉여 규칙이 있으면 제거
    i = 0
    while i < len(best_rules):
        trial = best_rules[:i] + best_rules[i + 1:]
        ev = eval_partial_rulebook(trial, valid_masks, empty_masks, transitions, roots)
        if ev is not None and len(ev[2]) == 0:
            best_rules = trial
        else:
            i += 1

    # 정준 우선순위 정렬: 도달 공간 무결성이 100% 보존되는 한 더 단순한(1-Hop) 규칙을 위로 배치
    def global_opt_hits(r_list):
        hits = 0
        for s_id, v in enumerate(vals):
            if v == -1:
                continue
            m = 0
            for _, _, rm in r_list:
                if rm[s_id]:
                    m = rm[s_id]
                    break
            if not m:
                m = empty_masks[s_id]
            if (m & ~opt_masks[s_id]) == 0:
                hits += 1
        return hits

    changed = True
    while changed:
        changed = False
        for idx in range(len(best_rules) - 1):
            swapped = best_rules[:idx] + [best_rules[idx + 1], best_rules[idx]] + best_rules[idx + 2:]
            ev = eval_partial_rulebook(swapped, valid_masks, empty_masks, transitions, roots)
            if ev is not None and len(ev[2]) == 0:
                key_cur = (round(best_rules[idx][1], 3), -global_opt_hits(best_rules))
                key_swp = (round(swapped[idx][1], 3), -global_opt_hits(swapped))
                if key_swp < key_cur:
                    best_rules = swapped
                    changed = True

    return best_rules


# =====================================================================
# 3. 독립 게임 트리 전수 검증기 & 자연어 해석기
# =====================================================================
def verify_closed_game_tree(rule_list, vals, empty_masks, opt_masks, transitions, roots):
    """선공·후공 개막부터 상대의 모든 응수 및 내 동률 후보 전원을 끝까지 펼쳐 승/무/패 전수 검증"""
    visited = set(roots)
    queue = deque(roots)
    win_leaves, draw_leaves, lose_leaves = 0, 0, 0
    reachable_opt = 0

    while queue:
        s_id = queue.popleft()
        matched = 0
        for _, _, r_masks in rule_list:
            if r_masks[s_id]:
                matched = r_masks[s_id]
                break
        if not matched:
            matched = empty_masks[s_id]  # 마지막 DEFAULT 규칙: 아무 빈칸 착수

        if (matched & ~opt_masks[s_id]) == 0:
            reachable_opt += 1

        for a in range(9):
            if (matched >> a) & 1:
                out = transitions[s_id][a]
                if out == "WIN":
                    win_leaves += 1
                elif out == "DRAW":
                    draw_leaves += 1
                else:
                    for rep in out:
                        if rep == "LOSE":
                            lose_leaves += 1
                        elif rep == "DRAW":
                            draw_leaves += 1
                        elif rep not in visited:
                            visited.add(rep)
                            queue.append(rep)

    # 전체 3,888개 임의 상태(도달 불가능 상태 포함)에서의 전역 최적수 적중률도 함께 측정
    global_opt = 0
    total_non_lose = 0
    for s_id, v in enumerate(vals):
        if v == -1:
            continue
        total_non_lose += 1
        matched = 0
        for _, _, r_masks in rule_list:
            if r_masks[s_id]:
                matched = r_masks[s_id]
                break
        if not matched:
            matched = empty_masks[s_id]
        if (matched & ~opt_masks[s_id]) == 0:
            global_opt += 1

    return {
        "reachable_states": len(visited),
        "reachable_opt": reachable_opt,
        "win_branches": win_leaves,
        "draw_branches": draw_leaves,
        "lose_branches": lose_leaves,
        "global_opt": global_opt,
        "total_non_lose": total_non_lose,
    }


STONE_KO = {1: "나", -1: "상대", 0: "빈칸"}


def fmt_pair(p):
    return f"[{STONE_KO[p[0]]}, {STONE_KO[p[1]]}]"


def describe_atom_ko(atom):
    kind = atom[0]
    if kind == "L1_ge":
        return f"후보 칸을 지나는 {fmt_pair(atom[1])} 줄 ≥ {atom[2]}개"
    if kind == "L1_eq0":
        return f"후보 칸을 지나는 {fmt_pair(atom[1])} 줄 == 0개"
    if kind == "deg_eq":
        role = {4: "중앙급", 3: "귀퉁이급", 2: "변급"}.get(atom[1], "")
        return f"후보 칸의 줄 교차 차수 == {atom[1]} ({role})"
    if kind == "board_ix_ge1":
        return f"보드에 {fmt_pair(atom[1])} 2줄 교차 빈칸 존재"
    if kind == "board_ix_eq0":
        return f"보드에 {fmt_pair(atom[1])} 2줄 교차 빈칸 없음"
    if kind == "other_ix_eq0":
        return f"후보 외 다른 빈칸에 {fmt_pair(atom[1])} 2줄 교차점 없음"
    if kind == "L2_nb_lt2":
        _, p, q = atom
        return f"후보의 {fmt_pair(p)} 줄의 빈 이웃이 외부에 {fmt_pair(q)} 줄 < 2개 보유(역포크 없음)"
    if kind == "L2_nb_eq0":
        _, p, q = atom
        return f"후보의 {fmt_pair(p)} 줄의 빈 이웃이 외부에 {fmt_pair(q)} 줄 == 0개 보유"
    if kind == "L2_nb_ge1":
        _, p, q = atom
        return f"후보의 {fmt_pair(p)} 줄의 빈 이웃이 외부에 {fmt_pair(q)} 줄 ≥ 1개 보유"
    return str(atom)


def describe_rule_ko(r_atoms):
    return "만약 (" + " AND ".join(describe_atom_ko(a) for a in r_atoms) + ") 이면 -> 그 빈칸에 둔다"


def build_static_human_8_rules(states, empty_masks, H, inc, deg):
    """비교용: 시뮬레이션 0회 정적 버전으로 구현한 인간 교과서 8대 규칙"""
    center = {u for u, d in deg.items() if d == 4}
    corners = {u for u, d in deg.items() if d == 3}
    sides = {u for u, d in deg.items() if d == 2}

    names = [
        "인간 규칙 1 (Win: [나, 나] 완성)",
        "인간 규칙 2 (Block: [상대, 상대] 차단)",
        "인간 규칙 3 (Fork: [나, 빈칸] 2줄 교차)",
        "인간 규칙 4a (포크 위협 시 역포크 없는 선공)",
        "인간 규칙 4b (상대 포크 교차점 직접 차단)",
        "인간 규칙 5 (Center: 차수 4 점유)",
        "인간 규칙 6 (Opposite Corner: 반대편 귀퉁이)",
        "인간 규칙 7 (Empty Corner: 빈 귀퉁이)",
    ]
    masks = [[0] * len(states) for _ in names]

    for s_id, s in enumerate(states):
        em = empty_masks[s_id]
        if not em:
            continue
        opp10 = [
            sum(1 for e in inc[v] if tuple(sorted(s[u] for u in e if u != v)) == (-1, 0))
            for v in range(9)
        ]
        opp_forks = {v for v in range(9) if s[v] == 0 and opp10[v] >= 2}

        for a in range(9):
            if not ((em >> a) & 1):
                continue
            bit = 1 << a
            pats = [tuple(sorted(s[u] for u in e if u != a)) for e in inc[a]]
            if (1, 1) in pats:
                masks[0][s_id] |= bit
            if (-1, -1) in pats:
                masks[1][s_id] |= bit
            if pats.count((0, 1)) >= 2:
                masks[2][s_id] |= bit
            if opp_forks:
                for e in inc[a]:
                    if tuple(sorted(s[u] for u in e if u != a)) == (0, 1):
                        u_emp = [u for u in e if u != a and s[u] == 0][0]
                        if u_emp not in opp_forks:
                            masks[3][s_id] |= bit
                if a in opp_forks:
                    masks[4][s_id] |= bit
            if a in center:
                masks[5][s_id] |= bit
            if a in corners:
                for e in inc[a]:
                    if e & center:
                        other = next(u for u in (e - center) if u != a)
                        if s[other] == -1:
                            masks[6][s_id] |= bit
                masks[7][s_id] |= bit

    return [((name,), 1.0, masks[i]) for i, name in enumerate(names)]


# =====================================================================
# 4. 메인 실행 및 비교 리포트
# =====================================================================
def print_strategy_report(title, rule_list, stats, is_human=False):
    print("=" * 78)
    print(title)
    print("=" * 78)
    total_rules = len(rule_list) + 1  # 마지막 DEFAULT 포함
    print(f" - 총 규칙 개수 (기본 규칙 포함) : {total_rules}개")
    print(f" - 개막 후 실제 도달하는 상태 수 : {stats['reachable_states']}개 / 3,888개 ({stats['reachable_states']/3888*100:.2f}% 만 도달!)")
    print(f" - 개막 후 패배 분기 수 (Loss)   : {stats['lose_branches']}건  <-- {'완전 무패(0패)!' if stats['lose_branches']==0 else '패배 발생!'}")
    print(f" - 도달 상태 내 최적수 유지율    : {stats['reachable_opt']} / {stats['reachable_states']} ({stats['reachable_opt']/stats['reachable_states']*100:.2f}%)")
    print(f" - (참고) 전체 3,888상태 적중률  : {stats['global_opt']} / {stats['total_non_lose']} ({stats['global_opt']/stats['total_non_lose']*100:.2f}%)\n")

    print(" [발견된 우선순위 규칙표 (0수 앞 정적 판단)]")
    for idx, (r_atoms, _, _) in enumerate(rule_list, 1):
        if is_human:
            print(f"  {idx}순위: {r_atoms[0]}")
        else:
            print(f"  {idx}순위: {describe_rule_ko(r_atoms)}")
    print(f"  {total_rules}순위: 위 조건에 해당하지 않으면 -> 아무 빈칸에나 둔다\n")


def main():
    env = BlindShuffledTicTacToe(seed=42)
    states, vals, empty_masks, opt_masks, nonlose_masks, transitions, roots = build_anonymous_game_graph(env)
    del env  # 시뮬레이터 폐기!

    H, inc, deg = discover_hyperedges(states, vals, empty_masks, opt_masks)
    cand_rules = build_static_candidate_rules(states, empty_masks, H, inc, deg)

    # 1) 비교 기준: 정적 인간 8규칙을 처음부터 두었을 때 검증
    human_rules = build_static_human_8_rules(states, empty_masks, H, inc, deg)
    human_stats = verify_closed_game_tree(human_rules, vals, empty_masks, opt_masks, transitions, roots)
    print_strategy_report("[비교 기준] 인간 8대 규칙을 개막부터 일관되게 따랐을 때", human_rules, human_stats, is_human=True)

    # 2) AI 압축 레벨 A: 개막 무패 극한 압축 ("처음부터 가면 절대 안 지는" 최소 규칙)
    unbeatable_rules = discover_closed_strategy(
        cand_rules, nonlose_masks, opt_masks, vals, empty_masks, transitions, roots
    )
    unbeatable_stats = verify_closed_game_tree(unbeatable_rules, vals, empty_masks, opt_masks, transitions, roots)
    print_strategy_report("[AI 극한 압축 1] 개막 무패(Never-Lose) 최소 정적 규칙", unbeatable_rules, unbeatable_stats)

    # 최소성(Ablation) 증명: 발견된 무패 규칙 중 어느 1개라도 지우면 패배가 발생하는가?
    print(" [최소성 검증: 발견된 조건 규칙을 1개씩 삭제했을 때 패배 발생 여부]")
    for idx in range(len(unbeatable_rules)):
        dropped = unbeatable_rules[:idx] + unbeatable_rules[idx + 1:]
        st = verify_closed_game_tree(dropped, vals, empty_masks, opt_masks, transitions, roots)
        r_name = describe_atom_ko(unbeatable_rules[idx][0][0])
        print(f"  - {idx+1}순위 삭제 시 ({r_name[:30]}...) -> 패배 분기: {st['lose_branches']}건 발생!")
    print()

    # 3) AI 압축 레벨 B: 개막 도달 최적 압축 ("안 질 뿐 아니라 상대 실수도 100% 필승 응징")
    reach_opt_rules = discover_closed_strategy(
        cand_rules, opt_masks, opt_masks, vals, empty_masks, transitions, roots
    )
    reach_opt_stats = verify_closed_game_tree(reach_opt_rules, vals, empty_masks, opt_masks, transitions, roots)
    print_strategy_report("[AI 극한 압축 2] 개막 도달 공간 내 100% 완벽 최적(Win+Draw) 정적 규칙", reach_opt_rules, reach_opt_stats)


if __name__ == "__main__":
    main()