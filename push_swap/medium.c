/* ************************************************************************** */
/*                                                                            */
/*                                                        :::      ::::::::   */
/*   medium.c                                           :+:      :+:    :+:   */
/*                                                    +:+ +:+         +:+     */
/*   By: sulee2 <sulee2@student.42gyeongsan.kr      +#+  +:+       +#+        */
/*                                                +#+#+#+#+#+   +#+           */
/*   Created: 2026/12/26 15:05:43 by sulee2            #+#    #+#             */
/*   Updated: 2026/12/26 15:05:43 by sulee2           ###   ########.fr       */
/*                                                                            */
/* ************************************************************************** */

#include "push_swap.h"

/*
** Bring b back to a, biggest rank (nb - 1) first.
** If we meet the second biggest (max - 1) on the way, pa it early.
** After pa of max, use sa to fix the order of the two.
*/
static void	pull_back(t_ps *p)
{
	int	max;
	int	op;
	int	held;

	while (p->nb)
	{
		max = p->nb - 1;
		op = RRB;
		if (find(p->b, max) <= p->nb / 2)
			op = RB;
		held = 0;
		while (p->b[0] != max)
		{
			if (!held && p->b[0] == max - 1)
			{
				do_op(p, PA);
				held = 1;
			}
			else
				do_op(p, op);
		}
		do_op(p, PA);
		if (held)
			do_op(p, SA);
	}
}

/*
** Chunk sort, O(n * sqrt(n)): push only ranks <= nb + off to b
** (off is about 1.4 * sqrt(n)). Ranks below nb go to the bottom of b.
** Pushed ranks keep growing, so big numbers end up at both ends of b.
** With 5 numbers or less, simple sort needs fewer ops.
*/
void	chunk_sort(t_ps *p)
{
	int	off;

	if (p->na <= 5)
		return (simple_sort(p));
	off = 0;
	while ((off + 1) * (off + 1) <= p->na)
		off++;
	off = off * 14 / 10;
	while (p->na)
	{
		if (p->a[0] > p->nb + off)
			do_op(p, RA);
		else
		{
			do_op(p, PB);
			if (p->nb > 1 && p->b[0] < p->nb)
			{
				if (p->na && p->a[0] > p->nb + off)
					do_op(p, RR);
				else
					do_op(p, RB);
			}
		}
	}
	pull_back(p);
}
