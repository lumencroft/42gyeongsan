#include "push_swap.h"

void	rra(t_ps *p)
{
	rrot(p->a, p->na);
	emit(p, RRA);
}

void	rrb(t_ps *p)
{
	rrot(p->b, p->nb);
	emit(p, RRB);
}

void	rrr(t_ps *p)
{
	rrot(p->a, p->na);
	rrot(p->b, p->nb);
	emit(p, RRR);
}
