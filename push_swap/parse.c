#include "push_swap.h"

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

static int	count_cap(int argc, char **argv)
{
	int	i;
	int	j;
	int	cap;

	cap = 1;
	i = 1;
	while (i < argc)
	{
		j = 0;
		while (argv[i][j])
		{
			j++;
			cap++;
		}
		i++;
	}
	return (cap);
}

static int	parse_arg(t_ps *p, char *s)
{
	int	before;

	before = p->na;
	while (*s)
	{
		while (*s == ' ')
			s++;
		if (!*s)
			break ;
		if (!read_int(&s, &p->a[p->na]))
			return (0);
		p->na++;
	}
	return (p->na != before);
}

int	parse(t_ps *p, int argc, char **argv)
{
	int	i;
	int	cap;

	cap = count_cap(argc, argv);
	p->a = malloc(cap * sizeof(int));
	p->b = malloc(cap * sizeof(int));
	if (!p->a || !p->b)
		return (0);
	i = 1;
	while (i < argc)
	{
		if (!is_flag(argv[i]) && !parse_arg(p, argv[i]))
			return (0);
		i++;
	}
	return (to_rank(p));
}
