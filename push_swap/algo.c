#include "push_swap.h"

static int	find(int *s, int n, int want_max)
{
	int	i;
	int	best;

	i = 1;
	best = 0;
	while (i < n)
	{
		if (want_max && s[i] > s[best])
			best = i;
		else if (!want_max && s[i] < s[best])
			best = i;
		i++;
	}
	return (best);
}

/* 1단계: O(n^2) 선택 정렬 (5개 이하 구간 최적화 포함) */
void	simple_sort(t_ps *p)
{
	int	pos;

	while (p->na > 3 && !is_sorted(p))
	{
		pos = find(p->a, p->na, 0);
		if (pos <= p->na / 2)
			while (pos--)
				ra(p);
		else
			while (pos++ < p->na)
				rra(p);
		pb(p);
	}
	if (p->na == 3 && p->a[0] > p->a[1] && p->a[0] > p->a[2])
		ra(p);
	else if (p->na == 3 && p->a[1] > p->a[0] && p->a[1] > p->a[2])
		rra(p);
	if (p->na >= 2 && p->a[0] > p->a[1])
		sa(p);
	while (p->nb)
		pa(p);
}

/* b에서 최댓값을 올리는 회전 도중 2순위(max_val - 1) 가로채기 회수 */
static void	pull_chunks(t_ps *p)
{
	int	pos;
	int	max_val;
	int	swapped;
	int	up;

	while (p->nb)
	{
		pos = find(p->b, p->nb, 1);
		max_val = p->b[pos];
		up = (pos <= p->nb / 2);
		swapped = 0;
		while (p->b[0] != max_val)
		{
			if (!swapped && p->b[0] == max_val - 1 && ++swapped)
				pa(p);
			else if (up)
				rb(p);
			else
				rrb(p);
		}
		pa(p);
		if (swapped)
			sa(p);
	}
}

/* 2단계: O(n√n) 청크 정렬 */
void	chunk_sort(t_ps *p)
{
	int	r;
	int	off;
	int	i;

	r = 0;
	i = 0;
	while ((r + 1) * (r + 1) <= p->na)
		r++;
	off = r * 14 / 10;
	while (p->na)
	{
		if (p->a[0] <= i + off)
		{
			pb(p);
			if (p->b[0] <= i && p->nb > 1)
				rb(p);
			i++;
		}
		else
			ra(p);
	}
	pull_chunks(p);
}

/* 3단계: O(n log n) 기수 정렬 */
void	radix_sort(t_ps *p)
{
	int	n;
	int	bits;
	int	bit;
	int	i;

	n = p->na;
	bits = 0;
	while ((n - 1) >> bits)
		bits++;
	bit = 0;
	while (bit < bits && !is_sorted(p))
	{
		i = -1;
		while (++i < n)
		{
			if ((p->a[0] >> bit) & 1)
				ra(p);
			else
				pb(p);
		}
		while (p->nb)
			pa(p);
		bit++;
	}
}