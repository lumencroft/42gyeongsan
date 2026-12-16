/* ************************************************************************** */
/*                                                                            */
/*                                                        :::      ::::::::   */
/*   flags.c                                            :+:      :+:    :+:   */
/*                                                    +:+ +:+         +:+     */
/*   By: donkim <marvin@42.fr>                      +#+  +:+       +#+        */
/*                                                +#+#+#+#+#+   +#+           */
/*   Created: 2026/12/16 16:02:25 by donkim            #+#    #+#             */
/*   Updated: 2026/12/16 16:02:25 by donkim           ###   ########.fr       */
/*                                                                            */
/* ************************************************************************** */

#include "push_swap.h"

static int	eq(char *a, char *b)
{
	while (*a && *a == *b)
	{
		a++;
		b++;
	}
	return (*a == *b);
}

static int	set_flag(char *s, int *strat, int *bench)
{
	if (eq(s, "--bench"))
	{
		*bench = 1;
		return (1);
	}
	if (*strat)
		return (0);
	if (eq(s, "--simple"))
		*strat = SIMPLE;
	else if (eq(s, "--medium"))
		*strat = MEDIUM;
	else if (eq(s, "--complex"))
		*strat = COMPLEX;
	else if (eq(s, "--adaptive"))
		*strat = ADAPTIVE;
	return (*strat != 0);
}

/* flags come first; returns the index of the first number */
int	parse_flags(int argc, char **argv, int *strat, int *bench)
{
	int	i;

	*strat = 0;
	*bench = 0;
	i = 1;
	while (i < argc && set_flag(argv[i], strat, bench))
		i++;
	if (!*strat)
		*strat = ADAPTIVE;
	return (i);
}
