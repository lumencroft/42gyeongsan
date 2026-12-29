/* ************************************************************************** */
/*                                                                            */
/*                                                        :::      ::::::::   */
/*   complex.c                                          :+:      :+:    :+:   */
/*                                                    +:+ +:+         +:+     */
/*   By: sulee2 <sulee2@student.42gyeongsan.kr      +#+  +:+       +#+        */
/*                                                +#+#+#+#+#+   +#+           */
/*   Created: 2026/12/26 15:05:43 by sulee2            #+#    #+#             */
/*   Updated: 2026/12/26 15:05:43 by sulee2           ###   ########.fr       */
/*                                                                            */
/* ************************************************************************** */

#include "push_swap.h"

/* The next number to take from place loc. */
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

/*
** Move one number from place "from" to place "to" (up to 3 ops).
** From a bottom: rra/rrb. Change stack: pb/pa. To a bottom: ra/rb.
*/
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

/*
** Split group s into big, middle, small (part[0], [1], [2]) and send
** them to the 3 places where s is not: k + (k >= s.loc) skips s.loc.
*/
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

/*
** Sort group s and put it on top of a (recursive).
** If s is the whole stack, treat it as a top group (saves rotates).
** 3 or less: bring to the top of a and sort (TOP_A -> TOP_A does nothing).
** 4 or more: split in 3. Do the big group first, so it lies deepest.
*/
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
		while (i++ < s.size)
			move(p, s.loc, TOP_A);
		sort_top(p, s.size);
	}
	else
	{
		split(p, s, part);
		quick(p, part[0]);
		quick(p, part[1]);
		quick(p, part[2]);
	}
}

/*
** 3-way quick sort, O(n log n): start with all of a as one group.
** With 5 numbers or less, simple sort needs fewer ops.
*/
void	quick_sort(t_ps *p)
{
	t_seg	all;

	if (p->na <= 5)
		return (simple_sort(p));
	all.loc = TOP_A;
	all.lo = 0;
	all.size = p->na;
	quick(p, all);
}
