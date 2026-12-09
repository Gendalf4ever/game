from dataclasses import dataclass, field
from pathlib import Path
import arcade


@dataclass
class RectBlock:
    x: float
    y: float
    width: float
    height: float
    color: tuple[int, int, int] = (70, 75, 85)

    def draw(self) -> None:
        half_w = self.width / 2.0
        half_h = self.height / 2.0
        arcade.draw_lrbt_rectangle_filled(
            self.x - half_w,
            self.x + half_w,
            self.y - half_h,
            self.y + half_h,
            self.color,
        )


@dataclass
class LevelData:
    blocks: list[RectBlock] = field(default_factory=list)
    mark_spawn: tuple[float, float] = (280.0, 200.0)
    sylvia_spawn: tuple[float, float] = (190.0, 200.0)
    width: float = 1280.0
    height: float = 720.0


def load_txt_level(filepath: str | Path, tile_size: float = 48.0) -> LevelData:
    path = Path(filepath)
    raw_lines = path.read_text(encoding="utf-8").splitlines()

    while raw_lines and raw_lines[-1].strip() == "":
        raw_lines.pop()

    if not raw_lines:
        return LevelData()

    rows = list(reversed(raw_lines))
    max_cols = max(len(row) for row in rows)

    blocks: list[RectBlock] = []
    mark_spawn = (280.0, 200.0)
    sylvia_spawn = (190.0, 200.0)

    for row_idx, row in enumerate(rows):
        for col_idx, ch in enumerate(row):
            center_x = col_idx * tile_size + tile_size / 2.0
            center_y = row_idx * tile_size + tile_size / 2.0

            if ch == "#":
                blocks.append(
                    RectBlock(
                        x=center_x,
                        y=center_y,
                        width=tile_size,
                        height=tile_size,
                    )
                )
            elif ch == "M":
                mark_spawn = (center_x, center_y)
            elif ch == "S":
                sylvia_spawn = (center_x, center_y)

    return LevelData(
        blocks=blocks,
        mark_spawn=mark_spawn,
        sylvia_spawn=sylvia_spawn,
        width=max_cols * tile_size,
        height=len(rows) * tile_size,
    )