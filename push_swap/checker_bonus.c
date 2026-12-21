/* ************************************************************************** */
/*                                                                            */
/*                                                        :::      ::::::::   */
/*   checker_bonus.c                                    :+:      :+:    :+:   */
/*                                                    +:+ +:+         +:+     */
/*   By: donkim <marvin@42.fr>                      +#+  +:+       +#+        */
/*                                                +#+#+#+#+#+   +#+           */
/*   Created: 2026/12/16 16:02:25 by donkim            #+#    #+#             */
/*   Updated: 2026/12/16 16:02:25 by donkim           ###   ########.fr       */
/*                                                                            */
/* ************************************************************************** */

#include "push_swap.h"

/* the code of the instruction `line`, or -1 if there is no such one */
static int	find_op(char *line, int len)
{
	int	op;
	int	i;

	op = 0;
	while (op < NOPS)
	{
		i = 0;
		while (i < len && line[i] == op_name(op)[i])
			i++;
		if (i == len && len == op_len(op))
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

int	main(int argc, char **argv)
{
	t_ps	p;
	int		ok;

	if (argc < 2)
		return (0);
	ok = (parse(&p, argc, argv, 1) && run(&p));
	if (!ok)
		write(2, "Error\n", 6);
	else if (p.nb == 0 && disorder(&p) == 0)
		write(1, "OK\n", 3);
	else
		write(1, "KO\n", 3);
	free(p.a);
	free(p.b);
	return (!ok);
}
