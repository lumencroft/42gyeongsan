NAME	= push_swap
BONUS	= checker
CC		= cc
CFLAGS	= -Wall -Wextra -Werror
SRCS	= main.c parse.c ops.c utils.c bench.c \
		simple.c medium.c complex.c
OBJS	= $(SRCS:.c=.o)
B_OBJS	= checker_bonus.o parse.o ops.o utils.o

all: $(NAME)

$(NAME): $(OBJS)
	$(CC) $(CFLAGS) $(OBJS) -o $(NAME)

bonus: $(BONUS)

$(BONUS): $(B_OBJS)
	$(CC) $(CFLAGS) $(B_OBJS) -o $(BONUS)

%.o: %.c push_swap.h
	$(CC) $(CFLAGS) -c $< -o $@

clean:
	rm -f $(OBJS) $(B_OBJS)

fclean: clean
	rm -f $(NAME) $(BONUS)

re: fclean all

.PHONY: all bonus clean fclean re
