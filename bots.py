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


#helpers shared by the bots below
def gap(env):
    #empty space between the player and the boss
    player, boss = env.player['rect'], env.boss['rect']
    return max(boss.left - player.right, player.left - boss.right)

def move_toward_boss(env):
    if env.player['rect'].centerx < env.boss['rect'].centerx:
        return 'move_right'
    return 'move_left'

def facing_boss(env):
    return (env.player['facing'] == 'right') == (move_toward_boss(env) == 'move_right')


class RusherBot:
    """Runs straight at the boss and never stops swinging. Countered by fast attacks"""

    name = "rusher"

    def choose_action(self, env):
        if gap(env) > 30 or not facing_boss(env):
            return move_toward_boss(env)
        if random.random() < 0.3:
            return 'heavy'
        return 'light'


class ParrierBot:
    """Waits for an attack, parries most of them, then punishes. Countered by feints"""

    name = "parrier"

    def choose_action(self, env):
        boss = env.boss

        #parry just before the attack lands, but miss some like a person would
        if boss['state'] == 'windup' and boss['state_timer'] == 3 and gap(env) < 120:
            if random.random() < 0.7:
                return 'parry'

        #hit back while the boss is open, and sometimes for no reason
        if boss['state'] in ('recovery', 'stunned') or random.random() < 0.02:
            if gap(env) > 45 or not facing_boss(env):
                return move_toward_boss(env)
            return 'heavy' if boss['state'] == 'stunned' else 'light'

        if gap(env) > 50:
            return move_toward_boss(env)
        return 'nothing'


ALL_BOTS = [JumperBot, RusherBot, ParrierBot]
