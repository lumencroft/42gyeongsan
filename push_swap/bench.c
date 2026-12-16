/* ************************************************************************** */
/*                                                                            */
/*                                                        :::      ::::::::   */
/*   bench.c                                            :+:      :+:    :+:   */
/*                                                    +:+ +:+         +:+     */
/*   By: donkim <marvin@42.fr>                      +#+  +:+       +#+        */
/*                                                +#+#+#+#+#+   +#+           */
/*   Created: 2026/12/16 16:02:26 by donkim            #+#    #+#             */
/*   Updated: 2026/12/16 16:02:26 by donkim           ###   ########.fr       */
/*                                                                            */
/* ************************************************************************** */

#include "push_swap.h"

static void	err_str(char *s)
{
	while (*s)
	{
		write(2, s, 1);
		s++;
	}
}

static void	err_num(int n)
{
	char	c;

	if (n > 9)
		err_num(n / 10);
	c = '0' + n % 10;
	write(2, &c, 1);
}

static void	print_strategy(int strat, int regime)
{
	err_str("[bench] strategy: ");
	if (strat == SIMPLE)
		err_str("Simple");
	else if (strat == MEDIUM)
		err_str("Medium");
	else if (strat == COMPLEX)
		err_str("Complex");
	else
		err_str("Adaptive");
	if (regime == SIMPLE)
		err_str(" / O(n^2)\n");
	else if (regime == MEDIUM)
		err_str(" / O(n√n)\n");
	else
		err_str(" / O(n log n)\n");
}

static void	print_ops(t_ps *p)
{
	int	i;

	i = 0;
	while (i < NOPS)
	{
		if (i == SA || i == RA)
			err_str("[bench] ");
		put_name(2, i);
		err_str(": ");
		err_num(p->cnt[i]);
		if (i == PB || i == RRR)
			err_str("\n");
		else
			err_str(" ");
		i++;
	}
}

void	print_bench(t_ps *p, int strat, int regime, double d)
{
	int	pm;
	int	total;
	int	i;

	pm = (int)(d * 10000 + 0.5);
	total = 0;
	i = 0;
	while (i < NOPS)
	{
		total += p->cnt[i];
		i++;
	}
	err_str("[bench] disorder: ");
	err_num(pm / 100);
	err_str(".");
	err_num(pm % 100 / 10);
	err_num(pm % 10);
	err_str("%\n");
	print_strategy(strat, regime);
	err_str("[bench] total_ops: ");
	err_num(total);
	err_str("\n");
	print_ops(p);
}
