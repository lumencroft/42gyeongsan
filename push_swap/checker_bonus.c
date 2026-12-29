/* ************************************************************************** */
/*                                                                            */
/*                                                        :::      ::::::::   */
/*   checker_bonus.c                                    :+:      :+:    :+:   */
/*                                                    +:+ +:+         +:+     */
/*   By: sulee2 <sulee2@student.42gyeongsan.kr      +#+  +:+       +#+        */
/*                                                +#+#+#+#+#+   +#+           */
/*   Created: 2026/12/26 15:05:43 by sulee2            #+#    #+#             */
/*   Updated: 2026/12/26 15:05:43 by sulee2           ###   ########.fr       */
/*                                                                            */
/* ************************************************************************** */

#include "push_swap.h"

/* Read one op line from stdin: 1 = ok, 0 = end of input, -1 = bad line. */
static int	read_op(int *op)
{
	char	line[4];
	int		len;
	int		got;

	len = 0;
	got = read(0, line, 1);
	while (got == 1 && line[len] != '\n' && len < 3)
		got = read(0, line + ++len, 1);
	if (got == 0 && len == 0)
		return (0);
	if (got != 1 || line[len] != '\n')
		return (-1);
	line[len] = '\0';
	*op = 0;
	while (*op < NOPS && !str_eq(line, op_name(*op)))
		(*op)++;
	if (*op == NOPS || str_len(line) != len)
		return (-1);
	return (1);
}

/* Run all ops without printing. Return 0 if one op is bad. */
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

/* Read numbers -> run ops -> OK if b is empty and a is sorted, else KO. */
int	main(int argc, char **argv)
{
	t_ps	p;
	int		ok;

	if (argc < 2)
		return (0);
	ok = (parse(&p, argv + 1) && run(&p));
	if (!ok)
		put_str(2, "Error\n");
	else if (p.nb == 0 && disorder(&p) == 0)
		put_str(1, "OK\n");
	else
		put_str(1, "KO\n");
	free(p.a);
	free(p.b);
	return (!ok);
}
