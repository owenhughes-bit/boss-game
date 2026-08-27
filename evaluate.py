import torch
from environment import BossFightEnv, STATE_SIZE, ACTION_SIZE
from agent import Agent
from bots import JumperBot
def evaluate(num_fights=100):
    env = BossFightEnv(opponent_bot=JumperBot())
    agent = Agent(STATE_SIZE, ACTION_SIZE)
    agent.policy_net.load_state_dict(torch.load("boss_model.pth"))
    agent.policy_net.eval()
    agent.epsilon = 0.0

    wins = 0
    boss_hp_total = 0
    for fight in range(num_fights):
        state = env.reset()
        done = False
        steps = 0
        while not done and steps < 2000:
            action = agent.choose_action(state)
            state, reward, done = env.step(action)
            steps += 1
        if env.boss['hp'] > 0 and env.player['hp'] <= 0:
            wins += 1
            boss_hp_total += max(env.boss['hp'], 0)

    print(f"Boss won {wins}/{num_fights} fights ({100*wins/num_fights:.0f}%)")
    print(f"Average boss HP at end: {boss_hp_total/num_fights:.1f} / 200")

if __name__ == "__main__":
    evaluate()
