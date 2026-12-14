#include "push_swap.h"

/* index in a of the number with rank x */
static int	find(t_ps *p, int x)
{
	int	i;

	i = 0;
	while (p->a[i] != x)
		i++;
	return (i);
}

/* up to 5 numbers: send 0, 1, ... to b until 3 are left, sort 3, take back */
void	small_sort(t_ps *p)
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
