import arcade
from pathlib import Path
from characters import CHARACTER_CONFIGS, Character
from levels import load_txt_level
import math

LEVEL_FILES = [
    Path("levels/level1.txt"),
    Path("levels/level2.txt"),
    Path("levels/level3.txt"),
]
TILE_SIZE = 48.0
FOLLOW_DISTANCE = 150.0

DEFAULT_KEYMAP = {
    "LEFT": (arcade.key.A , arcade.key.LEFT),
    "RIGHT": (arcade.key.D, arcade.key.RIGHT),
    "JUMP": (arcade.key.W, arcade.key.SPACE, arcade.key.UP),
    "SWAP_CHARACTER": (arcade.key.TAB, arcade.key.C),
    "SWAP_WEAPON": (arcade.key.Q, arcade.key.E),
    "SKILL": (arcade.key.F,)
}


window = arcade.Window(fullscreen=True)

class GameView(arcade.View):
    def __init__(self) -> None:
        super().__init__()
        self.floor_y = 60.0
        self.left_pressed = False
        self.right_pressed = False
        
        self.cam_x = 0.0
        self.mouse_x = 0   
        self.mouse_y = 0
        
        self.skill_is_being_used = False    
        self.skill_position = [0, 0]
        self.character_start_pos = [0, 0]
        self.tick_counter_skill_timer = 0
        
        #characters
        self.mark  = Character(CHARACTER_CONFIGS["mark"], x=280.0, y=250.0)
        self.sylvia = Character(CHARACTER_CONFIGS["sylvia"], x=190.0, y=250.0)
        
        #active player and companion
        self.active_player = self.mark
        self.companion = self.sylvia
        
        self.current_level_index = 0
        self.level = load_txt_level(LEVEL_FILES[self.current_level_index], TILE_SIZE)
        self._apply_spawns()
        
    def on_mouse_motion(self, x, y, dx, dy):  
        self.mouse_x = x
        self.mouse_y = y
    
    def use_skill(self) -> None:   
        if self.skill_is_being_used == False and self.active_player == self.sylvia:
            self.skill_position = [self.mouse_x + self.cam_x, self.mouse_y]
            self.character_start_pos = [self.active_player.x, self.active_player.y]
            self.skill_is_being_used = True
        
    def _apply_spawns(self) -> None:
        self.mark.x, self.mark.y = self.level.mark_spawn
        self.mark.vx = 0.0
        self.mark.vy = 0.0        
        
        self.sylvia.x, self.sylvia.y = self.level.sylvia_spawn        
        self.sylvia.vx = 0.0
        self.sylvia.vy = 0.0
    
    def load_level(self, index: int) -> None:
        if 0 <= index < len(LEVEL_FILES) and LEVEL_FILES[index].exists():
            self.current_level_index = index
            self.level = load_txt_level(LEVEL_FILES[index], TILE_SIZE)
            self._apply_spawns()        
        
    def swap_character(self) -> None:
        self.active_player, self.companion = self.companion, self.active_player    
    
    def update_companion_ai(self, leader: Character, follower: Character) -> None:
        dx = leader.x - follower.x
        abs_dx = abs(dx)
        
        if abs_dx > FOLLOW_DISTANCE:
            move_dir = 1 if dx > 0 else -1
            follower.set_move_input(move_dir)
        else: 
            follower.set_move_input(0)
            
        if leader.y - follower.y > 70.0 and abs_dx < 240.0 and follower.on_ground:
            follower.try_jump()        
                    
    def on_draw(self) -> None:    
        self.clear()
        
        offset_x = -self.cam_x
        
        for block in self.level.blocks:
            block.x += offset_x
            block.draw()
            block.x -= offset_x
        
        self.companion.x += offset_x
        self.companion.draw()
        self.companion.x -= offset_x
    
        self.active_player.x += offset_x
        self.active_player.draw()
        self.active_player.x -= offset_x
        
        arcade.draw_text(
            f"{self.active_player.stats.name} | HP: {self.active_player.hp}"
            f"{self.active_player.current_weapon}",
            x=20,
            y=self.window.height - 35,
            color=(230, 230, 230),
            font_size=14,
        )    
    
    def on_update(self, delta_time: float) -> None:
        dt = min(delta_time, 0.05)
        #movement
        move_dir = int(self.right_pressed) - int(self.left_pressed)
        self.active_player.set_move_input(move_dir)
        
        self.update_companion_ai(leader=self.active_player, follower=self.companion)

        self.mark.update_world(dt, self.level.blocks, self.level.width)
        self.sylvia.update_world(dt, self.level.blocks, self.level.width)

        #skills
        if self.skill_is_being_used == True:
            self.tick_counter_skill_timer += 1

            if self.active_player == self.sylvia:
                distance = math.sqrt((self.skill_position[0] - self.sylvia.x)**2 + (self.skill_position[1] - self.sylvia.y)**2)

                speed = 20

                if distance <= speed:
                    self.sylvia.x = self.skill_position[0]
                    self.sylvia.y = self.skill_position[1]
                    self.skill_is_being_used = False
                    self.tick_counter_skill_timer = 0
                else:
                    self.sylvia.x += ((self.skill_position[0] - self.sylvia.x) / distance) * speed
                    self.sylvia.y += ((self.skill_position[1] - self.sylvia.y) / distance) * speed
                
                if self.tick_counter_skill_timer == 30:
                    self.skill_is_being_used = False
                    self.tick_counter_skill_timer = 0
        
        #camera follow
        target_cam_x = self.active_player.x - self.window.width / 3.0
        max_cam_x = max(0.0, self.level.width - self.window.width)
        clamped_target = max(0.0, min(max_cam_x, target_cam_x))
        self.cam_x += (clamped_target - self.cam_x) * min(1.0, dt * 8.0)

    def on_key_press(self, key: int, modifiers: int) -> None:
        if key in DEFAULT_KEYMAP["LEFT"]:
            self.left_pressed=True
        elif key in DEFAULT_KEYMAP["RIGHT"]:
            self.right_pressed=True
        elif key in DEFAULT_KEYMAP["JUMP"]:
            self.active_player.try_jump()
        elif key in DEFAULT_KEYMAP["SWAP_WEAPON"]:
            self.active_player.next_weapon()   
        elif key in DEFAULT_KEYMAP["SWAP_CHARACTER"]:
            self.swap_character()    
        elif key in DEFAULT_KEYMAP["SKILL"]:
            self.use_skill()        
        elif key == arcade.key.ESCAPE:
            arcade.exit()         

    
    def on_key_release(self, key: int, modifiers: int) -> None:
        if key in DEFAULT_KEYMAP["LEFT"]:
            self.left_pressed = False
        elif key in DEFAULT_KEYMAP["RIGHT"]:
            self.right_pressed = False
            

#def main() -> None:
game = GameView()
window.show_view(game)
arcade.run()        


