#include "push_swap.h"

/* rotations that bring index i of n numbers to the top (negative: reverse) */
int	offset(int i, int n)
{
	if (i > n / 2)
		i -= n;
	return (i);
}

static int	dist(int x)
{
	if (x < 0)
		x = -x;
	return (x);
}

/* ops for x rotations of a and y of b: one rr / rrr counts for both */
int	cost(int x, int y)
{
	return ((dist(x) + dist(y) + dist(x - y)) / 2);
}

void	repeat(t_ps *p, int op, int times)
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
