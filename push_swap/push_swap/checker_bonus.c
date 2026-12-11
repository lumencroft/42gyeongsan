#include "push_swap.h"

/* the code of the instruction `line`, or -1 if there is no such one */
static int	find_op(char *line, int len)
{
	char	*names;
	int		op;
	int		i;

	names = "sa  sb  ss  pa  pb  ra  rb  rr  rra rrb rrr ";
	op = 0;
	while (op < NOPS)
	{
		i = 0;
		while (i < len && line[i] == names[op * 4 + i])
			i++;
		if (i == len && len == 2 + (op >= RRA))
			return (op);
		op++;
	}
	return (-1);
}

/* read one line from stdin: 1 = got *op, 0 = end of input, -1 = error */
static int	read_op(int *op)
{
	char	line[3];
	char	c;
	int		len;
	int		got;

	len = 0;
	got = read(0, &c, 1);
	while (got == 1 && c != '\n' && len < 3)
	{
		line[len] = c;
		len++;
		got = read(0, &c, 1);
	}
	if (got == 0 && len == 0)
		return (0);
	if (got != 1 || c != '\n')
		return (-1);
	*op = find_op(line, len);
	if (*op < 0)
		return (-1);
	return (1);
}

/* apply every instruction without printing it; 0 on a bad one */
static int	run(t_ps *p)
{
	int	op;
	int	got;

	got = read_op(&op);
	while (got == 1)
	{
		apply(p, op);
		got = read_op(&op);
	}
	return (got == 0);
}

/* parse the numbers; push_swap's flags are not accepted here */
static int	load(t_ps *p, int argc, char **argv)
{
	int	i;

	p->a = NULL;
	p->b = NULL;
	p->na = 0;
	p->nb = 0;
	i = 1;
	while (i < argc)
	{
		if (argv[i][0] == '-' && argv[i][1] == '-')
			return (0);
		i++;
	}
	return (parse(p, argc, argv));
}

int	main(int argc, char **argv)
{
	t_ps	p;
	int		ok;

	if (argc < 2)
		return (0);
	ok = (load(&p, argc, argv) && run(&p));
	if (!ok)
		write(2, "Error\n", 6);
	else if (p.nb == 0 && is_sorted(&p))
		write(1, "OK\n", 3);
	else
		write(1, "KO\n", 3);
	free(p.a);
	free(p.b);
	return (!ok);
}
