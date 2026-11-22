#include "push_swap.h"

static void	free_split(char **arr)
{
	int	i;

	if (!arr)
		return ;
	i = 0;
	while (arr[i])
		free(arr[i++]);
	free(arr);
}

static int	strict_atol(const char *s, long *out)
{
	long	res;
	int		sign;

	res = 0;
	sign = 1;
	if (*s == '-' || *s == '+')
		if (*s++ == '-')
			sign = -1;
	if (!*s)
		return (0);
	while (*s >= '0' && *s <= '9')
	{
		res = res * 10 + (*s++ - '0');
		if (res * sign > INT_MAX || res * sign < INT_MIN)
			return (0);
	}
	if (*s)
		return (0);
	*out = res * sign;
	return (1);
}

static t_node	*create_node(int val)
{
	t_node	*node;

	node = malloc(sizeof(t_node));
	if (!node)
		return (NULL);
	node->val = val;
	node->rank = 0;
	node->next = NULL;
	return (node);
}

static int	append_and_rank(t_stack *a, t_node *node)
{
	t_node	*cur;
	t_node	*prev;

	cur = a->top;
	prev = NULL;
	while (cur)
	{
		if (cur->val == node->val)
			return (free(node), 0);
		if (cur->val < node->val)
			node->rank++;
		else
			cur->rank++;
		prev = cur;
		cur = cur->next;
	}
	if (!prev)
		a->top = node;
	else
		prev->next = node;
	a->size++;
	return (1);
}

int	parse_args(int argc, char **argv, t_stack *a)
{
	char	**tok;
	t_node	*node;
	long	val;
	int		i;
	int		j;

	i = 0;
	while (++i < argc)
	{
		tok = ft_split(argv[i], ' ');
		if (!tok || !tok[0])
			return (free_split(tok), 0);
		j = -1;
		while (tok[++j])
		{
			if (!strict_atol(tok[j], &val))
				return (free_split(tok), 0);
			node = create_node((int)val);
			if (!node || !append_and_rank(a, node))
				return (free_split(tok), 0);
		}
		free_split(tok);
	}
	return (1);
}