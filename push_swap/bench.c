/* ************************************************************************** */
/*                                                                            */
/*                                                        :::      ::::::::   */
/*   bench.c                                            :+:      :+:    :+:   */
/*                                                    +:+ +:+         +:+     */
/*   By: sulee2 <sulee2@student.42gyeongsan.kr      +#+  +:+       +#+        */
/*                                                +#+#+#+#+#+   +#+           */
/*   Created: 2026/12/26 15:05:43 by sulee2            #+#    #+#             */
/*   Updated: 2026/12/26 15:05:43 by sulee2           ###   ########.fr       */
/*                                                                            */
/* ************************************************************************** */

#include "push_swap.h"

/* Print a number (0 or more) to stderr, first digit first. */
static void	err_num(int n)
{
	char	c;

	if (n > 9)
		err_num(n / 10);
	c = '0' + n % 10;
	write(2, &c, 1);
}

/* Strategy name, and the complexity of the level run_sort returned. */
static void	print_strategy(int strat, int regime)
{
	put_str(2, "[bench] strategy: ");
	if (strat == SIMPLE)
		put_str(2, "Simple");
	else if (strat == MEDIUM)
		put_str(2, "Medium");
	else if (strat == COMPLEX)
		put_str(2, "Complex");
	else
		put_str(2, "Adaptive");
	if (regime == SIMPLE)
		put_str(2, " / O(n^2)\n");
	else if (regime == MEDIUM)
		put_str(2, " / O(n√n)\n");
	else
		put_str(2, " / O(n log n)\n");
}

/* Count of each op, on two lines (sa ~ pb, ra ~ rrr). */
static void	print_ops(t_ps *p)
{
	int	i;

	i = -1;
	while (++i < NOPS)
	{
		if (i == SA || i == RA)
			put_str(2, "[bench] ");
		put_str(2, op_name(i));
		put_str(2, ": ");
		err_num(p->cnt[i]);
		if (i == PB || i == RRR)
			put_str(2, "\n");
		else
			put_str(2, " ");
	}
}

/* --bench: disorder (%), strategy, total ops, and each op count. */
void	print_bench(t_ps *p, int strat, int regime, double d)
{
	int	pm;
	int	total;
	int	i;

	pm = (int)(d * 10000 + 0.5);
	total = 0;
	i = -1;
	while (++i < NOPS)
		total += p->cnt[i];
	put_str(2, "[bench] disorder: ");
	err_num(pm / 100);
	put_str(2, ".");
	err_num(pm % 100 / 10);
	err_num(pm % 10);
	put_str(2, "%\n");
	print_strategy(strat, regime);
	put_str(2, "[bench] total_ops: ");
	err_num(total);
	put_str(2, "\n");
	print_ops(p);
}
