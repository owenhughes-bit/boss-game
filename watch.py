import torch
from environment import BossFightEnv, STATE_SIZE, ACTION_SIZE
from agent import Agent
from bots import JumperBot

def watch():
    env = BossFightEnv(render =True, opponent_bot = JumperBot())
    agent = Agent(STATE_SIZE, ACTION_SIZE)
    agent.policy_net.load_state_dict(torch.load("boss_model.pth"))
    agent.policy_net.eval()
    agent.epsilon = 0.0

    for fight in range(5):
        state = env.reset()
        done = False
        steps = 0

        while not done and steps < 2000:
            action = agent.choose_action(state)
            state, reward, done = env.step(action)
            env.render()
            steps += 1

        print (f"Fight {fight+1}: boss hp {env.boss['hp']}, player hp {env.player['hp']}")

if __name__ == "__main__":
    watch()