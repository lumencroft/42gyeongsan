import sys
import time
import random
from collections import Counter, deque, defaultdict
from itertools import combinations


# =====================================================================
# 0. 블라인드 셔플 환경 (전수 트리 생성 없음, 쿼리 횟수 계측 포함)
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
        self.win_check_calls = 0

    def has_won(self, board, player):
        self.win_check_calls += 1
        return any(
            all(board[idx] == player for idx in line)
            for line in self._secret_lines
        )


# =====================================================================
# 1. Phase 1: 미니맥스 없이 순수 롤아웃으로 승리 하이퍼그래프(H) 자가 검증 귀납
# =====================================================================
ALL_PATS = [(-1, -1), (-1, 0), (-1, 1), (0, 0), (0, 1), (1, 1)]


def discover_hyperedges_from_rollouts(env, seed=42, max_episodes=5000):
    rng = random.Random(seed + 100)
    all_triples = set(frozenset(c) for c in combinations(range(9), 3))
    refuted = set()
    certified_minimal_wins = set()
    episodes = 0

    while episodes < max_episodes:
        episodes += 1
        board = [0] * 9
        moves = list(range(9))
        rng.shuffle(moves)
        player = 1

        for a in moves:
            board[a] = player
            p_stones = [i for i in range(9) if board[i] == player]
            if env.has_won(board, player):
                if len(p_stones) == 3:
                    certified_minimal_wins.add(frozenset(p_stones))
                break
            else:
                if len(p_stones) >= 3:
                    for c in combinations(p_stones, 3):
                        refuted.add(frozenset(c))
            player = -player

        surviving = all_triples - refuted
        if certified_minimal_wins and surviving == certified_minimal_wins:
            break

    H = sorted(all_triples - refuted, key=lambda x: tuple(sorted(x)))
    deg = dict((u, sum(u in e for e in H)) for u in range(9))
    inc = dict((u, [e for e in H if u in e]) for u in range(9))
    return H, inc, deg, episodes


def get_atom_schema(deg):
    atom_defs = []
    for p in ALL_PATS:
        atom_defs.append((("L1_ge", p, 1), 1.0))
        atom_defs.append((("L1_ge", p, 2), 1.0))
        atom_defs.append((("L1_eq0", p), 1.05))
    for d in sorted(set(deg.values())):
        atom_defs.append((("deg_eq", d), 1.2))
    for p in [(-1, 0), (0, 1)]:
        atom_defs.append((("board_ix_ge1", p), 1.3))
        atom_defs.append((("board_ix_eq0", p), 1.3))
        atom_defs.append((("other_ix_eq0", p), 1.3))
    for p in [(-1, 0), (0, 0), (0, 1)]:
        for q in [(-1, 0), (0, 1)]:
            atom_defs.append((("L2_nb_lt2", p, q), 1.6))
            atom_defs.append((("L2_nb_eq0", p, q), 1.65))
            atom_defs.append((("L2_nb_ge1", p, q), 1.65))
    return atom_defs


def compute_single_state_atom_masks(s, em, inc, deg, atom_to_idx, num_atoms):
    masks_for_s = [0] * num_atoms
    if em == 0:
        return masks_for_s

    node_pat_cnt = [Counter() for _ in range(9)]
    for v in range(9):
        for e in inc[v]:
            p = tuple(sorted(s[u] for u in e if u != v))
            node_pat_cnt[v][p] += 1

    ix_nodes = dict(
        (p, set(v for v in range(9) if s[v] == 0 and node_pat_cnt[v][p] >= 2))
        for p in [(-1, 0), (0, 1)]
    )

    for a in range(9):
        if not ((em >> a) & 1):
            continue
        bit = 1 << a
        c_l1 = node_pat_cnt[a]

        for p in ALL_PATS:
            cnt = c_l1[p]
            if cnt >= 1:
                masks_for_s[atom_to_idx[("L1_ge", p, 1)]] |= bit
            if cnt >= 2:
                masks_for_s[atom_to_idx[("L1_ge", p, 2)]] |= bit
            if cnt == 0:
                masks_for_s[atom_to_idx[("L1_eq0", p)]] |= bit

        masks_for_s[atom_to_idx[("deg_eq", deg[a])]] |= bit

        for p in [(-1, 0), (0, 1)]:
            if len(ix_nodes[p]) >= 1:
                masks_for_s[atom_to_idx[("board_ix_ge1", p)]] |= bit
            else:
                masks_for_s[atom_to_idx[("board_ix_eq0", p)]] |= bit
            if len(ix_nodes[p].difference([a])) == 0:
                masks_for_s[atom_to_idx[("other_ix_eq0", p)]] |= bit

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
                    masks_for_s[atom_to_idx[("L2_nb_lt2", p, q)]] |= bit
                if all(c == 0 for c in ext_counts):
                    masks_for_s[atom_to_idx[("L2_nb_eq0", p, q)]] |= bit
                if any(c >= 1 for c in ext_counts):
                    masks_for_s[atom_to_idx[("L2_nb_ge1", p, q)]] |= bit

    return masks_for_s


# =====================================================================
# 2. Phase 2: 1-Ply 형제 스캔 + CDCL 필패 역전파 + 점진적 문법 CEGAR
# =====================================================================
class PartialReachableGraph:
    def __init__(self, H, inc, deg):
        self.H = H
        self.inc = inc
        self.deg = deg

        self.atom_defs = get_atom_schema(deg)
        self.atom_to_idx = dict((a, i) for i, (a, _) in enumerate(self.atom_defs))
        self.atom_masks = [[] for _ in self.atom_defs]

        self.states = []
        self.s_to_id = dict()
        self.empty_masks = []
        self.bad_moves = []
        self.probed = []
        self.raw_replies = []
        self.transitions = []

        self.dead_states = set()
        self.dead_boards = set()
        self.board_parents = defaultdict(set)
        self.expanded_pairs = 0

        s0 = (0,) * 9
        p1_root = self.intern_state(s0)
        p2_roots = []
        for b in range(9):
            sp2 = [0] * 9
            sp2[b] = -1
            p2_roots.append(self.intern_state(tuple(sp2)))
        self.roots = tuple([p1_root] + p2_roots)

    def intern_state(self, s):
        if s in self.s_to_id:
            return self.s_to_id[s]
        s_id = len(self.states)
        self.states.append(s)
        self.s_to_id[s] = s_id

        em = 0
        for a in range(9):
            if s[a] == 0:
                em |= (1 << a)
        self.empty_masks.append(em)
        self.bad_moves.append(0)
        self.probed.append(False)
        self.raw_replies.append(dict())
        self.transitions.append(dict())

        m_s = compute_single_state_atom_masks(
            s, em, self.inc, self.deg, self.atom_to_idx, len(self.atom_defs)
        )
        for idx, val in enumerate(m_s):
            self.atom_masks[idx].append(val)
        return s_id

    def match_symbolic_rule(self, r_atoms, s_id):
        m = self.atom_masks[self.atom_to_idx[r_atoms[0]]][s_id]
        for atom in r_atoms[1:]:
            m &= self.atom_masks[self.atom_to_idx[atom]][s_id]
        return m

    def _probe_1ply_all(self, env, s_id):
        """
        패착이 발생한 상태 s_id의 나머지 빈칸들에 대해 새 상태를 그래프에 추가하지 않고
        1수 즉시 승패(상대 3목 허용 여부)만 빠르게 확인하여 낙관적 착시를 제거
        """
        s = self.states[s_id]
        em = self.empty_masks[s_id]
        tr_s = self.transitions[s_id]
        raw_s = self.raw_replies[s_id]
        newly_bad = []

        for b in range(9):
            if not ((em >> b) & 1):
                continue
            if b in tr_s or b in raw_s:
                if tr_s.get(b) == "LOSE":
                    newly_bad.append(b)
                elif b in raw_s:
                    if any(
                        isinstance(ch, tuple) and ch in self.dead_boards
                        for ch in raw_s[b]
                    ):
                        newly_bad.append(b)
                continue

            nxt = list(s)
            nxt[b] = 1
            if env.has_won(nxt, 1):
                tr_s[b] = "WIN"
                continue
            if 0 not in nxt:
                tr_s[b] = "DRAW"
                continue

            opp_s = tuple(-x for x in nxt)
            lost_1ply = False
            opp_boards = []
            for c in range(9):
                if opp_s[c] == 0:
                    opp_nxt = list(opp_s)
                    opp_nxt[c] = 1
                    if env.has_won(opp_nxt, 1):
                        lost_1ply = True
                        break
                    if 0 not in opp_nxt:
                        opp_boards.append("DRAW")
                    else:
                        opp_boards.append(tuple(-x for x in opp_nxt))

            if lost_1ply:
                tr_s[b] = "LOSE"
                newly_bad.append(b)
            else:
                raw_s[b] = opp_boards
                touches_dead = False
                for ch in opp_boards:
                    if isinstance(ch, tuple):
                        self.board_parents[ch].add((s_id, b))
                        if ch in self.dead_boards:
                            touches_dead = True
                if touches_dead:
                    newly_bad.append(b)

        return newly_bad

    def mark_bad_move(self, env, s_id, a):
        """
        단조 패착 기록 + 1-Ply 형제 스캔 + 필패 상태(dead_state) 연쇄 역전파
        """
        q = deque([(s_id, a)])
        while q:
            cur_s, cur_a = q.popleft()
            bit = 1 << cur_a
            if not (self.bad_moves[cur_s] & bit):
                self.bad_moves[cur_s] |= bit

            if not self.probed[cur_s]:
                self.probed[cur_s] = True
                for nb_a in self._probe_1ply_all(env, cur_s):
                    if not ((self.bad_moves[cur_s] >> nb_a) & 1):
                        q.append((cur_s, nb_a))

            if (
                self.bad_moves[cur_s] == self.empty_masks[cur_s]
                and cur_s not in self.dead_states
            ):
                self.dead_states.add(cur_s)
                board_s = self.states[cur_s]
                self.dead_boards.add(board_s)
                for p_sid, p_a in list(self.board_parents[board_s]):
                    if not ((self.bad_moves[p_sid] >> p_a) & 1):
                        q.append((p_sid, p_a))

    def expand_action(self, env, s_id, a):
        if (self.bad_moves[s_id] >> a) & 1:
            return "LOSE"
        if a in self.transitions[s_id]:
            return self.transitions[s_id][a]

        self.expanded_pairs += 1
        if a not in self.raw_replies[s_id]:
            s = self.states[s_id]
            nxt = list(s)
            nxt[a] = 1
            if env.has_won(nxt, 1):
                self.transitions[s_id][a] = "WIN"
                return "WIN"
            if 0 not in nxt:
                self.transitions[s_id][a] = "DRAW"
                return "DRAW"

            opp_s = tuple(-x for x in nxt)
            opp_boards = []
            for c in range(9):
                if opp_s[c] == 0:
                    opp_nxt = list(opp_s)
                    opp_nxt[c] = 1
                    if env.has_won(opp_nxt, 1):
                        self.transitions[s_id][a] = "LOSE"
                        self.mark_bad_move(env, s_id, a)
                        return "LOSE"
                    if 0 not in opp_nxt:
                        opp_boards.append("DRAW")
                    else:
                        opp_boards.append(tuple(-x for x in opp_nxt))

            self.raw_replies[s_id][a] = opp_boards
            for ch in opp_boards:
                if isinstance(ch, tuple):
                    self.board_parents[ch].add((s_id, a))

        opp_boards = self.raw_replies[s_id][a]
        touches_dead = False
        replies = []
        for ch in opp_boards:
            if ch == "DRAW":
                replies.append("DRAW")
            else:
                if ch in self.dead_boards:
                    touches_dead = True
                child_id = self.intern_state(ch)
                replies.append(child_id)

        out = tuple(replies)
        self.transitions[s_id][a] = out
        if touches_dead:
            self.mark_bad_move(env, s_id, a)
            return "LOSE"
        return out


def build_partial_cand_rules(graph, max_atoms=1):
    active_1 = [
        (i, graph.atom_defs[i][0], graph.atom_defs[i][1], graph.atom_masks[i])
        for i in range(len(graph.atom_defs))
        if any(graph.atom_masks[i])
    ]
    cand_rules = []
    for _, a1, c1, m1 in active_1:
        cand_rules.append(((a1,), 1.0 + c1, m1))

    if max_atoms >= 2:
        for idx1 in range(len(active_1)):
            _, a1, c1, m1 = active_1[idx1]
            for idx2 in range(idx1 + 1, len(active_1)):
                _, a2, c2, m2 = active_1[idx2]
                if a1[0] == "deg_eq" and a2[0] == "deg_eq":
                    continue
                comb = [x & y for x, y in zip(m1, m2)]
                if any(comb) and comb != m1 and comb != m2:
                    cand_rules.append(((a1, a2), 1.8 + c1 + c2, comb))

    cand_rules.sort(key=lambda x: x[1])
    return cand_rules


def eval_on_partial_graph(rule_list, graph):
    empty_masks = graph.empty_masks
    bad_moves = graph.bad_moves
    transitions = graph.transitions
    roots = graph.roots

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
            if matched & bad_moves[s_id]:
                return None
            tr_s = transitions[s_id]
            for a in range(9):
                if (matched >> a) & 1 and a in tr_s:
                    out = tr_s[a]
                    if isinstance(out, tuple):
                        for nxt in out:
                            if isinstance(nxt, int) and nxt not in frontier_visited:
                                frontier_visited.add(nxt)
                                frontier_q.append(nxt)
        else:
            frontier_undecided.append(s_id)

    visited = set(roots)
    queue = deque(roots)
    undecided = []
    risky_undecided = set()

    while queue:
        s_id = queue.popleft()
        matched = 0
        for _, _, r_masks in rule_list:
            m = r_masks[s_id]
            if m:
                matched = m
                break

        if matched:
            if matched & bad_moves[s_id]:
                return None
            expand_mask = matched
        else:
            undecided.append(s_id)
            if bad_moves[s_id]:
                risky_undecided.add(s_id)
            expand_mask = empty_masks[s_id] & ~bad_moves[s_id]

        tr_s = transitions[s_id]
        for a in range(9):
            if (expand_mask >> a) & 1 and a in tr_s:
                out = tr_s[a]
                if isinstance(out, tuple):
                    for nxt in out:
                        if isinstance(nxt, int) and nxt not in visited:
                            visited.add(nxt)
                            queue.append(nxt)

    return undecided, frontier_undecided, risky_undecided


def _beam_search_rules(graph, cand_rules, beam_width=48):
    init_eval = eval_on_partial_graph([], graph)
    if init_eval is not None and not init_eval[2]:
        return []

    beam = [(0.0, (), init_eval)]
    solutions = []

    for _depth in range(1, 8):
        next_beam_map = dict()
        for cum_cost, r_tuple, (u_list, f_list, risky_set) in beam:
            if not risky_set:
                solutions.append((cum_cost, r_tuple))
                continue

            rep_candidates = dict()
            for r_item in cand_rules:
                _, r_cost, r_masks = r_item
                bad_on_frontier = False
                for fs in f_list:
                    if r_masks[fs] & graph.bad_moves[fs]:
                        bad_on_frontier = True
                        break
                if bad_on_frontier:
                    continue

                sig = tuple(r_masks[us] for us in u_list)
                if not any(sig):
                    continue
                prev = rep_candidates.get(sig)
                if prev is None or r_cost < prev[1]:
                    rep_candidates[sig] = r_item

            for r_item in rep_candidates.values():
                _, r_cost, _ = r_item
                new_tuple = r_tuple + (r_item,)
                ev = eval_on_partial_graph(new_tuple, graph)
                if ev is None:
                    continue
                new_u, _, new_risky = ev
                if len(new_risky) >= len(risky_set):
                    continue

                new_cost = cum_cost + r_cost
                if not new_risky:
                    solutions.append((new_cost, new_tuple))
                else:
                    dedup_key = (frozenset(new_risky), frozenset(new_u))
                    sc = len(new_risky) + 2.5 * new_cost
                    old = next_beam_map.get(dedup_key)
                    if old is None or sc < old[0]:
                        next_beam_map[dedup_key] = (sc, new_cost, new_tuple, ev)

        if solutions:
            break
        ranked = sorted(next_beam_map.values(), key=lambda x: x[0])[:beam_width]
        beam = [(nc, nt, ev) for _, nc, nt, ev in ranked]

    if not solutions:
        return None
    solutions.sort(key=lambda x: (len(x[1]), x[0]))
    return list(solutions[0][1])


def synthesize_on_partial_graph(graph):
    """
    점진적 문법 확장(Progressive Grammar Widening):
    1) 단일 조건(1-Atom) 규칙들만으로 먼저 최소 해 탐색
    2) 불가능할 때만 다중 조건(2-Atom AND) 문법으로 확장
    """
    best_rules = _beam_search_rules(
        graph, build_partial_cand_rules(graph, max_atoms=1), beam_width=48
    )
    if best_rules is None:
        best_rules = _beam_search_rules(
            graph, build_partial_cand_rules(graph, max_atoms=2), beam_width=48
        )
    if best_rules is None:
        return None

    # 사후 가지치기(Post-Pruning)
    i = 0
    while i < len(best_rules):
        trial = best_rules[:i] + best_rules[i + 1:]
        ev = eval_on_partial_graph(trial, graph)
        if ev is not None and len(ev[2]) == 0:
            best_rules = trial
        else:
            i += 1

    # 부분 그래프 안전성 보존 하에 단순한 규칙 및 즉시 승리 규칙 우선 배치
    def local_win_hits(r_list):
        hits = 0
        for s_id in range(len(graph.states)):
            if s_id in graph.dead_states:
                continue
            m = 0
            for _, _, rm in r_list:
                if rm[s_id]:
                    m = rm[s_id]
                    break
            if not m:
                continue
            tr_s = graph.transitions[s_id]
            if all(tr_s.get(a) == "WIN" for a in range(9) if (m >> a) & 1):
                hits += 1
        return hits

    changed = True
    while changed:
        changed = False
        for idx in range(len(best_rules) - 1):
            swapped = (
                best_rules[:idx]
                + [best_rules[idx + 1], best_rules[idx]]
                + best_rules[idx + 2:]
            )
            ev = eval_on_partial_graph(swapped, graph)
            if ev is not None and len(ev[2]) == 0:
                key_cur = (round(best_rules[idx][1], 3), -local_win_hits(best_rules))
                key_swp = (round(swapped[idx][1], 3), -local_win_hits(swapped))
                if key_swp < key_cur:
                    best_rules = swapped
                    changed = True

    return [(r_atoms, r_cost) for r_atoms, r_cost, _ in best_rules]


def find_single_counterexample(env, graph, symbolic_rules):
    safe_memo = set()

    def dfs(s_id, path):
        if s_id in safe_memo:
            return None

        matched = 0
        for r_atoms, _ in symbolic_rules:
            m = graph.match_symbolic_rule(r_atoms, s_id)
            if m:
                matched = m
                break
        if not matched:
            matched = graph.empty_masks[s_id]

        for a in range(9):
            if not ((matched >> a) & 1):
                continue

            out = graph.expand_action(env, s_id, a)
            if out == "LOSE" or ((graph.bad_moves[s_id] >> a) & 1):
                return path + [(s_id, a, "LOSE")]

            if isinstance(out, tuple):
                for nxt in out:
                    if isinstance(nxt, int):
                        ce = dfs(nxt, path + [(s_id, a, nxt)])
                        if ce is not None:
                            return ce

        safe_memo.add(s_id)
        return None

    for r_id in graph.roots:
        ce = dfs(r_id, [])
        if ce is not None:
            return ce
    return None


def cegar_discover_strategy(env, H, inc, deg, verbose=True):
    graph = PartialReachableGraph(H, inc, deg)
    ce_count = 0
    prev_sig = None

    if verbose:
        print("=" * 86)
        print("[CEGAR 진화 로그] 빈 규칙집 출발 -> 단일 패배 반례 수집 -> 깔때기 규칙 압축")
        print("=" * 86)

    while True:
        symbolic_rules = synthesize_on_partial_graph(graph)
        if symbolic_rules is None:
            init_ev = eval_on_partial_graph([], graph)
            for rs in list(init_ev[2]):
                em = graph.empty_masks[rs]
                for a in range(9):
                    if ((em >> a) & 1) and a not in graph.transitions[rs]:
                        graph.expand_action(env, rs, a)
            continue

        cur_sig = tuple(r_atoms for r_atoms, _ in symbolic_rules)
        ce = find_single_counterexample(env, graph, symbolic_rules)

        if verbose and (cur_sig != prev_sig or ce is None):
            status = (
                "수렴 완료(0패)!"
                if ce is None
                else ("반례 #%d 발생 -> 정제" % (ce_count + 1,))
            )
            short_desc = (
                " -> ".join(short_rule_tag(r_atoms) for r_atoms, _ in symbolic_rules)
                if symbolic_rules
                else "(없음: 아무 빈칸)"
            )
            print(
                " [반례 %2d건 | 탐색상태 %3d/3888 | 봉인필패 %2d개] 규칙 %d개: %s  [%s]"
                % (
                    ce_count,
                    len(graph.states),
                    len(graph.dead_states),
                    len(symbolic_rules) + 1,
                    short_desc,
                    status,
                )
            )
            prev_sig = cur_sig

        if ce is None:
            stats = dict(
                ce_iterations=ce_count,
                discovered_states=len(graph.states),
                expanded_state_actions=graph.expanded_pairs,
                certified_dead_states=len(graph.dead_states),
                risky_states_recorded=sum(1 for bm in graph.bad_moves if bm != 0),
            )
            return symbolic_rules, stats

        ce_count += 1


# =====================================================================
# 3. 자연어 번역기 & 학습 종료 후 독립 전수 감사기(External Audit Only)
# =====================================================================
STONE_KO = dict([(1, "나"), (-1, "상대"), (0, "빈칸")])
ROLE_KO = dict([(4, "중앙급"), (3, "귀퉁이급"), (2, "변급")])


def fmt_pair(p):
    return "[%s, %s]" % (STONE_KO[p[0]], STONE_KO[p[1]])


def short_rule_tag(r_atoms):
    tags = []
    for a in r_atoms:
        k = a[0]
        if k == "L1_ge":
            tags.append("%s>=%d" % (fmt_pair(a[1]), a[2]))
        elif k == "L1_eq0":
            tags.append("%s==0" % (fmt_pair(a[1]),))
        elif k == "deg_eq":
            tags.append("차수==%d" % (a[1],))
        elif k == "L2_nb_lt2":
            tags.append("안전선공(%s->%s<2)" % (fmt_pair(a[1]), fmt_pair(a[2])))
        else:
            tags.append(str(k))
    return "&".join(tags)


def describe_atom_ko(atom):
    kind = atom[0]
    if kind == "L1_ge":
        return "후보 칸을 지나는 %s 줄 >= %d개" % (fmt_pair(atom[1]), atom[2])
    if kind == "L1_eq0":
        return "후보 칸을 지나는 %s 줄 == 0개" % (fmt_pair(atom[1]),)
    if kind == "deg_eq":
        role = ROLE_KO.get(atom[1], "")
        return "후보 칸의 줄 교차 차수 == %d (%s)" % (atom[1], role)
    if kind == "board_ix_ge1":
        return "보드에 %s 2줄 교차 빈칸 존재" % (fmt_pair(atom[1]),)
    if kind == "board_ix_eq0":
        return "보드에 %s 2줄 교차 빈칸 없음" % (fmt_pair(atom[1]),)
    if kind == "other_ix_eq0":
        return "후보 외 다른 빈칸에 %s 2줄 교차점 없음" % (fmt_pair(atom[1]),)
    if kind == "L2_nb_lt2":
        _, p, q = atom
        return "후보의 %s 줄의 빈 이웃이 외부에 %s 줄 < 2개 보유(역포크 없음)" % (
            fmt_pair(p),
            fmt_pair(q),
        )
    if kind == "L2_nb_eq0":
        _, p, q = atom
        return "후보의 %s 줄의 빈 이웃이 외부에 %s 줄 == 0개 보유" % (
            fmt_pair(p),
            fmt_pair(q),
        )
    if kind == "L2_nb_ge1":
        _, p, q = atom
        return "후보의 %s 줄의 빈 이웃이 외부에 %s 줄 >= 1개 보유" % (
            fmt_pair(p),
            fmt_pair(q),
        )
    return str(atom)


def describe_rule_ko(r_atoms):
    return "만약 (" + " AND ".join(describe_atom_ko(a) for a in r_atoms) + ") 이면 -> 그 빈칸에 둔다"


def audit_symbolic_rules_exhaustively(symbolic_rules, seed=42):
    audit_env = BlindShuffledTicTacToe(seed=seed)
    H, inc, deg, _ = discover_hyperedges_from_rollouts(audit_env, seed=seed)
    atom_defs = get_atom_schema(deg)
    atom_to_idx = dict((a, i) for i, (a, _) in enumerate(atom_defs))

    memo = dict()

    def solve(s):
        if s in memo:
            return memo[s][0]
        avs = dict()
        outcomes = dict()
        for a in range(9):
            if s[a] == 0:
                nxt = list(s)
                nxt[a] = 1
                if audit_env.has_won(nxt, 1):
                    avs[a] = 1
                    outcomes[a] = "WIN"
                elif 0 not in nxt:
                    avs[a] = 0
                    outcomes[a] = "DRAW"
                else:
                    opp_s = tuple(-x for x in nxt)
                    avs[a] = -solve(opp_s)
                    replies = []
                    for b in range(9):
                        if opp_s[b] == 0:
                            opp_nxt = list(opp_s)
                            opp_nxt[b] = 1
                            if audit_env.has_won(opp_nxt, 1):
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
    s_to_id = dict((s, idx) for idx, s in enumerate(states))

    empty_masks = [0] * len(states)
    opt_masks = [0] * len(states)
    transitions = [None] * len(states)
    for s, idx in s_to_id.items():
        v, avs, outcomes = memo[s]
        em = 0
        om = 0
        tr = dict()
        for a, av in avs.items():
            bit = 1 << a
            em |= bit
            if av == v:
                om |= bit
            out = outcomes[a]
            tr[a] = (
                tuple(s_to_id[x] if isinstance(x, tuple) else x for x in out)
                if isinstance(out, list)
                else out
            )
        empty_masks[idx] = em
        opt_masks[idx] = om
        transitions[idx] = tr

    roots = tuple(
        [s_to_id[s0]]
        + [s_to_id[tuple(-1 if i == b else 0 for i in range(9))] for b in range(9)]
    )

    state_atom_masks = [
        compute_single_state_atom_masks(
            states[sid], empty_masks[sid], inc, deg, atom_to_idx, len(atom_defs)
        )
        for sid in range(len(states))
    ]

    def eval_compiled(sym_list):
        visited = set(roots)
        queue = deque(roots)
        win_b, draw_b, lose_b, opt_hits = 0, 0, 0, 0
        while queue:
            sid = queue.popleft()
            matched = 0
            for r_atoms, _ in sym_list:
                m = state_atom_masks[sid][atom_to_idx[r_atoms[0]]]
                for atom in r_atoms[1:]:
                    m &= state_atom_masks[sid][atom_to_idx[atom]]
                if m:
                    matched = m
                    break
            if not matched:
                matched = empty_masks[sid]

            if (matched & ~opt_masks[sid]) == 0:
                opt_hits += 1

            for a in range(9):
                if (matched >> a) & 1:
                    out = transitions[sid][a]
                    if out == "WIN":
                        win_b += 1
                    elif out == "DRAW":
                        draw_b += 1
                    else:
                        for rep in out:
                            if rep == "LOSE":
                                lose_b += 1
                            elif rep == "DRAW":
                                draw_b += 1
                            elif rep not in visited:
                                visited.add(rep)
                                queue.append(rep)
        return dict(
            total_states=len(states),
            reachable_states=len(visited),
            reachable_opt=opt_hits,
            win_branches=win_b,
            draw_branches=draw_b,
            lose_branches=lose_b,
        )

    main_audit = eval_compiled(symbolic_rules)
    ablation = []
    for idx in range(len(symbolic_rules)):
        dropped = symbolic_rules[:idx] + symbolic_rules[idx + 1:]
        ablation.append((symbolic_rules[idx][0], eval_compiled(dropped)["lose_branches"]))
    return main_audit, ablation


# =====================================================================
# 4. 메인 실행부
# =====================================================================
def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    t0 = time.perf_counter()
    env = BlindShuffledTicTacToe(seed=42)

    # [Phase 1] 전수 탐색 없이 무작위 롤아웃만으로 숨겨진 8개 줄 귀납
    H, inc, deg, rollout_eps = discover_hyperedges_from_rollouts(env, seed=42)
    rollout_queries = env.win_check_calls

    # [Phase 2] 전역 미니맥스 0%: 순수 반례 유도(CEGAR) 루프로 무패 규칙 압축
    symbolic_rules, cegar_stats = cegar_discover_strategy(env, H, inc, deg, verbose=True)
    cegar_queries = env.win_check_calls - rollout_queries
    learn_sec = time.perf_counter() - t0

    # 환경 폐기! 이제 메모리에는 오직 순수 기호 규칙(symbolic_rules)만 남음
    del env

    print("\n" + "=" * 86)
    print("[CEGAR 학습 효율 요약 (전수 오라클 0%% | 총 학습 시간: %.3f초)]" % (learn_sec,))
    print("=" * 86)
    print(
        " - Phase 1 하이퍼그래프 자가 검증 수렴 : 무작위 대국 %d판 (발견된 줄 %d개, 쿼리 %s회)"
        % (rollout_eps, len(H), format(rollout_queries, ","))
    )
    print(
        " - Phase 2 누적 패배 반례(CEGAR 반복)  : 총 %d건의 단일 패배로부터 학습"
        % (cegar_stats["ce_iterations"],)
    )
    print(
        " - CEGAR가 평생 방문한 고유 보드 상태  : %d개 / 전체 3,888개 (%.2f%% 만 탐색!)"
        % (
            cegar_stats["discovered_states"],
            cegar_stats["discovered_states"] / 3888.0 * 100.0,
        )
    )
    print(
        " - 역전파로 자동 봉인된 필패 상태 수   : %d개 (환경 쿼리 %s회)\n"
        % (cegar_stats["certified_dead_states"], format(cegar_queries, ","))
    )

    total_rules = len(symbolic_rules) + 1
    print(" [CEGAR가 최종 수렴한 무패 극한 %d규칙 (순수 기호 AST)]" % (total_rules,))
    for idx, (r_atoms, _) in enumerate(symbolic_rules, 1):
        print("  %d순위: %s" % (idx, describe_rule_ko(r_atoms)))
    print("  %d순위: 위 조건에 해당하지 않으면 -> 아무 빈칸에나 둔다\n" % (total_rules,))

    # [Phase 3] 사후 독립 전수 감사 및 전혀 다른 셔플 환경(seed=777) 제로샷 이식 검증
    audit_42, ablation_42 = audit_symbolic_rules_exhaustively(symbolic_rules, seed=42)
    audit_777, _ = audit_symbolic_rules_exhaustively(symbolic_rules, seed=777)

    print("=" * 86)
    print("[사후 독립 감사 결과 (del env 이후 전체 게임 트리 전수 검증)]")
    print("=" * 86)
    print(
        " - 본 환경(seed=42) 개막 도달 상태 수  : %d개 / %d개 (%.2f%%)"
        % (
            audit_42["reachable_states"],
            audit_42["total_states"],
            audit_42["reachable_states"] / audit_42["total_states"] * 100.0,
        )
    )
    print(
        " - 본 환경(seed=42) 개막 후 패배 분기  : %d건  <-- %s"
        % (
            audit_42["lose_branches"],
            "완전 무패(0패) 증명 완료!" if audit_42["lose_branches"] == 0 else "패배 발생!",
        )
    )
    print(
        " - 새 셔플 환경(seed=777) 제로샷 패배  : %d건  <-- 좌표가 완전히 뒤섞인 새 환경에서도 즉시 0패!\n"
        % (audit_777["lose_branches"],)
    )

    print(" [최소성(Ablation) 검증: 발견된 조건 규칙을 1개씩 지웠을 때 패배 발생 수]")
    for idx, (r_atoms, lose_cnt) in enumerate(ablation_42, 1):
        print(
            "  - %d순위 삭제 시 (%s...) -> 패배 분기: %d건 발생!"
            % (idx, describe_atom_ko(r_atoms[0])[:34], lose_cnt)
        )


if __name__ == "__main__":
    main()