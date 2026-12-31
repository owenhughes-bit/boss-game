import torch
import torch.nn as nn #the neural network
import random
from collections import deque
import torch.optim as optim

from environment import STATE_SIZE, ACTION_SIZE #input and output size

LEARNING_RATE = 0.0005
EPSILON_START = 1.0
EPSILON_END = 0.05
EPSILON_DECAY = 0.9999
GAMMA = 0.999 #discount per FRAME, so standing still for 100 frames is discounted as much as a 100-frame attack
REWARD_SCALE = 0.01 #keeps the numbers the network predicts small, which keeps learning steady
BATCH_SIZE = 64
TARGET_UPDATE = 500 #learning steps between copies of policy_net into target_net


class DQN(nn.Module): #every pytorch network is a class that inherits from nn.Module (the base class)
    def __init__(self, state_size, action_size):
        super().__init__() #calls nn.Module's setup. Without it the weight-tracking machinery isn't initialized.
        self.net = nn.Sequential( #container that chains layers in order
            nn.Linear(state_size, 64),
            nn.ReLU(), #silences negative numbers
            nn.Linear(64, 64),
            nn.ReLU(),
            nn.Linear(64, action_size),
        )

    def forward(self, x): #given the input x, run it through self.net and return the result
        return self.net(x)


class ReplayBuffer: #grabs a random handful from across all stored history to keep sample diverse and training stable.
    def __init__(self, capacity=50000):
        self.buffer = deque(maxlen=capacity)

    def push(self, state, action, reward, next_state, done, frames):
        self.buffer.append((state, action, reward, next_state, done, frames))

    def sample(self, batch_size):
        return random.sample(self.buffer, batch_size)

    def __len__(self):
        return len(self.buffer)

class Agent:
    def __init__(self, state_size, action_size):
        self.action_size = action_size

        #the two networks
        self.policy_net = DQN(state_size, action_size) #gets trained
        self.target_net = DQN(state_size, action_size) #provides stable targets to predict next_state's Q value
        self.target_net.load_state_dict(self.policy_net.state_dict()) #copies the policy_net's weights into the target net so they stay identical
        self.target_net.eval() #puts target_net into evaluation mode

        self.optimizer = optim.Adam(self.policy_net.parameters(), lr=LEARNING_RATE) #adjusts the weights using gradients autograd computes
        self.buffer = ReplayBuffer()

        #epsilon (exploration) schedule
        self.epsilon = EPSILON_START
        self.learn_steps = 0

    def choose_action(self, state):
        #explore: random action with probability epsilon
        if random.random() < self.epsilon:
            return random.randint(0, self.action_size - 1) #Does random moves early in trains to discover untried actions, decays over time.
        #exploit: best action according to the plicy network
        with torch.no_grad(): #prevents tracking during the deciding step that doesn't need to be tracked
            state_tensor = torch.tensor(state, dtype=torch.float32)
            q_values = self.policy_net(state_tensor)
            return torch.argmax(q_values).item()

    def learn(self):
        #don't train until we have enough experiences to fill a batch
        if len(self.buffer) < BATCH_SIZE:
            return

        #grab a random batch and split it into its six parts
        batch = self.buffer.sample(BATCH_SIZE)
        states, actions, rewards, next_states, dones, frames = zip(*batch) #turns a list of 64 six-tuples into six lists of 64, all states together

        #convert each part into a tensor
        states = torch.tensor(states, dtype=torch.float32)
        actions = torch.tensor(actions,dtype=torch.int64)
        rewards = torch.tensor(rewards, dtype=torch.float32) * REWARD_SCALE
        next_states = torch.tensor(next_states, dtype=torch.float32)
        dones = torch.tensor(dones, dtype=torch.float32)
        frames = torch.tensor(frames, dtype=torch.float32)

        #what the policy net CURRENTLY predicts for the actions we actually took, 64 numbers (for 64 states)
        current_q = self.policy_net(states).gather(1, actions.unsqueeze(1)).squeeze(1)

        #what the target SHOULD be: reward + discounted best next-state value
        with torch.no_grad():
            #policy_net picks the best next move and target_net scores it (double DQN).
            #letting one network do both makes it overrate moves that got lucky.
            best_next = self.policy_net(next_states).argmax(1, keepdim=True)
            next_q = self.target_net(next_states).gather(1, best_next).squeeze(1)
            target_q = rewards + GAMMA ** frames * next_q * (1 - dones)

        loss = nn.functional.smooth_l1_loss(current_q, target_q)

        #adjust the weights to reduce that wrongness
        self.optimizer.zero_grad() # clears out gradient info from last step
        loss.backward() # this is the backward pass. Makes autograd walk back throug hevery operation (grad_fn tags) computing wrongness weight for every grade
        self.optimizer.step() #takes the gradients from loss.backward() and nudges every weight a little in teh direction that recues the loss

        #refresh the target net every so often
        self.learn_steps += 1
        if self.learn_steps % TARGET_UPDATE == 0:
            self.target_net.load_state_dict(self.policy_net.state_dict())

        #decay epsilon (explore less over time)
        if self.epsilon > EPSILON_END:
            self.epsilon *= EPSILON_DECAY
