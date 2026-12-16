*This project has been created as part of the 42 curriculum by donkim, sulee2.*

# push_swap

## 설명 (Description)

`push_swap`은 중복 없는 정수들을 두 개의 스택 `a`, `b`와 정해진 명령어만으로
정렬하는 프로그램입니다. `a`를 오름차순(가장 작은 수가 맨 위)으로 만드는 명령어
목록을 출력하며, 명령어를 적게 쓰는 것이 목표입니다.

| 명령어 | 동작 |
|--------|------|
| `sa` `sb` `ss` | 맨 위 두 수를 맞바꿉니다 (`ss`는 둘 다) |
| `pa` `pb` | 한 스택의 맨 위 수를 다른 스택의 맨 위로 옮깁니다 |
| `ra` `rb` `rr` | 맨 위 수를 맨 아래로 보냅니다 (`rr`은 둘 다) |
| `rra` `rrb` `rrr` | 맨 아래 수를 맨 위로 올립니다 (`rrr`은 둘 다) |

## 사용법 (Instructions)

```sh
make        # push_swap 빌드
make bonus  # checker 빌드
make clean  # 오브젝트 파일 삭제
make fclean # 오브젝트 파일과 실행 파일 삭제
make re     # 다시 빌드
```

```sh
./push_swap [--simple | --medium | --complex | --adaptive] [--bench] 숫자...
```

- 옵션은 숫자보다 앞에 씁니다. 전략 옵션은 하나만 쓸 수 있고, 없으면 `--adaptive`입니다.
- 첫 번째 숫자가 `a`의 맨 위입니다.
- 숫자는 인자 하나에 하나씩 주거나, 한 인자에 공백으로 묶어 줄 수 있습니다.
- `--bench`는 무질서도, 전략, 시간 복잡도, 명령어 개수를 표준 에러로 출력합니다.
- 정수가 아닌 값, `int` 범위 밖의 값, 중복, 잘못된 옵션은 표준 에러에 `Error`를 출력합니다.

```sh
./push_swap 2 1 3 6 5 8
./push_swap --complex "4 67 3 87 23"
ARG="$(shuf -i 0-9999 -n 500 | tr '\n' ' ')"
./push_swap $ARG | wc -l                    # 명령어 개수
./push_swap $ARG | ./checker_linux $ARG     # 42 체커로 검사
./push_swap --bench $ARG > /dev/null        # 통계만 확인
```

### 체커 (보너스)

`./checker 숫자...`는 표준 입력에서 명령어를 한 줄씩 읽어 적용합니다. `a`가 정렬되어
있고 `b`가 비어 있으면 `OK`, 아니면 `KO`를 출력합니다. 잘못된 숫자나 명령어(마지막
줄에 개행이 없는 경우 포함)는 표준 에러에 `Error`를 출력합니다.

```sh
./push_swap $ARG | ./checker $ARG
```

## 코드 실행 흐름

`./push_swap 30 10 20`처럼 실행했을 때, 코드가 지나가는 순서대로 설명합니다.

```text
main                      main.c
├─ parse_flags            flags.c    옵션 읽기
├─ parse                  setup.c    숫자 읽기, 검사, 순위 계산
│   └─ parse_arg → read_int, add_ranks
├─ disorder               setup.c    무질서도 계산
├─ pick_regime            main.c     전략 결정
├─ run_sort               main.c     정렬 실행
│   ├─ simple_sort        simple.c
│   ├─ chunk_sort         medium.c
│   └─ quick_sort         complex.c
│       └─ do_op → apply  ops.c → moves.c   (모든 명령어가 거치는 길)
├─ print_bench            bench.c    --bench일 때만
└─ free
```

### 0. 공통 정의: `push_swap.h`

모든 `.c` 파일이 포함하는 헤더입니다.

- `t_ps`: 두 스택 배열 `a`, `b`, 각 크기 `na`, `nb`, 명령어별 사용 횟수 `cnt`
- `e_op`(명령어), `e_mode`(전략), `e_end`와 `t_seg`(complex 정렬용)

스택은 배열이고 **0번 칸이 맨 위**입니다.

### 1. 시작: `main` (`main.c`)

인자가 없으면 아무것도 출력하지 않고 끝납니다. 인자가 있으면 `parse_flags`로 옵션을
읽고, 그 반환값(첫 번째 숫자의 위치)을 `parse`에 넘깁니다.

### 2. 옵션 읽기: `parse_flags` (`flags.c`)

`set_flag`가 앞쪽 인자부터 `eq`(문자열 비교)로 확인해서 `strat`과 `bench`를 채웁니다.
옵션이 아닌 인자를 만나면 멈춥니다. 전략 옵션이 두 번 나오면 두 번째에서 멈추고,
그 인자는 다음 단계에서 숫자로 읽히다가 `Error`가 됩니다.

### 3. 숫자 읽기: `parse` (`setup.c`)

1. `na`, `nb`, `cnt`를 0으로 초기화합니다.
2. 인자 글자 수를 기준으로 `a`, `b`를 `malloc`합니다.
3. 인자마다 `parse_arg`가 공백을 건너뛰며 수를 하나씩 꺼냅니다.
   - `read_int`: 문자열을 정수로 바꾸고, 형식과 `int` 범위를 검사합니다.
   - `add_ranks`: 원래 값은 `b`에 두고, `a`에는 **순위(0 ~ n-1)**를 만듭니다. 새 수를
     앞의 수들과 비교해 양쪽 순위를 갱신하며, 중복도 여기서 걸립니다.

| 읽은 수 | `b` (원래 값) | `a` (순위) |
|---------|---------------|------------|
| 30      | 30            | 0          |
| 10      | 30 10         | 1 0        |
| 20      | 30 10 20      | 2 0 1      |

읽기가 끝나면 `a`에는 순위가 완성되어 있고, `nb = 0`이므로 `b`는 빈 스택으로
다룹니다. 실패하면 `main.c`의 `fail`이 메모리를 해제하고 `Error`를 출력합니다.

### 4. 무질서도: `disorder` (`setup.c`)

`i < j`인데 `a[i] > a[j]`인 쌍의 비율입니다. 0이면 정렬된 상태, 1이면 역순입니다.
`2 0 1`은 세 쌍 중 두 쌍이 뒤집혀 있어 약 0.67입니다.

### 5. 전략 선택: `pick_regime`, `run_sort` (`main.c`)

- `pick_regime`: 전략 옵션을 줬으면 그대로, adaptive면 무질서도로 고릅니다.
- 무질서도가 0이면 `run_sort`를 부르지 않습니다. 이미 정렬된 입력은 출력이 없습니다.
- `run_sort`: 정해진 전략의 함수를 부릅니다. adaptive이고 5개 이하면 무질서도와
  상관없이 `simple_sort`를 씁니다. 예시 입력이 이 경우입니다.

### 6. 명령어 실행: `do_op` (`ops.c`, `moves.c`)

세 정렬 모두 배열을 직접 바꾸지 않고 `do_op`를 부릅니다.

1. `apply`가 명령어에 맞춰 `moves.c`의 `swap`, `rot`, `rrot`, `push`를 실행합니다.
2. `cnt`의 해당 칸을 1 올립니다.
3. `put_name`(내부에서 `op_name`, `op_len` 사용)으로 명령어를 표준 출력에 씁니다.

### 7-A. `simple_sort` (`simple.c`): 선택 정렬

1. `a`에 3개가 넘게 있는 동안, `find`로 다음으로 작은 순위(`nb`)의 위치를 찾습니다.
2. `repeat`로 가까운 방향(`ra` 또는 `rra`)으로 돌려 맨 위로 올리고 `pb`합니다.
3. 남은 3개 이하는 `sort_top`이 직접 정렬합니다.
4. `b`의 수를 `pa`로 모두 되돌립니다. 큰 수부터 나오므로 그대로 정렬됩니다.

예시 `2 0 1`은 3개이므로 바로 `sort_top`으로 가고, `ra` 한 번으로 `0 1 2`가 됩니다.

### 7-B. `chunk_sort` (`medium.c`): 순위 구간 정렬

1. **밀어내기**: `off = floor(√n) * 14 / 10`을 구합니다. `a`의 맨 위 순위가
   `nb + off` 이하면 `pb`, 크면 `ra`를 합니다.
2. `pb`한 수의 순위가 `nb`보다 작으면 `b`의 맨 아래로 보냅니다(`rb`). `a`도 돌려야
   하면 `rr` 하나로 처리합니다. 큰 값이 `b`의 위아래 양 끝에 모입니다.
3. **꺼내기**: `pull_chunks`가 `find_max`로 `b`의 최댓값을 찾아 가까운 방향으로
   돌립니다. 가는 길에 `max - 1`이 먼저 나오면 함께 `pa`하고 마지막에 `sa`로
   순서를 바로잡습니다.

### 7-C. `quick_sort` (`complex.c`): 3분할 퀵 정렬

`a`의 위·아래, `b`의 위·아래 네 곳을 모두 수를 모아 두는 자리로 씁니다.

1. `quick_sort`가 전체를 하나의 그룹(`t_seg`: 위치 `loc`, 최소 순위 `lo`, 크기
   `size`)으로 만들어 `quick`에 넘깁니다.
2. 그룹이 그 스택의 전부이면 아래쪽을 위쪽으로 보고 처리해 회전을 아낍니다.
3. 3개 이하면 `move`로 `a`의 맨 위에 가져와 `sort_top`으로 정렬합니다.
4. 더 크면 `split`이 `peek`로 수를 확인하고 `move`로 큰·중간·작은 그룹을 나머지
   세 자리로 보냅니다.
5. `quick`을 큰 → 중간 → 작은 그룹 순서로 재귀 호출합니다. 큰 수가 먼저 놓여 가장
   깊이 들어갑니다.

### 8. 마무리: `print_bench` (`bench.c`)

`--bench`를 줬으면 무질서도, 전략, 전체 명령어 수, 명령어별 횟수를 표준 에러에
출력합니다. 마지막으로 `a`, `b`를 `free`하고 종료합니다.

### 보너스: `checker` (`checker_bonus.c`)

`setup.c`, `moves.c`, `ops.c`를 함께 사용합니다.

1. `parse`로 숫자를 읽습니다.
2. `run`이 `read_op`로 한 줄씩 읽고, `find_op`로 명령어를 확인한 뒤 `apply`합니다.
   `do_op`가 아니라 `apply`를 쓰므로 명령어를 다시 출력하지 않습니다.
3. `b`가 비어 있고 `disorder`가 0이면 `OK`, 아니면 `KO`를 출력합니다.

## 알고리즘 선택과 복잡도

복잡도는 과제 기준에 따라 **명령어 개수**로 계산합니다. 실제 CPU 시간은 회전 한 번에
배열 전체를 밀기 때문에 이보다 더 걸립니다.

### simple: O(n²)

- 수 하나를 보낼 때 회전은 최대 `|a| / 2`번이라 전체는 약 n²/4 + 2n 이하입니다.
- 코드가 가장 단순하고 작은 입력에서 명령어가 적어 골랐습니다. 5개 이하는 최대
  10번입니다(4개는 6번, 3개는 2번, 모든 순열로 확인).

### medium: O(n√n)

- 밀어내기: `off + 1`개 이상 남아 있으면 `a`를 한 바퀴 돌 때마다 최소 `off + 1`개가
  `b`로 갑니다. 따라서 O(√n)바퀴이고, 한 바퀴는 최대 n번 회전입니다.
- 꺼내기: 현재 최댓값은 필요한 위치에서 O(√n) 안에 있어, n번 꺼내는 비용이 각각
  O(√n)입니다.
- 계수 1.4는 실험으로 정했습니다.

### complex: O(n log n)

- 나눌 때 수 하나당 명령어는 최대 3개이고 그룹 크기는 1/3이 됩니다. 따라서
  `3n * ceil(log3 n)`에 작은 그룹용 선형 개수를 더한 정도가 상한입니다.
- 순위가 연속이라 기준값을 산수로 정할 수 있고 항상 균형 있게 나뉩니다. 최악의
  입력이 따로 없습니다.

### adaptive (기본값)

| 무질서도 `d`     | 전략    | 복잡도     |
|------------------|---------|------------|
| `d < 0.2`        | simple  | O(n²)      |
| `0.2 <= d < 0.5` | medium  | O(n√n)     |
| `d >= 0.5`       | complex | O(n log n) |

- 구간 값 0.2와 0.5는 과제에서 정한 값입니다.
- n이 크면 0.2 아래에서도 medium이 명령어를 덜 쓰지만, 이 구간은 O(n²) 방식 중 코드가
  단순한 선택 정렬을 사용합니다.
- 무작위 입력의 무질서도는 약 0.5이므로 큰 무작위 입력에는 medium이나 complex가
  쓰입니다.

### 공간 복잡도

두 스택 배열을 처음에 한 번만 할당합니다. complex는 여기에 깊이 `ceil(log3 n)`의
재귀를 더 씁니다. 전체 공간은 O(n)입니다.

## 측정 결과

무작위 입력에서 가장 많았던 명령어 수입니다 (n=100은 1000회, n=500은 100회 측정).

| 전략     | n = 100 | n = 500 |
|----------|---------|---------|
| simple   | 1746    | 35023   |
| medium   | 592     | 4827    |
| complex  | 690     | 4470    |
| adaptive | 690     | 4781    |

## 기여

- `donkim`: 정렬 알고리즘을 주로 맡았습니다. simple, medium, complex 전략과 무질서도에
  따라 전략을 고르는 adaptive를 담당했습니다.
- `sulee2`: 알고리즘 외의 부분, 특히 인자 파싱과 예외 처리(입력 검사, `Error` 출력)를
  담당했습니다.
- 두 사람은 서로의 코드를 공유하고 토론하며 작업했습니다.

## 참고 자료 (Resources)

- [Big O notation](https://en.wikipedia.org/wiki/Big_O_notation)
- [Inversion (무질서도)](https://en.wikipedia.org/wiki/Inversion_(discrete_mathematics))
- [Selection sort](https://en.wikipedia.org/wiki/Selection_sort)
- [Bucket sort](https://en.wikipedia.org/wiki/Bucket_sort)
- [Quicksort](https://en.wikipedia.org/wiki/Quicksort)
- Cormen, Leiserson, Rivest, Stein, *Introduction to Algorithms*, 7장 (퀵 정렬)

### AI 사용

Claude (Anthropic)를 다음 작업에 사용했습니다.

- **디버깅**: 파일·함수 이름 불일치, clang의 `op_name` 오류, Makefile의 없는 파일
  (`sort_utils.c`) 항목으로 생긴 빌드 오류 수정
- **코드 수정**: 순위 계산을 `add_ranks`로 단순화, 전략 선택 코드(`strategy.c`)를
  `main.c`와 `setup.c`로 통합, 초기화를 `parse`로 이동, `--simple`을 삽입 정렬에서
  선택 정렬로 교체
- **테스트**: 정렬 결과, 명령어 수, 수정 전후 출력 비교용 임시 스크립트 작성
- **문서**: README 작성·정리·번역 (실행 흐름과 복잡도 설명 포함)