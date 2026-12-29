/* ************************************************************************** */
/*                                                                            */
/*                                                        :::      ::::::::   */
/*   parse.c                                            :+:      :+:    :+:   */
/*                                                    +:+ +:+         +:+     */
/*   By: sulee2 <sulee2@student.42gyeongsan.kr      +#+  +:+       +#+        */
/*                                                +#+#+#+#+#+   +#+           */
/*   Created: 2026/12/26 15:05:43 by sulee2            #+#    #+#             */
/*   Updated: 2026/12/26 15:05:43 by sulee2           ###   ########.fr       */
/*                                                                            */
/* ************************************************************************** */

#include "push_swap.h"

/*
** Read one int from the string and move *s past it. Return 0 if invalid.
** The loop stops when v > INT_MAX, so v never overflows.
*/
static int	read_int(char **s, int *out)
{
	long long	v;
	int			sign;

	sign = 1;
	if (**s == '-')
		sign = -1;
	if (**s == '-' || **s == '+')
		(*s)++;
	if (**s < '0' || **s > '9')
		return (0);
	v = 0;
	while (**s >= '0' && **s <= '9' && v <= INT_MAX)
		v = v * 10 + *(*s)++ - '0';
	v *= sign;
	*out = v;
	return (v >= INT_MIN && v <= INT_MAX && (!**s || **s == ' '));
}

/* Read one argument (it can have many numbers) into b. Empty -> 0. */
static int	parse_arg(t_ps *p, char *s)
{
	int	before;

	before = p->na;
	while (*s)
	{
		if (*s == ' ')
			s++;
		else if (!read_int(&s, &p->b[p->na++]))
			return (0);
	}
	return (p->na > before);
}

/*
** rank = how many numbers are smaller than me.
** Make ranks (0 ~ n-1) in a from the real values in b.
** Example: b = 30 10 20 -> a = 2 0 1. Return 0 if a value appears twice.
*/
static int	make_ranks(t_ps *p)
{
	int	i;
	int	j;

	i = -1;
	while (++i < p->na)
	{
		p->a[i] = 0;
		j = -1;
		while (++j < p->na)
		{
			if (i != j && p->b[i] == p->b[j])
				return (0);
			p->a[i] += (p->b[j] < p->b[i]);
		}
	}
	return (1);
}

/*
** Read all number arguments (the list ends with NULL) and build stack a.
** Stack b starts empty. Return 0 on failure.
** cap (all chars + 1) is always bigger than the count of numbers.
*/
int	parse(t_ps *p, char **args)
{
	int	i;
	int	cap;

	p->na = 0;
	p->nb = 0;
	i = -1;
	while (++i < NOPS)
		p->cnt[i] = 0;
	cap = 1;
	i = -1;
	while (args[++i])
		cap += str_len(args[i]);
	p->a = malloc(cap * sizeof(int));
	p->b = malloc(cap * sizeof(int));
	if (!p->a || !p->b)
		return (0);
	i = -1;
	while (args[++i])
		if (!parse_arg(p, args[i]))
			return (0);
	return (p->na > 0 && make_ranks(p));
}

/*
** Disorder = share of pairs where the front number is bigger.
** 0 = sorted, 1 = fully reversed.
** There are n(n-1)/2 pairs, so it is 2 * wrong / (n(n-1)).
*/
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
