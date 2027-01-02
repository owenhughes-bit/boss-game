"""The training that happens during the break: the boss fights a copy of the player."""
import time

from agent import ReplayBuffer
from environment import BossFightEnv
from player_model import PlayerCopy, fit_player_copy

RECENT_FIGHTS = 3 #copy only the newest fights, so the boss keeps up when the player changes style
EXPLORE_START = 0.3
EXPLORE_END = 0.05


class BreakTraining:
    def __init__(self, agent, recordings, seconds):
        self.agent = agent
        self.seconds = seconds
        self.start = time.perf_counter()
        self.fights = 0
        self._work = self._train(recordings[-RECENT_FIGHTS:])

    def seconds_left(self):
        return max(0.0, self.seconds - (time.perf_counter() - self.start))

    def work_for(self, seconds):
        #train for a moment, then hand back control so the window can redraw
        stop = time.perf_counter() + min(seconds, self.seconds_left())
        while time.perf_counter() < stop:
            next(self._work)

    def finish(self):
        self.agent.epsilon = 0.0 #no random moves against the real player

    def _train(self, recordings):
        weights = yield from fit_player_copy(recordings)
        agent = self.agent
        agent.buffer = ReplayBuffer() #old experiences came from an older copy
        agent.target_net.load_state_dict(agent.policy_net.state_dict())
        env = BossFightEnv()

        while True:
            env.opponent_bot = PlayerCopy(weights)
            state = env.reset()
            done = False
            while not done:
                #explore less as the break runs out
                left = self.seconds_left() / self.seconds
                agent.epsilon = max(EXPLORE_END, EXPLORE_START * (1 - (1 - left) / 0.7))
                action = agent.choose_action(state)
                start_frame = env.frame
                next_state, reward, done = env.step_decision(action)
                agent.buffer.push(state, action, reward, next_state, done, env.frame - start_frame)
                agent.learn()
                state = next_state
                yield
            self.fights += 1
