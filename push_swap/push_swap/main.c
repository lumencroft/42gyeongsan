#include "push_swap.h"

static void	pr(char *s)
{
	while (*s)
		write(2, s++, 1);
}

static void	num(int n)
{
	char	c;

	if (n > 9)
		num(n / 10);
	c = '0' + n % 10;
	write(2, &c, 1);
}

static int	eq(char *a, char *b)
{
	while (*a && *a == *b)
	{
		a++;
		b++;
	}
	return (*a == *b);
}

/* "--"로 시작하는 인자 처리. 잘못된 플래그나 전략 중복은 0 */
static int	set_flag(char *s, int *strat, int *bench)
{
	int	v = 0;

	if (eq(s, "--bench"))
		return (*bench = 1);
	if (eq(s, "--simple"))
		v = SIMPLE;
	else if (eq(s, "--medium"))
		v = MEDIUM;
	else if (eq(s, "--complex"))
		v = COMPLEX;
	else if (eq(s, "--adaptive"))
		v = ADAPTIVE;
	if (!v || *strat)
		return (0);
	*strat = v;
	return (1);
}

static void	print_bench(t_ps *p, int strat, int regime, double d)
{
	char	*nm[NOPS] = {"sa", "sb", "ss", "pa", "pb", "ra", "rb", "rr",
		"rra", "rrb", "rrr"};
	int		total = 0;
	int		i;
	int		pm = (int)(d * 10000 + 0.5);

	for (i = 0; i < NOPS; i++)
		total += p->cnt[i];
	pr("[bench] disorder: ");
	num(pm / 100);
	pr(".");
	num(pm % 100 / 10);
	num(pm % 10);
	pr("%\n[bench] strategy: ");
	pr(strat == SIMPLE ? "Simple" : strat == MEDIUM ? "Medium"
		: strat == COMPLEX ? "Complex" : "Adaptive");
	pr(regime == SIMPLE ? " / O(n^2)\n" : regime == MEDIUM
		? " / O(n√n)\n" : " / O(n log n)\n");
	pr("[bench] total_ops: ");
	num(total);
	pr("\n");
	for (i = 0; i < NOPS; i++)
	{
		if (i == SA || i == RA)
			pr("[bench] ");
		pr(nm[i]);
		pr(": ");
		num(p->cnt[i]);
		pr(i == PB || i == RRR ? "\n" : " ");
	}
}

static int	fail(t_ps *p)
{
	free(p->a);
	free(p->b);
	write(2, "Error\n", 6);
	return (1);
}

int	main(int argc, char **argv)
{
	t_ps	p = {0};
	int		strat = AUTO;
	int		bench = 0;
	int		regime;
	int		i;
	double	d;

	if (argc < 2)
		return (0);
	for (i = 1; i < argc; i++)
		if (argv[i][0] == '-' && argv[i][1] == '-'
			&& !set_flag(argv[i], &strat, &bench))
			return (fail(&p));
	if (!parse(&p, argc, argv))
		return (fail(&p));
	d = disorder(&p);
	regime = strat;
	if (strat == AUTO || strat == ADAPTIVE)
		regime = d < 0.2 ? SIMPLE : d < 0.5 ? MEDIUM : COMPLEX;
	if (!is_sorted(&p))
	{
		if (regime == SIMPLE)
			simple_sort(&p);
		else if (regime == MEDIUM)
			chunk_sort(&p);
		else
			radix_sort(&p);
	}
	if (bench)
		print_bench(&p, strat, regime, d);
	free(p.a);
	free(p.b);
	return (0);
}
