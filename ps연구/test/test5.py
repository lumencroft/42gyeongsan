from __future__ import annotations

import collections
import heapq
import itertools
import math
import random
import time

# =====================================================================
# 1. 상태 전이 및 역방향 BFS (표현: (A, B), 각 스택은 인덱스 0이 Top)
# =====================================================================


def neighbors(
    A: tuple[int, ...], B: tuple[int, ...]
) -> list[tuple[str, tuple[int, ...], tuple[int, ...]]]:
  m, k = len(A), len(B)
  res = []
  if k >= 1:
    res.append(("pa", (B[0],) + A, B[1:]))
  if m >= 1:
    res.append(("pb", A[1:], (A[0],) + B))
  if m >= 2:
    A_sa = (A[1], A[0]) + A[2:]
    A_ra = A[1:] + (A[0],)
    A_rra = (A[-1],) + A[:-1]
    res.append(("sa", A_sa, B))
    res.append(("ra", A_ra, B))
    res.append(("rra", A_rra, B))
  if k >= 2:
    B_sb = (B[1], B[0]) + B[2:]
    B_rb = B[1:] + (B[0],)
    B_rrb = (B[-1],) + B[:-1]
    res.append(("sb", A, B_sb))
    res.append(("rb", A, B_rb))
    res.append(("rrb", A, B_rrb))
  if m >= 2 and k >= 2:
    res.append(("ss", A_sa, B_sb))
    res.append(("rr", A_ra, B_rb))
    res.append(("rrr", A_rra, B_rrb))
  return res


def bfs_universe(n: int) -> dict[tuple[tuple[int, ...], tuple[int, ...]], int]:
  """목표 상태 ((1..n), ())에서 전체 (n+1)! 우주 역방향 BFS"""
  goal = (tuple(range(1, n + 1)), ())
  dist = {goal: 0}
  q = collections.deque([goal])
  while q:
    A, B = q.popleft()
    d = dist[(A, B)] + 1
    for _, nA, nB in neighbors(A, B):
      st = (nA, nB)
      if st not in dist:
        dist[st] = d
        q.append(st)
  return dist


# =====================================================================
# 2. N에 무관한 원시 구조 재료 12개 (모두 목표 상태에서 0, O(N) 계산)
# =====================================================================


def f_b_len(A: tuple[int, ...], B: tuple[int, ...], N: int) -> float:
  """스택 B에 머물러 있는 원소 개수"""
  return float(len(B))


def f_a_lin_breaks(A: tuple[int, ...], B: tuple[int, ...], N: int) -> float:
  """스택 A의 선형 인접 역전(a_i > a_{i+1}) 횟수"""
  m = len(A)
  if m <= 1:
    return 0.0
  c = 0
  for i in range(m - 1):
    if A[i] > A[i + 1]:
      c += 1
  return float(c)


def f_a_circ_breaks(A: tuple[int, ...], B: tuple[int, ...], N: int) -> float:
  """스택 A의 원형 순서 깨짐 횟수 (원형 정렬 상태면 0)"""
  m = len(A)
  if m <= 1:
    return 0.0
  c = 1 if A[-1] > A[0] else 0
  for i in range(m - 1):
    if A[i] > A[i + 1]:
      c += 1
  return float(c - 1 if c > 0 else 0)


def f_b_lin_breaks(A: tuple[int, ...], B: tuple[int, ...], N: int) -> float:
  """스택 B의 선형 내림차순 깨짐(b_i < b_{i+1}) 횟수"""
  k = len(B)
  if k <= 1:
    return 0.0
  c = 0
  for i in range(k - 1):
    if B[i] < B[i + 1]:
      c += 1
  return float(c)


def f_b_circ_breaks(A: tuple[int, ...], B: tuple[int, ...], N: int) -> float:
  """스택 B의 원형 내림차순 깨짐 횟수"""
  k = len(B)
  if k <= 1:
    return 0.0
  c = 1 if B[-1] < B[0] else 0
  for i in range(k - 1):
    if B[i] < B[i + 1]:
      c += 1
  return float(c - 1 if c > 0 else 0)


def f_a_min_rot(A: tuple[int, ...], B: tuple[int, ...], N: int) -> float:
  """A의 최솟값을 A의 Top으로 끌어오는 최소 회전 거리"""
  m = len(A)
  if m <= 1:
    return 0.0
  idx = A.index(min(A))
  return float(idx if idx <= m - idx else m - idx)


def f_a_break_rot(A: tuple[int, ...], B: tuple[int, ...], N: int) -> float:
  """A에서 자연스러운 끝-처음 연결을 제외한 '가장 가까운 꼬임'까지의 회전 거리"""
  m = len(A)
  if m <= 1:
    return 0.0
  drops = []
  max_diff = -1
  max_idx = -1
  for i in range(m):
    nxt = A[i + 1] if i + 1 < m else A[0]
    if A[i] > nxt:
      diff = A[i] - nxt
      drops.append(i)
      if diff > max_diff:
        max_diff = diff
        max_idx = i
  if len(drops) <= 1:
    return 0.0
  best = m
  for i in drops:
    if i == max_idx:
      continue
    d = i if i <= m - i else m - i
    if d < best:
      best = d
  return float(best)


def f_b_align_rot(A: tuple[int, ...], B: tuple[int, ...], N: int) -> float:
  """B의 Top 원소가 들어갈 A의 올바른 틈을 A의 Top으로 가져오는 최소 회전 거리"""
  m, k = len(A), len(B)
  if k == 0 or m <= 1:
    return 0.0
  x = B[0]
  min_v = A[0]
  min_i = 0
  succ_v = N + 2
  succ_i = -1
  for i, v in enumerate(A):
    if v < min_v:
      min_v = v
      min_i = i
    if v > x and v < succ_v:
      succ_v = v
      succ_i = i
  target = succ_i if succ_i != -1 else min_i
  return float(target if target <= m - target else m - target)


def f_a_glob_gaps(A: tuple[int, ...], B: tuple[int, ...], N: int) -> float:
  """A에서 전역 순서상 바로 이어지지 않는 인접 쌍 개수"""
  m = len(A)
  if m <= 1:
    return 0.0
  c = 0
  for i in range(m):
    nxt = A[i + 1] if i + 1 < m else A[0]
    expected = A[i] + 1 if A[i] < N else 1
    if nxt != expected:
      c += 1
  return float(c)


def f_b_glob_gaps(A: tuple[int, ...], B: tuple[int, ...], N: int) -> float:
  """B에서 전역 내림차순으로 바로 이어지지 않는 인접 쌍 개수"""
  k = len(B)
  if k <= 1:
    return 0.0
  c = 0
  for i in range(k - 1):
    if B[i + 1] != B[i] - 1:
      c += 1
  return float(c)


def f_a_top_inv(A: tuple[int, ...], B: tuple[int, ...], N: int) -> float:
  """A의 Top 두 원소가 비정상 역전 상태인지 (sa 효용 지표)"""
  m = len(A)
  if m < 2 or A[0] <= A[1]:
    return 0.0
  if m > 2 and A[0] == max(A) and A[1] == min(A):
    return 0.0
  return 1.0


def f_a_non_run(A: tuple[int, ...], B: tuple[int, ...], N: int) -> float:
  """A에서 가장 긴 연속 원형 오름차순 구간에 속하지 못한 원소 수"""
  m = len(A)
  if m <= 1:
    return 0.0
  drops = [i for i in range(m) if A[i] > (A[i + 1] if i + 1 < m else A[0])]
  if len(drops) <= 1:
    return 0.0
  max_run = 0
  r = len(drops)
  for idx in range(r):
    run = (drops[(idx + 1) % r] - drops[idx]) % m
    if run > max_run:
      max_run = run
  return float(m - max_run)


FEATURES = [
    ("b_len", f_b_len),
    ("a_lin_brk", f_a_lin_breaks),
    ("a_circ_brk", f_a_circ_breaks),
    ("b_lin_brk", f_b_lin_breaks),
    ("b_circ_brk", f_b_circ_breaks),
    ("a_min_rot", f_a_min_rot),
    ("a_brk_rot", f_a_break_rot),
    ("b_aln_rot", f_b_align_rot),
    ("a_glob_gap", f_a_glob_gaps),
    ("b_glob_gap", f_b_glob_gaps),
    ("a_top_inv", f_a_top_inv),
    ("a_non_run", f_a_non_run),
]


# =====================================================================
# 3. 순수 파이썬 가우스 소거법 & MDL 파레토 전수 탐색
# =====================================================================


def solve_linear_system(mat: list[list[float]], rhs: list[float]) -> list[float] | None:
  k = len(rhs)
  M = [row[:] + [rhs[i]] for i, row in enumerate(mat)]
  for col in range(k):
    piv = max(range(col, k), key=lambda r: abs(M[r][col]))
    if abs(M[piv][col]) < 1e-10:
      return None
    M[col], M[piv] = M[piv], M[col]
    div = M[col][col]
    for j in range(col, k + 1):
      M[col][j] /= div
    for r in range(k):
      if r != col:
        factor = M[r][col]
        if factor != 0.0:
          for j in range(col, k + 1):
            M[r][j] -= factor * M[col][j]
  return [M[i][k] for i in range(k)]


def discover_pareto_formulas(
    train_data: list[tuple[tuple[int, ...], tuple[int, ...], int, int]],
    max_k: int = 5,
) -> list[tuple[int, tuple[int, ...], list[float], float]]:
  """G_4 ~ G_6 전체 상태에서 Gram 행렬을 1회 구축 후, k=1..max_k 최적 양수 수식 전수 탐색"""
  F = len(FEATURES)
  XtX = [[0.0] * F for _ in range(F)]
  Xty = [0.0] * F
  yty = 0.0
  n_samples = len(train_data)

  for A, B, N, d in train_data:
    vec = [fn(A, B, N) for _, fn in FEATURES]
    y = float(d)
    yty += y * y
    for i in range(F):
      vi = vec[i]
      if vi == 0.0:
        continue
      Xty[i] += vi * y
      row_i = XtX[i]
      for j in range(i, F):
        vj = vec[j]
        if vj != 0.0:
          row_i[j] += vi * vj

  for i in range(F):
    for j in range(i):
      XtX[i][j] = XtX[j][i]

  results = []
  for k in range(1, max_k + 1):
    best_rss = float("inf")
    best_combo: tuple[int, ...] = ()
    best_w: list[float] = []

    for combo in itertools.combinations(range(F), k):
      sub_mat = [[XtX[i][j] for j in combo] for i in combo]
      sub_rhs = [Xty[i] for i in combo]
      w = solve_linear_system(sub_mat, sub_rhs)
      if w is None or any(wi <= 0.05 for wi in w):
        continue
      rss = yty - sum(w[i] * sub_rhs[i] for i in range(k))
      if rss < best_rss:
        best_rss = rss
        best_combo = combo
        best_w = w

    rmse = math.sqrt(max(0.0, best_rss) / n_samples)
    results.append((k, best_combo, best_w, rmse))
  return results


# =====================================================================
# 4. 발명된 수식 E_hat 하나만 보고 푸는 범용 에너지 솔버 (알고리즘 하드코딩 0%)
# =====================================================================


def eval_energy(
    A: tuple[int, ...],
    B: tuple[int, ...],
    N: int,
    funcs: list,
    weights: list[float],
) -> float:
  s = 0.0
  for fn, w in zip(funcs, weights):
    s += w * fn(A, B, N)
  return s


def solve_with_energy(
    start_A: tuple[int, ...],
    combo: tuple[int, ...],
    weights: list[float],
    max_steps: int,
    escape_budget: int = 35,
) -> tuple[bool, int]:
  N = len(start_A)
  goal = (tuple(range(1, N + 1)), ())
  funcs = [FEATURES[i][1] for i in combo]

  cur = (start_A, ())
  if cur == goal:
    return True, 0

  visited = {cur}
  steps = 0
  cur_e = eval_energy(cur[0], cur[1], N, funcs, weights)

  while steps < max_steps:
    best_st = None
    best_e = float("inf")

    for _, nA, nB in neighbors(cur[0], cur[1]):
      st = (nA, nB)
      if st == goal:
        return True, steps + 1
      if st in visited:
        continue
      e = eval_energy(nA, nB, N, funcs, weights)
      if e < best_e:
        best_e = e
        best_st = st

    if best_st is not None and best_e < cur_e - 1e-9:
      cur = best_st
      cur_e = best_e
      visited.add(cur)
      steps += 1
      continue

    # 1스텝 만에 에너지가 안 줄면 짧은 국소 탐색(mini best-first)으로 얕은 턱 탈출
    pq: list[tuple[float, int, int, tuple[tuple[int, ...], tuple[int, ...]]]] = []
    local_parent: dict[
        tuple[tuple[int, ...], tuple[int, ...]],
        tuple[tuple[int, ...], tuple[int, ...]] | None,
    ] = {cur: None}
    tie = 0
    heapq.heappush(pq, (cur_e, 0, tie, cur))
    escaped = None
    expansions = 0

    while pq and expansions < escape_budget:
      _, depth, _, node = heapq.heappop(pq)
      expansions += 1
      for _, nA, nB in neighbors(node[0], node[1]):
        st = (nA, nB)
        if st in local_parent or st in visited:
          continue
        local_parent[st] = node
        if st == goal:
          escaped = (st, 0.0, depth + 1)
          break
        e = eval_energy(nA, nB, N, funcs, weights)
        if e < cur_e - 1e-9:
          escaped = (st, e, depth + 1)
          break
        tie += 1
        heapq.heappush(pq, (e + 0.05 * (depth + 1), depth + 1, tie, st))
      if escaped is not None:
        break

    if escaped is not None:
      target_st, target_e, add_steps = escaped
      if steps + add_steps > max_steps:
        return False, steps
      # 탈출 경로의 중간 상태들도 방문 처리
      trace = target_st
      while trace is not None and trace != cur:
        visited.add(trace)
        trace = local_parent[trace]
      cur = target_st
      cur_e = target_e
      steps += add_steps
      if cur == goal:
        return True, steps
    elif best_st is not None:
      cur = best_st
      cur_e = best_e
      visited.add(cur)
      steps += 1
    else:
      return False, steps

  return False, steps


# =====================================================================
# 5. 메인 실험 실행: G_4~G_6 발명 -> G_7 최적 대비 검증 -> N=20,50,100 실전
# =====================================================================


def main() -> None:
  t0 = time.perf_counter()
  print("=== push_swap 단순 규칙 발명(MDL) + 임의의 N 범용 솔버 실험 ===\n")

  # [1단계] 훈련 우주(G_4~G_6) 및 미지의 정확 검증 우주(G_7) 구축
  print("[1단계] 정확 우주 생성 (훈련: G_4~G_6 | 미지 검증: G_7)")
  train_data = []
  for n in (4, 5, 6):
    ts = time.perf_counter()
    dist = bfs_universe(n)
    for (A, B), d in dist.items():
      train_data.append((A, B, n, d))
    print(f"  G_{n} (훈련): {len(dist):>6,d}개 상태 ({time.perf_counter() - ts:.3f}s)")

  ts = time.perf_counter()
  dist_7 = bfs_universe(7)
  g7_a_only = [(A, d) for (A, B), d in dist_7.items() if len(B) == 0 and d > 0]
  rng = random.Random(42)
  g7_sample = rng.sample(g7_a_only, 200)
  print(
      f"  G_7 (검증): {len(dist_7):>6,d}개 상태 중 A-전용 200개 샘플 추출"
      f" ({time.perf_counter() - ts:.3f}s)"
  )

  # [2단계] 복잡도 제한 파레토 탐색 (항 개수 k = 1 .. 5)
  print("\n[2단계] G_4~G_6 데이터 기반 단순 규칙 자동 발명 (규칙 길이 k = 1..5)")
  ts = time.perf_counter()
  pareto = discover_pareto_formulas(train_data, max_k=5)
  print(f"  전수 탐색 완료 ({time.perf_counter() - ts:.3f}s)\n")

  # 미지의 큰 N 테스트셋 고정 시드 생성
  large_tests = {
      20: [tuple(rng.sample(range(1, 21), 20)) for _ in range(5)],
      50: [tuple(rng.sample(range(1, 51), 50)) for _ in range(3)],
      100: [tuple(rng.sample(range(1, 101), 100)) for _ in range(2)],
  }

  # [3단계] 각 복잡도 k별 수식 출력 + G_7 최적 대비 오차 + N=20, 50, 100 실전 정렬
  print("[3단계] 파레토 프론티어 평가: 규칙 단순함 vs 최적 근접도 & 대용량 N 일반화")
  print("-" * 92)

  for k, combo, w, train_rmse in pareto:
    formula_str = " + ".join(f"{wi:.2f}*{FEATURES[i][0]}" for i, wi in zip(combo, w))
    funcs = [FEATURES[i][1] for i in combo]

    # G_7 예측 RMSE & 실제 솔버 오차(Regret)
    sq_err = 0.0
    g7_solved = 0
    g7_regret_sum = 0
    g7_opt_sum = 0
    for A, opt_d in g7_sample:
      pred = eval_energy(A, (), 7, funcs, w)
      sq_err += (pred - opt_d) ** 2
      ok, steps = solve_with_energy(A, combo, w, max_steps=60, escape_budget=25)
      if ok:
        g7_solved += 1
        g7_regret_sum += steps - opt_d
        g7_opt_sum += opt_d
    g7_rmse = math.sqrt(sq_err / len(g7_sample))
    regret_str = (
        f"+{g7_regret_sum / g7_solved:.2f}스텝 (최적평균 {g7_opt_sum / g7_solved:.1f})"
        if g7_solved > 0
        else "실패"
    )

    # N = 20, 50, 100 실전 테스트
    large_summary = []
    for N, cases in large_tests.items():
      solved = 0
      step_sum = 0
      for perm in cases:
        ok, steps = solve_with_energy(
            perm, combo, w, max_steps=N * 25, escape_budget=35
        )
        if ok:
          solved += 1
          step_sum += steps
      if solved == len(cases):
        large_summary.append(f"N={N}: {step_sum / solved:6.1f}회(성공)")
      elif solved > 0:
        large_summary.append(
            f"N={N}: {step_sum / solved:6.1f}회({solved}/{len(cases)})"
        )
      else:
        large_summary.append(f"N={N}: 실패(0/{len(cases)})")

    print(f"k={k} | 수식: E = {formula_str}")
    print(
        f"    ├─ 정확도  | 훈련RMSE(G4~6): {train_rmse:.3f} | 미지RMSE(G7): {g7_rmse:.3f}"
        f" | G7솔버: {g7_solved/len(g7_sample)*100:5.1f}% ({regret_str})"
    )
    print(f"    └─ 대용량N | " + " | ".join(large_summary))

  print("-" * 92)
  print(f"총 소요 시간: {time.perf_counter() - t0:.2f}초")


if __name__ == "__main__":
  main()