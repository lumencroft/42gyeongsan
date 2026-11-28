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
	AUTO,
	SIMPLE,
	MEDIUM,
	COMPLEX,
	ADAPTIVE
};

typedef struct s_ps
{
	int	*a;
	int	na;
	int	*b;
	int	nb;
	int	cnt[NOPS];
}	t_ps;

/* stack.c */
int		parse(t_ps *p, int argc, char **argv);
int		is_sorted(t_ps *p);
double	disorder(t_ps *p);

/* ops.c */
void	sa(t_ps *p);
void	sb(t_ps *p);
void	ss(t_ps *p);
void	pa(t_ps *p);
void	pb(t_ps *p);
void	ra(t_ps *p);
void	rb(t_ps *p);
void	rr(t_ps *p);
void	rra(t_ps *p);
void	rrb(t_ps *p);
void	rrr(t_ps *p);

/* algo.c */
void	simple_sort(t_ps *p);
void	chunk_sort(t_ps *p);
void	radix_sort(t_ps *p);

#endif