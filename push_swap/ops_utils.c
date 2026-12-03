#include "push_swap.h"

void	print_op(t_ps *p, int op)
{
	const char	*s;
	int			len;
	int			off;

	s = "sa\nsb\nss\npa\npb\nra\nrb\nrr\nrra\nrrb\nrrr\n";
	len = 3;
	off = op * 3;
	if (op >= RRA)
	{
		len = 4;
		off = 24 + (op - RRA) * 4;
	}
	p->cnt[op]++;
	write(1, s + off, len);
}

void	swap(int *s, int n)
{
	int	t;

	if (n < 2)
		return ;
	t = s[0];
	s[0] = s[1];
	s[1] = t;
}

void	rot(int *s, int n)
{
	int	t;
	int	i;

	if (n < 2)
		return ;
	t = s[0];
	i = 0;
	while (i < n - 1)
	{
		s[i] = s[i + 1];
		i++;
	}
	s[n - 1] = t;
}

void	rrot(int *s, int n)
{
	int	t;
	int	i;

	if (n < 2)
		return ;
	t = s[n - 1];
	i = n - 1;
	while (i > 0)
	{
		s[i] = s[i - 1];
		i--;
	}
	s[0] = t;
}

void	push(int *from, int *nf, int *to, int *nt)
{
	int	x;
	int	i;

	if (!*nf)
		return ;
	x = from[0];
	i = 0;
	while (i < *nf - 1)
	{
		from[i] = from[i + 1];
		i++;
	}
	(*nf)--;
	i = *nt;
	while (i > 0)
	{
		to[i] = to[i - 1];
		i--;
	}
	to[0] = x;
	(*nt)++;
}
