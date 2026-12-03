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

/* parse.c */
int		parse(t_ps *p, int argc, char **argv);

/* stack.c */
int		to_rank(t_ps *p);
int		is_sorted(t_ps *p);
double	disorder(t_ps *p);

/* ops_*.c */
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

void	print_op(t_ps *p, int op);
void	swap(int *s, int n);
void	rot(int *s, int n);
void	rrot(int *s, int n);
void	push(int *from, int *nf, int *to, int *nt);

/* algo.c */
void	simple_sort(t_ps *p);
void	chunk_sort(t_ps *p);
void	radix_sort(t_ps *p);

/* flags.c */
int		parse_flags(int argc, char **argv, int *strat, int *bench);

/* bench.c */
void	err_str(char *s);
void	err_num(int n);

#endif