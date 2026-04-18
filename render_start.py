import math
import pygame
from game import tiles

# ── Colours ──────────────────────────────────────────────────────────────────
_BG          = (18, 18, 38)
_GRID_LINE   = (28, 28, 52)
_CELL_FILL   = (30, 32, 60)
_CELL_BORDER = (55, 58, 95)
_ROAD        = (40, 40, 40)
_BRICK       = [(255, 100, 100), (100, 150, 255)]

# ── Demo animation data ───────────────────────────────────────────────────────
# Each entry: (row, col, tile_type_id, n_rotations)
# Path: (0,0)→(0,1)→(0,2)→(1,2)→(2,2)→(2,3)  start(0,0) end(2,3)
_SEQUENCE = [
    (0, 0, 0, 0),   # straight horiz  [1,3]
    (0, 1, 0, 0),   # straight horiz  [1,3]
    (0, 2, 1, 2),   # L-bend ×2       [2,3]  (left + down)
    (1, 2, 0, 1),   # straight vert   [0,2]
    (2, 2, 1, 3),   # L-bend ×3       [0,1]  (up + right)
    (2, 3, 0, 0),   # straight horiz  [1,3]
]
_PATH       = [(0,0),(0,1),(0,2),(1,2),(2,2),(2,3)]
_TILE_MS    = 520
_CAR_MS     = 300
_PAUSE_MS   = 900
_CYCLE_MS   = len(_SEQUENCE)*_TILE_MS + len(_PATH)*_CAR_MS + _PAUSE_MS

# Floating background decorations: (x_frac, y_frac, type_id, n_rot, phase_offset)
_FLOATERS = [
    (0.06, 0.11, 0, 0, 0.0), (0.18, 0.77, 1, 1, 1.2),
    (0.87, 0.17, 0, 1, 0.5), (0.91, 0.83, 1, 2, 2.1),
    (0.50, 0.91, 0, 0, 0.8), (0.27, 0.44, 1, 3, 1.7),
    (0.77, 0.57, 0, 1, 0.3), (0.11, 0.54, 1, 0, 1.4),
    (0.62, 0.07, 0, 0, 0.9), (0.34, 0.93, 1, 2, 2.5),
    (0.42, 0.22, 1, 0, 0.6), (0.73, 0.35, 0, 1, 1.9),
]

# ── Pre-built tile instances (computed once at import) ────────────────────────
def _make(type_id, n_rot):
    t = tiles[type_id].copy()
    for _ in range(n_rot):
        t.rotate()
    return t

_demo_tiles  = {(r, c): _make(tid, nr) for r, c, tid, nr in _SEQUENCE}
_float_tiles = [_make(tid, nr) for _, _, tid, nr, _ in _FLOATERS]

# ── Font cache ────────────────────────────────────────────────────────────────
_font_cache: dict = {}

def _font(size: int, bold: bool = False) -> pygame.font.Font:
    key = (size, bold)
    if key not in _font_cache:
        for fam in ("PingFang SC", "Arial", "Helvetica", None):
            try:
                _font_cache[key] = pygame.font.SysFont(fam, size, bold=bold)
                break
            except Exception:
                pass
    return _font_cache[key]

# ── Drawing helpers ───────────────────────────────────────────────────────────
def _roads(surf, conns, x, y, size, color, width):
    cx, cy = x + size//2, y + size//2
    if 3 in conns: pygame.draw.line(surf, color, (x,     cy), (cx,      cy), width)
    if 1 in conns: pygame.draw.line(surf, color, (cx,    cy), (x+size,  cy), width)
    if 0 in conns: pygame.draw.line(surf, color, (cx,     y), (cx,      cy), width)
    if 2 in conns: pygame.draw.line(surf, color, (cx,    cy), (cx,   y+size), width)


def _draw_floater(screen, tile, px, py, size, alpha):
    surf = pygame.Surface((size, size), pygame.SRCALPHA)
    r, g, b = _BRICK[tile.type_id % 2]
    pygame.draw.rect(surf, (r, g, b, alpha), (0, 0, size, size))
    _roads(surf, tile.get_connections(), 0, 0, size, (80, 80, 80, alpha), 2)
    screen.blit(surf, (px - size//2, py - size//2))


def _draw_demo_tile(screen, tile, x1, y1, cell):
    r, g, b = _BRICK[tile.type_id % 2]
    pygame.draw.rect(screen, (r, g, b), (x1+2, y1+2, cell-4, cell-4))
    hl = (min(255,r+80), min(255,g+80), min(255,b+80))
    sh = (max(0,r-60),   max(0,g-60),   max(0,b-60))
    pygame.draw.line(screen, hl, (x1+2, y1+2),    (x1+cell-2, y1+2),    2)
    pygame.draw.line(screen, hl, (x1+2, y1+2),    (x1+2,    y1+cell-2), 2)
    pygame.draw.line(screen, sh, (x1+cell-2, y1+2),(x1+cell-2,y1+cell-2),2)
    pygame.draw.line(screen, sh, (x1+2, y1+cell-2),(x1+cell-2,y1+cell-2),2)
    _roads(screen, tile.get_connections(), x1, y1, cell, _ROAD, max(4, cell//8))


# ── Main entry point ──────────────────────────────────────────────────────────
def draw_start_screen(screen, state):
    t  = pygame.time.get_ticks()
    w, h = screen.get_size()

    # Background fill + subtle grid
    screen.fill(_BG)
    for gx in range(0, w, 55):
        pygame.draw.line(screen, _GRID_LINE, (gx, 0), (gx, h))
    for gy in range(0, h, 55):
        pygame.draw.line(screen, _GRID_LINE, (0, gy), (w, gy))

    # Floating background tiles
    for idx, (fx, fy, *_, phase) in enumerate(_FLOATERS):
        alpha = int(35 + 20 * math.sin(t / 1100.0 + phase))
        py    = int(fy * h) + int(7 * math.sin(t / 1700.0 + phase))
        _draw_floater(screen, _float_tiles[idx], int(fx * w), py, 44, alpha)

    # ── Demo animation ────────────────────────────────────────────────────────
    cell     = min(70, max(40, (h - h//2 - 60) // 4))
    grid_px  = cell * 4
    gx_demo  = (w - grid_px) // 2
    gy_demo  = h // 2 + 20

    phase        = t % _CYCLE_MS
    tiles_shown  = min(len(_SEQUENCE), phase // _TILE_MS)
    car_phase    = phase - len(_SEQUENCE) * _TILE_MS
    car_idx      = min(len(_PATH)-1, int(car_phase // _CAR_MS)) if car_phase >= 0 else None

    # Grid cells
    for row in range(4):
        for col in range(4):
            rect = pygame.Rect(gx_demo + col*cell, gy_demo + row*cell, cell, cell)
            pygame.draw.rect(screen, _CELL_FILL,   rect)
            pygame.draw.rect(screen, _CELL_BORDER, rect, 1)

    # Start (green) / end (red) markers
    r_start = cell // 5
    pygame.draw.circle(screen, (0, 180, 80),
                       (gx_demo + cell//2,         gy_demo + cell//2),         r_start)
    pygame.draw.circle(screen, (200, 60, 60),
                       (gx_demo + 3*cell + cell//2, gy_demo + 2*cell + cell//2), r_start)

    # Placed tiles
    for i in range(tiles_shown):
        row, col, *_ = _SEQUENCE[i]
        _draw_demo_tile(screen, _demo_tiles[(row, col)],
                        gx_demo + col*cell, gy_demo + row*cell, cell)

    # Car
    if car_idx is not None:
        cr, cc = _PATH[car_idx]
        cx = gx_demo + cc*cell + cell//2
        cy = gy_demo + cr*cell + cell//2
        pygame.draw.circle(screen, (50,  70, 210), (cx, cy), cell//5 + 3)
        pygame.draw.circle(screen, (150, 170, 255), (cx, cy), cell//5 - 1)

    # ── Title ─────────────────────────────────────────────────────────────────
    title_sz = max(56, h // 8)
    sub_sz   = max(22, h // 24)
    hint_sz  = max(16, h // 32)

    title_f = _font(title_sz, bold=True)
    sub_f   = _font(sub_sz)
    hint_f  = _font(hint_sz)

    title_surf  = title_f.render("Logic Road",         True, (255, 215, 50))
    shadow_surf = title_f.render("Logic Road",         True, (55,  42,  5))
    sub_surf    = sub_f.render("Construction Game",    True, (170, 170, 210))

    ty = int(h * 0.10)
    tx = w//2 - title_surf.get_width()//2
    screen.blit(shadow_surf, (tx + 4, ty + 4))
    screen.blit(title_surf,  (tx,     ty))
    screen.blit(sub_surf, (w//2 - sub_surf.get_width()//2,
                            ty + title_surf.get_height() + 8))

    # "Press any key" — blinks every 650 ms
    if (t // 650) % 2 == 0:
        hint = hint_f.render("Press any key to start", True, (190, 190, 215))
        screen.blit(hint, (w//2 - hint.get_width()//2,
                           gy_demo + grid_px + 18))
