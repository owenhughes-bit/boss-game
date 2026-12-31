import torch
from environment import BossFightEnv
from agent import Agent
from bots import JumperBot
from environment import STATE_SIZE, ACTION_SIZE, ACTION_MAP

NUM_EPISODES = 2000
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

        decision_state = state
        decision_action = 0
        accumulated_reward = 0

        for t in range(MAX_STEPS): #frames within a fight
            #The boss only truly decides when idle; otherwise it's committed
            boss_is_idle = (env.boss['state'] == 'idle')

            if boss_is_idle:
                #Store the PREVIOUS decision's experience (now that it's resolved)
                agent.buffer.push(decision_state, decision_action, accumulated_reward, state, False)
                agent.learn()

                #start a NEW decision
                action = agent.choose_action(state)
                decision_state = state
                decision_action = action
                accumulated_reward = 0
            else:
                # committed - keep doing the same move, don't re-choose
                action = decision_action

            #log split (keep your action counter here if you want)
            move = ACTION_MAP[action]
            if env.player['onGround']:
                grounded_actions[move] = grounded_actions.get(move, 0) + 1
            else:
                airborne_actions[move] = airborne_actions.get(move, 0) + 1

            next_state, reward, done = env.step(action)
            accumulated_reward += reward
            total_reward += reward
            state = next_state
            step_count += 1

            if step_count % TARGET_UPDATE == 0:
                agent.target_net.load_state_dict(agent.policy_net.state_dict())

            if done:
                #store the final decision's experience with done=True
                agent.buffer.push(decision_state, decision_action, accumulated_reward, state, True)
                agent.learn()
                break


        #progress report every 50 episodes
        if episode % 10 == 0:
            print(f"Episode {episode} | rewardL {total_reward:.1f} | epsilon: {agent.epsilon:.3f} | boss hp: {env.boss['hp']} | player hp: {env.player['hp']}")


    torch.save(agent.policy_net.state_dict(), "boss_model.pth")
    print("Training done. Weights saved to boss_model.pth")
    print("\nBoss actions when player GROUNDED", grounded_actions)
    print("Boss actions when player AIRBORNE:", airborne_actions)

if __name__ == "__main__":
    train()