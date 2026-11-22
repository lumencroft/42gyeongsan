#ifndef PUSH_SWAP_H
# define PUSH_SWAP_H

# include <stdlib.h>
# include <unistd.h>
# include <limits.h>
# include "libft.h"

typedef struct s_node
{
	int				val;
	int				rank;
	struct s_node	*next;
}	t_node;

typedef struct s_stack
{
	t_node	*top;
	int		size;
}	t_stack;

/* 초기화 및 파싱, 유틸리티 */
void	init_stack(t_stack *stack);
int		parse_args(int argc, char **argv, t_stack *a);
int		is_sorted(t_stack *a);
void	free_stack(t_stack *stack);
void	exit_error(t_stack *a, t_stack *b);

/* 기본 스택 연산 (출력 포함) */
void	sa(t_stack *a);
void	sb(t_stack *b);
void	ss(t_stack *a, t_stack *b);
void	pa(t_stack *a, t_stack *b);
void	pb(t_stack *a, t_stack *b);
void	ra(t_stack *a);
void	rb(t_stack *b);
void	rr(t_stack *a, t_stack *b);
void	rra(t_stack *a);
void	rrb(t_stack *b);
void	rrr(t_stack *a, t_stack *b);

/* 정렬 알고리즘 */
void	simple_selection_sort(t_stack *a, t_stack *b);

#endif