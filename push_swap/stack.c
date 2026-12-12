#include "push_swap.h"

/* rank = how many numbers are smaller; -1 if a[i] has a duplicate */
static int	rank_of(t_ps *p, int i)
{
	int	j;
	int	r;

	j = 0;
	r = 0;
	while (j < p->na)
	{
		if (p->a[j] < p->a[i])
			r++;
		else if (p->a[j] == p->a[i] && j != i)
			return (-1);
		j++;
	}
	return (r);
}

/* a[i] -> rank (0..n-1), built in the unused b; returns 0 on a duplicate */
int	to_rank(t_ps *p)
{
	int	i;
	int	r;

	i = 0;
	while (i < p->na)
	{
		r = rank_of(p, i);
		if (r < 0)
			return (0);
		p->b[i] = r;
		i++;
	}
	i = 0;
	while (i < p->na)
	{
		p->a[i] = p->b[i];
		i++;
	}
	return (1);
}

int	is_sorted(t_ps *p)
{
	int	i;

	i = 0;
	while (i + 1 < p->na)
	{
		if (p->a[i] > p->a[i + 1])
			return (0);
		i++;
	}
	return (1);
}

double	disorder(t_ps *p)
{
	long	wrong;
	long	total;
	int		i;
	int		j;

	wrong = 0;
	total = 0;
	i = 0;
	while (i < p->na)
	{
		j = i + 1;
		while (j < p->na)
		{
			total++;
			if (p->a[i] > p->a[j])
				wrong++;
			j++;
		}
		i++;
	}
	if (!total)
		return (0);
	return ((double)wrong / total);
}
