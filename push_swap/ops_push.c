#include "push_swap.h"

void	pa(t_ps *p)
{
	push(p->b, &p->nb, p->a, &p->na);
	emit(p, PA);
}

void	pb(t_ps *p)
{
	push(p->a, &p->na, p->b, &p->nb);
	emit(p, PB);
}
