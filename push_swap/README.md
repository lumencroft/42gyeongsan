*This project has been created as part of the 42 curriculum by donkim, sulee2.*

# push_swap

## 설명 (Description)

두 개의 스택 `a`, `b`와 정해진 11개 명령어만으로 정수들을 정렬하는 프로그램입니다.
`a`가 오름차순(가장 작은 수가 맨 위)이 되는 명령어 목록을 출력하며, 적게 쓸수록 좋습니다.

**스택**은 접시를 쌓듯 맨 위에서만 넣고 빼는 자료구조로, 나중에 넣은 것이 먼저 나옵니다(LIFO).
이 과제에서는 회전 명령으로 맨 위와 맨 아래의 수도 서로 옮길 수 있습니다.
처음에는 모든 수가 `a`에 있고 `b`는 비어 있습니다.

- `sa` `sb` `ss`: 맨 위 두 수 맞바꾸기
- `pa` `pb`: 맨 위 수를 다른 스택으로 옮기기
- `ra` `rb` `rr`: 맨 위 수를 맨 아래로
- `rra` `rrb` `rrr`: 맨 아래 수를 맨 위로

## 사용법 (Instructions)

```sh
make          # push_swap 빌드 (clean, fclean, re 지원)
make bonus    # checker 빌드
./push_swap [--simple | --medium | --complex | --adaptive] [--bench] 숫자...
```

- 첫 번째 숫자가 `a`의 맨 위입니다. `"3 1 2"`처럼 한 인자에 묶어도 됩니다.
- 옵션은 숫자 앞에 씁니다. 전략은 하나만 고를 수 있고 기본값은 `--adaptive`입니다.
- `--bench`는 무질서도, 전략, 복잡도, 명령어 개수를 표준 에러에 출력합니다.
- 잘못된 입력(정수 아님, `int` 범위 밖, 중복, 잘못된 옵션)은 `Error`를 출력합니다.

```sh
ARG="4 67 3 87 23"
./push_swap $ARG
./push_swap $ARG | ./checker $ARG    # OK / KO
```

## 파일 구조

| 파일 | 역할 |
|------|------|
| `main.c` | 옵션 읽기, 전략 선택, 전체 흐름 |
| `parse.c` | 숫자 읽기와 검사, 순위 계산, 무질서도 |
| `ops.c` | 11개 명령어의 동작 |
| `utils.c` | 문자열 도우미, 명령어 실행과 출력 |
| `simple.c` `medium.c` `complex.c` | 정렬 전략 |
| `bench.c` | `--bench` 출력 |
| `checker_bonus.c` | 보너스 checker |

스택은 배열이며 **0번 칸이 맨 위**입니다. 입력값은 먼저 **순위**(0 ~ n-1)로 바꿉니다
(`30 10 20` → `2 0 1`). 정렬 함수는 순위만 다루므로 "다음에 올 수"를 바로 알 수 있습니다.

## 알고리즘

복잡도는 과제 기준대로 **출력하는 명령어 개수**로 셉니다.

### simple: 선택 정렬, O(n²)

가장 작은 수부터 가까운 방향으로 돌려 `b`로 보내고, 3개가 남으면 직접 정렬한 뒤 모두
되돌립니다. 수 하나에 회전이 최대 `|a| / 2`번이라 전체는 약 n²/4 + 2n 이하입니다.
가장 단순하고 작은 입력에 강해서 골랐습니다(3개 최대 2번, 5개 최대 10번).

### medium: 청크 정렬, O(n√n)

1. 순위가 `nb + off` 이하인 수만 `b`로 보냅니다(`off` ≈ 1.4√n, 계수는 실험값).
   그중 작은 쪽은 `b`의 아래로 돌려, 큰 수가 `b`의 위·아래 끝에 모이게 합니다.
2. 가장 큰 수부터 `a`로 되돌립니다. 가는 길에 그 다음 수를 만나면 먼저 옮기고 `sa` 합니다.

보낼 때는 `a`를 O(√n)바퀴 돌고(한 바퀴 n번 이하), 되돌릴 때는 다음 최댓값이 O(√n)번
회전 안에 있어 전체가 O(n√n)입니다.

### complex: 3분할 퀵 정렬, O(n log n)

`a`의 위·아래, `b`의 위·아래 네 곳을 모두 사용합니다. 묶음을 큰/중간/작은 셋으로 나눠
나머지 세 곳에 보내고, 큰 묶음부터 재귀하며, 3개 이하면 직접 정렬합니다. 나눌 때 수 하나당
명령어가 최대 3개이고 크기가 1/3이 되므로 약 `3n·log₃n`입니다. 순위가 연속이라 항상
균등하게 나뉘어 최악의 입력이 따로 없습니다.

### adaptive (기본값)

| 무질서도 `d` | 전략 | 복잡도 |
|--------------|------|--------|
| `d < 0.2` | simple | O(n²) |
| `0.2 <= d < 0.5` | medium | O(n√n) |
| `d >= 0.5` | complex | O(n log n) |

- 무질서도는 앞이 뒤보다 큰 쌍의 비율입니다. 0이면 이미 정렬된 것이라 명령어가 없습니다.
- 경계값 0.2와 0.5, 구간별 복잡도는 과제에서 정한 것입니다.
- medium과 complex는 5개 이하일 때 준비 작업이 더 비싸서, 안에서 simple 방식으로 정렬합니다.
- `d < 0.2`라도 n이 크면 medium이 더 적게 쓰는 경우가 많지만, 이 구간은 O(n²) 방식 중
  단순한 선택 정렬을 사용합니다.

**공간 복잡도**: 두 배열을 한 번만 할당해 O(n)입니다. complex는 깊이 약 log₃n의 재귀를
더 씁니다.

### 측정 결과 (무작위 입력의 최대 명령어 수)

| 전략 | n = 100 (1000회) | n = 500 (100회) |
|------|------------------|-----------------|
| simple | 1724 | 34241 |
| medium | 582 | 4806 |
| complex | 689 | 4473 |
| adaptive | 689 | 4745 |

## 기여

- `donkim`: 정렬 알고리즘(simple, medium, complex, adaptive)을 주로 담당했습니다.
- `sulee2`: 인자 파싱과 예외 처리(입력 검사, `Error` 출력)를 담당했습니다.
- 두 사람은 서로의 코드를 공유하고 토론하며 작업했습니다.

## 참고 자료 (Resources)

- [Big O notation](https://en.wikipedia.org/wiki/Big_O_notation)
- [Inversion (무질서도)](https://en.wikipedia.org/wiki/Inversion_(discrete_mathematics))
- [Selection sort](https://en.wikipedia.org/wiki/Selection_sort)
- [Bucket sort](https://en.wikipedia.org/wiki/Bucket_sort)
- [Quicksort](https://en.wikipedia.org/wiki/Quicksort)

### AI 사용

Claude (Anthropic)를 다음 작업에 사용했습니다.

- **디버깅**: 파일·함수 이름 불일치와 Makefile에서 생긴 빌드 오류 수정
- **코드 수정**: 순위 계산(`parse.c`)과 전략 선택(`main.c`) 단순화, `--simple`을 선택
  정렬로 교체, 파일 병합과 함수 단순화, 5개 이하 입력 처리(`medium.c`, `complex.c`) 추가
- **주석**: 함수별 설명 작성, 영어 번역과 정리
- **테스트**: 정렬 결과, 명령어 수, 수정 전후 출력 비교
- **문서**: README 작성과 정리
