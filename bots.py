import random

class JumperBot:
    """Jumps constantly, occasionally jump-attacks, rarely does a normal attack. Should be countered by the boss"""

    name = "jumper"

    def choose_action(self, env):
        player = env.player
        boss = env.boss

        if player['rect'].centerx < env.boss['rect'].centerx:
            toward = 'move_right'
        else:
            toward = 'move_left'

        distance = abs(player['rect'].centerx - boss['rect'].centerx)

        #if airborne, attack the boss. Otherwise, close in
        if not player['onGround']:
            if distance < 120:
                return 'jump_attack'
            return toward
        
        #on the ground, jump most of the itmer
        if distance < 150:
            if random.random() < 0.6:
                return 'jump'    
        if random.random() < 0.15:
            return 'jump'
        
        #otherwise drift towards the boss
        return toward