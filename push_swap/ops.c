/* ************************************************************************** */
/*                                                                            */
/*                                                        :::      ::::::::   */
/*   ops.c                                              :+:      :+:    :+:   */
/*                                                    +:+ +:+         +:+     */
/*   By: donkim <marvin@42.fr>                      +#+  +:+       +#+        */
/*                                                +#+#+#+#+#+   +#+           */
/*   Created: 2026/12/16 16:02:25 by donkim            #+#    #+#             */
/*   Updated: 2026/12/16 16:02:25 by donkim           ###   ########.fr       */
/*                                                                            */
/* ************************************************************************** */

#include "push_swap.h"

/* every name is padded to 4 chars, so name number `op` starts at op * 4 */
char	*op_name(int op)
{
	return (&"sa  sb  ss  pa  pb  ra  rb  rr  rra rrb rrr "[op * 4]);
}

int	op_len(int op)
{
	return (2 + (op >= RRA));
}

void	put_name(int fd, int op)
{
	write(fd, op_name(op), op_len(op));
}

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

void	do_op(t_ps *p, int op)
{
	apply(p, op);
	p->cnt[op]++;
	put_name(1, op);
	write(1, "\n", 1);
}
