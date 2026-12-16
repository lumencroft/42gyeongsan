/* ************************************************************************** */
/*                                                                            */
/*                                                        :::      ::::::::   */
/*   main.c                                             :+:      :+:    :+:   */
/*                                                    +:+ +:+         +:+     */
/*   By: donkim <marvin@42.fr>                      +#+  +:+       +#+        */
/*                                                +#+#+#+#+#+   +#+           */
/*   Created: 2026/12/16 16:02:26 by donkim            #+#    #+#             */
/*   Updated: 2026/12/16 16:02:26 by donkim           ###   ########.fr       */
/*                                                                            */
/* ************************************************************************** */

#include "push_swap.h"

static int	fail(t_ps *p)
{
	free(p->a);
	free(p->b);
	write(2, "Error\n", 6);
	return (1);
}

static int	pick_regime(int strat, double d)
{
	if (strat != ADAPTIVE)
		return (strat);
	if (d < 0.2)
		return (SIMPLE);
	if (d < 0.5)
		return (MEDIUM);
	return (COMPLEX);
}

static void	run_sort(t_ps *p, int strat, int regime)
{
	if (regime == SIMPLE || (p->na <= 5 && strat == ADAPTIVE))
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
	if (!parse(&p, argc, argv, parse_flags(argc, argv, &strat, &bench)))
		return (fail(&p));
	d = disorder(&p);
	regime = pick_regime(strat, d);
	if (d > 0)
		run_sort(&p, strat, regime);
	if (bench)
		print_bench(&p, strat, regime, d);
	free(p.a);
	free(p.b);
	return (0);
}
