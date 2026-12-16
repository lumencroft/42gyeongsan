/* ************************************************************************** */
/*                                                                            */
/*                                                        :::      ::::::::   */
/*   moves.c                                            :+:      :+:    :+:   */
/*                                                    +:+ +:+         +:+     */
/*   By: donkim <marvin@42.fr>                      +#+  +:+       +#+        */
/*                                                +#+#+#+#+#+   +#+           */
/*   Created: 2026/12/16 16:02:26 by donkim            #+#    #+#             */
/*   Updated: 2026/12/16 16:02:26 by donkim           ###   ########.fr       */
/*                                                                            */
/* ************************************************************************** */

#include "push_swap.h"

void	swap(int *s, int n)
{
	int	t;

	if (n < 2)
		return ;
	t = s[0];
	s[0] = s[1];
	s[1] = t;
}

void	rot(int *s, int n)
{
	int	t;
	int	i;

	if (n < 2)
		return ;
	t = s[0];
	i = 0;
	while (i < n - 1)
	{
		s[i] = s[i + 1];
		i++;
	}
	s[n - 1] = t;
}

void	rrot(int *s, int n)
{
	int	t;
	int	i;

	if (n < 2)
		return ;
	t = s[n - 1];
	i = n - 1;
	while (i > 0)
	{
		s[i] = s[i - 1];
		i--;
	}
	s[0] = t;
}

/*
** x is the top of `from`. rot sends it to the old last slot, which n--
** then drops; rrot moves the new last slot of `to` to the top for x.
*/
void	push(int *from, int *nf, int *to, int *nt)
{
	int	x;

	if (!*nf)
		return ;
	x = from[0];
	rot(from, *nf);
	(*nf)--;
	(*nt)++;
	rrot(to, *nt);
	to[0] = x;
}
