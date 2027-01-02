"""Fight the boss for 10 rounds. Between rounds it trains on a copy of you. Run: python play.py"""
import sys

import pygame
import torch

from adapt import BreakTraining
from agent import Agent
from environment import ACTION_SIZE, FPS, HEIGHT, IDLE_HOLD_FRAMES, STATE_SIZE, WHITE, WIDTH, BossFightEnv
from player_model import Recorder

ROUNDS = 10
BREAK_SECONDS = 60
SAVE_PATH = "my_fights.pt"

CONTROLS = "arrows move/jump  Z light  X heavy  C parry  SPACE air hit"
ATTACK_KEYS = {
    pygame.K_z: 'light',
    pygame.K_x: 'heavy',
    pygame.K_c: 'parry',
    pygame.K_SPACE: 'jump_attack',
}


class HumanPlayer:
    """Turns the keyboard into player actions, one per frame, like the bots do."""

    def __init__(self):
        self.pressed = None #attack key pressed since the last frame

    def choose_action(self, env):
        if self.pressed:
            action, self.pressed = self.pressed, None
            return action
        keys = pygame.key.get_pressed()
        if keys[pygame.K_UP] and env.player['onGround']:
            return 'jump'
        if keys[pygame.K_LEFT] and not keys[pygame.K_RIGHT]:
            return 'move_left'
        if keys[pygame.K_RIGHT] and not keys[pygame.K_LEFT]:
            return 'move_right'
        return 'nothing'


def read_events(human=None):
    """Handles the window closing and returns the keys pressed since last time."""
    pressed = []
    for event in pygame.event.get():
        if event.type == pygame.QUIT or (event.type == pygame.KEYDOWN and event.key == pygame.K_q):
            raise SystemExit
        if event.type == pygame.KEYDOWN:
            pressed.append(event.key)
            if human and event.key in ATTACK_KEYS:
                human.pressed = ATTACK_KEYS[event.key]
    return pressed


def fight_round(env, agent, player, after_frame=None):
    """One fight. Returns a recording of everything the player did."""
    recording = Recorder(player)
    env.opponent_bot = recording
    state = env.reset()
    done = False
    action = 0
    hold = 0
    while not done:
        #same timing as step_decision, one frame at a time so it can be drawn
        if env.boss['state'] == 'idle' and hold <= 0:
            action = agent.choose_action(state)
            hold = IDLE_HOLD_FRAMES if action == 0 else 0
        state, _, done = env.step(action)
        hold -= 1
        if after_frame:
            after_frame()
    return recording


def write(env, lines, top=130):
    for i, line in enumerate(lines):
        text = env.font.render(line, True, WHITE)
        env.screen.blit(text, (WIDTH // 2 - text.get_width() // 2, top + i * 30))


def wait_for_enter(env, lines):
    while pygame.K_RETURN not in read_events():
        env.screen.fill((20, 20, 28))
        write(env, lines + ["", "Press ENTER"])
        pygame.display.flip()
        env.clock.tick(FPS)


def take_break(env, agent, recordings, headline):
    training = BreakTraining(agent, recordings, BREAK_SECONDS)
    while training.seconds_left() > 0:
        read_events()
        training.work_for(1 / 30)
        env.screen.fill((20, 20, 28))
        write(env, [headline, "", "The boss is fighting a copy of you",
                    f"{training.fights} practice fights", f"{training.seconds_left():.0f} seconds left"])
        pygame.display.flip()
    training.finish()
    return training.fights


def describe(result):
    name = {'player': "you won", 'boss': "boss won", 'draw': "draw"}[result['winner']]
    return f"Round {result['round']}: {name}  (you {result['player_hp']}, boss {result['boss_hp']})"


def main():
    pygame.init()
    pygame.display.set_caption("Boss that learns you")
    torch.set_num_threads(1)
    env = BossFightEnv(render=True)
    agent = Agent(STATE_SIZE, ACTION_SIZE) #starts untrained, and picks random moves in round 1
    human = HumanPlayer()
    recordings = []
    results = []
    practice_fights = 0

    def draw_fight():
        read_events(human)
        env.draw()
        info = f"Round {len(results) + 1}/{ROUNDS}   boss practice fights: {practice_fights}"
        env.screen.blit(env.font.render(info, True, WHITE), (20, 85))
        env.screen.blit(env.font.render(CONTROLS, True, WHITE), (20, HEIGHT - 75))
        pygame.display.flip()
        env.clock.tick(FPS)

    wait_for_enter(env, ["The boss knows nothing yet.", "After each round it trains on how you fought.",
                         "", CONTROLS, "Q quits"])
    for round_number in range(1, ROUNDS + 1):
        human.pressed = None
        recordings.append(fight_round(env, agent, human, draw_fight))
        results.append({
            'round': round_number,
            'winner': env.winner,
            'player_hp': max(env.player['hp'], 0),
            'boss_hp': max(env.boss['hp'], 0),
            'seconds': round(env.frame / FPS, 1),
            'practice_fights_before': practice_fights,
        })
        print(describe(results[-1]), flush=True)
        torch.save({'results': results, 'views': [r.views for r in recordings],
                    'actions': [r.actions for r in recordings]}, SAVE_PATH)
        if round_number < ROUNDS:
            practice_fights += take_break(env, agent, recordings, describe(results[-1]))
            wait_for_enter(env, [f"Round {round_number + 1}", f"The boss has had {practice_fights} practice fights."])

    wait_for_enter(env, [describe(result) for result in results])


if __name__ == "__main__":
    try:
        main()
    finally:
        pygame.quit()
    sys.exit()
