#include "push_swap.h"

int	main(int argc, char **argv)
{
	t_stack	a;
	t_stack	b;

	if (argc < 2)
		return (0);
	init_stack(&a);
	init_stack(&b);
	if (!parse_args(argc, argv, &a))
		exit_error(&a, &b);
	if (!is_sorted(&a))
		simple_selection_sort(&a, &b);
	free_stack(&a);
	free_stack(&b);
	return (0);
}