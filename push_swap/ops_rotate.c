#include "push_swap.h"

void	ra(t_ps *p)
{
	rot(p->a, p->na);
	emit(p, RA);
}

void	rb(t_ps *p)
{
	rot(p->b, p->nb);
	emit(p, RB);
}

void	rr(t_ps *p)
{
	rot(p->a, p->na);
	rot(p->b, p->nb);
	emit(p, RR);
}
