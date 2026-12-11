*This project has been created as part of the 42 curriculum by donkim, <login2>.*

# push_swap

## Description

`push_swap` sorts a list of unique integers using two stacks, `a` and `b`, and a
fixed set of operations (`sa sb ss pa pb ra rb rr rra rrb rrr`). It prints the
operations that sort `a` in ascending order, smallest number on top. The goal is
to use as few operations as possible, and to compare algorithms by the number of
operations they generate.

The program embeds four strategies: a simple O(n²) sort, a medium O(n√n) sort,
a complex O(n log n) sort, and an adaptive mode (default) that picks one of them
from the disorder of the input.

## Instructions

```sh
make        # builds ./push_swap
make bonus  # builds ./checker
make clean  # removes object files
make fclean # removes object files and the binaries
make re     # rebuilds from scratch
```

```sh
./push_swap [--simple | --medium | --complex | --adaptive] [--bench] numbers...
```

- The first number is the top of stack `a`.
- Numbers can be separate arguments or space-separated inside one argument.
- At most one strategy flag. Without one, `--adaptive` is used.
- `--bench` prints disorder, strategy, complexity class and operation counts to
  standard error.
- Invalid input (not an integer, out of `int` range, duplicate, unknown flag,
  two strategy flags) prints `Error` to standard error.

```sh
./push_swap 2 1 3 6 5 8
./push_swap --complex "4 67 3 87 23"
ARG="$(shuf -i 0-9999 -n 500 | tr '\n' ' ')"
./push_swap $ARG | wc -l                    # count operations
./push_swap $ARG | ./checker_linux $ARG     # verify with the 42 checker
./push_swap --bench $ARG > /dev/null        # metrics only
```

### Checker (bonus)

`./checker numbers...` reads instructions from standard input, one per line,
applies them to the numbers and prints `OK` if `a` is sorted and `b` is empty,
otherwise `KO`. A bad number, duplicate or instruction (including a last line
without a newline) prints `Error` to standard error.

```sh
./push_swap $ARG | ./checker $ARG
```

## Algorithms

### Preparation

Each value is replaced by its rank (0 to n-1). The order is unchanged, and the
strategies can then work with small consecutive numbers.

**Disorder** is the share of pairs `(i, j)`, `i < j`, with `a[i] > a[j]`. It is
measured before the first operation.

### Simple: cheapest insertion, O(n²)

1. Push to `b` until 3 numbers are left in `a`. A number below the median is
   also rotated to the bottom of `b`, which roughly pre-sorts `b`. Sort the 3.
2. For every number in `b`, count the rotations needed to bring it to the top
   and to bring its successor in `a` to the top. Rotations in the same
   direction are shared (`rr`, `rrr`). Insert the cheapest one with `pa`.
3. Rotate `a` until the smallest number is on top.

- Bound: the cheapest choice never costs more than inserting the top of `b`,
  which is at most `|a| / 2` rotations and one `pa`. The total is at most about
  n²/4 + 4n operations.
- Why: an insertion sort is easy to follow, and on nearly sorted input many
  numbers are already next to their place, so they cost very little.

### Medium: sliding window of ranks, O(n√n)

1. With `nb` elements already in `b`, push the top of `a` if its rank is at most
   `nb + off`, where `off = floor(√n) * 14 / 10`; otherwise `ra`. Ranks below the
   current size of `b` are rotated to the bottom of `b`, so `b` keeps large
   values near both ends. If `a` must rotate too, one `rr` does both.
2. Bring back the maximum of `b` by the shorter direction. If `max - 1` passes by
   first, push it too and fix the pair with one `sa`.

- Push phase: while at least `off + 1` elements remain, each full turn of `a`
  pushes at least `off + 1` of them. That is O(√n) turns of at most n rotations.
- Pull phase: the push rule keeps the current maximum within O(√n) positions of
  where it is needed, so each of the n pulls costs O(√n).
- Total: O(n√n) operations. The factor 1.4 was kept as a tuning constant.

### Complex: three-way quicksort, O(n log n)

Both ends of both stacks are used as four places that can hold a group of
numbers: top of `a`, bottom of `a`, top of `b`, bottom of `b`.

1. A group holds the consecutive ranks `[lo, lo + size)`. Send its large, middle
   and small thirds to the three places other than its own.
2. Sort the three groups in that order, each one onto the top of `a`. The
   largest values are therefore placed first and end up deepest.
3. A group of 3 or fewer is brought to the top of `a` and sorted directly.

When a group is everything in its stack, its bottom is treated as its top, which
saves rotations.

- Bound: a split moves each number once with at most 3 operations, and divides
  the group size by 3. That gives at most `3n * ceil(log3 n)` operations plus a
  linear amount for the small groups.
- Why: ranks are consecutive, so the two pivots are simple arithmetic and the
  split is always balanced. There is no bad input.

### Adaptive (default)

| Disorder            | Strategy used | Class      |
|---------------------|---------------|------------|
| `d < 0.2`           | Simple        | O(n²)      |
| `0.2 <= d < 0.5`    | Medium        | O(n√n)     |
| `d >= 0.5`          | Complex       | O(n log n) |

The thresholds are the regimes required by the subject. At low disorder most
numbers are already near their neighbours, which suits the insertion method. In
the middle range the window method moves elements in groups. At high disorder
the quicksort guarantees the O(n log n) bound. An already sorted input produces
no operations.

Inputs of 5 numbers or fewer are sorted with the simple method in every mode:
at that size every method is constant time, and this one needs the fewest
operations.

### Space

All strategies use the two stack arrays, allocated once from the argument length.
The quicksort adds a recursion of depth `ceil(log3 n)`; the others need only a
few variables. Space is O(n) for ordinary input.

The classes above count **Push_swap operations**, as the subject requires. CPU
time is higher: each operation shifts an array, and the simple method also
searches for the cheapest insertion.

### Measured operation counts

Highest count seen over random inputs: 10,000 lists of 100 numbers and 1,000
lists of 500 numbers.

| Strategy  | n = 100 | n = 500 |
|-----------|---------|---------|
| Simple    | 665     | 4949    |
| Medium    | 596     | 4831    |
| Complex   | 693     | 4477    |
| Adaptive  | 693     | 4831    |

## Project layout

| File       | Content                                          |
|------------|--------------------------------------------------|
| `main.c`   | program flow and strategy selection              |
| `flags.c`  | command-line flags                               |
| `parse.c`  | number parsing and input errors                  |
| `stack.c`  | ranks, sorted test, disorder                     |
| `moves.c`  | array moves: swap, rotate, push                  |
| `ops.c`    | `do_op`: apply, count and print one operation    |
| `simple.c` | cheapest insertion sort                          |
| `medium.c` | sliding window sort                              |
| `complex.c`| three-way quicksort                              |
| `sort_utils.c` | rotation helpers, sorting 3 numbers          |
| `bench.c`  | `--bench` report                                 |
| `checker_bonus.c` | bonus checker                             |

## Contributions

<!-- Fill in what each of you really did. Remove this comment before submitting. -->

- `<login1>`: TODO
- `<login2>`: TODO

## Resources

- [Big O notation](https://en.wikipedia.org/wiki/Big_O_notation)
- [Inversion (disorder measure)](https://en.wikipedia.org/wiki/Inversion_(discrete_mathematics))
- [Insertion sort](https://en.wikipedia.org/wiki/Insertion_sort)
- [Bucket sort](https://en.wikipedia.org/wiki/Bucket_sort)
- [Quicksort](https://en.wikipedia.org/wiki/Quicksort)
- Cormen, Leiserson, Rivest, Stein, *Introduction to Algorithms*, chapter 7
  (quicksort)

### Use of AI

Claude (Anthropic) was used for the following tasks:

- finding build errors caused by mismatched file and function names;
- merging the eleven operation functions into `do_op` (`ops.c`, `moves.c`);
- adding the `rr` merge in the medium strategy (`medium.c`);
- designing and writing the current simple and complex strategies (`simple.c`,
  `complex.c`, `sort_utils.c`);
- writing the bonus checker (`checker_bonus.c`);
- writing temporary test scripts to check sorting and count operations;
- drafting this README, including the complexity arguments.

<!-- Add any other AI use of your own, for example while writing the first version. -->
