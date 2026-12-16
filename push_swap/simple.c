/* ************************************************************************** */
/*                                                                            */
/*                                                        :::      ::::::::   */
/*   simple.c                                           :+:      :+:    :+:   */
/*                                                    +:+ +:+         +:+     */
/*   By: donkim <marvin@42.fr>                      +#+  +:+       +#+        */
/*                                                +#+#+#+#+#+   +#+           */
/*   Created: 2026/12/16 16:02:25 by donkim            #+#    #+#             */
/*   Updated: 2026/12/16 16:02:25 by donkim           ###   ########.fr       */
/*                                                                            */
/* ************************************************************************** */

#include "push_swap.h"

static	void	repeat(t_ps *p, int op, int times)
{
	while (times-- > 0)
		do_op(p, op);
}

/* sort the top n (3 or fewer) numbers of a */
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

/* index in a of the number with rank x */
static int	find(t_ps *p, int x)
{
	int	i;

	i = 0;
	while (p->a[i] != x)
		i++;
	return (i);
}

/* O(n^2) selection sort: send 0, 1, ... to b, sort the last 3, take back */
void	simple_sort(t_ps *p)
{
	int	i;

	while (p->na > 3)
	{
		i = find(p, p->nb);
		if (i <= p->na / 2)
			repeat(p, RA, i);
		else
			repeat(p, RRA, p->na - i);
		do_op(p, PB);
	}
	sort_top(p, p->na);
	repeat(p, PA, p->nb);
}
