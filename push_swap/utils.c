/* ************************************************************************** */
/*                                                                            */
/*                                                        :::      ::::::::   */
/*   utils.c                                            :+:      :+:    :+:   */
/*                                                    +:+ +:+         +:+     */
/*   By: sulee2 <sulee2@student.42gyeongsan.kr      +#+  +:+       +#+        */
/*                                                +#+#+#+#+#+   +#+           */
/*   Created: 2026/12/26 15:05:43 by sulee2            #+#    #+#             */
/*   Updated: 2026/12/26 15:05:43 by sulee2           ###   ########.fr       */
/*                                                                            */
/* ************************************************************************** */

#include "push_swap.h"

int	str_len(char *s)
{
	int	len;

	len = 0;
	while (s[len])
		len++;
	return (len);
}

/* Print a string to fd (1 = stdout, 2 = stderr). */
void	put_str(int fd, char *s)
{
	write(fd, s, str_len(s));
}

int	str_eq(char *a, char *b)
{
	while (*a && *a == *b)
	{
		a++;
		b++;
	}
	return (*a == *b);
}

/* Op number -> name. Same order as enum e_op. */
char	*op_name(int op)
{
	static char	*name[NOPS] = {"sa", "sb", "ss", "pa", "pb",
		"ra", "rb", "rr", "rra", "rrb", "rrr"};

	return (name[op]);
}

/* Used by the sorts: run the op, count it, and print its name. */
void	do_op(t_ps *p, int op)
{
	apply(p, op);
	p->cnt[op]++;
	put_str(1, op_name(op));
	put_str(1, "\n");
}
