import math
import pygame
from game import GRID_SIZE, tiles, challenges, WHITE, get_elapsed

# ── Menu card constants ───────────────────────────────────────────────────────
_CARD_GAP     = 14
_LIST_TOP     = 115
_LIST_PAD     = 20
_SECT_LABEL_H = 32   # height of section header row

_LEVEL_ACCENTS = [
    (70,  130, 220), (70,  180, 100), (220, 150,  50),
    (160,  80, 210), (220,  80,  80), (60,  190, 190),
    (220, 130, 190), (150, 190,  50),
]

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


def menu_layout(state):
    """Shared layout metrics used by both render and input.

    Returns:
        (content_w, cx, list_top, list_h, sq, max_scroll,
         official_grid_y, custom_grid_y)

    official_grid_y / custom_grid_y are y-offsets from the top of the
    scrollable content area (add list_top, subtract scroll for screen-y).
    """
    content_w = min(520, state.screen_width - 40)
    cx        = state.screen_width // 2 - content_w // 2
    sq        = (content_w - _CARD_GAP) // 2   # square card side length
    list_h    = state.screen_height - _LIST_TOP - _LIST_PAD

    n_official = sum(1 for c in challenges if not c.get('custom'))
    n_custom   = sum(1 for c in challenges if c.get('custom'))

    n_official_rows = max(1, math.ceil(n_official / 2))
    n_custom_rows   = math.ceil(max(n_custom + 1, 1) / 2)   # +1 for create btn

    official_grid_y = _CARD_GAP + _SECT_LABEL_H
    custom_grid_y   = (official_grid_y
                       + n_official_rows * (sq + _CARD_GAP)
                       + 20 + _SECT_LABEL_H)

    total_h    = custom_grid_y + n_custom_rows * (sq + _CARD_GAP) + _CARD_GAP
    max_scroll = max(0.0, float(total_h - list_h))
    return content_w, cx, _LIST_TOP, list_h, sq, max_scroll, official_grid_y, custom_grid_y


BRICK_COLORS = [
    (255, 100, 100),
    (100, 150, 255),
    (100, 255, 100),
    (255, 200, 100),
    (200, 100, 255),
    (255, 255, 100),
]


def draw_grid(screen, state):
    for i in range(GRID_SIZE):
        for j in range(GRID_SIZE):
            rect = pygame.Rect(j * state.cell_size, i * state.cell_size, state.cell_size, state.cell_size)
            pygame.draw.rect(screen, (0, 0, 0), rect, 1)
            if state.grid[i][j] is not None:
                draw_tile(screen, state, i, j, state.grid[i][j])

            if state.selected_grid_pos == (i, j):
                pygame.draw.rect(screen, (0, 100, 255), rect, 3)


def draw_tile(screen, state, i, j, tile):
    conns = tile.get_connections()
    brick_color = BRICK_COLORS[tile.type_id % len(BRICK_COLORS)]
    x1 = j * state.cell_size
    y1 = i * state.cell_size
    x2 = (j + 1) * state.cell_size
    y2 = (i + 1) * state.cell_size
    center_x = (x1 + x2) // 2
    center_y = (y1 + y2) // 2

    pygame.draw.rect(screen, brick_color, (x1 + 2, y1 + 2, x2 - x1 - 4, y2 - y1 - 4))

    highlight_color = tuple(min(255, c + 80) for c in brick_color)
    pygame.draw.line(screen, highlight_color, (x1 + 2, y1 + 2), (x2 - 2, y1 + 2), 2)
    pygame.draw.line(screen, highlight_color, (x1 + 2, y1 + 2), (x1 + 2, y2 - 2), 2)

    shadow_color = tuple(max(0, c - 60) for c in brick_color)
    pygame.draw.line(screen, shadow_color, (x2 - 2, y1 + 2), (x2 - 2, y2 - 2), 2)
    pygame.draw.line(screen, shadow_color, (x1 + 2, y2 - 2), (x2 - 2, y2 - 2), 2)

    road_color = (50, 50, 50)
    if 3 in conns:
        pygame.draw.line(screen, road_color, (x1, center_y), (center_x, center_y), 8)
    if 1 in conns:
        pygame.draw.line(screen, road_color, (center_x, center_y), (x2, center_y), 8)
    if 0 in conns:
        pygame.draw.line(screen, road_color, (center_x, y1), (center_x, center_y), 8)
    if 2 in conns:
        pygame.draw.line(screen, road_color, (center_x, center_y), (center_x, y2), 8)

    stud_radius = 3
    stud_color = (100, 100, 100)
    if 0 in conns:
        pygame.draw.circle(screen, stud_color, (center_x, y1 + 5), stud_radius)
    if 1 in conns:
        pygame.draw.circle(screen, stud_color, (x2 - 5, center_y), stud_radius)
    if 2 in conns:
        pygame.draw.circle(screen, stud_color, (center_x, y2 - 5), stud_radius)
    if 3 in conns:
        pygame.draw.circle(screen, stud_color, (x1 + 5, center_y), stud_radius)

    if state.selected_grid_pos == (i, j):
        button_size = 20
        button_gap = 4

        rotate_x = x2 - button_size - 2
        rotate_y = y2 - button_size - 2
        rotate_rect = pygame.Rect(rotate_x, rotate_y, button_size, button_size)
        pygame.draw.rect(screen, (100, 200, 100), rotate_rect)
        pygame.draw.rect(screen, (0, 0, 0), rotate_rect, 1)
        pygame.draw.circle(screen, (0, 0, 0), (rotate_x + button_size // 2, rotate_y + button_size // 2), 3)
        state.rotate_button_rect = rotate_rect

        delete_x = x2 - button_size * 2 - button_gap - 2
        delete_y = y2 - button_size - 2
        delete_rect = pygame.Rect(delete_x, delete_y, button_size, button_size)
        pygame.draw.rect(screen, (200, 100, 100), delete_rect)
        pygame.draw.rect(screen, (0, 0, 0), delete_rect, 1)
        pygame.draw.line(screen, (0, 0, 0), (delete_x + 4, delete_y + 4), (delete_x + button_size - 4, delete_y + button_size - 4), 2)
        pygame.draw.line(screen, (0, 0, 0), (delete_x + button_size - 4, delete_y + 4), (delete_x + 4, delete_y + button_size - 4), 2)
        state.delete_button_rect = delete_rect


def draw_start_end(screen, state):
    start_i, start_j = challenges[state.current_challenge]['start']
    end_i, end_j = challenges[state.current_challenge]['end']

    start_x = start_j * state.cell_size + state.cell_size // 2
    start_y = start_i * state.cell_size + state.cell_size // 2
    end_x = end_j * state.cell_size + state.cell_size // 2
    end_y = end_i * state.cell_size + state.cell_size // 2

    pygame.draw.circle(screen, (0, 200, 0), (start_x, start_y), 22)
    pygame.draw.circle(screen, (0, 255, 0), (start_x, start_y), 18)
    pygame.draw.circle(screen, (100, 255, 100), (start_x - 5, start_y - 5), 6)

    pygame.draw.circle(screen, (200, 0, 0), (end_x, end_y), 22)
    pygame.draw.circle(screen, (255, 0, 0), (end_x, end_y), 18)
    pygame.draw.circle(screen, (255, 100, 100), (end_x + 5, end_y + 5), 6)


def draw_car(screen, state):
    if state.car_pos:
        i, j = state.car_pos
        pygame.draw.rect(screen, (0, 0, 255), (j * state.cell_size + state.cell_size // 4, i * state.cell_size + state.cell_size // 4, state.cell_size // 2, state.cell_size // 2))


def draw_tile_preview(screen, tile, x, y, size, border=False, grayed=False):
    brick_color = BRICK_COLORS[tile.type_id % len(BRICK_COLORS)]
    if grayed:
        brick_color = tuple(max(0, c - 80) for c in brick_color)

    pygame.draw.rect(screen, brick_color, (x + 1, y + 1, size - 2, size - 2))

    highlight_color = tuple(min(255, c + 80) for c in brick_color)
    pygame.draw.line(screen, highlight_color, (x + 1, y + 1), (x + size - 1, y + 1), 1)
    pygame.draw.line(screen, highlight_color, (x + 1, y + 1), (x + 1, y + size - 1), 1)

    shadow_color = tuple(max(0, c - 60) for c in brick_color)
    pygame.draw.line(screen, shadow_color, (x + size - 1, y + 1), (x + size - 1, y + size - 1), 1)
    pygame.draw.line(screen, shadow_color, (x + 1, y + size - 1), (x + size - 1, y + size - 1), 1)

    if border:
        pygame.draw.rect(screen, (50, 150, 250), (x - 2, y - 2, size + 4, size + 4), 3)

    conns = tile.get_connections()
    center_x = x + size // 2
    center_y = y + size // 2
    road_color = (50, 50, 50) if not grayed else (120, 120, 120)

    if 3 in conns:
        pygame.draw.line(screen, road_color, (x, center_y), (center_x, center_y), 2)
    if 1 in conns:
        pygame.draw.line(screen, road_color, (center_x, center_y), (x + size, center_y), 2)
    if 0 in conns:
        pygame.draw.line(screen, road_color, (center_x, y), (center_x, center_y), 2)
    if 2 in conns:
        pygame.draw.line(screen, road_color, (center_x, center_y), (center_x, y + size), 2)


def render_hud(screen, state, font):
    pygame.draw.rect(screen, (240, 240, 240), (state.grid_area, 0, state.palette_width, state.screen_height))
    pygame.draw.line(screen, (0, 0, 0), (state.grid_area, 0), (state.grid_area, state.screen_height), 2)

    text = font.render(challenges[state.current_challenge]['description'], True, (0, 0, 0))
    screen.blit(text, (10, 10))

    title = font.render("Palette", True, (0, 0, 0))
    screen.blit(title, (state.grid_area + 10, 10))

    tile_size = 50
    palette_x = state.grid_area + 10
    palette_y = 40

    for idx, tile_id in enumerate(challenges[state.current_challenge]['available_tiles']):
        item_y = palette_y + idx * (tile_size + 15)
        remaining = state.tile_remaining[idx] if idx < len(state.tile_remaining) else 0
        selected = idx == state.selected_tile
        grayed = remaining <= 0
        draw_tile_preview(screen, tiles[tile_id], palette_x, item_y, tile_size, border=selected, grayed=grayed)
        count_color = (180, 0, 0) if remaining <= 0 else (0, 0, 0)
        count_text = font.render(f"x{remaining}", True, count_color)
        screen.blit(count_text, (palette_x + tile_size + 8, item_y + tile_size // 2 - font.get_height() // 2))

    if state.dragging and state.drag_pos and state.drag_tile is not None:
        preview_x = state.drag_pos[0] + state.drag_preview_offset[0]
        preview_y = state.drag_pos[1] + state.drag_preview_offset[1]
        draw_tile_preview(screen, state.drag_tile, preview_x, preview_y, tile_size)

    if state.message and state.message_timer > 0:
        color = (0, 200, 0) if "successful" in state.message else (200, 0, 0)
        message_text = font.render(state.message, True, color)
        screen.blit(message_text, (state.grid_area // 2 - message_text.get_width() // 2, state.screen_height - 40))
        state.message_timer -= 1

    # Timer
    elapsed = get_elapsed(state)
    mins, secs = divmod(int(elapsed), 60)
    timer_color = (0, 160, 0) if not state.is_solved else (100, 100, 100)
    timer_text = font.render(f"Time: {mins:02d}:{secs:02d}", True, timer_color)
    screen.blit(timer_text, (state.grid_area + 10, state.screen_height - 70))

    # Score (shown after solving)
    if state.is_solved:
        score_text = font.render(f"Score: {state.score}", True, (200, 140, 0))
        screen.blit(score_text, (state.grid_area + 10, state.screen_height - 48))
        tiles_used = sum(1 for row in state.grid for cell in row if cell is not None)
        detail = font.render(f"Tiles: {tiles_used}  +{max(0, (8-tiles_used)*250)} eff", True, (120, 120, 120))
        screen.blit(detail, (state.grid_area + 10, state.screen_height - 26))

    back_button_rect = pygame.Rect(state.screen_width - 100, 10, 80, 30)
    pygame.draw.rect(screen, (200, 200, 200), back_button_rect)
    pygame.draw.rect(screen, (0, 0, 0), back_button_rect, 2)
    back_text = font.render("Back", True, (0, 0, 0))
    screen.blit(back_text, (back_button_rect.x + 10, back_button_rect.y + 5))


def delete_icon_rect(card_x, card_w, card_y):
    """Rect of the × delete icon — top-right corner of the square card."""
    return pygame.Rect(card_x + card_w - 30, card_y + 6, 24, 24)


def _draw_level_card(screen, font, challenge, display_num, x, y, sq):
    """Draw a square level card.  display_num is 1-based within its section."""
    is_custom = challenge.get('custom', False)
    accent    = (200, 165, 40) if is_custom else _LEVEL_ACCENTS[(display_num - 1) % len(_LEVEL_ACCENTS)]
    bg        = (42, 44, 72)

    pygame.draw.rect(screen, bg,     (x, y, sq, sq), border_radius=10)
    pygame.draw.rect(screen, accent, (x, y, 6,  sq), border_radius=4)   # left strip
    pygame.draw.rect(screen, tuple(max(0, c - 20) for c in bg),
                     (x, y, sq, sq), 1, border_radius=10)

    # Number badge (top-left)
    badge_r = 16
    bx, by_ = x + badge_r + 10, y + badge_r + 10
    pygame.draw.circle(screen, accent, (bx, by_), badge_r)
    num_s = font.render(str(display_num), True, (255, 255, 255))
    screen.blit(num_s, (bx - num_s.get_width() // 2, by_ - num_s.get_height() // 2))

    # Description — centred, truncated to fit
    card_font = _font(max(13, sq // 14))
    desc = ("★ " if is_custom else "") + challenge['description']
    max_w = sq - 24
    while card_font.size(desc)[0] > max_w and len(desc) > 4:
        desc = desc[:-2] + "…"
    lbl_s = card_font.render(desc, True, (200, 200, 240))
    screen.blit(lbl_s, (x + sq // 2 - lbl_s.get_width() // 2,
                         y + sq // 2 - lbl_s.get_height() // 2))

    # Tile count (bottom-centre)
    total_tiles = sum(challenge.get('tile_counts', []))
    info_s = font.render(f"{total_tiles} tiles", True, (120, 120, 160))
    screen.blit(info_s, (x + sq // 2 - info_s.get_width() // 2,
                          y + sq - info_s.get_height() - 10))

    # Delete icon (top-right, custom levels only)
    if is_custom:
        icon = delete_icon_rect(x, sq, y)
        pygame.draw.rect(screen, (80, 30, 30), icon, border_radius=4)
        pygame.draw.rect(screen, (180, 60, 60), icon, 1, border_radius=4)
        m = 6
        pygame.draw.line(screen, (220, 100, 100),
                         (icon.x + m,     icon.y + m),
                         (icon.right - m, icon.bottom - m), 2)
        pygame.draw.line(screen, (220, 100, 100),
                         (icon.right - m, icon.y + m),
                         (icon.x + m,     icon.bottom - m), 2)


def _draw_create_card(screen, x, y, sq):
    pygame.draw.rect(screen, (30, 46, 42),   (x, y, sq, sq), border_radius=10)
    pygame.draw.rect(screen, (60, 150, 100), (x, y, sq, sq), 2, border_radius=10)
    # Plus icon
    half = sq // 6
    cx_, cy_ = x + sq // 2, y + sq // 2
    pygame.draw.line(screen, (80, 210, 130), (cx_ - half, cy_), (cx_ + half, cy_), 3)
    pygame.draw.line(screen, (80, 210, 130), (cx_, cy_ - half), (cx_, cy_ + half), 3)
    t = _font(max(13, sq // 14)).render("Create", True, (80, 210, 130))
    screen.blit(t, (x + sq // 2 - t.get_width() // 2,
                    y + sq - t.get_height() - 10))


def draw_menu(screen, state, font):
    w, h = state.screen_width, state.screen_height
    screen.fill((18, 18, 38))

    # Background grid
    for gx in range(0, w, 55):
        pygame.draw.line(screen, (28, 28, 52), (gx, 0), (gx, h))
    for gy in range(0, h, 55):
        pygame.draw.line(screen, (28, 28, 52), (0, gy), (w, gy))

    # Header
    title_f = _font(max(36, h // 18), bold=True)
    title_s = title_f.render("Select Level", True, (255, 215, 50))
    screen.blit(title_s, (w // 2 - title_s.get_width() // 2, 20))

    official = [c for c in challenges if not c.get('custom')]
    custom   = [c for c in challenges if c.get('custom')]
    sub_s = font.render(
        f"{len(official)} official  •  {len(custom)} custom  •  drag to scroll",
        True, (120, 120, 160))
    screen.blit(sub_s, (w // 2 - sub_s.get_width() // 2,
                         20 + title_s.get_height() + 6))

    _, cx, list_top, list_h, sq, max_scroll, official_grid_y, custom_grid_y = \
        menu_layout(state)
    scroll = int(state.menu_scroll_y)
    sect_f = _font(max(15, h // 30), bold=True)

    screen.set_clip(pygame.Rect(0, list_top, w, list_h))

    # ── Official section ──────────────────────────────────────────────────────
    off_lbl_y = list_top + (official_grid_y - _SECT_LABEL_H) - scroll
    lbl = sect_f.render("OFFICIAL LEVELS", True, (255, 215, 50))
    screen.blit(lbl, (cx, off_lbl_y + (_SECT_LABEL_H - lbl.get_height()) // 2))

    for slot, ch in enumerate(official):
        row, col = divmod(slot, 2)
        card_x = cx + col * (sq + _CARD_GAP)
        card_y = list_top + official_grid_y + row * (sq + _CARD_GAP) - scroll
        if card_y + sq >= list_top and card_y <= list_top + list_h:
            _draw_level_card(screen, font, ch, slot + 1, card_x, card_y, sq)

    # ── Custom section ────────────────────────────────────────────────────────
    cust_lbl_y = list_top + (custom_grid_y - _SECT_LABEL_H) - scroll
    clbl = sect_f.render("CUSTOM LEVELS", True, (200, 165, 40))
    screen.blit(clbl, (cx, cust_lbl_y + (_SECT_LABEL_H - clbl.get_height()) // 2))

    for slot, ch in enumerate(custom):
        row, col = divmod(slot, 2)
        card_x = cx + col * (sq + _CARD_GAP)
        card_y = list_top + custom_grid_y + row * (sq + _CARD_GAP) - scroll
        if card_y + sq >= list_top and card_y <= list_top + list_h:
            _draw_level_card(screen, font, ch, slot + 1, card_x, card_y, sq)

    # Create button — next slot after custom cards
    n_custom   = len(custom)
    create_col = n_custom % 2
    create_row = n_custom // 2
    create_x   = cx + create_col * (sq + _CARD_GAP)
    create_y   = list_top + custom_grid_y + create_row * (sq + _CARD_GAP) - scroll
    if create_y + sq >= list_top and create_y <= list_top + list_h:
        _draw_create_card(screen, create_x, create_y, sq)

    screen.set_clip(None)

    # Scrollbar
    if max_scroll > 0:
        n_cust_rows = math.ceil(max(n_custom + 1, 1) / 2)
        total_h = custom_grid_y + n_cust_rows * (sq + _CARD_GAP) + _CARD_GAP
        sb_h = max(28, int(list_h * list_h / total_h))
        sb_y = list_top + int((state.menu_scroll_y / max_scroll) * (list_h - sb_h))
        pygame.draw.rect(screen, (70, 70, 110),
                         (w - 10, list_top, 6, list_h), border_radius=3)
        pygame.draw.rect(screen, (150, 150, 210),
                         (w - 10, sb_y, 6, sb_h), border_radius=3)

    # Fade edges
    for edge_y, direction in ((list_top, 1), (list_top + list_h, -1)):
        for i in range(22):
            alpha = int(220 * (1 - i / 22))
            s = pygame.Surface((w, 1), pygame.SRCALPHA)
            s.fill((18, 18, 38, alpha))
            screen.blit(s, (0, edge_y + i * direction))


def _draw_star(screen, center, radius, filled):
    cx, cy = center
    color = (255, 215, 50) if filled else (40, 42, 68)
    points = []
    for i in range(10):
        angle = -math.pi / 2 + i * math.pi / 5
        r = radius if i % 2 == 0 else radius * 0.42
        points.append((cx + r * math.cos(angle), cy + r * math.sin(angle)))
    pygame.draw.polygon(screen, color, points)
    outline = (200, 160, 30) if filled else (80, 85, 120)
    pygame.draw.polygon(screen, outline, points, 1)


def draw_completion_screen(screen, state, font):
    w, h = state.screen_width, state.screen_height

    # Dark overlay
    overlay = pygame.Surface((w, h), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 185))
    screen.blit(overlay, (0, 0))

    # Panel
    pw, ph = min(480, w - 40), 300
    px, py = w // 2 - pw // 2, h // 2 - ph // 2

    pygame.draw.rect(screen, (22, 24, 52), (px, py, pw, ph), border_radius=16)
    pygame.draw.rect(screen, (80, 140, 240), (px, py, pw, ph), 2, border_radius=16)

    # Title
    title_f = _font(max(26, h // 22), bold=True)
    title_s = title_f.render("LEVEL COMPLETE", True, (255, 215, 50))
    screen.blit(title_s, (w // 2 - title_s.get_width() // 2, py + 18))

    # Stars (1–3 based on score)
    score = state.score
    n_stars = 3 if score >= 3500 else 2 if score >= 2000 else 1
    star_r   = max(16, pw // 22)
    star_gap = star_r * 3
    star_y   = py + 90
    for i in range(3):
        sx = w // 2 + (i - 1) * star_gap
        _draw_star(screen, (sx, star_y), star_r, i < n_stars)

    # Score label + value
    lbl_s = font.render("YOUR SCORE", True, (140, 145, 200))
    screen.blit(lbl_s, (w // 2 - lbl_s.get_width() // 2, py + 126))
    score_f = _font(max(24, h // 20), bold=True)
    score_s = score_f.render(f"{state.score:,}", True, (255, 255, 255))
    screen.blit(score_s, (w // 2 - score_s.get_width() // 2, py + 148))

    # Buttons: Back / Restart / Next
    btn_h = 44
    btn_w = max(100, (pw - 60) // 3)
    btn_y = py + ph - btn_h - 22
    total_w = btn_w * 3 + 16 * 2
    bx0 = w // 2 - total_w // 2
    btn_f = _font(max(13, h // 36), bold=True)

    specs = [
        ("BACK",    (55, 65, 110),  (90, 105, 180)),
        ("RESTART", (110, 70, 25),  (200, 130, 45)),
        ("NEXT →",  (25, 100, 55),  (45, 170, 85)),
    ]
    rects = []
    for i, (label, bg, border) in enumerate(specs):
        bx = bx0 + i * (btn_w + 16)
        rect = pygame.Rect(bx, btn_y, btn_w, btn_h)
        rects.append(rect)
        pygame.draw.rect(screen, bg, rect, border_radius=8)
        pygame.draw.rect(screen, border, rect, 2, border_radius=8)
        t = btn_f.render(label, True, (255, 255, 255))
        screen.blit(t, (bx + btn_w // 2 - t.get_width() // 2,
                        btn_y + btn_h // 2 - t.get_height() // 2))

    state.completion_back_rect    = rects[0]
    state.completion_restart_rect = rects[1]
    state.completion_next_rect    = rects[2]


def get_editor_name_rect(state):
    return pygame.Rect(state.grid_area + 10, 60, state.palette_width - 20, 26)


def get_editor_layout(state):
    """Returns (avail_rects, sel_rows, save_rect) for editor hit-testing and drawing.

    avail_rects: dict {tile_id: pygame.Rect}
    sel_rows:    list of (tile_id, tile_rect, minus_rect, plus_rect, remove_rect)
    save_rect:   pygame.Rect for Save button
    """
    px = state.grid_area + 10
    ts = 38  # tile size in available section

    avail_base_y = 115
    avail_rects = {}
    n_tiles = len(tiles)
    for i in range(n_tiles):
        x = px + i * 76
        avail_rects[i] = pygame.Rect(x, avail_base_y, ts, ts)

    sel_base_y = avail_base_y + ts + 25
    sel_rows = []
    for idx, tile_id in enumerate(state.editor_selected_tiles):
        ry = sel_base_y + idx * 48
        tile_rect  = pygame.Rect(px,       ry + 4, 30, 30)
        minus_rect = pygame.Rect(px + 36,  ry + 9, 22, 22)
        plus_rect  = pygame.Rect(px + 88,  ry + 9, 22, 22)
        remove_rect= pygame.Rect(px + 118, ry + 9, 22, 22)
        sel_rows.append((tile_id, tile_rect, minus_rect, plus_rect, remove_rect))

    save_rect = pygame.Rect(px, sel_base_y + len(state.editor_selected_tiles) * 48 + 10, 100, 28)
    return avail_rects, sel_rows, save_rect


def draw_editor(screen, state, font):
    screen.fill(WHITE)
    draw_grid(screen, state)

    if state.editor_start:
        si, sj = state.editor_start
        sx = sj * state.cell_size + state.cell_size // 2
        sy = si * state.cell_size + state.cell_size // 2
        pygame.draw.circle(screen, (0, 200, 0), (sx, sy), 22)
        pygame.draw.circle(screen, (0, 255, 0), (sx, sy), 18)
        pygame.draw.circle(screen, (100, 255, 100), (sx - 5, sy - 5), 6)

    if state.editor_end:
        ei, ej = state.editor_end
        ex = ej * state.cell_size + state.cell_size // 2
        ey = ei * state.cell_size + state.cell_size // 2
        pygame.draw.circle(screen, (200, 0, 0), (ex, ey), 22)
        pygame.draw.circle(screen, (255, 0, 0), (ex, ey), 18)
        pygame.draw.circle(screen, (255, 100, 100), (ex + 5, ey + 5), 6)

    # Grid instructions (left side)
    steps = [
        "1. Click grid: set Start",
        "2. Click grid again: set End",
        "3. Pick tiles in panel →",
        "4. Click Save",
    ]
    for k, step in enumerate(steps):
        col = (0, 180, 0) if k == 0 and state.editor_start is None else \
              (200, 0, 0) if k == 1 and state.editor_start and state.editor_end is None else \
              (0, 0, 0)
        screen.blit(font.render(step, True, col), (10, 10 + k * 20))

    if state.editor_start:
        screen.blit(font.render(f"Start: {state.editor_start}", True, (0, 150, 0)), (10, 95))
    if state.editor_end:
        screen.blit(font.render(f"End:   {state.editor_end}", True, (180, 0, 0)), (10, 115))

    # Right panel background
    px = state.grid_area + 10
    pygame.draw.rect(screen, (240, 240, 240), (state.grid_area, 0, state.palette_width, state.screen_height))
    pygame.draw.line(screen, (0, 0, 0), (state.grid_area, 0), (state.grid_area, state.screen_height), 2)

    # Back button
    back_rect = pygame.Rect(state.screen_width - 80, 8, 68, 26)
    pygame.draw.rect(screen, (200, 200, 200), back_rect)
    pygame.draw.rect(screen, (0, 0, 0), back_rect, 1)
    screen.blit(font.render("Back", True, (0, 0, 0)), (back_rect.x + 8, back_rect.y + 4))

    screen.blit(font.render("Tile Types  (click to toggle)", True, (0, 0, 0)), (px, 10))
    screen.blit(font.render("(click tile to add/remove)", True, (100, 100, 100)), (px, 28))

    # Level name field
    name_rect = get_editor_name_rect(state)
    border_color = (50, 120, 220) if state.editor_name_active else (160, 160, 160)
    pygame.draw.rect(screen, (255, 255, 255), name_rect)
    pygame.draw.rect(screen, border_color, name_rect, 2)
    display_name = state.editor_level_name + ("|" if state.editor_name_active else "")
    screen.blit(font.render(display_name, True, (0, 0, 0)), (name_rect.x + 4, name_rect.y + 4))

    avail_rects, sel_rows, save_rect = get_editor_layout(state)
    ts = 38

    tile_names = ["Straight", "L-bend"]
    for tile_id, rect in avail_rects.items():
        selected = tile_id in state.editor_selected_tiles
        draw_tile_preview(screen, tiles[tile_id], rect.x, rect.y, ts, border=selected)
        label = font.render(tile_names[tile_id] if tile_id < len(tile_names) else str(tile_id), True, (0, 0, 0))
        screen.blit(label, (rect.x + ts // 2 - label.get_width() // 2, rect.y + ts + 2))

    # Divider
    div_y = max(r.bottom for r in avail_rects.values()) + 18
    pygame.draw.line(screen, (180, 180, 180), (px, div_y), (state.screen_width - 12, div_y), 1)
    screen.blit(font.render("Selected  (set count):", True, (0, 0, 0)), (px, div_y + 4))

    if not sel_rows:
        screen.blit(font.render("(none yet)", True, (150, 150, 150)), (px, div_y + 22))

    for tile_id, tile_rect, minus_rect, plus_rect, remove_rect in sel_rows:
        draw_tile_preview(screen, tiles[tile_id], tile_rect.x, tile_rect.y, 30)
        count = state.editor_tile_counts.get(tile_id, 1)

        # − button
        pygame.draw.rect(screen, (200, 180, 180), minus_rect)
        pygame.draw.rect(screen, (0, 0, 0), minus_rect, 1)
        screen.blit(font.render("−", True, (0, 0, 0)), (minus_rect.x + 5, minus_rect.y + 2))

        # count
        ct = font.render(str(count), True, (0, 0, 0))
        screen.blit(ct, (minus_rect.right + 7, minus_rect.y + 2))

        # + button
        pygame.draw.rect(screen, (180, 200, 180), plus_rect)
        pygame.draw.rect(screen, (0, 0, 0), plus_rect, 1)
        screen.blit(font.render("+", True, (0, 0, 0)), (plus_rect.x + 5, plus_rect.y + 2))

        # × remove button
        pygame.draw.rect(screen, (220, 150, 150), remove_rect)
        pygame.draw.rect(screen, (0, 0, 0), remove_rect, 1)
        screen.blit(font.render("×", True, (0, 0, 0)), (remove_rect.x + 5, remove_rect.y + 2))

    # Save button
    can_save = state.editor_start and state.editor_end and state.editor_selected_tiles
    save_color = (80, 160, 80) if can_save else (160, 160, 160)
    pygame.draw.rect(screen, save_color, save_rect)
    pygame.draw.rect(screen, (0, 0, 0), save_rect, 1)
    screen.blit(font.render("Save", True, (255, 255, 255)), (save_rect.x + 10, save_rect.y + 5))
