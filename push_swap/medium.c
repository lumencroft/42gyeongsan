/* ************************************************************************** */
/*                                                                            */
/*                                                        :::      ::::::::   */
/*   medium.c                                           :+:      :+:    :+:   */
/*                                                    +:+ +:+         +:+     */
/*   By: donkim <marvin@42.fr>                      +#+  +:+       +#+        */
/*                                                +#+#+#+#+#+   +#+           */
/*   Created: 2026/12/16 16:02:25 by donkim            #+#    #+#             */
/*   Updated: 2026/12/16 16:02:25 by donkim           ###   ########.fr       */
/*                                                                            */
/* ************************************************************************** */

#include "push_swap.h"

static int	find_max(int *s, int n)
{
	int	i;
	int	best;

	best = 0;
	i = 1;
	while (i < n)
	{
		if (s[i] > s[best])
			best = i;
		i++;
	}
	return (best);
}

/* pull the maximum first; grab max - 1 on the way and fix it with sa */
static void	pull_chunks(t_ps *p)
{
	int	pos;
	int	max_val;
	int	swapped;
	int	up;

	while (p->nb)
	{
		pos = find_max(p->b, p->nb);
		max_val = p->b[pos];
		up = (pos <= p->nb / 2);
		swapped = 0;
		while (p->b[0] != max_val)
		{
			if (!swapped && p->b[0] == max_val - 1 && ++swapped)
				do_op(p, PA);
			else if (up)
				do_op(p, RB);
			else
				do_op(p, RRB);
		}
		do_op(p, PA);
		if (swapped)
			do_op(p, SA);
	}
}

/* O(n*sqrt(n)): push a sliding window of ranks to b (rr = ra + rb) */
void	chunk_sort(t_ps *p)
{
	int	r;
	int	off;

	r = 0;
	while ((r + 1) * (r + 1) <= p->na)
		r++;
	off = r * 14 / 10;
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
	pull_chunks(p);
}
