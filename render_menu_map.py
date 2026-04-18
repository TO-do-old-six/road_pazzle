import math
import pygame
from game import challenges
from render import _font, _LEVEL_ACCENTS

# ── World / camera constants ──────────────────────────────────────────────────
# The "world" is _WORLD_SCALE times taller than the visible map viewport.
# The camera scrolls vertically over this world; the path fits inside it.
_WORLD_SCALE = 2.4   # base world height = viewport_h * _WORLD_SCALE
_TITLE_H     = 46   # pixels reserved for the title at the top

_NODE_RADIUS  = 24

# Hand-crafted organic winding path — positions as fractions of (world_w, world_h).
# Level 1 starts near the top; later levels and custom slots extend further down.
_PATH_FRACS = [
    (0.14, 0.05), (0.38, 0.11), (0.66, 0.05), (0.88, 0.15),
    (0.78, 0.27), (0.52, 0.33), (0.24, 0.27), (0.11, 0.40),
    (0.34, 0.47), (0.62, 0.41), (0.84, 0.52), (0.74, 0.64),
    (0.46, 0.70), (0.20, 0.64), (0.10, 0.78), (0.36, 0.84),
    (0.64, 0.78), (0.86, 0.88), (0.62, 0.94),
]


# ── Camera helpers ────────────────────────────────────────────────────────────

def info_panel_height(state):
    return max(88, state.screen_height // 7)


def _viewport_h(state):
    return state.screen_height - info_panel_height(state) - _TITLE_H


def _base_wh(state):
    """World height for the hand-crafted base path (no overflow nodes)."""
    return int(_viewport_h(state) * _WORLD_SCALE)


def _world_h(state):
    """Actual world height: just past the last node, plus a small margin."""
    wps = node_world_positions(state)
    if not wps:
        return _base_wh(state)
    last_y = max(wy for _, wy in wps)
    return last_y + _NODE_RADIUS * 4 + int(0.04 * _base_wh(state))


def camera_max_oy(state):
    return max(0.0, float(_world_h(state) - _viewport_h(state)))


def ensure_node_visible(state):
    """Scroll camera so the selected node is within the viewport."""
    wps = node_world_positions(state)
    idx = min(state.menu_selected_node, len(wps) - 1)
    _, wy = wps[idx]
    vh = _viewport_h(state)
    margin = _NODE_RADIUS + 28

    if wy < state.menu_map_oy + margin:
        state.menu_map_oy = max(0.0, float(wy - margin))
    elif wy > state.menu_map_oy + vh - margin:
        state.menu_map_oy = min(camera_max_oy(state), float(wy - vh + margin))


# ── Node positions ────────────────────────────────────────────────────────────

def node_world_positions(state):
    """Positions in world pixel coordinates.

    The path tiles: every len(_PATH_FRACS) nodes the same winding pattern
    repeats, shifted down by one bwh (base world height).  This makes every
    section of the map look identical to the first 19 levels.
    """
    w   = state.screen_width
    bwh = _base_wh(state)
    n   = len(challenges) + 1

    positions = []
    for i in range(n):
        tile   = i // len(_PATH_FRACS)
        within = i %  len(_PATH_FRACS)
        fx, fy = _PATH_FRACS[within]
        positions.append((int(fx * w), int(fy * bwh) + tile * bwh))

    return positions


def node_positions(state):
    """Screen-space positions after applying the camera offset."""
    oy  = int(state.menu_map_oy)
    return [(wx, wy - oy + _TITLE_H) for wx, wy in node_world_positions(state)]


# ── Background ────────────────────────────────────────────────────────────────

def _draw_background(screen, w, h):
    screen.fill((17, 23, 40))
    for gx in range(0, w, 44):
        for gy in range(0, h, 44):
            pygame.draw.circle(screen, (26, 34, 54), (gx, gy), 2)


# ── Road (puzzle-tile paved) ──────────────────────────────────────────────────

def _draw_road_segment(screen, p1, p2):
    dx, dy = p2[0] - p1[0], p2[1] - p1[1]
    dist   = math.hypot(dx, dy)
    if dist < 2:
        return
    ux, uy = dx / dist, dy / dist
    px, py = -uy, ux

    pygame.draw.line(screen, (8, 10, 20),   p1, p2, 34)   # shadow
    pygame.draw.line(screen, (36, 50, 46),  p1, p2, 26)   # road base

    tile_half = 11
    spacing   = 26
    n_tiles   = max(1, int(dist / spacing))
    for i in range(n_tiles):
        t  = (i + 0.5) / n_tiles
        cx = p1[0] + t * dx
        cy = p1[1] + t * dy
        corners = [
            (cx - ux*tile_half - px*tile_half, cy - uy*tile_half - py*tile_half),
            (cx + ux*tile_half - px*tile_half, cy + uy*tile_half - py*tile_half),
            (cx + ux*tile_half + px*tile_half, cy + uy*tile_half + py*tile_half),
            (cx - ux*tile_half + px*tile_half, cy - uy*tile_half + py*tile_half),
        ]
        base = (58, 94, 68) if i % 2 == 0 else (46, 78, 56)
        pygame.draw.polygon(screen, base, corners)
        pygame.draw.line(screen, (80, 125, 90),
                         (int(corners[0][0]), int(corners[0][1])),
                         (int(corners[1][0]), int(corners[1][1])), 1)
        pygame.draw.line(screen, (170, 170, 70),
                         (int(cx - ux*tile_half*0.4), int(cy - uy*tile_half*0.4)),
                         (int(cx + ux*tile_half*0.5), int(cy + uy*tile_half*0.5)), 1)


# ── Nodes ─────────────────────────────────────────────────────────────────────

def _glow(screen, x, y, r, color):
    for gr in range(r + 13, r, -3):
        a = int(110 * (gr - r) / 13)
        s = pygame.Surface((gr*2+2, gr*2+2), pygame.SRCALPHA)
        pygame.draw.circle(s, (*color, a), (gr+1, gr+1), gr)
        screen.blit(s, (x - gr - 1, y - gr - 1))


def _draw_node(screen, font, display_num, short_label, pos, selected, is_custom):
    x, y   = pos
    r      = _NODE_RADIUS
    accent = (185, 150, 28) if is_custom else _LEVEL_ACCENTS[(display_num-1) % len(_LEVEL_ACCENTS)]

    if selected:
        _glow(screen, x, y, r, accent)

    pygame.draw.circle(screen, (10, 12, 24), (x+2, y+2), r+2)
    pygame.draw.circle(screen, accent, (x, y), r)
    pygame.draw.circle(screen, tuple(min(255, c+45) for c in accent), (x, y), r-5)
    pygame.draw.circle(screen, (255, 255, 255), (x, y), r, 2)

    num_f = _font(max(12, r-2), bold=True)
    num_s = num_f.render(str(display_num), True, (255, 255, 255))
    screen.blit(num_s, (x - num_s.get_width()//2, y - num_s.get_height()//2))

    lbl_s = font.render(short_label, True, (200, 212, 245))
    lx = x - lbl_s.get_width()//2
    ly = y + r + 5
    screen.blit(font.render(short_label, True, (0, 0, 0)), (lx+1, ly+1))
    screen.blit(lbl_s, (lx, ly))


def _draw_create_node(screen, font, pos, selected):
    x, y  = pos
    r     = _NODE_RADIUS
    color = (38, 145, 85)

    if selected:
        _glow(screen, x, y, r, color)

    pygame.draw.circle(screen, (5, 22, 12), (x+2, y+2), r+2)
    pygame.draw.circle(screen, color, (x, y), r)
    pygame.draw.circle(screen, (55, 185, 115), (x, y), r-5)
    pygame.draw.circle(screen, (255, 255, 255), (x, y), r, 2)
    pygame.draw.line(screen, (255, 255, 255), (x-9, y), (x+9, y), 3)
    pygame.draw.line(screen, (255, 255, 255), (x, y-9), (x, y+9), 3)

    lbl_s = font.render("Create", True, (95, 220, 140))
    lx = x - lbl_s.get_width()//2
    ly = y + r + 5
    screen.blit(font.render("Create", True, (0, 0, 0)), (lx+1, ly+1))
    screen.blit(lbl_s, (lx, ly))


# ── Car ───────────────────────────────────────────────────────────────────────

def _draw_car(screen, pos):
    x, y = int(pos[0]), int(pos[1])
    sh   = pygame.Surface((28, 34), pygame.SRCALPHA)
    pygame.draw.ellipse(sh, (0, 0, 0, 65), (0, 4, 28, 26))
    screen.blit(sh, (x-14, y-10))

    body = pygame.Surface((22, 30), pygame.SRCALPHA)
    pygame.draw.rect(body, (210, 65, 45), (0, 0, 22, 30), border_radius=5)
    pygame.draw.rect(body, (175, 215, 255), (3, 2, 16, 11), border_radius=2)
    pygame.draw.rect(body, (145, 185, 215), (4, 18, 14, 8), border_radius=2)
    pygame.draw.line(body, (235, 100, 80), (4, 1), (18, 1), 1)
    screen.blit(body, (x-11, y-15))

    for wx, wy in [(-13, -9), (13, -9), (-13, 9), (13, 9)]:
        pygame.draw.rect(screen, (28, 28, 28),
                         (x+wx-3, y+wy-4, 6, 9), border_radius=2)
        pygame.draw.rect(screen, (55, 55, 55),
                         (x+wx-2, y+wy-3, 4, 7), border_radius=1)


# ── Scrollbar ─────────────────────────────────────────────────────────────────

def _draw_scrollbar(screen, state):
    max_oy = camera_max_oy(state)
    if max_oy <= 0:
        return
    w  = state.screen_width
    ph = info_panel_height(state)
    vh = _viewport_h(state)
    track_top = _TITLE_H
    track_h   = vh

    ratio  = vh / (_world_h(state))
    sb_h   = max(30, int(track_h * ratio))
    sb_y   = track_top + int((state.menu_map_oy / max_oy) * (track_h - sb_h))

    pygame.draw.rect(screen, (30, 38, 60),   (w-8, track_top, 5, track_h), border_radius=2)
    pygame.draw.rect(screen, (100, 120, 185),(w-8, sb_y,       5, sb_h),   border_radius=2)


# ── Info panel ────────────────────────────────────────────────────────────────

def _draw_info_panel(screen, state, font):
    w, h = state.screen_width, state.screen_height
    ph   = info_panel_height(state)
    py   = h - ph

    panel = pygame.Surface((w, ph), pygame.SRCALPHA)
    panel.fill((12, 16, 36, 235))
    screen.blit(panel, (0, py))
    pygame.draw.line(screen, (55, 85, 145), (0, py), (w, py), 2)

    idx    = state.menu_selected_node
    btn_h  = 36
    btn_y  = py + ph//2 - btn_h//2

    if idx < len(challenges):
        ch        = challenges[idx]
        is_custom = ch.get('custom', False)
        accent    = (200, 165, 40) if is_custom else (100, 155, 255)

        name_f = _font(max(15, h//28), bold=True)
        name_s = name_f.render(("★ " if is_custom else "") + ch['description'], True, accent)
        screen.blit(name_s, (20, py + 10))

        n_tiles = sum(ch.get('tile_counts', []))
        info_s  = font.render(f"{n_tiles} tiles available", True, (125, 140, 188))
        screen.blit(info_s, (20, py + 12 + name_s.get_height()))

        btn_w  = 100
        bx     = w - btn_w - 18
        sr     = pygame.Rect(bx, btn_y, btn_w, btn_h)
        pygame.draw.rect(screen, (28, 108, 58), sr, border_radius=8)
        pygame.draw.rect(screen, (48, 185, 95), sr, 2, border_radius=8)
        st = _font(max(13, h//36), bold=True).render("START", True, (255, 255, 255))
        screen.blit(st, (bx + btn_w//2 - st.get_width()//2,
                         btn_y + btn_h//2 - st.get_height()//2))
        state.map_start_rect = sr

        if is_custom:
            dw = 85
            dx = bx - dw - 10
            dr = pygame.Rect(dx, btn_y, dw, btn_h)
            pygame.draw.rect(screen, (75, 22, 22), dr, border_radius=8)
            pygame.draw.rect(screen, (155, 55, 55), dr, 2, border_radius=8)
            dt = _font(max(13, h//36), bold=True).render("DELETE", True, (215, 95, 95))
            screen.blit(dt, (dx + dw//2 - dt.get_width()//2,
                             btn_y + btn_h//2 - dt.get_height()//2))
            state.map_delete_rect = dr
        else:
            state.map_delete_rect = None
    else:
        name_f = _font(max(15, h//28), bold=True)
        name_s = name_f.render("Create Custom Level", True, (75, 205, 125))
        screen.blit(name_s, (20, py + ph//2 - name_s.get_height()//2))

        btn_w = 110
        bx    = w - btn_w - 18
        cr    = pygame.Rect(bx, btn_y, btn_w, btn_h)
        pygame.draw.rect(screen, (22, 88, 48), cr, border_radius=8)
        pygame.draw.rect(screen, (48, 175, 98), cr, 2, border_radius=8)
        ct = _font(max(13, h//36), bold=True).render("CREATE", True, (255, 255, 255))
        screen.blit(ct, (bx + btn_w//2 - ct.get_width()//2,
                         btn_y + btn_h//2 - ct.get_height()//2))
        state.map_start_rect  = cr
        state.map_delete_rect = None

    hint_s = font.render("drag or scroll to explore", True, (52, 62, 98))
    screen.blit(hint_s, (w//2 - hint_s.get_width()//2, py + ph - hint_s.get_height() - 5))


# ── Car interpolation ─────────────────────────────────────────────────────────

def car_screen_pos(state, nodes):
    if not state.menu_car_animating:
        return nodes[min(state.menu_selected_node, len(nodes)-1)]
    fi, ti = state.menu_car_from, state.menu_selected_node
    if fi >= len(nodes) or ti >= len(nodes):
        return nodes[min(state.menu_selected_node, len(nodes)-1)]
    t  = state.menu_car_t
    x  = nodes[fi][0] + t * (nodes[ti][0] - nodes[fi][0])
    y  = nodes[fi][1] + t * (nodes[ti][1] - nodes[fi][1])
    return (int(x), int(y))


# ── Main draw entry ───────────────────────────────────────────────────────────

def draw_menu_map(screen, state, font):
    w, h  = state.screen_width, state.screen_height
    ph    = info_panel_height(state)
    vh    = _viewport_h(state)
    nodes = node_positions(state)   # screen-space (camera applied)

    _draw_background(screen, w, h)

    # Title
    title_f = _font(max(20, h//26), bold=True)
    title_s = title_f.render("Road Puzzle", True, (255, 215, 50))
    screen.blit(title_s, (w//2 - title_s.get_width()//2, 8))

    map_rect = pygame.Rect(0, _TITLE_H, w, vh)
    screen.set_clip(map_rect)

    # Roads
    for i in range(len(nodes) - 1):
        _draw_road_segment(screen, nodes[i], nodes[i+1])

    # Gold gem divider between official and custom sections
    off_count = sum(1 for c in challenges if not c.get('custom'))
    if 0 < off_count < len(challenges) and off_count < len(nodes) - 1:
        p1, p2 = nodes[off_count-1], nodes[off_count]
        mid    = ((p1[0]+p2[0])//2, (p1[1]+p2[1])//2)
        pygame.draw.circle(screen, (180, 148, 28), mid, 9)
        pygame.draw.circle(screen, (235, 205, 80), mid, 9, 2)

    # Official nodes
    for slot, ch in enumerate(c for c in challenges if not c.get('custom')):
        _draw_node(screen, font, slot+1, f"Lv.{slot+1}",
                   nodes[slot], slot == state.menu_selected_node, False)

    # Custom nodes
    for slot, ch in enumerate(c for c in challenges if c.get('custom')):
        gi = off_count + slot
        _draw_node(screen, font, slot+1, f"C.{slot+1}",
                   nodes[gi], gi == state.menu_selected_node, True)

    # Create node
    ci = len(challenges)
    if ci < len(nodes):
        _draw_create_node(screen, font, nodes[ci], ci == state.menu_selected_node)

    # Car on top of everything
    _draw_car(screen, car_screen_pos(state, nodes))

    screen.set_clip(None)

    _draw_info_panel(screen, state, font)
    _draw_scrollbar(screen, state)
