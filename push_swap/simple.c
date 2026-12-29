/* ************************************************************************** */
/*                                                                            */
/*                                                        :::      ::::::::   */
/*   simple.c                                           :+:      :+:    :+:   */
/*                                                    +:+ +:+         +:+     */
/*   By: sulee2 <sulee2@student.42gyeongsan.kr      +#+  +:+       +#+        */
/*                                                +#+#+#+#+#+   +#+           */
/*   Created: 2026/12/26 15:05:43 by sulee2            #+#    #+#             */
/*   Updated: 2026/12/26 15:05:43 by sulee2           ###   ########.fr       */
/*                                                                            */
/* ************************************************************************** */

#include "push_swap.h"

/* Position of "rank" in stack s (0 = top). */
int	find(int *s, int rank)
{
	int	i;

	i = 0;
	while (s[i] != rank)
		i++;
	return (i);
}

/*
** Sort only the top n (3 or less) of a. Do not touch the numbers below.
** If a has only 3 numbers, one ra or rra puts the biggest one last.
*/
void	sort_top(t_ps *p, int n)
{
	if (n == 3 && p->a[0] > p->a[1] && p->a[0] > p->a[2])
	{
		if (p->na == 3)
			do_op(p, RA);
		else
			do_op(p, SA);
	}
	if (n == 3 && p->a[1] > p->a[0] && p->a[1] > p->a[2])
	{
		if (p->na == 3)
			do_op(p, RRA);
		else
		{
			do_op(p, RA);
			do_op(p, SA);
			do_op(p, RRA);
		}
	}
	if (n >= 2 && p->a[0] > p->a[1])
		do_op(p, SA);
}

/*
** Selection sort, O(n^2).
** Send the smallest number to b first, rotating the shorter way.
** When 3 are left, sort them with sort_top, then bring all of b back.
** nb (count in b) is also the next smallest rank.
*/
void	simple_sort(t_ps *p)
{
	int	op;

	while (p->na > 3)
	{
		op = RRA;
		if (find(p->a, p->nb) <= p->na / 2)
			op = RA;
		while (p->a[0] != p->nb)
			do_op(p, op);
		do_op(p, PB);
	}
	sort_top(p, p->na);
	while (p->nb)
		do_op(p, PA);
}
