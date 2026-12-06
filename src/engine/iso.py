"""True 2:1 Isometric projection helpers and depth-sorting utilities."""

from src.engine.constants import TILE_W, TILE_H, ISO_ORIGIN_X, ISO_ORIGIN_Y


def grid_to_screen(col: float, row: float, z: float = 0.0) -> tuple[float, float]:
    """Convert grid (col, row, z) coordinates to screen (x, y) pixels."""
    sx = ISO_ORIGIN_X + (col - row) * (TILE_W * 0.5)
    sy = ISO_ORIGIN_Y + (col + row) * (TILE_H * 0.5) - z * TILE_H
    return sx, sy


def screen_to_grid(sx: float, sy: float) -> tuple[float, float]:
    """Convert screen (x, y) pixels (at z=0) to grid (col, row)."""
    dx = (sx - ISO_ORIGIN_X) / (TILE_W * 0.5)
    dy = (sy - ISO_ORIGIN_Y) / (TILE_H * 0.5)
    col = (dx + dy) * 0.5
    row = (dy - dx) * 0.5
    return col, row


def iso_depth(col: float, row: float, layer_bias: float = 0.0) -> float:
    """Painter's algorithm depth key: higher values are drawn later (closer to camera)."""
    return col + row + layer_bias
