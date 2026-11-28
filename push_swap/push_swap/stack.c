#include "push_swap.h"

/* 문자열 *s 맨 앞의 정수 하나를 읽는다. 정수가 아니거나 int 범위를 넘으면 0 */
static int	read_int(char **s, int *out)
{
	long	v = 0;
	int		sign = 1;
	int		digits = 0;

	if (**s == '-' || **s == '+')
	{
		if (**s == '-')
			sign = -1;
		(*s)++;
	}
	while (**s >= '0' && **s <= '9')
	{
		v = v * 10 + (**s - '0');
		(*s)++;
		digits++;
		if (v * sign > INT_MAX || v * sign < INT_MIN)
			return (0);
	}
	if (!digits || (**s && **s != ' '))
		return (0);
	*out = (int)(v * sign);
	return (1);
}

/* 값을 순위(0..n-1)로 바꾼다. 중복이 있으면 0. b를 임시 공간으로 쓴다 */
static int	to_rank(t_ps *p)
{
	int	i;
	int	j;
	int	r;

	for (i = 0; i < p->na; i++)
	{
		r = 0;
		for (j = 0; j < p->na; j++)
		{
			if (p->a[j] < p->a[i])
				r++;
			else if (p->a[j] == p->a[i] && j != i)
				return (0);
		}
		p->b[i] = r;
	}
	for (i = 0; i < p->na; i++)
		p->a[i] = p->b[i];
	return (1);
}

/* 인자들 → 스택 a. "--"로 시작하는 인자(플래그)는 건너뛴다 */
int	parse(t_ps *p, int argc, char **argv)
{
	int		i;
	int		j;
	int		before;
	int		cap = 1;
	char	*s;

	for (i = 1; i < argc; i++)
		for (j = 0; argv[i][j]; j++)
			cap++;
	p->a = malloc(cap * sizeof(int));
	p->b = malloc(cap * sizeof(int));
	if (!p->a || !p->b)
		return (0);
	for (i = 1; i < argc; i++)
	{
		if (argv[i][0] == '-' && argv[i][1] == '-')
			continue ;
		before = p->na;
		for (s = argv[i]; *s; p->na++)
		{
			while (*s == ' ')
				s++;
			if (!*s)
				break ;
			if (!read_int(&s, &p->a[p->na]))
				return (0);
		}
		if (p->na == before)
			return (0);
	}
	return (to_rank(p));
}

int	is_sorted(t_ps *p)
{
	int	i;

	for (i = 0; i + 1 < p->na; i++)
		if (p->a[i] > p->a[i + 1])
			return (0);
	return (1);
}

/* 뒤집힌 쌍(앞이 뒤보다 큰 쌍) / 전체 쌍 */
double	disorder(t_ps *p)
{
	long	wrong = 0;
	long	total = 0;
	int		i;
	int		j;

	for (i = 0; i < p->na; i++)
	{
		for (j = i + 1; j < p->na; j++)
		{
			total++;
			if (p->a[i] > p->a[j])
				wrong++;
		}
	}
	if (!total)
		return (0);
	return ((double)wrong / total);
}
