"""Measures how often a boss wins against each opponent. Run: python evaluate.py"""
import random

from bots import ALL_BOTS
from environment import ACTION_MAP, BossFightEnv

FIGHTS = 500


def win_rate(choose_action, bot_class, fights=FIGHTS):
    #choose_action takes the state and returns an action number. Draws don't count as wins.
    wins = 0
    for i in range(fights):
        random.seed(i) #same starting positions for every boss, so the comparison is fair
        env = BossFightEnv(opponent_bot=bot_class())
        state = env.reset()
        done = False
        while not done:
            state, _, done = env.step_decision(choose_action(state))
        wins += env.winner == 'boss'
    return wins / fights


def print_row(name, choose_action):
    rates = [win_rate(choose_action, bot) for bot in ALL_BOTS]
    cells = "".join(f"{rate:>10.1%}" for rate in rates + [sum(rates) / len(rates)])
    print(f"{name:<14}{cells}", flush=True)


if __name__ == "__main__":
    print(f"{'boss':<14}" + "".join(f"{bot.name:>10}" for bot in ALL_BOTS) + f"{'average':>10}")
    print_row("random", lambda state: random.randrange(len(ACTION_MAP)))
    for number, move in ACTION_MAP.items():
        print_row("only " + move, lambda state, number=number: number)
