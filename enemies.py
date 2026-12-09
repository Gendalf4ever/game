import arcade
from dataclasses import dataclass

@dataclass
class EnemyStats:
    name: str = "Enemy"
    hp: int = 100
    move_speed: float = 140.0
    gravity: float = 1400.0
    width: float = 42.0
    height: float = 54.0
    aggro_range: float = 500.0
    color: tuple[int, int, int] = (230, 70, 70)

class Enemy:
    def __init__(self, x: float, y: float, stats: EnemyStats | None = None) -> None:
        self.stats = stats or EnemyStats()
        self.x = x
        self.y = y
        self.width = self.stats.width
        self.height = self.stats.height
        self.vx = 0.0
        self.vy = 0.0
        self.hp = self.stats.hp
        self.alive = True
        self.on_ground = False

    def take_damage(self, amount: int, knockback_x: float = 0.0, knockback_y: float = 0.0) -> None:
        if not self.alive:
            return
        self.hp -= amount
        if knockback_x != 0.0:
            self.vx = knockback_x
        if knockback_y != 0.0:
            self.vy = knockback_y
        if self.hp <= 0:
            self.hp = 0
            self.alive = False

    def update_ai(self, target_x: float) -> None:
        if not self.alive:
            return
        dx = target_x - self.x
        if abs(dx) <= self.stats.aggro_range and abs(dx) > 14.0:
            self.vx = self.stats.move_speed if dx > 0 else -self.stats.move_speed
        else:
            self.vx = 0.0

    def update_world(self, dt: float, blocks: list, world_width: float) -> None:
        if not self.alive:
            return

        half_w = self.width / 2.0
        half_h = self.height / 2.0

        #horizontal movement and walls collision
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
        #vertical gravity and collision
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

    def draw(self) -> None:
        if not self.alive:
            return

        half_w = self.width / 2.0
        half_h = self.height / 2.0

        arcade.draw_lrbt_rectangle_filled(
            self.x - half_w,
            self.x + half_w,
            self.y - half_h,
            self.y + half_h,
            self.stats.color,
        )     

        #enemy hp bar
        hp_ratio = max(0.0, self.hp / self.stats.hp)
        bar_w = self.width
        bar_h = 6.0
        bar_y = self.y + half_h + 8.0

        arcade.draw_lrbt_rectangle_filled(
            self.x - bar_w / 2.0,
            self.x - bar_w / 2.0 + bar_w * hp_ratio,
            bar_y,
            bar_y + bar_h,
            (240, 60, 60),
        )           