"""Trains one boss against all three opponents. Run: python train.py [seed]"""
import random
import sys

import torch

from agent import Agent
from bots import ALL_BOTS
from environment import ACTION_SIZE, STATE_SIZE, BossFightEnv

NUM_EPISODES = 6000
REPORT_EVERY = 300
MODEL_PATH = "boss_model.pth"


def train(seed=1):
    random.seed(10_000 + seed) #evaluate.py uses seeds 0-499, so these fights are different
    torch.manual_seed(seed)
    torch.set_num_threads(1) #the network is tiny, so extra threads only add overhead

    env = BossFightEnv()
    agent = Agent(STATE_SIZE, ACTION_SIZE)
    results = {bot.name: [] for bot in ALL_BOTS} #1 for each fight the boss won, 0 otherwise

    for episode in range(1, NUM_EPISODES + 1): # one full fight each
        env.opponent_bot = random.choice(ALL_BOTS)() #a random opponent, so it can't settle on one move
        state = env.reset()
        done = False

        while not done: #one loop = one boss choice, held until the attack finishes
            action = agent.choose_action(state)
            start_frame = env.frame
            next_state, reward, done = env.step_decision(action)
            agent.buffer.push(state, action, reward, next_state, done, env.frame - start_frame)
            agent.learn()
            state = next_state

        results[env.opponent_bot.name].append(int(env.winner == 'boss'))

        if episode % REPORT_EVERY == 0:
            #win rate over the last 100 fights with each opponent, random exploring included
            rates = " | ".join(f"{name} {sum(r[-100:]) / max(len(r[-100:]), 1):.0%}" for name, r in results.items())
            print(f"Fight {episode} | epsilon {agent.epsilon:.2f} | {rates}", flush=True)

    torch.save(agent.policy_net.state_dict(), MODEL_PATH)
    print(f"Training done. Weights saved to {MODEL_PATH}")


if __name__ == "__main__":
    train(int(sys.argv[1]) if len(sys.argv) > 1 else 1)
