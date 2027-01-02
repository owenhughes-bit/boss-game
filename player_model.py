"""Makes a rough copy of how a person plays, from a recording of their fights.

The copy looks at the same things the player sees each frame (distance, what the boss is
doing, and so on) and learns how often the player pressed each button in that situation.
"""
import random

import torch
import torch.nn as nn

from environment import ACTION_MAP, FLOOR, WIDTH

#'toward' and 'away' instead of left and right, so what it learns works on both sides of the boss
PLAYER_ACTIONS = ['nothing', 'toward', 'away', 'jump', 'light', 'heavy', 'jump_attack', 'parry']
BOSS_STATES = ['idle', 'windup', 'active', 'recovery', 'stunned']
BOSS_MOVES = [move for move in ACTION_MAP.values() if move != 'idle']
PLAYER_ATTACKS = ['light', 'heavy', 'jump_attack']
FIT_STEPS = 1200


def player_on_left(env):
    return env.player['rect'].centerx < env.boss['rect'].centerx

def to_relative(action, env):
    if action not in ('move_left', 'move_right'):
        return action
    return 'toward' if (action == 'move_right') == player_on_left(env) else 'away'

def to_absolute(action, env):
    if action not in ('toward', 'away'):
        return action
    return 'move_right' if (action == 'toward') == player_on_left(env) else 'move_left'


class PlayerView:
    """Turns what the player can see this frame into a list of numbers."""

    def __init__(self):
        self.last_state = None
        self.frames_in_state = 0

    def look(self, env):
        player, boss = env.player, env.boss
        p, b = player['rect'], boss['rect']
        if boss['state'] == self.last_state:
            self.frames_in_state += 1
        else:
            self.last_state = boss['state']
            self.frames_in_state = 0

        on_left = player_on_left(env)
        busy = boss['state'] != 'idle'
        view = [
            max(b.left - p.right, p.left - b.right) / 200, #gap between them
            abs(p.centerx - b.centerx) / 400,
            (FLOOR - p.bottom) / 150,
            player['vel_y'] / 12,
            player['onGround'],
            (player['facing'] == 'right') == on_left, #facing the boss
            player['attack_timer'] / 40,
            player['recovery_timer'] / 40,
            player['parry_active'],
            player['parry_recovery_timer'] > 0,
            player['invincible_timer'] / 40,
            (p.left if on_left else WIDTH - p.right) / WIDTH, #room behind the player
            min(self.frames_in_state, 40) / 40,
            self.frames_in_state < 12, #too recent for a person to have reacted
            boss['state_timer'] / 90 if busy else 0,
        ]
        view += [boss['state'] == state for state in BOSS_STATES]
        view += [player['attack_type'] == attack for attack in PLAYER_ATTACKS]
        view += [busy and boss['attack_type'] == move for move in BOSS_MOVES]
        return [float(number) for number in view]


class Recorder:
    """Sits between the player and the game and writes down every frame."""

    def __init__(self, player):
        self.player = player
        self.view = PlayerView()
        self.views = []
        self.actions = []

    def choose_action(self, env):
        seen = self.view.look(env)
        action = self.player.choose_action(env)
        self.views.append(seen)
        self.actions.append(PLAYER_ACTIONS.index(to_relative(action, env)))
        return action


class PlayerCopy:
    """A bot that plays roughly like the recorded player."""

    name = "copy"

    def __init__(self, weights):
        self.weights = weights
        self.view = PlayerView()

    def choose_action(self, env):
        #plain numpy instead of pytorch, because it is much faster for one frame at a time
        w1, b1, w2, b2, w3, b3 = self.weights
        x = (w1 @ self.view.look(env) + b1).clip(0)
        x = (w2 @ x + b2).clip(0)
        scores = w3 @ x + b3
        chances = 2.718281828 ** (scores - scores.max())
        action = random.choices(PLAYER_ACTIONS, weights=chances.tolist())[0]
        return to_absolute(action, env)


def fit_player_copy(recordings):
    """Generator: does a little work each time it is advanced, and returns the copy's weights."""
    views = torch.tensor([view for r in recordings for view in r.views])
    actions = torch.tensor([action for r in recordings for action in r.actions])
    net = nn.Sequential(
        nn.Linear(views.shape[1], 32), nn.ReLU(),
        nn.Linear(32, 32), nn.ReLU(),
        nn.Linear(32, len(PLAYER_ACTIONS)),
    )
    optimizer = torch.optim.Adam(net.parameters(), lr=0.003, weight_decay=1e-5)
    for _ in range(FIT_STEPS):
        batch = torch.randint(len(views), (256,))
        loss = nn.functional.cross_entropy(net(views[batch]), actions[batch])
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()
        yield
    return [p.detach().numpy().astype('float64') for p in net.parameters()]
