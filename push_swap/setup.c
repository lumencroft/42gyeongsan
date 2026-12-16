/* ************************************************************************** */
/*                                                                            */
/*                                                        :::      ::::::::   */
/*   setup.c                                            :+:      :+:    :+:   */
/*                                                    +:+ +:+         +:+     */
/*   By: donkim <marvin@42.fr>                      +#+  +:+       +#+        */
/*                                                +#+#+#+#+#+   +#+           */
/*   Created: 2026/12/16 16:02:26 by donkim            #+#    #+#             */
/*   Updated: 2026/12/16 16:02:26 by donkim           ###   ########.fr       */
/*                                                                            */
/* ************************************************************************** */

#include "push_swap.h"

/* append v to b and update the ranks (0..n-1) in a; 0 on a duplicate */
static int	add_ranks(t_ps *p, int v)
{
	int	j;

	p->b[p->na] = v;
	p->a[p->na] = 0;
	j = -1;
	while (++j < p->na)
	{
		if (p->b[j] == v)
			return (0);
		p->a[p->na] += (p->b[j] < v);
		p->a[j] += (p->b[j] > v);
	}
	p->na++;
	return (1);
}

static int	read_int(char **s, int *out)
{
	long long	v;
	int			sign;
	int			digits;

	v = 0;
	sign = 1;
	digits = 0;
	if (**s == '-')
		sign = -1;
	if (**s == '-' || **s == '+')
		(*s)++;
	while (**s >= '0' && **s <= '9')
	{
		v = v * 10 + (**s - '0');
		(*s)++;
		digits++;
		if (v * sign > INT_MAX || v * sign < INT_MIN)
			return (0);
	}
	if (!digits || (**s && **s != ' '))
		return (0);
	*out = (int)(v * sign);
	return (1);
}

static int	parse_arg(t_ps *p, char *s)
{
	int	before;
	int	v;

	before = p->na;
	while (*s)
	{
		while (*s == ' ')
			s++;
		if (!*s)
			break ;
		if (!read_int(&s, &v) || !add_ranks(p, v))
			return (0);
	}
	return (p->na != before);
}

int	parse(t_ps *p, int argc, char **argv, int start)
{
	int	i;
	int	j;
	int	cap;

	p->na = 0;
	p->nb = 0;
	i = -1;
	while (++i < NOPS)
		p->cnt[i] = 0;
	cap = 1;
	i = start - 1;
	while (++i < argc)
	{
		j = -1;
		while (argv[i][++j])
			cap++;
	}
	p->a = malloc(cap * sizeof(int));
	p->b = malloc(cap * sizeof(int));
	if (!p->a || !p->b)
		return (0);
	while (start < argc)
		if (!parse_arg(p, argv[start++]))
			return (0);
	return (p->na > 0);
}

/* share of the pairs i < j with a[i] > a[j]: 0 = sorted, 1 = reversed */
double	disorder(t_ps *p)
{
	int	wrong;
	int	i;
	int	j;

	if (p->na < 2)
		return (0);
	wrong = 0;
	i = -1;
	while (++i < p->na)
	{
		j = i;
		while (++j < p->na)
			wrong += (p->a[i] > p->a[j]);
	}
	return (2.0 * wrong / (p->na * (p->na - 1.0)));
}
