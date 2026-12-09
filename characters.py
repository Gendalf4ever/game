from dataclasses import dataclass, field
import arcade

@dataclass
class CharacterStats:
    name: str
    role: str
    move_speed: float
    jump_speed: float
    gravity: float
    max_hp: int
    width: float = 44.0
    height: float = 64.0
    color: tuple[int, int, int] = (0, 220, 255)
    weapons: list[str] = field(default_factory=list)
    
    
CHARACTER_CONFIGS: dict[str, CharacterStats] = {
    "mark": CharacterStats(
        name="Марк",
        role="melee",
        move_speed=320.0,
        jump_speed=650.0,
        gravity=1400.0,
        max_hp = 150,
        width=46.0,
        height=66.0,
        color=(0,220,255),
        weapons=["katana", "axe", "bat"],
    ),
    "sylvia": CharacterStats(
        name="Сильвия",
        role="ranged",
        move_speed=350.0,
        jump_speed=680.0,
        gravity=1300.0,
        max_hp=100,
        width=40.0,
        height=60.0,
        color=(255, 90,160),
        weapons=["pistol", "smg", "rifle"],
    ),
}    

class Character:
    def __init__(self, stats: CharacterStats, x: float, y: float) -> None:
        self.stats = stats
        self.x = x
        self.y = y
        self.vx = 0.0
        self.vy = 0.0
        self.hp = stats.max_hp
        self.on_ground = False
        self.facing = 1 #1 = вправо, -1 = влево
        self.current_weapon = stats.weapons[0] if stats.weapons else None
        
    def set_move_input(self, move_dir: int) -> None:
        # move_dir: -1 (влево), 0 (стой), 1 (вправо).
        self.vx = move_dir * self.stats.move_speed
        if move_dir != 0:
            self.facing = move_dir
    
    
    def update_world(self, dt: float, blocks: list, world_width: float) -> None:
        half_w = self.stats.width / 2.0
        half_h = self.stats.height / 2.0
        
        #movement
        self.x += self.vx * dt
        self.x = max(half_w, min(world_width - half_w, self.x))
        
        for b in blocks:
            b_half_w = b.width / 2.0
            b_half_h = b.height / 2.0
            
            if abs(self.x - b.x) < half_w + b_half_w and abs(self.y - b.y) < half_h + b_half_h - 2.0:
                if self.vx > 0:
                    self.x = b.x - b_half_w - half_w
                elif self.vx < 0:
                    self.x = b.x + b_half_w + half_w
                
        #gravitation
        self.vy -= self.stats.gravity * dt
        self.y += self.vy * dt
        self.on_ground = False
        
        for b in blocks:
            b_half_w = b.width / 2.0
            b_half_h = b.height / 2.0
            if abs(self.x - b.x) < half_w + b_half_w - 2.0 and abs(self.y - b.y) < half_h + b_half_h:
               if self.vy <= 0 and self.y > b.y:
                   self.y = b.y + b_half_h + half_h
                   self.vy = 0.0
                   self.on_ground = True
               elif self.vy > 0 and self.y < b.y:
                   self.y = b.y - b_half_h - half_h
                   self.vy = 0.0
                                   
    
    def try_jump(self) -> None:
        if self.on_ground:
            self.vy = self.stats.jump_speed
            self.on_ground = False
    
    def next_weapon(self) -> None: 
        if len(self.stats.weapons) > 1 and self.current_weapon in self.stats.weapons:
          idx = self.stats.weapons.index(self.current_weapon)
          self.current_weapon = self.stats.weapons[(idx + 1) % len(self.stats.weapons)]
    
    
    def draw(self) -> None: 
        half_w = self.stats.width / 2.0
        half_h = self.stats.height /2.0
        arcade.draw_lrbt_rectangle_filled(
            self.x - half_w,
            self.x + half_w,
            self.y - half_h,
            self.y + half_h,
            self.stats.color,
        )
                         