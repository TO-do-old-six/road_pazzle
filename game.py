from collections import deque
from dataclasses import dataclass, field
import time

GRID_SIZE = 4
CELL_SIZE = 360
SCREEN_SIZE = GRID_SIZE * CELL_SIZE
PALETTE_WIDTH = 250
MIN_GRID_AREA = GRID_SIZE * 40
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
RED = (255, 0, 0)
GREEN = (0, 255, 0)
BLUE = (0, 0, 255)


class Tile:
    def __init__(self, type_id, connections, rotations=4):
        self.type_id = type_id
        self.connections = list(connections)
        self._base_connections = list(connections)
        self.rotation = 0
        self.rotations = rotations

    def rotate(self):
        self.rotation = (self.rotation + 1) % self.rotations
        self.connections = [(c + 1) % 4 for c in self.connections]

    def get_connections(self):
        return self.connections

    def copy(self):
        return Tile(self.type_id, self._base_connections, self.rotations)


# Template tiles — 2 unique shapes; rotation covers all orientations
tiles = [
    Tile(0, [1, 3], 2),  # Straight  (horizontal → vertical on rotate)
    Tile(1, [1, 2], 4),  # L-bend    (4 corner orientations on rotate)
]

challenges = [
    {
        'start': (0, 0),
        'end': (3, 3),
        'available_tiles': [0, 1],
        'tile_counts': [3, 3],
        'description': 'Challenge 1: Simple Connection'
    },
    {
        'start': (0, 3),
        'end': (3, 0),
        'available_tiles': [0, 1],
        'tile_counts': [3, 4],
        'description': 'Challenge 2: Diagonal Connection'
    },
    {
        'start': (1, 0),
        'end': (2, 3),
        'available_tiles': [0, 1],
        'tile_counts': [2, 4],
        'description': 'Challenge 3: Middle Path'
    },
    {
        'start': (0, 1),
        'end': (3, 2),
        'available_tiles': [0, 1],
        'tile_counts': [3, 5],
        'description': 'Challenge 4: Complex Path'
    }
]


@dataclass
class GameState:
    current_challenge: int = 0
    grid: list = field(default_factory=lambda: [[None for _ in range(GRID_SIZE)] for _ in range(GRID_SIZE)])
    tile_remaining: list = field(default_factory=list)
    selected_tile: int = 0
    animating: bool = False
    animation_path: list = field(default_factory=list)
    animation_index: int = 0
    car_pos: tuple = None
    dragging: bool = False
    drag_tile: object = None  # Tile instance
    drag_pos: tuple = None
    last_mouse_pos: tuple = None
    message: str = None
    message_timer: int = 0
    drag_preview_offset: tuple = (15, 15)
    screen_width: int = 900
    screen_height: int = 700
    grid_area: int = 650
    palette_width: int = PALETTE_WIDTH
    cell_size: int = 162
    animation_delay_ms: int = 300
    animation_elapsed_ms: int = 0
    in_start_screen: bool = True
    in_menu: bool = False
    menu_scroll_y: float = 0.0
    menu_drag_start: tuple = None   # (mouse_y, scroll_y) when drag began
    in_editor: bool = False
    editor_start: tuple = None
    editor_end: tuple = None
    editor_selected_tiles: list = field(default_factory=list)
    editor_tile_counts: dict = field(default_factory=dict)
    selected_grid_pos: tuple = None
    rotate_button_rect: object = None
    delete_button_rect: object = None
    drag_from_grid: bool = False
    drag_grid_pos: tuple = None
    editor_level_name: str = "Custom Level"
    editor_name_active: bool = False
    game_start_time: float = None
    solve_time: float = None
    score: int = 0
    is_solved: bool = False
    show_completion: bool = False
    completion_back_rect: object = None
    completion_restart_rect: object = None
    completion_next_rect: object = None
    # World-map menu state
    menu_selected_node: int = 0
    menu_car_animating: bool = False
    menu_car_from: int = 0
    menu_car_t: float = 0.0
    map_start_rect: object = None
    map_delete_rect: object = None
    menu_map_oy: float = 0.0          # camera vertical offset (pixels into world)
    menu_map_drag_start: tuple = None  # (mouse_y, oy) when drag began
    menu_map_dragged: bool = False

    def __post_init__(self):
        if not self.tile_remaining:
            self.tile_remaining = list(challenges[self.current_challenge]['tile_counts'])


def get_elapsed(state) -> float:
    if state.game_start_time is None:
        return 0.0
    end = state.solve_time if state.is_solved else time.time()
    return end - state.game_start_time


def calculate_score(state) -> int:
    elapsed = get_elapsed(state)
    tiles_used = sum(1 for row in state.grid for cell in row if cell is not None)
    time_bonus = max(0, 3000 - int(elapsed) * 8)
    efficiency_bonus = max(0, (GRID_SIZE * 2 - tiles_used) * 250)
    return 1000 + time_bonus + efficiency_bonus


def _restore_tile_count(state, tile):
    avail = challenges[state.current_challenge]['available_tiles']
    for slot_idx, tid in enumerate(avail):
        if tid == tile.type_id:
            state.tile_remaining[slot_idx] += 1
            return


def check_path(state: GameState):
    start = challenges[state.current_challenge]['start']
    end = challenges[state.current_challenge]['end']
    visited = set()
    queue = deque([(start, [])])
    directions = [(-1, 0), (0, 1), (1, 0), (0, -1)]  # up right down left

    while queue:
        (i, j), path = queue.popleft()
        if (i, j) in visited:
            continue
        visited.add((i, j))
        path = path + [(i, j)]

        if (i, j) == end:
            return path

        if state.grid[i][j] is None:
            continue

        tile = state.grid[i][j]
        conns = tile.get_connections()

        for conn in conns:
            di, dj = directions[conn]
            ni, nj = i + di, j + dj
            if 0 <= ni < GRID_SIZE and 0 <= nj < GRID_SIZE:
                if state.grid[ni][nj] is not None:
                    opp_conn = (conn + 2) % 4
                    if opp_conn in state.grid[ni][nj].get_connections():
                        queue.append(((ni, nj), path))

    return None


def animate_car(state: GameState):
    if state.animation_index < len(state.animation_path):
        state.car_pos = state.animation_path[state.animation_index]
        state.animation_index += 1
    else:
        state.animating = False
        state.car_pos = None
        if state.is_solved:
            state.show_completion = True


def start_challenge(state: GameState, idx: int):
    """Reset all gameplay state and begin challenge idx."""
    state.current_challenge  = idx
    state.in_menu            = False
    state.show_completion    = False
    state.menu_scroll_y      = 0.0
    state.menu_drag_start    = None
    state.grid               = [[None for _ in range(GRID_SIZE)] for _ in range(GRID_SIZE)]
    state.tile_remaining     = list(challenges[idx]['tile_counts'])
    state.selected_tile      = 0
    state.selected_grid_pos  = None
    state.dragging           = False
    state.drag_tile          = None
    state.drag_pos           = None
    state.drag_from_grid     = False
    state.drag_grid_pos      = None
    state.message            = None
    state.message_timer      = 0
    state.game_start_time    = time.time()
    state.solve_time         = None
    state.score              = 0
    state.is_solved          = False
    state.animating          = False
    state.car_pos            = None


def reset_challenge(state: GameState):
    state.current_challenge = (state.current_challenge + 1) % len(challenges)
    state.grid = [[None for _ in range(GRID_SIZE)] for _ in range(GRID_SIZE)]
    state.tile_remaining = list(challenges[state.current_challenge]['tile_counts'])
    state.animating = False
    state.car_pos = None
    state.message = None
    state.message_timer = 0
    state.selected_grid_pos = None
    state.drag_from_grid = False
    state.drag_grid_pos = None
    state.game_start_time = None
    state.solve_time = None
    state.score = 0
    state.is_solved = False


def save_custom_level(state: GameState):
    import json, os
    avail = list(state.editor_selected_tiles)
    counts = [state.editor_tile_counts.get(tid, 1) for tid in avail]
    level_data = {
        'start': list(state.editor_start),
        'end': list(state.editor_end),
        'available_tiles': avail,
        'tile_counts': counts,
        'description': state.editor_level_name.strip() or 'Custom Level',
        'custom': True,
    }
    existing = []
    if os.path.exists('custom_levels.json'):
        with open('custom_levels.json') as f:
            try:
                existing = json.load(f)
            except Exception:
                existing = []
    existing.append(level_data)
    with open('custom_levels.json', 'w') as f:
        json.dump(existing, f, indent=2)
    # Add to in-memory challenges immediately
    live = dict(level_data)
    live['start'] = tuple(live['start'])
    live['end'] = tuple(live['end'])
    challenges.append(live)
    return level_data


def delete_custom_level(idx: int):
    """Remove challenge at index idx from memory and from custom_levels.json."""
    import json, os
    challenges.pop(idx)
    remaining = [c for c in challenges if c.get('custom')]
    if os.path.exists('custom_levels.json'):
        with open('custom_levels.json', 'w') as f:
            out = []
            for c in remaining:
                entry = dict(c)
                entry['start'] = list(entry['start'])
                entry['end']   = list(entry['end'])
                out.append(entry)
            json.dump(out, f, indent=2)


def load_custom_levels():
    import json, os
    if not os.path.exists('custom_levels.json'):
        return
    with open('custom_levels.json') as f:
        try:
            saved = json.load(f)
        except Exception:
            return
    for lvl in saved:
        lvl['start'] = tuple(lvl['start'])
        lvl['end'] = tuple(lvl['end'])
        lvl.setdefault('tile_counts', [1] * len(lvl.get('available_tiles', [])))
        lvl['custom'] = True
        challenges.append(lvl)
