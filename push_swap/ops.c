/* ************************************************************************** */
/*                                                                            */
/*                                                        :::      ::::::::   */
/*   ops.c                                              :+:      :+:    :+:   */
/*                                                    +:+ +:+         +:+     */
/*   By: sulee2 <sulee2@student.42gyeongsan.kr      +#+  +:+       +#+        */
/*                                                +#+#+#+#+#+   +#+           */
/*   Created: 2026/12/26 15:05:43 by sulee2            #+#    #+#             */
/*   Updated: 2026/12/26 15:05:43 by sulee2           ###   ########.fr       */
/*                                                                            */
/* ************************************************************************** */

#include "push_swap.h"

/* Swap the top two numbers of a stack of size n (sa, sb). */
static void	swap(int *s, int n)
{
	int	t;

	if (n < 2)
		return ;
	t = s[0];
	s[0] = s[1];
	s[1] = t;
}

/* Top goes to bottom (ra, rb): swap neighbors, from top to bottom. */
static void	rot(int *s, int n)
{
	int	i;

	i = -1;
	while (++i < n - 1)
		swap(s + i, 2);
}

/* Bottom goes to top (rra, rrb): swap neighbors, from bottom to top. */
static void	rrot(int *s, int n)
{
	while (--n > 0)
		swap(s + n - 1, 2);
}

/* Move the top of "from" to the top of "to" (pa, pb). */
static void	push(int *from, int *nf, int *to, int *nt)
{
	if (!*nf)
		return ;
	rrot(to, ++(*nt));
	to[0] = from[0];
	rot(from, (*nf)--);
}

/* Run op without printing. ss, rr, rrr work on both stacks. */
void	apply(t_ps *p, int op)
{
	if (op == SA || op == SS)
		swap(p->a, p->na);
	if (op == SB || op == SS)
		swap(p->b, p->nb);
	if (op == PA)
		push(p->b, &p->nb, p->a, &p->na);
	if (op == PB)
		push(p->a, &p->na, p->b, &p->nb);
	if (op == RA || op == RR)
		rot(p->a, p->na);
	if (op == RB || op == RR)
		rot(p->b, p->nb);
	if (op == RRA || op == RRR)
		rrot(p->a, p->na);
	if (op == RRB || op == RRR)
		rrot(p->b, p->nb);
}
