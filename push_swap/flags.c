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
	int	v;

	v = 0;
	if (eq(s, "--bench"))
	{
		*bench = 1;
		return (1);
	}
	if (eq(s, "--simple"))
		v = SIMPLE;
	else if (eq(s, "--medium"))
		v = MEDIUM;
	else if (eq(s, "--complex"))
		v = COMPLEX;
	else if (eq(s, "--adaptive"))
		v = ADAPTIVE;
	if (!v || *strat)
		return (0);
	*strat = v;
	return (1);
}

/* an argument starting with `--` is an option, never a number */
int	is_flag(char *s)
{
	return (s[0] == '-' && s[1] == '-');
}

int	parse_flags(int argc, char **argv, int *strat, int *bench)
{
	int	i;

	i = 1;
	while (i < argc)
	{
		if (is_flag(argv[i]) && !set_flag(argv[i], strat, bench))
			return (0);
		i++;
	}
	return (1);
}
