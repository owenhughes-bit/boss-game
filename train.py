import torch
from environment import BossFightEnv
from agent import Agent
from bots import JumperBot
from environment import STATE_SIZE, ACTION_SIZE, ACTION_MAP

NUM_EPISODES = 500
MAX_STEPS = 2000
TARGET_UPDATE = 1000

def train():
    env = BossFightEnv(opponent_bot=JumperBot())
    agent = Agent(STATE_SIZE, ACTION_SIZE)

    step_count = 0

    grounded_actions = {}
    airborne_actions = {}

    for episode in range(NUM_EPISODES): # one full fight each
        state = env.reset()
        total_reward = 0

        for t in range(MAX_STEPS): #frames within a fight
            action = agent.choose_action(state)

            move = ACTION_MAP[action]
            if env.player['onGround']:
                grounded_actions[move] = grounded_actions.get(move, 0) + 1
            else:
                airborne_actions[move] = airborne_actions.get(move, 0) + 1

            next_state, reward, done = env.step(action)

            agent.buffer.push(state, action, reward, next_state, done)
            agent.learn()

            state = next_state
            total_reward += reward
            step_count += 1

            #periodically sync the target net to the policy net
            if step_count % TARGET_UPDATE == 0:
                agent.target_net.load_state_dict(agent.policy_net.state_dict())

            if done: break

        #progress report every 50 episodes
        if episode % 10 == 0:
            print(f"Episode {episode} | rewardL {total_reward:.1f} | epsilon: {agent.epsilon:.3f} | boss hp: {env.boss['hp']} | player hp: {env.player['hp']}")


    torch.save(agent.policy_net.state_dict(), "boss_model.pth")
    print("Training done. Weights saved to boss_model.pth")
    print("\nBoss actions when player GROUNDED", grounded_actions)
    print("Boss actions when player AIRBORNE:", airborne_actions)

if __name__ == "__main__":
    train()