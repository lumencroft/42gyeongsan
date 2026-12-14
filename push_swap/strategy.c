#include "push_swap.h"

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

int	pick_regime(int strat, double d)
{
	if (strat != AUTO && strat != ADAPTIVE)
		return (strat);
	if (d < 0.2)
		return (SIMPLE);
	if (d < 0.5)
		return (MEDIUM);
	return (COMPLEX);
}

/* tiny inputs go to small_sort, unless a strategy flag forces another one */
void	run_sort(t_ps *p, int strat, int regime)
{
	if (is_sorted(p))
		return ;
	if (p->na <= 5 && (strat == AUTO || strat == ADAPTIVE))
		small_sort(p);
	else if (regime == SIMPLE)
		simple_sort(p);
	else if (regime == MEDIUM)
		chunk_sort(p);
	else
		quick_sort(p);
}
