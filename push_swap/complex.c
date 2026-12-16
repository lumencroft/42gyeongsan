/* ************************************************************************** */
/*                                                                            */
/*                                                        :::      ::::::::   */
/*   complex.c                                          :+:      :+:    :+:   */
/*                                                    +:+ +:+         +:+     */
/*   By: donkim <marvin@42.fr>                      +#+  +:+       +#+        */
/*                                                +#+#+#+#+#+   +#+           */
/*   Created: 2026/12/16 16:02:25 by donkim            #+#    #+#             */
/*   Updated: 2026/12/16 16:02:25 by donkim           ###   ########.fr       */
/*                                                                            */
/* ************************************************************************** */

#include "push_swap.h"

/* the next number of the group that sits at this end */
static int	peek(t_ps *p, int loc)
{
	if (loc == TOP_A)
		return (p->a[0]);
	if (loc == BOT_A)
		return (p->a[p->na - 1]);
	if (loc == TOP_B)
		return (p->b[0]);
	return (p->b[p->nb - 1]);
}

/* move one number from one end to another */
static void	move(t_ps *p, int from, int to)
{
	if (from == BOT_A)
		do_op(p, RRA);
	if (from == BOT_B)
		do_op(p, RRB);
	if (from <= BOT_A && to >= TOP_B)
		do_op(p, PB);
	if (from >= TOP_B && to <= BOT_A)
		do_op(p, PA);
	if (to == BOT_A && p->na > 1)
		do_op(p, RA);
	if (to == BOT_B && p->nb > 1)
		do_op(p, RB);
}

/* send the large, middle and small third of s to the other three ends */
static void	split(t_ps *p, t_seg s, t_seg *part)
{
	int	i;
	int	k;

	k = -1;
	while (++k < 3)
	{
		part[k].loc = k + (k >= s.loc);
		part[k].size = 0;
	}
	i = 0;
	while (i++ < s.size)
	{
		k = 2 - (peek(p, s.loc) - s.lo) * 3 / s.size;
		move(p, s.loc, part[k].loc);
		part[k].size++;
	}
	part[0].lo = s.lo + s.size - part[0].size;
	part[1].lo = part[0].lo - part[1].size;
	part[2].lo = s.lo;
}

/* put the ranks [lo, lo + size) of s, sorted, on top of a */
static void	quick(t_ps *p, t_seg s)
{
	t_seg	part[3];
	int		i;

	if (s.loc == BOT_A && p->na == s.size)
		s.loc = TOP_A;
	if (s.loc == BOT_B && p->nb == s.size)
		s.loc = TOP_B;
	if (s.size <= 3)
	{
		i = 0;
		while (s.loc != TOP_A && i++ < s.size)
			move(p, s.loc, TOP_A);
		sort_top(p, s.size);
		return ;
	}
	split(p, s, part);
	quick(p, part[0]);
	quick(p, part[1]);
	quick(p, part[2]);
}

/* O(n log n) quicksort in three parts, using both ends of both stacks */
void	quick_sort(t_ps *p)
{
	t_seg	all;

	all.loc = TOP_A;
	all.lo = 0;
	all.size = p->na;
	quick(p, all);
}
