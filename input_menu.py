import math
import pygame
from game import challenges, delete_custom_level, start_challenge
from render_menu_map import (node_positions, camera_max_oy,
                              ensure_node_visible, _NODE_RADIUS, _TITLE_H,
                              info_panel_height)

_DRAG_THRESHOLD = 6
_SCROLL_STEP    = 50


def handle_menu_event(event, state):
    if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
        state.menu_map_drag_start = (event.pos[1], state.menu_map_oy)
        state.menu_map_dragged    = False

    elif event.type == pygame.MOUSEMOTION:
        if state.menu_map_drag_start and pygame.mouse.get_pressed()[0]:
            dy  = event.pos[1] - state.menu_map_drag_start[0]
            if abs(dy) >= _DRAG_THRESHOLD:
                state.menu_map_dragged = True
                new_oy = state.menu_map_drag_start[1] - dy
                state.menu_map_oy = max(0.0, min(camera_max_oy(state), new_oy))

    elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
        if state.menu_map_drag_start and not state.menu_map_dragged:
            _on_click(event.pos, state)
        state.menu_map_drag_start = None

    elif event.type == pygame.MOUSEWHEEL:
        new_oy = state.menu_map_oy - event.y * _SCROLL_STEP
        state.menu_map_oy = max(0.0, min(camera_max_oy(state), new_oy))

    elif event.type == pygame.KEYDOWN:
        _on_key(event, state)


def _on_key(event, state):
    n = len(challenges) + 1
    if event.key in (pygame.K_LEFT, pygame.K_UP):
        if state.menu_selected_node > 0:
            _move_to(state, state.menu_selected_node - 1)
    elif event.key in (pygame.K_RIGHT, pygame.K_DOWN):
        if state.menu_selected_node < n - 1:
            _move_to(state, state.menu_selected_node + 1)
    elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
        _activate(state)


def _move_to(state, idx):
    state.menu_car_from       = state.menu_selected_node
    state.menu_selected_node  = idx
    state.menu_car_animating  = True
    state.menu_car_t          = 0.0
    ensure_node_visible(state)


def _on_click(pos, state):
    px, py = pos

    # Info-panel buttons
    if state.map_start_rect and state.map_start_rect.collidepoint(pos):
        _activate(state)
        return
    if state.map_delete_rect and state.map_delete_rect.collidepoint(pos):
        idx = state.menu_selected_node
        if idx < len(challenges) and challenges[idx].get('custom'):
            delete_custom_level(idx)
            state.menu_selected_node = min(state.menu_selected_node,
                                           len(challenges))
        return

    # Clicks inside the map area only
    ph = info_panel_height(state)
    if py >= state.screen_height - ph:
        return

    nodes = node_positions(state)   # already in screen space
    for i, (nx, ny) in enumerate(nodes):
        if math.hypot(px - nx, py - ny) <= _NODE_RADIUS + 6:
            if i == state.menu_selected_node:
                _activate(state)
            else:
                _move_to(state, i)
            return


def _activate(state):
    idx = state.menu_selected_node
    if idx < len(challenges):
        start_challenge(state, idx)
    else:
        state.in_editor = True
        state.in_menu   = False
