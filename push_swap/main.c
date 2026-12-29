/* ************************************************************************** */
/*                                                                            */
/*                                                        :::      ::::::::   */
/*   main.c                                             :+:      :+:    :+:   */
/*                                                    +:+ +:+         +:+     */
/*   By: sulee2 <sulee2@student.42gyeongsan.kr      +#+  +:+       +#+        */
/*                                                +#+#+#+#+#+   +#+           */
/*   Created: 2026/12/26 15:05:43 by sulee2            #+#    #+#             */
/*   Updated: 2026/12/26 15:05:43 by sulee2           ###   ########.fr       */
/*                                                                            */
/* ************************************************************************** */

#include "push_swap.h"

/* Read one option. Return 0 if it is not an option or a 2nd strategy. */
static int	set_flag(char *s, int *strat, int *bench)
{
	if (str_eq(s, "--bench"))
	{
		*bench = 1;
		return (1);
	}
	if (*strat)
		return (0);
	if (str_eq(s, "--simple"))
		*strat = SIMPLE;
	else if (str_eq(s, "--medium"))
		*strat = MEDIUM;
	else if (str_eq(s, "--complex"))
		*strat = COMPLEX;
	else if (str_eq(s, "--adaptive"))
		*strat = ADAPTIVE;
	return (*strat != 0);
}

/* Read all options. Return where the numbers start. Default: adaptive. */
static char	**parse_flags(char **argv, int *strat, int *bench)
{
	*strat = 0;
	*bench = 0;
	argv++;
	while (*argv && set_flag(*argv, strat, bench))
		argv++;
	if (!*strat)
		*strat = ADAPTIVE;
	return (argv);
}

/* Parsing failed: free memory and print "Error" to stderr. */
static int	fail(t_ps *p)
{
	free(p->a);
	free(p->b);
	put_str(2, "Error\n");
	return (1);
}

/*
** Pick a strategy and sort. Return the level used.
** adaptive: go up one level at disorder 0.2, and one more at 0.5.
** d == 0 means already sorted, so do nothing.
*/
static int	run_sort(t_ps *p, int strat, double d)
{
	int	regime;

	regime = strat;
	if (strat == ADAPTIVE)
		regime = SIMPLE + (d >= 0.2) + (d >= 0.5);
	if (d > 0)
	{
		if (regime == SIMPLE)
			simple_sort(p);
		else if (regime == MEDIUM)
			chunk_sort(p);
		else
			quick_sort(p);
	}
	return (regime);
}

/* Main flow: options -> numbers -> disorder -> sort -> stats. */
int	main(int argc, char **argv)
{
	t_ps	p;
	int		strat;
	int		bench;
	int		regime;
	double	d;

	if (argc < 2)
		return (0);
	if (!parse(&p, parse_flags(argv, &strat, &bench)))
		return (fail(&p));
	d = disorder(&p);
	regime = run_sort(&p, strat, d);
	if (bench)
		print_bench(&p, strat, regime, d);
	free(p.a);
	free(p.b);
	return (0);
}
