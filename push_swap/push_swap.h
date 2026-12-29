/* ************************************************************************** */
/*                                                                            */
/*                                                        :::      ::::::::   */
/*   push_swap.h                                        :+:      :+:    :+:   */
/*                                                    +:+ +:+         +:+     */
/*   By: sulee2 <sulee2@student.42gyeongsan.kr      +#+  +:+       +#+        */
/*                                                +#+#+#+#+#+   +#+           */
/*   Created: 2026/12/26 15:05:43 by sulee2            #+#    #+#             */
/*   Updated: 2026/12/26 15:05:43 by sulee2           ###   ########.fr       */
/*                                                                            */
/* ************************************************************************** */

#ifndef PUSH_SWAP_H
# define PUSH_SWAP_H

# include <stdlib.h>
# include <unistd.h>
# include <limits.h>

/* The 11 operations. NOPS = how many there are. */
enum e_op
{
	SA,
	SB,
	SS,
	PA,
	PB,
	RA,
	RB,
	RR,
	RRA,
	RRB,
	RRR,
	NOPS
};

/* Sorting strategies. */
enum e_mode
{
	SIMPLE = 1,
	MEDIUM,
	COMPLEX,
	ADAPTIVE
};

/* The 4 places where complex.c keeps numbers: top/bottom of a and b. */
enum e_end
{
	TOP_A,
	BOT_A,
	TOP_B,
	BOT_B
};

/* A group of numbers: "size" ranks starting at "lo", kept at place "loc". */
typedef struct s_seg
{
	int	loc;
	int	lo;
	int	size;
}	t_seg;

/* Stacks a and b (index 0 = top), their sizes, and how often each op ran. */
typedef struct s_ps
{
	int	*a;
	int	na;
	int	*b;
	int	nb;
	int	cnt[NOPS];
}	t_ps;

/* parse.c */
int		parse(t_ps *p, char **args);
double	disorder(t_ps *p);

/* ops.c */
void	apply(t_ps *p, int op);

/* utils.c */
int		str_len(char *s);
void	put_str(int fd, char *s);
int		str_eq(char *a, char *b);
char	*op_name(int op);
void	do_op(t_ps *p, int op);

/* simple.c, medium.c, complex.c */
int		find(int *s, int rank);
void	sort_top(t_ps *p, int n);
void	simple_sort(t_ps *p);
void	chunk_sort(t_ps *p);
void	quick_sort(t_ps *p);

/* bench.c */
void	print_bench(t_ps *p, int strat, int regime, double d);

#endif
