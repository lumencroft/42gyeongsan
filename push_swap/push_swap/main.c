#include "push_swap.h"

static void	init_ps(t_ps *p)
{
	int	i;

	p->a = NULL;
	p->b = NULL;
	p->na = 0;
	p->nb = 0;
	i = 0;
	while (i < NOPS)
	{
		p->cnt[i] = 0;
		i++;
	}
}

static int	fail(t_ps *p)
{
	free(p->a);
	free(p->b);
	write(2, "Error\n", 6);
	return (1);
}

static int	pick_regime(int strat, double d)
{
	if (strat != AUTO && strat != ADAPTIVE)
		return (strat);
	if (d < 0.2)
		return (SIMPLE);
	if (d < 0.5)
		return (MEDIUM);
	return (COMPLEX);
}

static void	run_sort(t_ps *p, int regime)
{
	if (is_sorted(p))
		return ;
	if (regime == SIMPLE || p->na <= 5)
		simple_sort(p);
	else if (regime == MEDIUM)
		chunk_sort(p);
	else
		quick_sort(p);
}

int	main(int argc, char **argv)
{
	t_ps	p;
	int		strat;
	int		bench;
	int		regime;
	double	d;

	if (argc < 2)
		return (0);
	init_ps(&p);
	strat = AUTO;
	bench = 0;
	if (!parse_flags(argc, argv, &strat, &bench))
		return (fail(&p));
	if (!parse(&p, argc, argv))
		return (fail(&p));
	d = disorder(&p);
	regime = pick_regime(strat, d);
	run_sort(&p, regime);
	if (bench)
		print_bench(&p, strat, regime, d);
	free(p.a);
	free(p.b);
	return (0);
}
