from collections import deque
from itertools import permutations
import time

OPS = ["sa", "sb", "ss", "pa", "pb", "ra", "rb", "rr", "rra", "rrb", "rrr"]

def apply_op(state, op):
    a, b = state
    if op == "sa":
        return ((a[1], a[0]) + a[2:], b) if len(a) >= 2 else None
    elif op == "sb":
        return (a, (b[1], b[0]) + b[2:]) if len(b) >= 2 else None
    elif op == "ss":
        return ((a[1], a[0]) + a[2:], (b[1], b[0]) + b[2:]) if len(a) >= 2 and len(b) >= 2 else None
    elif op == "pa":
        return ((b[0],) + a, b[1:]) if len(b) >= 1 else None
    elif op == "pb":
        return (a[1:], (a[0],) + b) if len(a) >= 1 else None
    elif op == "ra":
        return (a[1:] + (a[0],), b) if len(a) >= 2 else None
    elif op == "rb":
        return (a, b[1:] + (b[0],)) if len(b) >= 2 else None
    elif op == "rr":
        return (a[1:] + (a[0],), b[1:] + (b[0],)) if len(a) >= 2 and len(b) >= 2 else None
    elif op == "rra":
        return ((a[-1],) + a[:-1], b) if len(a) >= 2 else None
    elif op == "rrb":
        return (a, (b[-1],) + b[:-1]) if len(b) >= 2 else None
    elif op == "rrr":
        return ((a[-1],) + a[:-1], (b[-1],) + b[:-1]) if len(a) >= 2 and len(b) >= 2 else None

INV_OP = {
    "sa": "sa", "sb": "sb", "ss": "ss",
    "pa": "pb", "pb": "pa",
    "ra": "rra", "rra": "ra",
    "rb": "rrb", "rrb": "rb",
    "rr": "rrr", "rrr": "rrr",
}

def build_bfs_oracle(n):
    goal = (tuple(range(n)), ())
    dist = {goal: 0}
    q = deque([goal])
    while q:
        cur = q.popleft()
        d = dist[cur]
        for op in OPS:
            prev = apply_op(cur, INV_OP[op])
            if prev is not None and prev not in dist:
                if apply_op(prev, op) == cur:
                    dist[prev] = d + 1
                    q.append(prev)

    opt_actions = {}
    for s, d in dist.items():
        if d == 0:
            continue
        good = set()
        for op in OPS:
            nxt = apply_op(s, op)
            if nxt is not None and dist.get(nxt) == d - 1:
                good.add(op)
        opt_actions[s] = frozenset(good)
    return dist, opt_actions

def fits_between(x, left, right):
    if left < right:
        return left < x < right
    return x > left or x < right

def cyclic_drops(seq):
    if len(seq) <= 1:
        return 0
    return sum(1 for i in range(len(seq)) if seq[i] > seq[(i + 1) % len(seq)])

def cyclic_ascents(seq):
    if len(seq) <= 1:
        return 0
    return sum(1 for i in range(len(seq)) if seq[i] < seq[(i + 1) % len(seq)])

def lcis_length(seq):
    m = len(seq)
    if m <= 1:
        return m
    best = 1
    for shift in range(m):
        rot = seq[shift:] + seq[:shift]
        dp = [1] * m
        for i in range(m):
            for j in range(i):
                if rot[j] < rot[i] and dp[j] + 1 > dp[i]:
                    dp[i] = dp[j] + 1
        cur_max = max(dp)
        if cur_max > best:
            best = cur_max
    return best

FEATURE_NAMES = [
    "lenA>=2", "lenA>=3", "lenA>=4", "lenA>=5", "lenA>=6",
    "lenB>=1", "lenB>=2", "lenB>=3",
    "a0>a1", "a0>aL", "a1>aL", "a1>a2", "a2>a3", "a3>a4", "a_prevL>aL",
    "a2>aL", "a2>a_prevL", "a1>a_prevL",
    "a1>a3", "a3>aL", "a3>a_prevL", "a0>a3",
    "b0<b1", "b0<bL", "b1<b2",
    "a0_is_minA", "a1_is_minA", "a2_is_minA", "a3_is_minA", "aL_is_minA",
    "a0_is_maxA", "a1_is_maxA", "a2_is_maxA", "a3_is_maxA", "aL_is_maxA",
    "b0_is_maxB", "b1_is_maxB", "bL_is_maxB", "b0_is_minB",
    "b0>a0", "b0>a1", "b0>a2", "b0>a3", "b0<aL", "b1>a0", "b1>a1",
    "A_cyclic_sorted", "A_strict_sorted", "B_desc_sorted", "B_cyclic_desc",
    "lcis_defA==1", "lcis_defA==2", "lcis_defA>=3",
    "dropsA==2",
    "A_cyclic_after_sa",
    "A_cyclic_after_rra_sa",
    "A_cyclic_after_bottom_swap",
    "A_cyclic_after_both_ends_swap",
    "A_cyclic_after_pb",
    "A_cyclic_after_pb_sa",
    "A_cyclic_after_sa_pb_sa",
    "A_cyclic_after_ra_pb_sa",
    "B_cyclic_after_sb",
    "minA_in_top_half", "maxB_in_top_half",
    "fitA_top", "fitA_second", "fitA_third", "fitA_bottom",
    # n=6 마지막 충돌 버킷에서 도출된 B 배치 삽입 시너지 술어
    "b1_fitA_top", "b1_fitA_second", "b1_is_global_max",
    "rank_a0==1", "rank_a0==2", "rank_a0==lenA-2",
    "rank_a1==0", "rank_a1==lenA-1",
    "a0_in_lower_halfA",
    "b0_belongs_top_halfA", "b0_belongs_before_maxA",
    "a0_is_global_min", "b0_is_global_max",
]

def extract_features_mask(state):
    a, b = state
    la, lb = len(a), len(b)
    minA = min(a) if la else -1
    maxA = max(a) if la else -1
    minB = min(b) if lb else -1
    maxB = max(b) if lb else -1
    g_min = min(minA, minB) if (la and lb) else (minA if la else minB)
    g_max = max(maxA, maxB) if (la and lb) else (maxA if la else maxB)

    drops_a = cyclic_drops(a)
    a_cyclic = (la <= 1) or (drops_a == 1)
    a_strict = all(a[i] < a[i + 1] for i in range(la - 1))
    b_desc = all(b[i] > b[i + 1] for i in range(lb - 1))
    b_cyclic_desc = (lb <= 1) or (cyclic_ascents(b) == 1)
    lcis_def = la - lcis_length(a)

    a_sa = (a[1], a[0]) + a[2:] if la >= 2 else a
    a_rra_sa = (a[0], a[-1]) + a[1:-1] if la >= 3 else a
    a_bot_swap = a[:-2] + (a[-1], a[-2]) if la >= 3 else a
    a_both_swap = (a[1], a[0]) + a[2:-2] + (a[-1], a[-2]) if la >= 4 else a
    a_pb = a[1:] if la >= 1 else a
    a_pb_sa = (a[2], a[1]) + a[3:] if la >= 3 else a_pb
    a_sa_pb_sa = (a[2], a[0]) + a[3:] if la >= 3 else a_pb
    a_ra_pb_sa = (a[2], a[1]) + a[3:] + (a[0],) if la >= 3 else a_pb
    b_sb = (b[1], b[0]) + b[2:] if lb >= 2 else b

    fit_top = (la >= 1 and lb >= 1 and ((la == 1) or fits_between(b[0], a[-1], a[0])))
    fit_second = (la >= 2 and lb >= 1 and fits_between(b[0], a[0], a[1]))
    fit_third = (la >= 3 and lb >= 1 and fits_between(b[0], a[1], a[2]))
    fit_bottom = (la >= 2 and lb >= 1 and fits_between(b[0], a[-2], a[-1]))

    b1_fit_top = (la >= 1 and lb >= 2 and ((la == 1) or fits_between(b[1], a[-1], a[0])))
    b1_fit_second = (la >= 2 and lb >= 2 and fits_between(b[1], a[0], a[1]))

    rank_a0 = sum(1 for x in a if x < a[0]) if la >= 1 else 0
    rank_a1 = sum(1 for x in a if x < a[1]) if la >= 2 else 0
    ins_b0 = sum(1 for x in a if x < b[0]) if (la >= 1 and lb >= 1) else 0

    vals = [
        la >= 2, la >= 3, la >= 4, la >= 5, la >= 6,
        lb >= 1, lb >= 2, lb >= 3,
        (la >= 2 and a[0] > a[1]),
        (la >= 2 and a[0] > a[-1]),
        (la >= 3 and a[1] > a[-1]),
        (la >= 3 and a[1] > a[2]),
        (la >= 4 and a[2] > a[3]),
        (la >= 5 and a[3] > a[4]),
        (la >= 2 and a[-2] > a[-1]),
        (la >= 3 and a[2] > a[-1]),
        (la >= 4 and a[2] > a[-2]),
        (la >= 3 and a[1] > a[-2]),
        (la >= 4 and a[1] > a[3]),
        (la >= 4 and a[3] > a[-1]),
        (la >= 5 and a[3] > a[-2]),
        (la >= 4 and a[0] > a[3]),
        (lb >= 2 and b[0] < b[1]),
        (lb >= 2 and b[0] < b[-1]),
        (lb >= 3 and b[1] < b[2]),
        (la >= 1 and a[0] == minA),
        (la >= 2 and a[1] == minA),
        (la >= 3 and a[2] == minA),
        (la >= 4 and a[3] == minA),
        (la >= 2 and a[-1] == minA),
        (la >= 1 and a[0] == maxA),
        (la >= 2 and a[1] == maxA),
        (la >= 3 and a[2] == maxA),
        (la >= 4 and a[3] == maxA),
        (la >= 2 and a[-1] == maxA),
        (lb >= 1 and b[0] == maxB),
        (lb >= 2 and b[1] == maxB),
        (lb >= 2 and b[-1] == maxB),
        (lb >= 1 and b[0] == minB),
        (la >= 1 and lb >= 1 and b[0] > a[0]),
        (la >= 2 and lb >= 1 and b[0] > a[1]),
        (la >= 3 and lb >= 1 and b[0] > a[2]),
        (la >= 4 and lb >= 1 and b[0] > a[3]),
        (la >= 1 and lb >= 1 and b[0] < a[-1]),
        (la >= 1 and lb >= 2 and b[1] > a[0]),
        (la >= 2 and lb >= 2 and b[1] > a[1]),
        a_cyclic, a_strict, b_desc, b_cyclic_desc,
        (lcis_def == 1), (lcis_def == 2), (lcis_def >= 3),
        (drops_a == 2),
        (la >= 2 and cyclic_drops(a_sa) <= 1),
        (la >= 3 and cyclic_drops(a_rra_sa) <= 1),
        (la >= 3 and cyclic_drops(a_bot_swap) <= 1),
        (la >= 4 and cyclic_drops(a_both_swap) <= 1),
        (la >= 2 and cyclic_drops(a_pb) <= 1),
        (la >= 3 and cyclic_drops(a_pb_sa) <= 1),
        (la >= 3 and cyclic_drops(a_sa_pb_sa) <= 1),
        (la >= 3 and cyclic_drops(a_ra_pb_sa) <= 1),
        (lb >= 2 and cyclic_ascents(b_sb) <= 1),
        (la >= 2 and a.index(minA) <= la // 2),
        (lb >= 2 and b.index(maxB) <= lb // 2),
        fit_top, fit_second, fit_third, fit_bottom,
        b1_fit_top, b1_fit_second, (lb >= 2 and b[1] == g_max),
        (la >= 2 and rank_a0 == 1),
        (la >= 3 and rank_a0 == 2),
        (la >= 2 and rank_a0 == la - 2),
        (la >= 2 and rank_a1 == 0),
        (la >= 2 and rank_a1 == la - 1),
        (la >= 2 and rank_a0 < la / 2),
        (la >= 1 and lb >= 1 and ins_b0 <= la / 2),
        (la >= 2 and lb >= 1 and ins_b0 == la - 1),
        (la >= 1 and a[0] == g_min),
        (lb >= 1 and b[0] == g_max),
    ]
    mask = 0
    for i, v in enumerate(vals):
        if v:
            mask |= (1 << i)
    return mask

def check_aliasing(subset_opt_actions, feat_cache):
    buckets = {}
    for s, acts in subset_opt_actions.items():
        fv = feat_cache[s]
        if fv not in buckets:
            buckets[fv] = [set(acts), [s]]
        else:
            buckets[fv][0] &= acts
            buckets[fv][1].append(s)

    conflicts = {fv: states for fv, (common, states) in buckets.items() if not common}
    valid_map = {fv: frozenset(common) for fv, (common, _) in buckets.items() if common}
    return valid_map, conflicts

def minimal_conjunction_bitmask(target_mask, action, uncovered_valid):
    neg_diffs = [target_mask ^ neg_mask for neg_mask, acts in uncovered_valid.items() if action not in acts]
    if not neg_diffs:
        return (0, 0, 0)

    pos_mask = 0
    lit_count = 0
    remaining = neg_diffs
    while remaining:
        freq = {}
        for d in remaining:
            if d == 0:
                return None
            tmp = d
            while tmp:
                lsb = tmp & -tmp
                freq[lsb] = freq.get(lsb, 0) + 1
                tmp ^= lsb
        best_bit = max(freq, key=freq.get)
        pos_mask |= best_bit
        lit_count += 1
        remaining = [d for d in remaining if not (d & best_bit)]

    val_mask = target_mask & pos_mask
    return (pos_mask, val_mask, lit_count)

def synthesize_decision_list_fast(valid_map):
    uncovered = dict(valid_map)
    rules = []
    while uncovered:
        best_rule = None
        best_covered = []
        for fv, acts in list(uncovered.items()):
            for act in acts:
                cond = minimal_conjunction_bitmask(fv, act, uncovered)
                if cond is None:
                    continue
                pos_mask, val_mask, lit_count = cond
                cov = [u for u in uncovered if (u & pos_mask) == val_mask]
                if all(act in uncovered[u] for u in cov):
                    if len(cov) > len(best_covered) or (
                        len(cov) == len(best_covered) and best_rule and lit_count < best_rule[0][2]
                    ):
                        best_rule = (cond, act)
                        best_covered = cov
        if best_rule is None:
            return None
        rules.append(best_rule)
        for u in best_covered:
            del uncovered[u]
    return rules

def predict_action_fast(fv_mask, rules):
    for (pos_mask, val_mask, _), act in rules:
        if (fv_mask & pos_mask) == val_mask:
            return act
    return None

def synthesize_trajectory_closed(n, dist, opt_actions, feat_cache):
    goal = (tuple(range(n)), ())
    starts = [(p, ()) for p in permutations(range(n)) if (p, ()) != goal]
    active_states = set(starts)

    while True:
        sub_opt = {s: opt_actions[s] for s in active_states if s != goal}
        valid_map, conflicts = check_aliasing(sub_opt, feat_cache)
        if conflicts:
            return None, conflicts, len(active_states)

        rules = synthesize_decision_list_fast(valid_map)
        if rules is None:
            return None, {}, len(active_states)

        new_states = set()
        for s0 in starts:
            cur = s0
            steps = 0
            while cur != goal and steps <= dist[s0]:
                if cur not in active_states:
                    new_states.add(cur)
                act = predict_action_fast(feat_cache[cur], rules)
                if act is None or act not in opt_actions[cur]:
                    new_states.add(cur)
                    break
                cur = apply_op(cur, act)
                steps += 1
            if cur != goal and cur not in new_states:
                new_states.add(cur)

        if not new_states:
            return rules, {}, len(active_states)
        active_states |= new_states

def diagnose_generalization_failures(rules, target_n, dist):
    goal = (tuple(range(target_n)), ())
    starts = [(p, ()) for p in permutations(range(target_n)) if (p, ()) != goal]
    solved, opt_cnt, total_extra = 0, 0, 0
    fail_reasons = {"cycle": 0, "invalid_op": 0, "step_limit": 0}
    sample_fail = None

    for s0 in starts:
        cur = s0
        visited = {cur}
        steps = 0
        reason = "step_limit"
        while cur != goal and steps < target_n * target_n * 3:
            act = predict_action_fast(extract_features_mask(cur), rules)
            nxt = apply_op(cur, act) if act else None
            if nxt is None:
                reason = "invalid_op"
                break
            if nxt in visited:
                reason = "cycle"
                break
            visited.add(nxt)
            cur = nxt
            steps += 1
        if cur == goal:
            solved += 1
            if steps == dist[s0]:
                opt_cnt += 1
            total_extra += (steps - dist[s0])
        else:
            fail_reasons[reason] += 1
            if sample_fail is None:
                sample_fail = (s0, reason, cur)

    print(f"\n[일반화 심층 진단] n=5 최적 규칙 -> n=6 ({len(starts)}개 순열):")
    print(f"  정렬 성공: {solved}/{len(starts)} ({solved/len(starts)*100:.1f}%), 100% 최적 일치: {opt_cnt}/{len(starts)}, 평균 추가 연산: +{total_extra/max(1,solved):.2f}수")
    print(f"  실패 유형 분포: {fail_reasons}")
    if sample_fail:
        print(f"  첫 실패 사례: 시작 {sample_fail[0]} -> {sample_fail[1]} 발생 지점 {sample_fail[2]}")

learned_rules_by_n = {}
oracles_by_n = {}

for n in [3, 4, 5, 6]:
    t0 = time.time()
    dist, opt_actions = build_bfs_oracle(n)
    feat_cache = {s: extract_features_mask(s) for s in dist}
    oracles_by_n[n] = dist

    print(f"\n================ n = {n} (전체 상태: {len(dist)}) ================")
    traj_rules, traj_conflicts, visited_cnt = synthesize_trajectory_closed(n, dist, opt_actions, feat_cache)
    if traj_conflicts:
        print(f"[궤적 모드 - 어휘 한계] 충돌 버킷: {len(traj_conflicts)} (방문 상태: {visited_cnt})")
    else:
        learned_rules_by_n[n] = traj_rules
        print(f"[궤적 모드 - 100% 최적 수렴!] 방문 상태 {visited_cnt}개 커버, 최소 규칙 수: {len(traj_rules)}개 ({time.time()-t0:.2f}s)")

if 5 in learned_rules_by_n and 6 in oracles_by_n:
    diagnose_generalization_failures(learned_rules_by_n[5], 6, oracles_by_n[6])