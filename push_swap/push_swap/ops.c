#include "push_swap.h"

/* 출력 + 횟수 기록 */
static void	emit(t_ps *p, int op)
{
	char	*name[NOPS] = {"sa\n", "sb\n", "ss\n", "pa\n", "pb\n", "ra\n",
		"rb\n", "rr\n", "rra\n", "rrb\n", "rrr\n"};

	p->cnt[op]++;
	write(1, name[op], op >= RRA ? 4 : 3);
}

static void	swap(int *s, int n)
{
	int	t;

	if (n < 2)
		return ;
	t = s[0];
	s[0] = s[1];
	s[1] = t;
}

static void	rot(int *s, int n)
{
	int	t;
	int	i;

	if (n < 2)
		return ;
	t = s[0];
	for (i = 0; i < n - 1; i++)
		s[i] = s[i + 1];
	s[n - 1] = t;
}

static void	rrot(int *s, int n)
{
	int	t;
	int	i;

	if (n < 2)
		return ;
	t = s[n - 1];
	for (i = n - 1; i > 0; i--)
		s[i] = s[i - 1];
	s[0] = t;
}

static void	move(int *from, int *nf, int *to, int *nt)
{
	int	x;
	int	i;

	if (!*nf)
		return ;
	x = from[0];
	for (i = 0; i < *nf - 1; i++)
		from[i] = from[i + 1];
	(*nf)--;
	for (i = *nt; i > 0; i--)
		to[i] = to[i - 1];
	to[0] = x;
	(*nt)++;
}

void	sa(t_ps *p)  { swap(p->a, p->na); emit(p, SA); }
void	sb(t_ps *p)  { swap(p->b, p->nb); emit(p, SB); }
void	ss(t_ps *p)  { swap(p->a, p->na); swap(p->b, p->nb); emit(p, SS); }
void	pa(t_ps *p)  { move(p->b, &p->nb, p->a, &p->na); emit(p, PA); }
void	pb(t_ps *p)  { move(p->a, &p->na, p->b, &p->nb); emit(p, PB); }
void	ra(t_ps *p)  { rot(p->a, p->na); emit(p, RA); }
void	rb(t_ps *p)  { rot(p->b, p->nb); emit(p, RB); }
void	rr(t_ps *p)  { rot(p->a, p->na); rot(p->b, p->nb); emit(p, RR); }
void	rra(t_ps *p) { rrot(p->a, p->na); emit(p, RRA); }
void	rrb(t_ps *p) { rrot(p->b, p->nb); emit(p, RRB); }
void	rrr(t_ps *p) { rrot(p->a, p->na); rrot(p->b, p->nb); emit(p, RRR); }
