#include "push_swap.h"

void	sa(t_ps *p)
{
	swap(p->a, p->na);
	emit(p, SA);
}

void	sb(t_ps *p)
{
	swap(p->b, p->nb);
	emit(p, SB);
}

void	ss(t_ps *p)
{
	swap(p->a, p->na);
	swap(p->b, p->nb);
	emit(p, SS);
}
