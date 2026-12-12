import sys
import time
import random
from collections import deque, defaultdict,Counter



# =====================================================================
# 비트 연산 호환 헬퍼 (121비트 임의 정밀도 정수 초고속 처리)
# =====================================================================
if hasattr(int, "bit_count"):
    def popcount(x):
        return x.bit_count()
else:
    def popcount(x):
        return bin(x).count("1")


def iter_bits(mask):
    while mask:
        lsb = mask & -mask
        yield lsb.bit_length() - 1
        mask ^= lsb


# =====================================================================
# 0. 11x11 블라인드 셔플 오목 환경 (좌표 121개 완전 은닉, 252개 비밀 줄)
# =====================================================================
class BlindShuffledGomoku:
    def __init__(self, size=11, win_len=5, seed=42):
        self.size = size
        self.win_len = win_len
        self.n_cells = size * size

        rng = random.Random(seed)
        self.perm = rng.sample(range(self.n_cells), self.n_cells)

        base_lines = []
        # 가로 및 세로 세그먼트
        for r in range(size):
            for c in range(size - win_len + 1):
                base_lines.append(tuple((r * size + c + k) for k in range(win_len)))
                base_lines.append(tuple(((c + k) * size + r) for k in range(win_len)))
        # 우하향 및 우상향 대각선 세그먼트
        for r in range(size - win_len + 1):
            for c in range(size - win_len + 1):
                base_lines.append(
                    tuple(((r + k) * size + (c + k)) for k in range(win_len))
                )
            for c in range(win_len - 1, size):
                base_lines.append(
                    tuple(((r + k) * size + (c - k)) for k in range(win_len))
                )

        self._secret_lines = [
            frozenset(self.perm[i] for i in line) for line in base_lines
        ]
        self._secret_tuples = [tuple(e) for e in self._secret_lines]
        self.win_check_calls = 0

    def has_won(self, board, player):
        self.win_check_calls += 1
        for line in self._secret_tuples:
            if (
                board[line[0]] == player
                and board[line[1]] == player
                and board[line[2]] == player
                and board[line[3]] == player
                and board[line[4]] == player
            ):
                return True
        return False


# =====================================================================
# 1. Phase 1: C(121, 5) = 1.98억 개 열거 없이 능동 회피 롤아웃 + Delta Debugging
# =====================================================================
def extract_minimal_witness(env, board, player, rng):
    """
    승리한 보드에서 돌을 하나씩 제거하며 has_won이 유지되는지 검사하여
    줄 길이(5)조차 미리 알지 못한 채 정확히 최소 승리 하이퍼에지 1개를 추출
    """
    stones = [i for i, v in enumerate(board) if v == player]
    rng.shuffle(stones)
    for u in stones:
        board[u] = 0
        if not env.has_won(board, player):
            board[u] = player
    return frozenset(i for i, v in enumerate(board) if v == player)


def discover_hyperedges_active_delta(env, n_cells, seed=42, quiet_limit=300):
    """
    이미 발견한 줄(found_lines)의 완성 직전 칸만 회피하며 교대 대국을 진행해
    미발견 비밀 승리 줄만 선택적으로 터뜨리는 자가 수렴 하이퍼그래프 귀납기
    """
    rng = random.Random(seed + 100)
    found_set = set()
    found_list = []
    found_lens = []
    cell_to_eids = [[] for _ in range(n_cells)]

    episodes = 0
    quiet_streak = 0

    while quiet_streak < quiet_limit:
        episodes += 1
        board = [0] * n_cells
        num_known = len(found_list)
        cnt_pos = [0] * num_known
        cnt_neg = [0] * num_known

        order = list(range(n_cells))
        rng.shuffle(order)
        used = [False] * n_cells
        player = 1

        # 교대 대국으로 이미 아는 승리 줄 완성만 피하며 보드를 최대한 채움
        for _step in range(n_cells):
            counts = cnt_pos if player == 1 else cnt_neg
            chosen = -1
            for u in order:
                if used[u]:
                    continue
                completes_known = False
                for eid in cell_to_eids[u]:
                    if counts[eid] == found_lens[eid] - 1:
                        completes_known = True
                        break
                if not completes_known:
                    chosen = u
                    break

            if chosen == -1:
                break

            used[chosen] = True
            board[chosen] = player
            for eid in cell_to_eids[chosen]:
                counts[eid] += 1
            player = -player

        # 최종 보드에서 미발견 승리 줄이 완성되었는지 검사 및 연쇄 추출
        found_new_in_ep = False
        for pl in (1, -1):
            if not env.has_won(board, pl):
                continue
            work_board = [v if v == pl else 0 for v in board]
            while env.has_won(work_board, pl):
                probe_board = list(work_board)
                witness = extract_minimal_witness(env, probe_board, pl, rng)
                if witness not in found_set:
                    eid = len(found_list)
                    found_set.add(witness)
                    found_list.append(witness)
                    found_lens.append(len(witness))
                    for u in witness:
                        cell_to_eids[u].append(eid)
                    found_new_in_ep = True
                # 추출된 줄의 돌 1개를 지워 같은 판에 숨은 다른 미발견 줄도 계속 추출
                drop_u = next(iter(witness))
                work_board[drop_u] = 0

        if found_new_in_ep:
            quiet_streak = 0
        else:
            quiet_streak += 1

    H = sorted(found_list, key=lambda x: tuple(sorted(x)))
    return H, episodes


def analyze_hypergraph_topology(H, n_cells):
    """
    좌표 하드코딩 0% 순수 하이퍼그래프 위상 분석:
    1) 정점 차수 중심성 (1-WL Color Refinement: deg1, deg2, deg3) -> 대칭 궤도 분리
    2) |e1 & e2| >= 2 공리로 슬라이딩 하이퍼에지들을 전체 직선 섬유(Fiber)로 자동 분해
    """
    k_len = min(len(e) for e in H)
    num_e = len(H)
    edge_masks = []
    inc = [[] for _ in range(n_cells)]

    for eid, e in enumerate(H):
        m = 0
        for u in e:
            m |= (1 << u)
            inc[u].append(eid)
        edge_masks.append(m)

    deg1 = [len(inc[u]) for u in range(n_cells)]
    deg2 = [sum(deg1[v] for eid in inc[u] for v in H[eid]) for u in range(n_cells)]
    deg3 = [sum(deg2[v] for eid in inc[u] for v in H[eid]) for u in range(n_cells)]

    # 대칭 동치 궤도(Topological Orbits) 대표 정점 자동 추출
    orbit_map = dict()
    for u in range(n_cells):
        sig = (deg1[u], deg2[u], deg3[u])
        if sig not in orbit_map:
            orbit_map[sig] = u
    orbit_reps = sorted(orbit_map.values(), key=lambda u: (-deg2[u], u))

    # |e1 & e2| >= 2 연결 요소로 직선 방향 섬유(Line Fibers) 자동 분해
    edge_fiber = [-1] * num_e
    num_fibers = 0
    for start_e in range(num_e):
        if edge_fiber[start_e] != -1:
            continue
        q = deque([start_e])
        edge_fiber[start_e] = num_fibers
        while q:
            cur_e = q.popleft()
            cur_set = H[cur_e]
            cand_edges = set()
            for u in cur_set:
                for nxt_e in inc[u]:
                    if edge_fiber[nxt_e] == -1:
                        cand_edges.add(nxt_e)
            for nxt_e in cand_edges:
                if len(cur_set.intersection(H[nxt_e])) >= 2:
                    edge_fiber[nxt_e] = num_fibers
                    q.append(nxt_e)
        num_fibers += 1

    return dict(
        n_cells=n_cells,
        k_len=k_len,
        H=H,
        edge_masks=edge_masks,
        inc=inc,
        deg1=deg1,
        deg2=deg2,
        deg3=deg3,
        orbit_reps=orbit_reps,
        edge_fiber=edge_fiber,
        num_fibers=num_fibers,
        full_mask=(1 << n_cells) - 1,
    )


# =====================================================================
# 2. 범용 K-균일 하이퍼그래프 정적 원자(Atom) 스키마 및 비트마스크 추출기
# =====================================================================
def get_atom_schema():
    """시뮬레이션 없이 현재 보드의 위상만으로 판정되는 범용 정적 원자 정의"""
    return [
        (("W1_my_win",), 1.00),        # [내 K-1목 줄 >= 1] 즉시 승리 완성
        (("W1_opp_win",), 1.02),       # [상대 K-1목 줄 >= 1] 즉시 패배 차단
        (("W1_my_u4",), 1.08),         # [내 K-2목 독립 완성점 >= 2] 열린4 / 쌍사 완성
        (("W1_opp_u4",), 1.10),        # [상대 K-2목 독립 완성점 >= 2] 열린3 / 쌍사 급소 차단
        (("X_my_43",), 1.16),          # [내 4목선공 + 타 직선 활삼] 사삼(4-3) 포크 완성
        (("X_opp_43",), 1.18),         # [상대 4목 + 타 직선 활삼] 상대 사삼 급소 선제 차단
        (("F_my_33",), 1.22),          # [내 활삼 직선 >= 2] 쌍삼(3-3) 포크 완성
        (("F_opp_33",), 1.24),         # [상대 활삼 직선 >= 2] 상대 쌍삼 급소 차단
        (("L2_safe_my3",), 1.32),      # [역카운터 없는 내 K-2목 위협] 안전 4목 선공
        (("F_my_open3",), 1.36),       # [내 활삼 직선 >= 1] 열린 3목 공격 전개
        (("F_opp_open3",), 1.38),      # [상대 활삼 직선 >= 1] 상대 열린 3목 길목 견제
        (("W1_opp_c3",), 1.42),        # [상대 K-2목 완성점 >= 1] 상대 3목 견제
        (("top_center",), 1.45),       # [빈칸 중 2-Hop 위상 중심성 최대] 천원/중앙 선점
        (("hub_active",), 1.48),       # [열린 공방 에지 교차 가중치 최대] 중앙 세력 결집
    ]


def analyze_board_static(my_mask, opp_mask, topo, atom_to_idx, num_atoms):
    """
    단일 보드 상태 (my_mask, opp_mask)에 대해:
    1) 모든 정적 원자의 121비트 매칭 마스크 계산
    2) 1-Ply 및 2-Ply 수학적 확정 패착(Certified Unstoppable Loss) 마스크 연역 계산
    3) 동률 해소용 정적 위상 우선순위 배열 계산
    """
    n_cells = topo["n_cells"]
    k_len = topo["k_len"]
    edge_masks = topo["edge_masks"]
    edge_fiber = topo["edge_fiber"]
    deg2 = topo["deg2"]
    em = topo["full_mask"] ^ (my_mask | opp_mask)

    atom_masks = [0] * num_atoms
    if em == 0:
        return dict(
            em=0,
            atom_masks=atom_masks,
            win1_my=0,
            win1_opp=0,
            certified_bad=0,
            priority=deg2,
            default_move=-1,
        )

    win1_my = 0
    win1_opp = 0
    my3_wit = [0] * n_cells
    opp3_wit = [0] * n_cells
    my3_fibs = [set() for _ in range(n_cells)]
    opp3_fibs = [set() for _ in range(n_cells)]

    my2_pairs = defaultdict(list)
    opp2_pairs = defaultdict(list)
    my_open3_fibs = [set() for _ in range(n_cells)]
    opp_open3_fibs = [set() for _ in range(n_cells)]

    act_score = [0] * n_cells

    for eid, emask in enumerate(edge_masks):
        m_sub = my_mask & emask
        o_sub = opp_mask & emask
        if m_sub and o_sub:
            continue
        fid = edge_fiber[eid]

        if o_sub == 0 and m_sub != 0:
            mc = popcount(m_sub)
            rem = emask ^ m_sub
            w_add = mc * mc * 5
            for u in iter_bits(rem):
                act_score[u] += w_add

            if mc == k_len - 1:
                win1_my |= rem
            elif mc == k_len - 2:
                it = list(iter_bits(rem))
                u, v = it[0], it[1]
                my3_wit[u] |= (1 << v)
                my3_wit[v] |= (1 << u)
                my3_fibs[u].add(fid)
                my3_fibs[v].add(fid)
            elif mc == k_len - 3:
                for u in iter_bits(rem):
                    others = rem ^ (1 << u)
                    key = (u, fid)
                    for prev in my2_pairs[key]:
                        if popcount(prev & others) == 1:
                            my_open3_fibs[u].add(fid)
                            break
                    my2_pairs[key].append(others)

        elif m_sub == 0 and o_sub != 0:
            oc = popcount(o_sub)
            rem = emask ^ o_sub
            w_add = oc * oc * 4
            for u in iter_bits(rem):
                act_score[u] += w_add

            if oc == k_len - 1:
                win1_opp |= rem
            elif oc == k_len - 2:
                it = list(iter_bits(rem))
                u, v = it[0], it[1]
                opp3_wit[u] |= (1 << v)
                opp3_wit[v] |= (1 << u)
                opp3_fibs[u].add(fid)
                opp3_fibs[v].add(fid)
            elif oc == k_len - 3:
                for u in iter_bits(rem):
                    others = rem ^ (1 << u)
                    key = (u, fid)
                    for prev in opp2_pairs[key]:
                        if popcount(prev & others) == 1:
                            opp_open3_fibs[u].add(fid)
                            break
                    opp2_pairs[key].append(others)

    # 정적 우선순위 점수 (공방 열린 줄 교차 밀도 + 위상 중심성)
    priority = [act_score[u] * 10000 + deg2[u] for u in range(n_cells)]

    # 최고 위상 중심성 칸 & 최고 활성 교차 칸 계산
    max_deg2 = -1
    max_act = 0
    for u in iter_bits(em):
        if deg2[u] > max_deg2:
            max_deg2 = deg2[u]
        if act_score[u] > max_act:
            max_act = act_score[u]

    my_force4_mask = 0
    opp_u4_list = []

    for a in iter_bits(em):
        bit = 1 << a
        if (win1_my >> a) & 1:
            atom_masks[atom_to_idx[("W1_my_win",)]] |= bit
        if (win1_opp >> a) & 1:
            atom_masks[atom_to_idx[("W1_opp_win",)]] |= bit

        mw_cnt = popcount(my3_wit[a])
        ow_cnt = popcount(opp3_wit[a])

        if mw_cnt >= 1:
            my_force4_mask |= bit
        if mw_cnt >= 2:
            atom_masks[atom_to_idx[("W1_my_u4",)]] |= bit
        if ow_cnt >= 2:
            atom_masks[atom_to_idx[("W1_opp_u4",)]] |= bit
            opp_u4_list.append(a)
        if ow_cnt >= 1:
            atom_masks[atom_to_idx[("W1_opp_c3",)]] |= bit

        # 역카운터 없는 안전 4목 선공 및 사삼(4-3) 판정
        safe_force = False
        clean_43 = False
        if mw_cnt >= 1:
            for u_blk in iter_bits(my3_wit[a]):
                if (win1_opp >> u_blk) & 1:
                    continue
                rem_opp_w = opp3_wit[u_blk] & ~bit
                if popcount(rem_opp_w) >= 2:
                    continue
                safe_force = True
                if rem_opp_w == 0 and len(my_open3_fibs[a]) >= 1:
                    if len(my3_fibs[a].union(my_open3_fibs[a])) >= 2:
                        clean_43 = True
                        break

        if safe_force:
            atom_masks[atom_to_idx[("L2_safe_my3",)]] |= bit
        if clean_43:
            atom_masks[atom_to_idx[("X_my_43",)]] |= bit

        if ow_cnt >= 1 and len(opp_open3_fibs[a]) >= 1:
            if len(opp3_fibs[a].union(opp_open3_fibs[a])) >= 2:
                atom_masks[atom_to_idx[("X_opp_43",)]] |= bit

        if len(my_open3_fibs[a]) >= 2:
            atom_masks[atom_to_idx[("F_my_33",)]] |= bit
        if len(opp_open3_fibs[a]) >= 2:
            atom_masks[atom_to_idx[("F_opp_33",)]] |= bit
        if len(my_open3_fibs[a]) >= 1:
            atom_masks[atom_to_idx[("F_my_open3",)]] |= bit
        if len(opp_open3_fibs[a]) >= 1:
            atom_masks[atom_to_idx[("F_opp_open3",)]] |= bit

        if deg2[a] == max_deg2:
            atom_masks[atom_to_idx[("top_center",)]] |= bit
        if max_act > 0 and act_score[a] == max_act:
            atom_masks[atom_to_idx[("hub_active",)]] |= bit

    # 1-Ply & 2-Ply 수학적 확정 패착(Certified Loss) 일괄 연역
    # (내 즉시 5목이 없을 때 상대의 다중 5목 위협 또는 방어 불가 열린4 급소에 의해 확정 패배하는 허공 착수 소거)
    certified_bad = 0
    if win1_my == 0:
        opp_win_cnt = popcount(win1_opp)
        if opp_win_cnt >= 2:
            certified_bad = em
        elif opp_win_cnt == 1:
            certified_bad = em & ~win1_opp
        elif opp_u4_list:
            surviving = em
            for c in opp_u4_list:
                safe_vs_c = (1 << c) | opp3_wit[c] | my_force4_mask
                surviving &= safe_vs_c
            certified_bad = em & ~surviving

    # 기본 규칙(DEFAULT): 돌 배치를 보지 않는 고정 위상 중심성 최우선 빈칸 1개
    best_def = -1
    best_deg_key = (-1, -1)
    for u in iter_bits(em):
        k = (deg2[u], -u)
        if k > best_deg_key:
            best_deg_key = k
            best_def = u

    return dict(
        em=em,
        atom_masks=atom_masks,
        win1_my=win1_my,
        win1_opp=win1_opp,
        opp3_wit=opp3_wit,
        my_open3_fibs=my_open3_fibs,
        opp_open3_fibs=opp_open3_fibs,
        certified_bad=certified_bad,
        priority=priority,
        default_move=best_def,
    )


def pick_best_from_mask(mask, priority):
    best_a = -1
    best_sc = -1
    for a in iter_bits(mask):
        sc = priority[a]
        if sc > best_sc:
            best_sc = sc
            best_a = a
    return best_a


# =====================================================================
# 3. Phase 2: 부분 도달 그래프 & 전술 비평가 기반 CEGAR 규칙 합성기
# =====================================================================
class GomokuPartialGraph:
    def __init__(self, topo):
        self.topo = topo
        self.atom_defs = get_atom_schema()
        self.atom_to_idx = dict((a, i) for i, (a, _) in enumerate(self.atom_defs))
        self.num_atoms = len(self.atom_defs)

        self.states = []
        self.s_to_id = dict()
        self.empty_masks = []
        self.atom_masks = [[] for _ in self.atom_defs]
        self.priorities = []
        self.default_moves = []
        self.win1_my_list = []
        self.win1_opp_list = []
        self.certified_init = []

        self.bad_moves = []
        self.probed = []
        self.dead_states = set()
        self.dead_boards = set()
        self.transitions = []
        self.board_parents = defaultdict(set)
        self.unresolved_states = set()

        # 개막 루트 구성: 선공 빈 보드 1개 + 후공 대표 대칭 궤도 7개 (천원 ~ 중앙외곽 ~ 변 ~ 귀퉁이)
        r_p1 = self.intern_state((0, 0))
        reps = topo["orbit_reps"]
        sample_indices = sorted(
            set([0, 1, 2, 4, 8, len(reps) // 2, len(reps) - 1])
        )
        p2_roots = []
        for idx in sample_indices:
            if idx < len(reps):
                u_opp = reps[idx]
                p2_roots.append(self.intern_state((0, 1 << u_opp)))
        self.roots = tuple([r_p1] + p2_roots)

    def intern_state(self, s_pair):
        if s_pair in self.s_to_id:
            return self.s_to_id[s_pair]
        s_id = len(self.states)
        self.states.append(s_pair)
        self.s_to_id[s_pair] = s_id

        info = analyze_board_static(
            s_pair[0], s_pair[1], self.topo, self.atom_to_idx, self.num_atoms
        )
        self.empty_masks.append(info["em"])
        for idx, m_val in enumerate(info["atom_masks"]):
            self.atom_masks[idx].append(m_val)
        self.priorities.append(info["priority"])
        self.default_moves.append(info["default_move"])
        self.win1_my_list.append(info["win1_my"])
        self.win1_opp_list.append(info["win1_opp"])
        self.certified_init.append(info["certified_bad"])

        self.bad_moves.append(0)
        self.probed.append(False)
        self.transitions.append(dict())
        return s_id

    def select_rule_move(self, symbolic_rules, s_id):
        prio = self.priorities[s_id]
        for r_atoms, _ in symbolic_rules:
            m = self.atom_masks[self.atom_to_idx[r_atoms[0]]][s_id]
            for atom in r_atoms[1:]:
                m &= self.atom_masks[self.atom_to_idx[atom]][s_id]
            if m:
                return pick_best_from_mask(m, prio)
        return self.default_moves[s_id]

    def mark_bad_move(self, s_id, a):
        """패착 기록 + 1·2-Ply 확정 패착 일괄 활성화 + CDCL 필패 상태 연쇄 역전파"""
        q = deque([(s_id, a)])
        while q:
            cur_s, cur_a = q.popleft()
            if cur_a < 0:
                continue
            self.bad_moves[cur_s] |= (1 << cur_a)
            if not self.probed[cur_s]:
                self.probed[cur_s] = True
                self.bad_moves[cur_s] |= self.certified_init[cur_s]

            if (
                self.bad_moves[cur_s] == self.empty_masks[cur_s]
                and cur_s not in self.dead_states
            ):
                self.dead_states.add(cur_s)
                b_pair = self.states[cur_s]
                self.dead_boards.add(b_pair)
                for p_sid, p_a in list(self.board_parents[b_pair]):
                    if not ((self.bad_moves[p_sid] >> p_a) & 1):
                        q.append((p_sid, p_a))

    def select_critic_replies(self, opp_my, opp_opp, branch_k):
        """
        적대적 전술 비평가(Adversarial Critic)의 상위 위협/방어 응수 추출:
        1) 상대(Critic) 즉시 5목 완성 -> 즉시 패배("LOSE_NOW")
        2) 에이전트 4목 위협 존재 시 -> 강제 방어 응수
        3) 열린4 완성, 에이전트 열린3 차단, 사삼/쌍삼/활삼 전술 점수 상위 branch_k개 선택
        """
        info = analyze_board_static(
            opp_my, opp_opp, self.topo, self.atom_to_idx, self.num_atoms
        )
        em = info["em"]
        if em == 0:
            return "DRAW_NOW", []

        if info["win1_my"] != 0:
            win_u = next(iter_bits(info["win1_my"]))
            return "LOSE_NOW", [win_u]

        # 에이전트가 4목 위협을 걸었을 때: 막는 칸 하나만 응수하여 다음 턴 에이전트가 진짜 5목을 완성하는지 시험
        if info["win1_opp"] != 0:
            blk_u = pick_best_from_mask(info["win1_opp"], info["priority"])
            return "FORCED", [blk_u]

        am = info["atom_masks"]
        ai = self.atom_to_idx
        prio = info["priority"]

        # 만약 상대에게 즉시 열린4/쌍사 완성 수가 있으면 최우선 타격
        u4_mask = am[ai[("W1_my_u4",)]]
        if u4_mask:
            return "NORMAL", [pick_best_from_mask(u4_mask, prio)]

        scored = []
        for u in iter_bits(em):
            bit = 1 << u
            t_sc = prio[u]
            if am[ai[("W1_opp_u4",)]] & bit:
                t_sc += 50000000
            if am[ai[("X_my_43",)]] & bit:
                t_sc += 20000000
            if am[ai[("F_my_33",)]] & bit:
                t_sc += 12000000
            if am[ai[("X_opp_43",)]] & bit or am[ai[("F_opp_33",)]] & bit:
                t_sc += 8000000
            if am[ai[("L2_safe_my3",)]] & bit:
                t_sc += 3500000
            if am[ai[("F_my_open3",)]] & bit:
                t_sc += 2500000
            if am[ai[("F_opp_open3",)]] & bit:
                t_sc += 1500000
            scored.append((t_sc, u))

        scored.sort(reverse=True)
        return "NORMAL", [u for _, u in scored[:branch_k]]

    def step_action(self, env, s_id, a, branch_k):
        if (self.bad_moves[s_id] >> a) & 1:
            return "LOSE"

        cached = self.transitions[s_id].get((a, branch_k))
        if cached is not None:
            return cached

        my_mask, opp_mask = self.states[s_id]
        n_cells = self.topo["n_cells"]
        nxt_my = my_mask | (1 << a)

        # 블랙박스 환경에 에이전트 5목 승리 검증 질의
        if (self.win1_my_list[s_id] >> a) & 1:
            board = [
                1 if ((nxt_my >> i) & 1) else (-1 if ((opp_mask >> i) & 1) else 0)
                for i in range(n_cells)
            ]
            if env.has_won(board, 1):
                self.transitions[s_id][(a, branch_k)] = "WIN"
                return "WIN"

        if (nxt_my | opp_mask) == self.topo["full_mask"]:
            self.transitions[s_id][(a, branch_k)] = "DRAW"
            return "DRAW"

        mode, replies = self.select_critic_replies(opp_mask, nxt_my, branch_k)
        if mode == "DRAW_NOW":
            self.transitions[s_id][(a, branch_k)] = "DRAW"
            return "DRAW"

        if mode == "LOSE_NOW":
            win_u = replies[0]
            opp_after = opp_mask | (1 << win_u)
            board = [
                1 if ((nxt_my >> i) & 1) else (-1 if ((opp_after >> i) & 1) else 0)
                for i in range(n_cells)
            ]
            if env.has_won(board, -1):
                self.mark_bad_move(s_id, a)
                self.transitions[s_id][(a, branch_k)] = "LOSE"
                return "LOSE"

        children = []
        touches_dead = False
        for b in replies:
            opp_after = opp_mask | (1 << b)
            if (nxt_my | opp_after) == self.topo["full_mask"]:
                children.append("DRAW")
            else:
                ch_pair = (nxt_my, opp_after)
                self.board_parents[ch_pair].add((s_id, a))
                if ch_pair in self.dead_boards:
                    touches_dead = True
                ch_id = self.intern_state(ch_pair)
                children.append((ch_id, mode == "FORCED"))

        if touches_dead:
            self.mark_bad_move(s_id, a)
            self.transitions[s_id][(a, branch_k)] = "LOSE"
            return "LOSE"

        out = tuple(children)
        self.transitions[s_id][(a, branch_k)] = out
        return out


def build_cand_rules(graph, max_atoms=1):
    active_1 = [
        (i, graph.atom_defs[i][0], graph.atom_defs[i][1], graph.atom_masks[i])
        for i in range(graph.num_atoms)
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
                comb = [x & y for x, y in zip(m1, m2)]
                if any(comb) and comb != m1 and comb != m2:
                    cand_rules.append(((a1, a2), 1.8 + c1 + c2, comb))

    cand_rules.sort(key=lambda x: x[1])
    return cand_rules


def eval_rules_on_graph(rule_list, graph):
    """부분 그래프 상에서 결정론적 정적 규칙집의 도달 경로 안전성 및 미해결 위험 상태 평가"""
    live_roots = [
        r for r in graph.roots
        if r not in graph.dead_states and r not in graph.unresolved_states
    ]
    visited = set(live_roots)
    queue = deque(live_roots)
    undecided = []
    risky_undecided = set()

    while queue:
        s_id = queue.popleft()
        if s_id in graph.dead_states or s_id in graph.unresolved_states:
            continue

        prio = graph.priorities[s_id]
        matched_mask = 0
        for _, _, r_masks in rule_list:
            if r_masks[s_id]:
                matched_mask = r_masks[s_id]
                break

        if matched_mask:
            pick_a = pick_best_from_mask(matched_mask, prio)
            if (graph.bad_moves[s_id] >> pick_a) & 1:
                return None
            chosen_actions = [pick_a]
        else:
            undecided.append(s_id)
            def_a = graph.default_moves[s_id]
            if def_a >= 0 and ((graph.bad_moves[s_id] >> def_a) & 1):
                risky_undecided.add(s_id)
                safe_em = graph.empty_masks[s_id] & ~graph.bad_moves[s_id]
                chosen_actions = (
                    [pick_best_from_mask(safe_em, prio)] if safe_em else []
                )
            else:
                chosen_actions = [def_a] if def_a >= 0 else []

        tr_s = graph.transitions[s_id]
        for a in chosen_actions:
            for (act_k, _bk), out in tr_s.items():
                if act_k == a and isinstance(out, tuple):
                    for item in out:
                        if isinstance(item, tuple):
                            nxt_id = item[0]
                            if nxt_id not in visited:
                                visited.add(nxt_id)
                                queue.append(nxt_id)

    return undecided, risky_undecided


def _beam_synthesize(graph, cand_rules, beam_width=40):
    init_ev = eval_rules_on_graph([], graph)
    if init_ev is not None and not init_ev[1]:
        return [], 0

    beam = [(0.0, (), init_ev)]
    exact_solutions = []
    best_approx = None

    for _depth in range(1, 11):
        next_map = dict()
        for cum_cost, r_tuple, (u_list, risky_set) in beam:
            if not risky_set:
                exact_solutions.append((cum_cost, r_tuple))
                continue

            rep_cands = dict()
            for r_item in cand_rules:
                _, r_cost, r_masks = r_item
                sig = tuple(
                    pick_best_from_mask(r_masks[us], graph.priorities[us])
                    if r_masks[us] else -1
                    for us in u_list
                )
                if all(x == -1 for x in sig):
                    continue
                prev = rep_cands.get(sig)
                if prev is None or r_cost < prev[1]:
                    rep_cands[sig] = r_item

            for r_item in rep_cands.values():
                _, r_cost, _ = r_item
                new_tuple = r_tuple + (r_item,)
                ev = eval_rules_on_graph(new_tuple, graph)
                if ev is None:
                    continue
                new_u, new_risky = ev
                if len(new_risky) >= len(risky_set):
                    continue

                new_cost = cum_cost + r_cost
                approx_key = (len(new_risky), len(new_tuple), new_cost)
                if best_approx is None or approx_key < best_approx[0]:
                    best_approx = (approx_key, new_tuple)

                if not new_risky:
                    exact_solutions.append((new_cost, new_tuple))
                else:
                    d_key = (frozenset(new_risky), len(new_u))
                    sc = len(new_risky) * 5.0 + new_cost
                    old = next_map.get(d_key)
                    if old is None or sc < old[0]:
                        next_map[d_key] = (sc, new_cost, new_tuple, ev)

        if exact_solutions:
            break
        ranked = sorted(next_map.values(), key=lambda x: x[0])[:beam_width]
        if not ranked:
            break
        beam = [(nc, nt, ev) for _, nc, nt, ev in ranked]

    if exact_solutions:
        exact_solutions.sort(key=lambda x: (len(x[1]), x[0]))
        return list(exact_solutions[0][1]), 0

    if best_approx is not None:
        return list(best_approx[1]), best_approx[0][0]
    return None, 999999


def synthesize_gomoku_rules(graph):
    best_rules, rem_risk = _beam_synthesize(
        graph, build_cand_rules(graph, max_atoms=1), beam_width=44
    )
    if best_rules is None or rem_risk > 0:
        r2, risk2 = _beam_synthesize(
            graph, build_cand_rules(graph, max_atoms=2), beam_width=44
        )
        if r2 is not None and (best_rules is None or risk2 < rem_risk):
            best_rules, rem_risk = r2, risk2

    if best_rules is None:
        return []

    # 사후 가지치기(Post-Pruning)
    i = 0
    while i < len(best_rules):
        trial = best_rules[:i] + best_rules[i + 1:]
        ev = eval_rules_on_graph(trial, graph)
        if ev is not None and len(ev[1]) <= rem_risk:
            best_rules = trial
        else:
            i += 1

    # 안전성이 보존되는 한 저비용(직관적 상위 전술) 규칙을 위로 정준 배치
    changed = True
    while changed:
        changed = False
        for idx in range(len(best_rules) - 1):
            swapped = (
                best_rules[:idx]
                + [best_rules[idx + 1], best_rules[idx]]
                + best_rules[idx + 2:]
            )
            ev = eval_rules_on_graph(swapped, graph)
            if ev is not None and len(ev[1]) <= rem_risk:
                if round(swapped[idx][1], 3) < round(best_rules[idx][1], 3):
                    best_rules = swapped
                    changed = True

    return [(r_atoms, r_cost) for r_atoms, r_cost, _ in best_rules]


def find_tactical_counterexample(
    env, graph, symbolic_rules, branch_k=2, max_turns=6, hard_ply_cap=16
):
    """단계적 심화 전술 비평가: 현재 규칙집이 도달하는 궤적 안에서만 패배 반례 1건을 탐색"""
    safe_memo = set()

    def dfs(s_id, turns_left, ply_used, path):
        if s_id in graph.dead_states or s_id in graph.unresolved_states:
            return None
        state_key = (s_id, turns_left, branch_k)
        if state_key in safe_memo or turns_left <= 0 or ply_used >= hard_ply_cap:
            return None

        a = graph.select_rule_move(symbolic_rules, s_id)
        if a < 0:
            return None

        out = graph.step_action(env, s_id, a, branch_k)
        if out == "LOSE" or ((graph.bad_moves[s_id] >> a) & 1):
            return path + [(s_id, a, "LOSE")]

        if isinstance(out, tuple):
            for item in out:
                if item == "DRAW":
                    continue
                nxt_id, was_forced = item
                # 4목 강제 응수 교환(VCF) 중에는 비평가 탐색 턴을 소모하지 않고 연장 추적
                nxt_turns = turns_left if was_forced else (turns_left - 1)
                ce = dfs(nxt_id, nxt_turns, ply_used + 1, path + [(s_id, a, nxt_id)])
                if ce is not None:
                    return ce

        safe_memo.add(state_key)
        return None

    for r_id in graph.roots:
        ce = dfs(r_id, max_turns, 0, [])
        if ce is not None:
            return ce
    return None


def cegar_discover_gomoku(env, topo, verbose=True):
    graph = GomokuPartialGraph(topo)
    ce_count = 0
    prev_sig = None
    seen_ce_leaf = Counter()

    # 단계적 심화 비평가 스케줄: 얕은 전술 반례 제거 -> 깊은 VCF/포크 전술 반례 정밀 검증
    critic_stages = [
        (2, 5, 14, "Stage-1 기초전술"),
        (3, 7, 18, "Stage-2 심화포크/VCF"),
    ]
    stage_idx = 0

    if verbose:
        print("=" * 90)
        print("[11x11 오목 CEGAR 진화 로그] 빈 규칙집 출발 -> 전술 반례 수집 -> 깔때기 규칙 압축")
        print("=" * 90)

    while stage_idx < len(critic_stages):
        bk, m_turns, cap, st_name = critic_stages[stage_idx]
        symbolic_rules = synthesize_gomoku_rules(graph)
        cur_sig = tuple(r_atoms for r_atoms, _ in symbolic_rules)

        ce = find_tactical_counterexample(
            env, graph, symbolic_rules, branch_k=bk, max_turns=m_turns, hard_ply_cap=cap
        )

        if verbose and (cur_sig != prev_sig or ce is None):
            status = (
                ("%s 통과!" % (st_name,))
                if ce is None
                else ("반례 #%d -> 정제" % (ce_count + 1,))
            )
            short_desc = (
                " -> ".join(short_rule_ko(r_atoms) for r_atoms, _ in symbolic_rules)
                if symbolic_rules
                else "(없음: 고정 중심성)"
            )
            print(
                " [반례 %2d건 | 부분상태 %3d개 | 봉인필패 %2d개] 규칙 %d개: %s  [%s]"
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
            stage_idx += 1
            prev_sig = None
            continue

        leaf_sid, leaf_a, _ = ce[-1]
        seen_ce_leaf[(leaf_sid, leaf_a)] += 1
        if seen_ce_leaf[(leaf_sid, leaf_a)] >= 3:
            # 정적 0수 어휘의 표현력 한계(지평선 너머 깊은 수순)로 판명된 노드 격리
            graph.unresolved_states.add(leaf_sid)

        ce_count += 1
        if ce_count >= 45:
            break

    stats = dict(
        ce_iterations=ce_count,
        discovered_states=len(graph.states),
        certified_dead_states=len(graph.dead_states),
        unresolved_horizon_states=len(graph.unresolved_states),
    )
    return symbolic_rules, stats


# =====================================================================
# 4. 자연어 번역기 & 제로샷 셔플 환경(seed=777) Alpha-Beta 실전 대국 감사기
# =====================================================================
ATOM_DESC_KO = dict([
    (("W1_my_win",), "내 [4목, 빈1] 줄 >= 1개 (즉시 5목 승리 완성)"),
    (("W1_opp_win",), "상대 [4목, 빈1] 줄 >= 1개 (상대 4목 즉시 차단)"),
    (("W1_my_u4",), "내 [3목] 독립 완성점 >= 2개 (열린4 / 쌍사 필승 완성)"),
    (("W1_opp_u4",), "상대 [3목] 독립 완성점 >= 2개 (상대 열린3 / 쌍사 급소 차단)"),
    (("X_my_43",), "내 안전 4목 위협 + 타 직선 활삼 동시 생성 (사삼 4-3 포크 공격)"),
    (("X_opp_43",), "상대 4목 위협 + 타 직선 활삼 교차점 (상대 사삼 급소 선제 차단)"),
    (("F_my_33",), "내 활삼 생성 직선 >= 2개 교차 (쌍삼 3-3 포크 공격)"),
    (("F_opp_33",), "상대 활삼 생성 직선 >= 2개 교차 (상대 쌍삼 급소 차단)"),
    (("L2_safe_my3",), "역카운터 없는 내 [3목] 위협 생성 (안전 4목 선공)"),
    (("F_my_open3",), "내 활삼(열린3) 생성 직선 >= 1개 (활삼 공격 전개)"),
    (("F_opp_open3",), "상대 활삼(열린3) 길목 직선 >= 1개 (상대 활삼 선제 견제)"),
    (("W1_opp_c3",), "상대 [3목] 완성점 >= 1개 (상대 닫힌3 견제)"),
    (("top_center",), "현재 빈칸 중 2-Hop 위상 중심성 최대 (천원/중앙 핵심 선점)"),
    (("hub_active",), "열린 공방 에지 교차 가중치 최대 (중앙 세력 밀집 결집)"),
])

ATOM_SHORT_KO = dict([
    (("W1_my_win",), "5목완성"),
    (("W1_opp_win",), "4목차단"),
    (("W1_my_u4",), "내열린4/쌍사"),
    (("W1_opp_u4",), "상대열린3차단"),
    (("X_my_43",), "내사삼(4-3)"),
    (("X_opp_43",), "상대사삼차단"),
    (("F_my_33",), "내쌍삼(3-3)"),
    (("F_opp_33",), "상대쌍삼차단"),
    (("L2_safe_my3",), "안전4목선공"),
    (("F_my_open3",), "내활삼전개"),
    (("F_opp_open3",), "상대활삼견제"),
    (("W1_opp_c3",), "상대3목견제"),
    (("top_center",), "천원선점"),
    (("hub_active",), "세력결집"),
])


def short_rule_ko(r_atoms):
    return "&".join(ATOM_SHORT_KO.get(a, str(a)) for a in r_atoms)


def describe_rule_ko(r_atoms):
    cond = " AND ".join(ATOM_DESC_KO.get(a, str(a)) for a in r_atoms)
    return "만약 (" + cond + ") 이면 -> 그 빈칸에 둔다"


def play_symbolic_agent_move(my_mask, opp_mask, symbolic_rules, topo, atom_to_idx, num_atoms):
    info = analyze_board_static(my_mask, opp_mask, topo, atom_to_idx, num_atoms)
    prio = info["priority"]
    for r_atoms, _ in symbolic_rules:
        m = info["atom_masks"][atom_to_idx[r_atoms[0]]]
        for atom in r_atoms[1:]:
            m &= info["atom_masks"][atom_to_idx[atom]]
        if m:
            return pick_best_from_mask(m, prio)
    return info["default_move"]


def evaluate_board_heuristic(my_mask, opp_mask, topo, atom_to_idx, num_atoms):
    """Alpha-Beta 전술 탐색기용 정적 보드 형세 평가 함수"""
    info = analyze_board_static(my_mask, opp_mask, topo, atom_to_idx, num_atoms)
    if info["win1_my"]:
        return 900000
    if popcount(info["win1_opp"]) >= 2:
        return -850000
    am = info["atom_masks"]
    ai = atom_to_idx
    if popcount(info["win1_opp"]) == 0 and am[ai[("W1_my_u4",)]]:
        return 700000

    sc = 0
    sc += popcount(am[ai[("X_my_43",)]]) * 45000
    sc -= popcount(am[ai[("W1_opp_u4",)]]) * 55000
    sc -= popcount(am[ai[("X_opp_43",)]]) * 40000
    sc += popcount(am[ai[("F_my_33",)]]) * 25000
    sc -= popcount(am[ai[("F_opp_33",)]]) * 25000
    sc += popcount(am[ai[("F_my_open3",)]]) * 4000
    sc -= popcount(am[ai[("F_opp_open3",)]]) * 4000
    return sc


def alphabeta_move(my_mask, opp_mask, topo, atom_to_idx, num_atoms, depth=3, width=5):
    """다수 앞 수읽기를 수행하는 비교 대조군 Alpha-Beta 전술 탐색기"""
    nodes = [0]

    def get_candidates(m_me, m_op):
        info = analyze_board_static(m_me, m_op, topo, atom_to_idx, num_atoms)
        em = info["em"]
        if em == 0:
            return []
        if info["win1_my"]:
            return [next(iter_bits(info["win1_my"]))]
        if info["win1_opp"]:
            return [pick_best_from_mask(info["win1_opp"], info["priority"])]
        am = info["atom_masks"]
        ai = atom_to_idx
        prio = info["priority"]
        if am[ai[("W1_my_u4",)]]:
            return [pick_best_from_mask(am[ai[("W1_my_u4",)]], prio)]

        cands = []
        for u in iter_bits(em):
            bit = 1 << u
            s = prio[u]
            if am[ai[("W1_opp_u4",)]] & bit:
                s += 50000000
            if am[ai[("X_my_43",)]] & bit or am[ai[("F_my_33",)]] & bit:
                s += 20000000
            if am[ai[("X_opp_43",)]] & bit or am[ai[("F_opp_33",)]] & bit:
                s += 10000000
            if am[ai[("F_my_open3",)]] & bit or am[ai[("L2_safe_my3",)]] & bit:
                s += 3000000
            if am[ai[("F_opp_open3",)]] & bit:
                s += 1500000
            cands.append((s, u))
        cands.sort(reverse=True)
        return [u for _, u in cands[:width]]

    def ab(m_me, m_op, d, alpha, beta):
        nodes[0] += 1
        if d == 0 or ((m_me | m_op) == topo["full_mask"]):
            return evaluate_board_heuristic(m_me, m_op, topo, atom_to_idx, num_atoms)
        info_now = analyze_board_static(m_me, m_op, topo, atom_to_idx, num_atoms)
        if info_now["win1_my"]:
            return 950000 + d * 1000

        cands = get_candidates(m_me, m_op)
        if not cands:
            return 0
        best_v = -10000000
        for u in cands:
            val = -ab(m_op, m_me | (1 << u), d - 1, -beta, -alpha)
            if val > best_v:
                best_v = val
            if best_v > alpha:
                alpha = best_v
            if alpha >= beta:
                break
        return best_v

    root_cands = get_candidates(my_mask, opp_mask)
    if len(root_cands) == 1:
        return root_cands[0], 1

    best_act = root_cands[0]
    best_sc = -10000000
    for u in root_cands:
        nxt_me = my_mask | (1 << u)
        val = -ab(opp_mask, nxt_me, depth - 1, -10000000, -best_sc)
        if val > best_sc:
            best_sc = val
            best_act = u
    return best_act, nodes[0]


def run_zero_shot_benchmark(symbolic_rules, seed=777):
    """좌표가 완전히 새로 뒤섞인 제로샷 블라인드 환경에서 실전 대국 감사 수행"""
    test_env = BlindShuffledGomoku(size=11, win_len=5, seed=seed)
    H_test, _ = discover_hyperedges_active_delta(test_env, test_env.n_cells, seed=seed)
    topo = analyze_hypergraph_topology(H_test, test_env.n_cells)
    atom_defs = get_atom_schema()
    atom_to_idx = dict((a, i) for i, (a, _) in enumerate(atom_defs))
    num_atoms = len(atom_defs)
    n_cells = topo["n_cells"]
    rng = random.Random(seed + 999)

    def play_match(opp_kind, agent_first=True, forced_opp_first=-1):
        m_agent = 0
        m_opp = 0
        turn_agent = agent_first
        ab_nodes_total = 0

        if not agent_first and forced_opp_first >= 0:
            m_opp |= (1 << forced_opp_first)
            turn_agent = True

        for _ply in range(n_cells):
            if (m_agent | m_opp) == topo["full_mask"]:
                return 0, ab_nodes_total
            if turn_agent:
                a = play_symbolic_agent_move(
                    m_agent, m_opp, symbolic_rules, topo, atom_to_idx, num_atoms
                )
                m_agent |= (1 << a)
                board = [
                    1 if ((m_agent >> i) & 1) else (-1 if ((m_opp >> i) & 1) else 0)
                    for i in range(n_cells)
                ]
                if test_env.has_won(board, 1):
                    return 1, ab_nodes_total
            else:
                if opp_kind == "random":
                    empties = list(iter_bits(topo["full_mask"] ^ (m_agent | m_opp)))
                    b = rng.choice(empties)
                elif opp_kind == "greedy1":
                    inf = analyze_board_static(
                        m_opp, m_agent, topo, atom_to_idx, num_atoms
                    )
                    if inf["win1_my"]:
                        b = next(iter_bits(inf["win1_my"]))
                    elif inf["win1_opp"]:
                        b = next(iter_bits(inf["win1_opp"]))
                    else:
                        # 약간의 무작위성을 섞은 중앙/인접 1수 탐욕 상대
                        em_list = sorted(
                            iter_bits(inf["em"]),
                            key=lambda x: inf["priority"][x],
                            reverse=True,
                        )
                        b = rng.choice(em_list[:3])
                else:
                    b, used_n = alphabeta_move(
                        m_opp, m_agent, topo, atom_to_idx, num_atoms, depth=3, width=5
                    )
                    ab_nodes_total += used_n

                m_opp |= (1 << b)
                board = [
                    1 if ((m_agent >> i) & 1) else (-1 if ((m_opp >> i) & 1) else 0)
                    for i in range(n_cells)
                ]
                if test_env.has_won(board, -1):
                    return -1, ab_nodes_total
            turn_agent = not turn_agent
        return 0, ab_nodes_total

    res = dict()
    for kind, games_half in [("random", 40), ("greedy1", 40)]:
        w, d, l = 0, 0, 0
        for g in range(games_half * 2):
            out, _ = play_match(kind, agent_first=(g < games_half))
            if out == 1:
                w += 1
            elif out == 0:
                d += 1
            else:
                l += 1
        res[kind] = (w, d, l)

    # 3-Ply Alpha-Beta 탐색기 상대: 선공 대국 + 후공 21개 모든 대칭 개막 위치 전수 대국
    ab_p1_out, n1 = play_match("alphabeta", agent_first=True)
    ab_p2_w, ab_p2_d, ab_p2_l = 0, 0, 0
    ab_nodes_sum = n1
    for rep_u in topo["orbit_reps"]:
        out, nu = play_match("alphabeta", agent_first=False, forced_opp_first=rep_u)
        ab_nodes_sum += nu
        if out == 1:
            ab_p2_w += 1
        elif out == 0:
            ab_p2_d += 1
        else:
            ab_p2_l += 1

    res["ab_p1"] = ab_p1_out
    res["ab_p2"] = (ab_p2_w, ab_p2_d, ab_p2_l)
    res["ab_avg_nodes"] = ab_nodes_sum // (1 + len(topo["orbit_reps"]))

    # 최소성(Ablation) 검증: 규칙을 1개씩 제거했을 때 전술 상대(Greedy/AlphaBeta 혼합) 패배 변화
    ablation = []
    for idx in range(len(symbolic_rules)):
        dropped = symbolic_rules[:idx] + symbolic_rules[idx + 1:]
        losses = 0
        # 선공 1판 + 후공 핵심 중앙/화점 궤도 7판에서 Alpha-Beta 상대 패배 수 측정
        saved_rules = list(symbolic_rules)
        symbolic_rules[:] = dropped
        o1, _ = play_match("alphabeta", agent_first=True)
        if o1 == -1:
            losses += 1
        for rep_u in topo["orbit_reps"][:7]:
            o2, _ = play_match("alphabeta", agent_first=False, forced_opp_first=rep_u)
            if o2 == -1:
                losses += 1
        for _ in range(12):
            og, _ = play_match("greedy1", agent_first=False)
            if og == -1:
                losses += 1
        symbolic_rules[:] = saved_rules
        ablation.append((symbolic_rules[idx][0], losses))

    # 기준선(삭제 전 전체 규칙)의 동일 20판 패배 수
    base_losses = 0
    if ab_p1_out == -1:
        base_losses += 1
    for rep_u in topo["orbit_reps"][:7]:
        o2, _ = play_match("alphabeta", agent_first=False, forced_opp_first=rep_u)
        if o2 == -1:
            base_losses += 1
    for _ in range(12):
        og, _ = play_match("greedy1", agent_first=False)
        if og == -1:
            base_losses += 1
    res["base_20_losses"] = base_losses

    return res, ablation


# =====================================================================
# 5. 메인 실행부
# =====================================================================
def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    t_start = time.perf_counter()
    env = BlindShuffledGomoku(size=11, win_len=5, seed=42)
    true_secret_set = set(env._secret_lines)

    # [Phase 1] C(121, 5) 열거 없이 능동 회피 롤아웃 + Delta Debugging으로 252개 비밀 줄 복원
    t_p1 = time.perf_counter()
    H, rollout_eps = discover_hyperedges_active_delta(
        env, env.n_cells, seed=42, quiet_limit=300
    )
    p1_sec = time.perf_counter() - t_p1
    p1_queries = env.win_check_calls
    exact_match = (set(H) == true_secret_set)

    topo = analyze_hypergraph_topology(H, env.n_cells)

    print("=" * 90)
    print("[Phase 1 완료] 11x11 블라인드 셔플 보드(121칸) 위상 복원 결과 (소요: %.2f초)" % (p1_sec,))
    print("=" * 90)
    print(
        " - 능동 회피 대국 %d판 수행 (has_won 쿼리 %s회 / C(121,5)=197,597,857개 조합 열거 0회)"
        % (rollout_eps, format(p1_queries, ","))
    )
    print(
        " - 발견된 최소 승리 하이퍼에지 : %d개 (줄 길이 K=%d 자동 감지 | 실제 비밀 줄과 일치: %s)"
        % (len(H), topo["k_len"], "100% 완벽 일치!" if exact_match else "일부 누락")
    )
    print(
        " - 위상 자동 분해 결과         : 전체 직선 섬유 %d개 | 고유 대칭 궤도 %d개 (최고 차수=%d, 최저 차수=%d)\n"
        % (
            topo["num_fibers"],
            len(topo["orbit_reps"]),
            max(topo["deg1"]),
            min(topo["deg1"]),
        )
    )

    # [Phase 2] 전술 비평가 기반 CEGAR 정적 기호 규칙 압축
    t_p2 = time.perf_counter()
    symbolic_rules, cegar_stats = cegar_discover_gomoku(env, topo, verbose=True)
    p2_sec = time.perf_counter() - t_p2
    p2_queries = env.win_check_calls - p1_queries

    # 환경 폐기! 이제 메모리에는 순수 기호 규칙(symbolic_rules)만 남음
    del env

    total_learn_sec = time.perf_counter() - t_start
    total_rules = len(symbolic_rules) + 1

    print("\n" + "=" * 90)
    print(
        "[Phase 2 완료] 11x11 오목 CEGAR 정적 규칙 압축 요약 (Phase 2: %.2f초 | 총 학습: %.2f초)"
        % (p2_sec, total_learn_sec)
    )
    print("=" * 90)
    print(
        " - 누적 전술 반례 수 : %d건 | 탐색한 부분 상태 수 : %d개 / 3^121 (환경 검증 쿼리 %s회)"
        % (
            cegar_stats["ce_iterations"],
            cegar_stats["discovered_states"],
            format(p2_queries, ","),
        )
    )
    print(
        " - 연역·역전파로 봉인된 필패 상태 : %d개\n"
        % (cegar_stats["certified_dead_states"],)
    )

    print(" [AI가 블라인드 환경에서 스스로 압축해 낸 11x11 오목 %d규칙 (0수 앞 정적 판단)]" % (total_rules,))
    for idx, (r_atoms, _) in enumerate(symbolic_rules, 1):
        print("  %d순위: %s" % (idx, describe_rule_ko(r_atoms)))
    print(
        "  %d순위: 위 조건에 해당하지 않으면 -> 빈칸 중 고정 위상 중심성(deg2) 최대 칸에 둔다\n"
        % (total_rules,)
    )

    # [Phase 3] 좌표가 완전히 새로 뒤섞인 제로샷 환경(seed=777) 실전 대국 감사
    bench, ablation = run_zero_shot_benchmark(symbolic_rules, seed=777)

    print("=" * 90)
    print("[Phase 3 사후 감사] 새 블라인드 셔플 환경(seed=777) 제로샷 대국 검증 (수읽기 탐색 0노드!)")
    print("=" * 90)
    rw, rd, rl = bench["random"]
    gw, gd, gl = bench["greedy1"]
    p2w, p2d, p2l = bench["ab_p2"]
    p1_str = "승리!" if bench["ab_p1"] == 1 else ("무승부" if bench["ab_p1"] == 0 else "패배")

    print(" - vs 무작위 플레이어 (선·후공 80판)        : %2d승 %2d무 %2d패 (무패율 %.1f%%)" % (rw, rd, rl, (rw + rd) / 80.0 * 100.0))
    print(" - vs 1수 공방 탐욕 플레이어 (선·후공 80판) : %2d승 %2d무 %2d패 (무패율 %.1f%%)" % (gw, gd, gl, (gw + gd) / 80.0 * 100.0))
    print(
        " - vs 3-Ply Alpha-Beta 탐색기 (판당 평균 %s노드 수읽기 vs 우리 규칙 0노드):"
        % (format(bench["ab_avg_nodes"], ","),)
    )
    print("     * 우리 규칙 [선공] 개막 대국           : %s" % (p1_str,))
    print(
        "     * 우리 규칙 [후공] 21개 전 대칭 궤도   : %2d승 %2d무 %2d패\n"
        % (p2w, p2d, p2l)
    )

    print(
        " [최소성(Ablation) 검증: 전술 시험대 20판 기준 (전체 규칙 유지 시 패배: %d패)]"
        % (bench["base_20_losses"],)
    )
    for idx, (r_atoms, l_cnt) in enumerate(ablation, 1):
        print(
            "  - %d순위 삭제 시 (%-16s) -> 20판 중 패배: %2d패"
            % (idx, short_rule_ko(r_atoms), l_cnt)
        )


if __name__ == "__main__":
    main()