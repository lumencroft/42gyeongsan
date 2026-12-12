

import itertools
import math
import random
from collections import Counter, defaultdict

POPCOUNT = getattr(int, "bit_count", lambda x: bin(x).count("1"))


# =====================================================================
# 0. 데이터셋 생성용 블라인드 환경 (데이터 추출 직후 메모리에서 완전히 삭제됨!)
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


def generate_solved_table(env):
    """게임 전체를 풀어 (상태 s, 상태가치 v, 최적수 집합 opt_moves) 정적 테이블만 반환"""
    memo = {}

    def solve(s):
        if s in memo:
            return memo[s]
        avs = {}
        for a in range(9):
            if s[a] == 0:
                nxt = list(s)
                nxt[a] = 1
                if env.has_won(nxt, 1):
                    avs[a] = 1
                elif 0 not in nxt:
                    avs[a] = 0
                else:
                    opp_v, _ = solve(tuple(-x for x in nxt))
                    avs[a] = -opp_v
        memo[s] = (max(avs.values()), avs)
        return memo[s]

    solve((0,) * 9)
    # WIN(1) 및 DRAW(0) 상태 3,888개의 정적 정답 테이블
    dataset = []
    for s, (v, avs) in memo.items():
        if v in (1, 0):
            opt_moves = frozenset(a for a, av in avs.items() if av == v)
            dataset.append((s, v, opt_moves))
    return dataset


# =====================================================================
# 1. 잠재 하이퍼그래프(8개 줄) 및 대칭군 Aut(H) 순수 정적 추출 (시뮬레이션 없음)
# =====================================================================
def discover_hypergraph_and_symmetries(dataset):
    tot3, ok3 = defaultdict(int), defaultdict(int)
    for s, v, opt_moves in dataset:
        empty = [a for a in range(9) if s[a] == 0]
        occ = [(i, s[i]) for i in range(9) if s[i] != 0]
        for a in empty:
            is_win_opt = (v == 1) and (a in opt_moves)
            for idx1 in range(len(occ)):
                i, vi = occ[idx1]
                for idx2 in range(idx1 + 1, len(occ)):
                    j, vj = occ[idx2]
                    k3 = (i, vi, j, vj, a) if i < j else (j, vj, i, vi, a)
                    tot3[k3] += 1
                    if is_win_opt:
                        ok3[k3] += 1

    univ_r3 = [k for k, t in tot3.items() if t > 0 and ok3[k] == t]
    H = sorted(
        {frozenset([i, j, a]) for (i, _, j, _, a) in univ_r3},
        key=lambda x: tuple(sorted(x)),
    )
    H_set = set(H)
    deg = {u: sum(u in e for e in H) for u in range(9)}
    inc_edges = {u: [e for e in H if u in e] for u in range(9)}

    # 차수(Degree) 파티션 내에서 H를 보존하는 모든 순열(대칭군 Aut(H)) 자동 계산
    by_deg = defaultdict(list)
    for u, d in deg.items():
        by_deg[d].append(u)
    deg_keys = sorted(by_deg.keys())
    aut_perms = []
    for prod in itertools.product(*(itertools.permutations(by_deg[d]) for d in deg_keys)):
        mapping = {}
        for d, perm_nodes in zip(deg_keys, prod):
            for src, dst in zip(by_deg[d], perm_nodes):
                mapping[src] = dst
        if all(frozenset(mapping[u] for u in e) in H_set for e in H):
            aut_perms.append(tuple(mapping[i] for i in range(9)))

    return H, inc_edges, deg, aut_perms


# =====================================================================
# 2. 0수 앞(Zero-Lookahead) 정적 그래프 속성 추출기 (좌표 및 시뮬레이션 0%)
# =====================================================================
ALL_L1_PATS = [(-1, -1), (-1, 0), (-1, 1), (0, 0), (0, 1), (1, 1)]


def build_feature_vocab(dataset, H, inc_edges, deg):
    vocab_dp, vocab_ep = set(), set()
    for s, _, _ in dataset:
        for e in H:
            vocab_ep.add(tuple(sorted((s[u], deg[u]) for u in e)))
        for a in range(9):
            if s[a] == 0:
                for e in inc_edges[a]:
                    vocab_dp.add(tuple(sorted((s[u], deg[u]) for u in e if u != a)))
    return sorted(vocab_dp), sorted(vocab_ep)


def extract_static_atoms(s, a, meta):
    """
    오직 현재 보드 s와 후보 빈칸 a의 정적 하이퍼그래프 연결 상태만 읽어
    (속성 튜플, 복잡도 비용) 리스트를 반환함. (미래 착수 시뮬레이션 절대 없음!)
    """
    H, inc_edges, deg, aut_perms, vocab_dp, vocab_ep = meta
    atoms = []

    # 각 노드의 기본 열린 줄 개수 (현재 보드 기준)
    my01 = [0] * 9
    opp10 = [0] * 9
    for v in range(9):
        for e in inc_edges[v]:
            p = tuple(sorted(s[u] for u in e if u != v))
            if p == (0, 1):
                my01[v] += 1
            elif p == (-1, 0):
                opp10[v] += 1

    # [Tier 1: 비용 1.0~1.1] 1-Hop 줄 돌 구성 (기하/차수 완전 무관)
    c_l1 = Counter(
        tuple(sorted(s[u] for u in e if u != a)) for e in inc_edges[a]
    )
    for p in ALL_L1_PATS:
        cnt = c_l1[p]
        for k in range(1, cnt + 1):
            atoms.append((("L1_ge", p, k), 1.0))
        if cnt == 0:
            atoms.append((("L1_eq0", p), 1.1))

    # [Tier 2: 비용 1.3~1.4] 후보 칸의 위상 차수 및 보드 내 상대 쌍위협 지점 유무
    atoms.append((("deg_eq", deg[a]), 1.3))
    other_opp_forks = sum(
        1 for v in range(9) if v != a and s[v] == 0 and opp10[v] >= 2
    )
    if other_opp_forks == 0:
        atoms.append((("other_opp_forks_eq0",), 1.4))
    else:
        atoms.append((("other_opp_forks_ge1",), 1.4))

    # [Tier 3: 비용 1.8~1.9] 차수 결합 1-Hop 줄 구성
    c_dp = Counter(
        tuple(sorted((s[u], deg[u]) for u in e if u != a)) for e in inc_edges[a]
    )
    for dp, cnt in c_dp.items():
        for k in range(1, cnt + 1):
            atoms.append((("L1_deg_ge", dp, k), 1.8))
    for dp in vocab_dp:
        if c_dp[dp] == 0:
            atoms.append((("L1_deg_eq0", dp), 1.9))

    # [Tier 4: 비용 2.1~2.4] 2-Hop 이웃 칸의 외부 줄 연결 상태
    c_l2_nd = Counter()
    c_l2_deg = Counter()
    for e in inc_edges[a]:
        nd_list, deg_list = [], []
        for u in e:
            if u != a:
                p_self = tuple(sorted(s[w] for w in e if w != u))
                m_excl = my01[u] - (1 if p_self == (0, 1) else 0)
                o_excl = opp10[u] - (1 if p_self == (-1, 0) else 0)
                nd_list.append((s[u], min(m_excl, 2), min(o_excl, 2)))
                deg_list.append((s[u], deg[u], min(m_excl, 2), min(o_excl, 2)))
        c_l2_nd[tuple(sorted(nd_list))] += 1
        c_l2_deg[tuple(sorted(deg_list))] += 1

    for sig, cnt in c_l2_nd.items():
        for k in range(1, cnt + 1):
            atoms.append((("L2_nd_ge", sig, k), 2.1))
    for sig, cnt in c_l2_deg.items():
        for k in range(1, cnt + 1):
            atoms.append((("L2_deg_ge", sig, k), 2.4))

    # [Tier 5: 비용 3.0~3.2] 후보 칸 외부의 배경 줄 패턴
    inc_set = set(inc_edges[a])
    c_ep = Counter(
        tuple(sorted((s[u], deg[u]) for u in e)) for e in H if e not in inc_set
    )
    for ep, cnt in c_ep.items():
        for k in range(1, cnt + 1):
            atoms.append((("ext_ep_ge", ep, k), 3.0))
    for ep in vocab_ep:
        if c_ep[ep] == 0:
            atoms.append((("ext_ep_eq0", ep), 3.2))

    # [Tier 6: 비용 50.0] 대칭군 정준 궤도 (압축이 불가능한 특이점 존재 시에만 작동하는 안전장치)
    canon_sig = min(
        (tuple(s[pi_idx] for pi_idx in perm), perm.index(a))
        for perm in aut_perms
    )
    atoms.append((("exact_orbit", canon_sig), 50.0))

    return atoms, canon_sig


# =====================================================================
# 3. 무오류 최소 집합 피복 기반 정적 규칙 압축기 (Sequential Covering + MDL)
# =====================================================================
def compress_into_static_rules(dataset):
    H, inc_edges, deg, aut_perms = discover_hypergraph_and_symmetries(dataset)
    vocab_dp, vocab_ep = build_feature_vocab(dataset, H, inc_edges, deg)
    meta = (H, inc_edges, deg, aut_perms, vocab_dp, vocab_ep)

    num_states = len(dataset)
    state_vals = [v for _, v, _ in dataset]
    pair_state = []
    pair_canon = []
    pair_atom_ids = []

    atom_to_id = {}
    id_to_atom = []
    atom_cost = []
    atom_masks = []

    good_mask = 0
    bad_mask = 0
    state_pair_masks = [0] * num_states

    pair_idx = 0
    for s_id, (s, v, opt_moves) in enumerate(dataset):
        for a in range(9):
            if s[a] == 0:
                bit = 1 << pair_idx
                state_pair_masks[s_id] |= bit
                if a in opt_moves:
                    good_mask |= bit
                else:
                    bad_mask |= bit

                atoms, canon_sig = extract_static_atoms(s, a, meta)
                a_ids = []
                for atom, cost in atoms:
                    aid = atom_to_id.get(atom)
                    if aid is None:
                        aid = len(id_to_atom)
                        atom_to_id[atom] = aid
                        id_to_atom.append(atom)
                        atom_cost.append(cost)
                        atom_masks.append(0)
                    atom_masks[aid] |= bit
                    a_ids.append(aid)

                pair_state.append(s_id)
                pair_canon.append(canon_sig)
                pair_atom_ids.append(a_ids)
                pair_idx += 1

    uncovered_states = set(range(num_states))
    active_good = good_mask
    active_bad = bad_mask
    learned_rules = []

    def count_covered_states(match_good_bits):
        cov_s = set()
        tmp = match_good_bits
        while tmp:
            lsb = tmp & -tmp
            p_id = lsb.bit_length() - 1
            cov_s.add(pair_state[p_id])
            tmp ^= lsb
        return cov_s

    def minimize_conjunction(chosen_aids, act_bad):
        # 비싼 조건부터 제거해 보며 여전히 오류(act_bad 교집합)가 0인지 역방향 가지치기
        chosen = sorted(chosen_aids, key=lambda x: -atom_cost[x])
        i = 0
        while i < len(chosen) and len(chosen) > 1:
            without = [x for j, x in enumerate(chosen) if j != i]
            m = -1
            for aid in without:
                m &= atom_masks[aid]
            if (m & act_bad) == 0:
                chosen.pop(i)
            else:
                i += 1
        return tuple(sorted(chosen, key=lambda x: (atom_cost[x], x)))

    # 오답 가능성이 있는 모든 상태가 덮일 때까지 순차 규칙 압축 수행
    while active_bad != 0 and uncovered_states:
        candidates = {}  # rule_tuple -> match_good_bits

        # 1) 단일 조건(1-Atom) 무오류 규칙 전수 스캔
        for aid, amask in enumerate(atom_masks):
            if atom_cost[aid] >= 50.0:
                continue
            mg = amask & active_good
            if mg and (amask & active_bad) == 0:
                candidates[(aid,)] = mg

        # 2) 미해결 정준 궤도(Canonical Orbit) 대표 시드들로부터 최소 집합 피복 규칙 합성
        seen_orbits = set()
        seed_pairs = []
        # WIN 상태 시드를 먼저 수집한 뒤 Critical DRAW 시드 수집
        for target_v in (1, 0):
            for s_id in uncovered_states:
                if state_vals[s_id] != target_v:
                    continue
                # 해당 상태에 오답 수가 하나라도 있거나 WIN 상태인 경우 시드로 채택
                s_bits = state_pair_masks[s_id] & active_good
                tmp = s_bits
                while tmp:
                    lsb = tmp & -tmp
                    p_id = lsb.bit_length() - 1
                    orb = pair_canon[p_id]
                    if orb not in seen_orbits:
                        seen_orbits.add(orb)
                        seed_pairs.append(p_id)
                    tmp ^= lsb

        # 초반 대규모 상태 구간에서는 상위 60개 대표 궤도만 샘플링해도 충분하며 속도가 매우 빠름
        if len(seed_pairs) > 80:
            seed_pairs = seed_pairs[:80]

        for p_id in seed_pairs:
            rem_bad = active_bad
            cur_good = active_good
            chosen = []
            avail = pair_atom_ids[p_id]

            while rem_bad != 0:
                best_aid = None
                best_sc = -1.0
                for aid in avail:
                    amask = atom_masks[aid]
                    new_bad = rem_bad & amask
                    if new_bad == rem_bad:
                        continue
                    elim = POPCOUNT(rem_bad ^ new_bad)
                    kept = POPCOUNT(cur_good & amask)
                    sc = (elim * math.log2(kept + 1.0)) / (atom_cost[aid] ** 1.6)
                    if sc > best_sc:
                        best_sc = sc
                        best_aid = aid
                chosen.append(best_aid)
                rem_bad &= atom_masks[best_aid]
                cur_good &= atom_masks[best_aid]

            minimized = minimize_conjunction(chosen, active_bad)
            if minimized not in candidates:
                m = active_good
                for aid in minimized:
                    m &= atom_masks[aid]
                candidates[minimized] = m

        # MDL 점수(덮는 미해결 상태 수 / 규칙 복잡도)가 가장 높은 최적 정적 규칙 선택
        best_rule = None
        best_cov_states = None
        best_mdl_score = -1.0

        for rule_aids, mg in candidates.items():
            cov_s = count_covered_states(mg)
            if not cov_s:
                continue
            r_cost = 1.5 + sum(atom_cost[aid] for aid in rule_aids)
            mdl_score = len(cov_s) / r_cost
            if mdl_score > best_mdl_score:
                best_mdl_score = mdl_score
                best_rule = rule_aids
                best_cov_states = cov_s

        rule_atoms = tuple(id_to_atom[aid] for aid in best_rule)
        win_cov = sum(1 for s_id in best_cov_states if state_vals[s_id] == 1)
        draw_cov = len(best_cov_states) - win_cov
        learned_rules.append((rule_atoms, win_cov, draw_cov))

        # 덮인 상태들을 활성 비트마스크에서 제거 (Peeling off)
        clear_bits = 0
        for s_id in best_cov_states:
            clear_bits |= state_pair_masks[s_id]
        uncovered_states -= best_cov_states
        active_good &= ~clear_bits
        active_bad &= ~clear_bits

    # active_bad == 0 이면 남은 모든 상태는 어느 빈칸에 둬도 100% 최적수인 평화 상태!
    if uncovered_states:
        win_cov = sum(1 for s_id in uncovered_states if state_vals[s_id] == 1)
        draw_cov = len(uncovered_states) - win_cov
        learned_rules.append((("DEFAULT_ANY_EMPTY",), win_cov, draw_cov))

    return learned_rules, meta


# =====================================================================
# 4. 창발된 정적 규칙을 자연어("~하면 ~한다")로 번역하는 해석기
# =====================================================================
STONE_KO = {1: "나", -1: "상대", 0: "빈칸"}


def fmt_stone_pair(p):
    return f"[{STONE_KO[p[0]]}, {STONE_KO[p[1]]}]"


def fmt_deg_pair(dp):
    return "[" + ", ".join(f"{STONE_KO[v]}(차수{d})" for v, d in dp) + "]"


def describe_atom_ko(atom):
    kind = atom[0]
    if kind == "L1_ge":
        _, p, k = atom
        return f"후보 칸의 줄 중 {fmt_stone_pair(p)} 줄 ≥ {k}개"
    if kind == "L1_eq0":
        _, p = atom
        return f"후보 칸의 줄 중 {fmt_stone_pair(p)} 줄 == 0개"
    if kind == "deg_eq":
        return f"후보 칸의 교차 차수 == {atom[1]}"
    if kind == "other_opp_forks_eq0":
        return "다른 빈칸에 상대의 [상대, 빈칸] 2줄 교차점 없음"
    if kind == "other_opp_forks_ge1":
        return "보드에 상대의 [상대, 빈칸] 2줄 교차점 존재"
    if kind == "L1_deg_ge":
        _, dp, k = atom
        return f"후보 칸의 줄 중 {fmt_deg_pair(dp)} 줄 ≥ {k}개"
    if kind == "L1_deg_eq0":
        _, dp = atom
        return f"후보 칸의 줄 중 {fmt_deg_pair(dp)} 줄 == 0개"
    if kind == "L2_nd_ge":
        _, sig, k = atom
        desc = ", ".join(
            f"{STONE_KO[sv]}(내열린줄{m}/상대열린줄{o})" for sv, m, o in sig
        )
        return f"2-Hop 이웃상태 [{desc}]인 줄 ≥ {k}개"
    if kind == "L2_deg_ge":
        _, sig, k = atom
        desc = ", ".join(
            f"{STONE_KO[sv]}·차수{d}(내{m}/상{o})" for sv, d, m, o in sig
        )
        return f"2-Hop 상세이웃 [{desc}]인 줄 ≥ {k}개"
    if kind == "ext_ep_ge":
        _, ep, k = atom
        return f"외부 배경에 {fmt_deg_pair(ep)} 줄 ≥ {k}개"
    if kind == "ext_ep_eq0":
        _, ep = atom
        return f"외부 배경에 {fmt_deg_pair(ep)} 줄 == 0개"
    if kind == "exact_orbit":
        return "특이 대칭 보드 형태 일치"
    return str(atom)


def describe_rule_ko(rule_atoms):
    if rule_atoms == ("DEFAULT_ANY_EMPTY",):
        return "위 조건에 모두 해당하지 않으면(위험/필승 구조 없음) -> 아무 빈칸에나 둔다"
    cond_str = " AND ".join(describe_atom_ko(a) for a in rule_atoms)
    return f"만약 ({cond_str}) 이면 -> 그 후보 빈칸에 둔다"


# =====================================================================
# 5. 실행 및 0수 앞(시뮬레이션 제로) 완전 독립 검증
# =====================================================================
def evaluate_static_policy(dataset, learned_rules, meta):
    """환경/시뮬레이션 없이 오직 현재 보드 s에서 정적 규칙만 매칭해 정확도 검증"""
    strict_all_optimal = 0
    for s, _, opt_moves in dataset:
        empty_slots = [a for a in range(9) if s[a] == 0]
        slot_atom_sets = {
            a: {atom for atom, _ in extract_static_atoms(s, a, meta)[0]}
            for a in empty_slots
        }
        matched_moves = None
        for rule_atoms, _, _ in learned_rules:
            if rule_atoms == ("DEFAULT_ANY_EMPTY",):
                matched_moves = set(empty_slots)
                break
            req = set(rule_atoms)
            m = {a for a in empty_slots if req.issubset(slot_atom_sets[a])}
            if m:
                matched_moves = m
                break
        # 매칭된 후보 수 중 '어떤 것'을 골라도(심지어 최악을 골라도) 100% 최적수인지 검사
        if matched_moves and matched_moves.issubset(opt_moves):
            strict_all_optimal += 1
    return strict_all_optimal


def main():
    # 1단계: 기보 테이블 생성 후 환경(시뮬레이터)을 메모리에서 완전 삭제!
    env = BlindShuffledTicTacToe(seed=42)
    static_dataset = generate_solved_table(env)
    del env  # <-- 이후 모든 압축 및 추론 과정에서 1수 앞 시뮬레이션조차 물리적으로 불가능!

    total_states = len(static_dataset)
    total_pairs = sum(s.count(0) for s, _, _ in static_dataset)

    print("=" * 76)
    print("[0수 앞(Zero-Lookahead) 정적 구조 규칙 압축 실험 — 시뮬레이터 완전 폐기]")
    print("=" * 76)
    print(f"압축 대상 원본 데이터 : {total_states:,}개 상태 (총 {total_pairs:,}개 상태-행동 쌍)")

    learned_rules, meta = compress_into_static_rules(static_dataset)
    orbit_fallbacks = sum(
        1 for r, _, _ in learned_rules if any(a[0] == "exact_orbit" for a in r)
    )

    print(f"최종 압축된 정적 규칙 : 총 {len(learned_rules)}개 규칙 (압축비: {total_states / len(learned_rules):.1f}배 압축!)")
    print(f"특이 보드 통암기(Fallback) 사용 횟수 : {orbit_fallbacks}회\n")

    print("=" * 76)
    print("[창발된 정적 규칙 리스트 (우선순위 순) 및 누적 상태 피복률]")
    print("=" * 76)
    cum = 0
    for idx, (r_atoms, w_cov, d_cov) in enumerate(learned_rules, 1):
        sub = w_cov + d_cov
        cum += sub
        pct = cum / total_states * 100
        print(f"규칙 {idx:2d} | 피복: {sub:4d}개 (WIN {w_cov:4d}, DRAW {d_cov:4d}) | 누적: {cum:4d}/{total_states} ({pct:6.2f}%)")
        print(f"   └─ {describe_rule_ko(r_atoms)}")

    strict_ok = evaluate_static_policy(static_dataset, learned_rules, meta)
    print("\n" + "=" * 76)
    print("[시뮬레이션 0회 독립 검증 결과 (최악 타이브레이킹 기준)]")
    print("=" * 76)
    print(f"정적 규칙 매칭 수 전원 최적수 일치 : {strict_ok:,} / {total_states:,} ({strict_ok / total_states * 100:.2f}%)")


if __name__ == "__main__":
    main()