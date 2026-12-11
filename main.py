import arcade
from pathlib import Path
from characters import CHARACTER_CONFIGS, Character
from levels import load_txt_level
import math
from enemies import EnemyStats, Enemy
import random
from menu import PauseMenuView

MIN_WAVE_SIZE = 3
MAX_WAVE_SIZE = 7

LEVEL_CONFIGS = [
    {"mode": "waves", "enemy_budget": 1}, #20
    {"mode": "waves", "enemy_budget": 1}, #30 
    {"mode": "boss", "enemy_budget": 0},
]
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
BOSS_STATS = EnemyStats(
    name="Boss",
    hp=1000,
    move_speed = 110.0,
    gravity = 1400.0,
    width = 88.0,
    height = 110.0,
    aggro_range=3000.0,
    color=(175, 45, 190),
)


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
        self.mark_aoe_cooldown = 0.0
        
        #active player and companion
        self.active_player = self.mark
        self.companion = self.sylvia
        
        self.current_level_index = 0
        self.level = load_txt_level(LEVEL_FILES[self.current_level_index], TILE_SIZE)
        self._apply_spawns()

        #aoe
        self.attack_effect_timer = 0.0
        self.attack_effect_pos = (0.0, 0.0)
        self.attack_effect_radius = 120.0

        #enemies
        self.enemies: list[Enemy] = []
        self.total_level_enemies = 0
        self.remaining_to_spawn = 0
        self.wave_number = 0

        self.current_level_index = 0
        self.level = load_txt_level(LEVEL_FILES[self.current_level_index], TILE_SIZE)
        self._apply_spawns()
        self._setup_level_encounters()

    def on_hide_view(self) -> None:
        self.left_pressed = False
        self.right_pressed = False

    def _find_spawn_y_above_blocks(self, x: float, fallback_y: float) -> float:
        highest_top: float | None = None
        for b in self.level.blocks:
            half_w = b.width / 2.0
            if (b.x - half_w) <= x <= (b.x + half_w):
                top_y = b.y + b.height / 2.0
                if highest_top is None or top_y > highest_top:
                    highest_top = top_y
        if highest_top is not None:
            return highest_top + 40.0
        return fallback_y

    def _spawn_next_wave(self) -> None:
        if self.remaining_to_spawn <= 0:
            return

        wave_count = min(
            random.randint(MIN_WAVE_SIZE, MAX_WAVE_SIZE),
            self.remaining_to_spawn,
        )
        self.wave_number += 1

        view_w = float(self.window.width)
        margin = 90.0
        enemy_half_w = 24.0
        min_x = enemy_half_w + 10.0
        max_x = max(min_x, self.level.width - enemy_half_w - 10.0)
        for i in range(wave_count):
            from_right = (i % 2 == 0)
            if from_right:
                raw_x = self.cam_x + view_w + margin + i * 55.0
            else:
                raw_x = self.cam_x - margin - i * 55.0

            if raw_x > max_x:
                raw_x = max(min_x, min(max_x, self.cam_x - margin - i * 55.00))
            if raw_x < min_x:
                raw_x = max(min_x, min(max_x, self.cam_x + view_w + margin + i * 55.0))

            spawn_x = max(min_x, min(max_x, raw_x))
            spawn_y = self._find_spawn_y_above_blocks(spawn_x, self.level.mark_spawn[1] + 40.0)
            self.enemies.append(Enemy(x=spawn_x, y=spawn_y))

        self.remaining_to_spawn -= wave_count


    def _go_to_next_level(self) -> None:
        next_index = self.current_level_index + 1
        if next_index < len(LEVEL_FILES) and LEVEL_FILES[next_index].exists():
            self.current_level_index = next_index
            self.level = load_txt_level(LEVEL_FILES[self.current_level_index], TILE_SIZE)
            self._apply_spawns()
            self._setup_level_encounters()

    def on_mouse_press(self, x: float, y: float, button: int, modifiers: int) -> None:
        if button != arcade.MOUSE_BUTTON_LEFT:
            return
        world_mouse_x = x + self.cam_x
        world_mouse_y = float(y)
        
        if world_mouse_x < self.active_player.x:
            self.active_player.facing = -1
        elif world_mouse_x > self.active_player.x:
            self.active_player.facing = 1
        
        if self.active_player == self.mark:
            weapon_stats = {
                "katana": (115.0, 45),
                "axe": (105.0, 65),
                "bat": (125.0, 35),
            }.get(self.mark.current_weapon or "", (115.0, 45))
            reach, damage = weapon_stats
        else: 
            reach = 95.0
            damage = 25
        
        best_enemy: Enemy | None = None
        best_score: float | None = None
        
        for enemy in self.enemies:
            if not enemy.alive:
                continue
            dist_to_player = math.hypot(
                enemy.x - self.active_player.x,
                enemy.y - self.active_player.y,
            )
            max_dist = reach + max(enemy.width, enemy.height) * 0.5
            if dist_to_player > max_dist:
                continue
            
            dist_to_cursor = math.hypot(
                enemy.x - world_mouse_x,
                enemy.y - world_mouse_y,
            )
            score = dist_to_cursor * 0.6 + dist_to_player * 0.4
            if best_score is None or score < best_score:
                best_score = score
                best_enemy = enemy
        
        if best_enemy is not None:
            kb_dir = 1.0 if best_enemy.x >= self.active_player.x else -1.0
            kb_scale = 0.25 if getattr(best_enemy, "is_boss", False) else 1.0
            best_enemy.take_damage(
                damage,
                knockback_x=kb_dir * 180 * kb_scale,
                knockback_y=120.0 * kb_scale
            )    
        

    def _setup_level_encounters(self) -> None:
        cfg = LEVEL_CONFIGS[self.current_level_index]
        mode = cfg["mode"]
        self.enemies: list[Enemy] = []
        self.remaining_to_spawn = 0

        if mode == "waves":
            budget = cfg["enemy_budget"]
            self.total_level_enemies = budget
            self.remaining_to_spawn = budget
            self.wave_number = 0
            self._spawn_next_wave()
        elif mode == "boss":
            self.total_level_enemies = 1
            boss_x = min(
                self.level.width - 220.0,
                max(250.0, self.level.mark_spawn[0] + 520.0),
            )
            boss_y = self._find_spawn_y_above_blocks(
                boss_x, self.level.mark_spawn[1] + 60.0
            )
            boss = Enemy(x=boss_x, y=boss_y, stats=BOSS_STATS)
            boss.is_boss = True
            self.enemies.append(boss)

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

        self.cam_x = max(0.0, self.active_player.x - self.window.width / 3.0)
    
    def load_level(self, index: int) -> None:
        if 0 <= index < len(LEVEL_FILES) and LEVEL_FILES[index].exists():
            self.current_level_index = index
            self.level = load_txt_level(LEVEL_FILES[index], TILE_SIZE)
            self._apply_spawns()
            self._setup_level_encounters()        
        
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
        
        remaining_total = len(self.enemies) + self.remaining_to_spawn
        
        arcade.draw_text(
            f"{self.active_player.stats.name} | HP: {self.active_player.hp}"
            f" {self.active_player.current_weapon} | Enemies: {remaining_total}",
            
            x=20,
            y=self.window.height - 35,
            color=(230, 230, 230),
            font_size=14,
        ) 

    #enemy drawing
        for enemy in self.enemies:
            if enemy.alive:
                enemy.x += offset_x
                enemy.draw()
                enemy.x -= offset_x

        if self.attack_effect_timer > 0.0:
            arcade.draw_circle_outline(
                self.attack_effect_pos[0] + offset_x,
                self.attack_effect_pos[1],
                self.attack_effect_radius,
                (255, 220, 80),
                border_width=3,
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
        #enemy spawn
        alive_enemies = [e for e in self.enemies if e.alive]
        for enemy in alive_enemies:
            #attack nearest character
            dist_mark = math.hypot(enemy.x - self.mark.x, enemy.y - self.mark.y)
            dist_sylvia = math.hypot(enemy.x - self.sylvia.x, enemy.y - self.sylvia.y)
            nearest_hero = self.mark if dist_mark <= dist_sylvia else self.sylvia
            
            enemy.update_ai(self.active_player.x, dt)
            enemy.update_world(dt, self.level.blocks, self.level.width)
            enemy.try_attack(nearest_hero)
        self.enemies = alive_enemies
        
        if self.active_player.hp <= 0:
            if self.companion.hp > 0:
                self.swap_character()
            else:
                self.mark.hp = self.mark.stats.max_hp
                self.sylvia.hp = self.sylvia.stats.max_hp
                self.load_level(self.current_level_index)
                return
        
        if len(self.enemies) == 0:
            if self.remaining_to_spawn > 0:
                self._spawn_next_wave()
            else:
                self._go_to_next_level()    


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
            self.window.show_view(PauseMenuView(self))         

    
    def on_key_release(self, key: int, modifiers: int) -> None:
        if key in DEFAULT_KEYMAP["LEFT"]:
            self.left_pressed = False
        elif key in DEFAULT_KEYMAP["RIGHT"]:
            self.right_pressed = False
            

#def main() -> None:
game = GameView()
window.show_view(game)
arcade.run()        


