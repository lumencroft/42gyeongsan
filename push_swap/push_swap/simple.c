#include "push_swap.h"

/* index in a of the number that comes right after x, going around */
static int	target(t_ps *p, int x)
{
	int	n;
	int	j;
	int	best;

	n = p->na + p->nb;
	best = 0;
	j = 1;
	while (j < p->na)
	{
		if ((p->a[j] - x + n) % n < (p->a[best] - x + n) % n)
			best = j;
		j++;
	}
	return (best);
}

/* index of the number in b that is the cheapest to insert into a */
static int	cheapest(t_ps *p)
{
	int	i;
	int	best;
	int	min;
	int	x;
	int	y;

	i = 0;
	best = 0;
	min = INT_MAX;
	while (i < p->nb)
	{
		y = offset(i, p->nb);
		if (cost(0, y) < min)
		{
			x = offset(target(p, p->b[i]), p->na);
			if (cost(x, y) < min)
			{
				min = cost(x, y);
				best = i;
			}
		}
		i++;
	}
	return (best);
}

/* rotate a by x and b by y: together first (rr / rrr), then the rest */
static void	rotate_both(t_ps *p, int x, int y)
{
	while (x > 0 && y > 0)
	{
		do_op(p, RR);
		x--;
		y--;
	}
	while (x < 0 && y < 0)
	{
		do_op(p, RRR);
		x++;
		y++;
	}
	repeat(p, RA, x);
	repeat(p, RRA, -x);
	repeat(p, RB, y);
	repeat(p, RRB, -y);
}

/* O(n^2) insertion sort: keep 3 in a, insert the others one by one */
void	simple_sort(t_ps *p)
{
	int	i;

	while (p->na > 3)
	{
		do_op(p, PB);
		if (p->nb > 1 && p->b[0] < (p->na + p->nb) / 2)
			do_op(p, RB);
	}
	sort_top(p, p->na);
	while (p->nb)
	{
		i = cheapest(p);
		rotate_both(p, offset(target(p, p->b[i]), p->na), offset(i, p->nb));
		do_op(p, PA);
	}
	rotate_both(p, offset(target(p, 0), p->na), 0);
}
