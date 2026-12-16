/* ************************************************************************** */
/*                                                                            */
/*                                                        :::      ::::::::   */
/*   push_swap.h                                        :+:      :+:    :+:   */
/*                                                    +:+ +:+         +:+     */
/*   By: donkim <marvin@42.fr>                      +#+  +:+       +#+        */
/*                                                +#+#+#+#+#+   +#+           */
/*   Created: 2026/12/16 16:02:26 by donkim            #+#    #+#             */
/*   Updated: 2026/12/16 16:02:26 by donkim           ###   ########.fr       */
/*                                                                            */
/* ************************************************************************** */

#ifndef PUSH_SWAP_H
# define PUSH_SWAP_H

# include <stdlib.h>
# include <unistd.h>
# include <limits.h>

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

enum e_mode
{
	SIMPLE = 1,
	MEDIUM,
	COMPLEX,
	ADAPTIVE
};

/* the four places a group of numbers can sit (complex.c) */
enum e_end
{
	TOP_A,
	BOT_A,
	TOP_B,
	BOT_B
};

typedef struct s_seg
{
	int	loc;
	int	lo;
	int	size;
}	t_seg;

typedef struct s_ps
{
	int	*a;
	int	na;
	int	*b;
	int	nb;
	int	cnt[NOPS];
}	t_ps;

/* flags.c */
int		parse_flags(int argc, char **argv, int *strat, int *bench);

/* setup.c */
int		parse(t_ps *p, int argc, char **argv, int start);
double	disorder(t_ps *p);

/* moves.c */
void	swap(int *s, int n);
void	rot(int *s, int n);
void	rrot(int *s, int n);
void	push(int *from, int *nf, int *to, int *nt);

/* ops.c */
char	*op_name(int op);
int		op_len(int op);
void	put_name(int fd, int op);
void	apply(t_ps *p, int op);
void	do_op(t_ps *p, int op);

/* simple.c, medium.c, complex.c */
void	simple_sort(t_ps *p);
void	chunk_sort(t_ps *p);
void	quick_sort(t_ps *p);
void	sort_top(t_ps *p, int n);

/* bench.c */
void	print_bench(t_ps *p, int strat, int regime, double d);

#endif
