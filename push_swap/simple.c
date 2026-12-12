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

/* 0 to the top, then keep the ascending chain in a and push the rest to b */
static void	push_out_of_order(t_ps *p)
{
	int	n;
	int	last;

	n = p->na;
	last = -1;
	rotate_both(p, offset(target(p, 0), p->na), 0);
	while (n--)
	{
		if (p->a[0] > last)
		{
			last = p->a[0];
			do_op(p, RA);
		}
		else
			do_op(p, PB);
	}
}

/* insert the number of b that costs the fewest operations into a */
static void	insert_cheapest(t_ps *p)
{
	int	i;
	int	best;
	int	min;
	int	c;

	best = 0;
	min = INT_MAX;
	i = 0;
	while (i < p->nb)
	{
		c = cost(offset(target(p, p->b[i]), p->na), offset(i, p->nb));
		if (c < min)
		{
			min = c;
			best = i;
		}
		i++;
	}
	rotate_both(p, offset(target(p, p->b[best]), p->na), offset(best, p->nb));
	do_op(p, PA);
}

/* O(n^2) insertion sort: keep the ascending chain from 0, insert the rest */
void	simple_sort(t_ps *p)
{
	push_out_of_order(p);
	while (p->nb)
		insert_cheapest(p);
	rotate_both(p, offset(target(p, 0), p->na), 0);
}
