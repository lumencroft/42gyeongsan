NAME		= push_swap

CC			= cc
CFLAGS		= -Wall -Wextra -Werror -Iincludes -Ilibft
RM			= rm -f

LIBFT_DIR	= libft
LIBFT		= $(LIBFT_DIR)/libft.a

SRCS_DIR	= srcs
SRCS		= $(SRCS_DIR)/main.c \
			  $(SRCS_DIR)/parse.c \
			  $(SRCS_DIR)/stack_utils.c \
			  $(SRCS_DIR)/ops_swap.c \
			  $(SRCS_DIR)/ops_push.c \
			  $(SRCS_DIR)/ops_rotate.c \
			  $(SRCS_DIR)/ops_rev_rotate.c \
			  $(SRCS_DIR)/simple_sort.c

OBJS		= $(SRCS:.c=.o)

all: $(NAME)

$(LIBFT):
	make -C $(LIBFT_DIR)

$(NAME): $(LIBFT) $(OBJS)
	$(CC) $(CFLAGS) $(OBJS) $(LIBFT) -o $(NAME)

%.o: %.c includes/push_swap.h
	$(CC) $(CFLAGS) -c $< -o $@

clean:
	make -C $(LIBFT_DIR) clean
	$(RM) $(OBJS)

fclean: clean
	make -C $(LIBFT_DIR) fclean
	$(RM) $(NAME)

re: fclean all

.PHONY: all clean fclean re