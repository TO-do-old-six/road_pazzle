import time
import pygame
from game import GRID_SIZE, challenges, check_path, reset_challenge, start_challenge, tiles, _restore_tile_count, calculate_score


def _palette_tile_rects(state):
    tile_size = 50
    x = state.grid_area + 10
    rects = []
    for idx, tile_id in enumerate(challenges[state.current_challenge]['available_tiles']):
        rects.append((pygame.Rect(x, 40 + idx * (tile_size + 15), tile_size, tile_size), tile_id, idx))
    return rects


def handle_gameplay_event(event, state):
    if state.show_completion:
        _on_completion_click(event, state)
        return
    if event.type == pygame.MOUSEBUTTONDOWN:
        _on_mouse_down(event, state)
    elif event.type == pygame.MOUSEMOTION:
        _on_mouse_motion(event, state)
    elif event.type == pygame.MOUSEBUTTONUP:
        _on_mouse_up(event, state)
    elif event.type == pygame.KEYDOWN:
        _on_key_down(event, state)


def _on_completion_click(event, state):
    if event.type != pygame.MOUSEBUTTONDOWN or event.button != 1:
        return
    pos = event.pos
    if state.completion_back_rect and state.completion_back_rect.collidepoint(pos):
        state.show_completion = False
        state.in_menu = True
    elif state.completion_restart_rect and state.completion_restart_rect.collidepoint(pos):
        start_challenge(state, state.current_challenge)
    elif state.completion_next_rect and state.completion_next_rect.collidepoint(pos):
        start_challenge(state, (state.current_challenge + 1) % len(challenges))


def _on_mouse_down(event, state):
    x, y = event.pos

    if event.button == 1:
        back_rect = pygame.Rect(state.screen_width - 100, 10, 80, 30)
        if back_rect.collidepoint(x, y):
            state.in_menu = True
            state.selected_grid_pos = None
            reset_challenge(state)
            return

        if state.rotate_button_rect and state.rotate_button_rect.collidepoint(x, y):
            if state.selected_grid_pos:
                i, j = state.selected_grid_pos
                if state.grid[i][j] is not None:
                    state.grid[i][j].rotate()
            _clear_drag(state)
            return

        if state.delete_button_rect and state.delete_button_rect.collidepoint(x, y):
            if state.selected_grid_pos:
                i, j = state.selected_grid_pos
                if state.grid[i][j] is not None:
                    _restore_tile_count(state, state.grid[i][j])
                    state.grid[i][j] = None
                    state.selected_grid_pos = None
            return

        if 0 <= x < state.grid_area and 0 <= y < state.grid_area:
            i, j = y // state.cell_size, x // state.cell_size
            if 0 <= i < GRID_SIZE and 0 <= j < GRID_SIZE:
                if state.grid[i][j] is not None:
                    state.dragging = False
                    state.drag_from_grid = True
                    state.drag_grid_pos = (i, j)
                    state.drag_tile = state.grid[i][j]
                    state.drag_pos = (x, y)
                    state.selected_grid_pos = (i, j)
                else:
                    slot = state.selected_tile
                    if slot < len(state.tile_remaining) and state.tile_remaining[slot] > 0:
                        tile_id = challenges[state.current_challenge]['available_tiles'][slot]
                        state.grid[i][j] = tiles[tile_id].copy()
                        state.tile_remaining[slot] -= 1
                        state.selected_grid_pos = None
                    else:
                        state.message = "No tiles left!"
                        state.message_timer = 90
        else:
            for rect, tile_id, idx in _palette_tile_rects(state):
                if rect.collidepoint(x, y):
                    if state.tile_remaining[idx] > 0:
                        state.dragging = True
                        state.drag_tile = tiles[tile_id].copy()
                        state.drag_pos = (x, y)
                        state.selected_tile = idx
                        state.selected_grid_pos = None
                    else:
                        state.message = "No tiles left!"
                        state.message_timer = 90
                    break

    elif event.button == 3:
        if 0 <= x < state.grid_area and 0 <= y < state.grid_area:
            i, j = y // state.cell_size, x // state.cell_size
            if 0 <= i < GRID_SIZE and 0 <= j < GRID_SIZE and state.grid[i][j] is not None:
                state.grid[i][j].rotate()


def _on_mouse_motion(event, state):
    if state.drag_from_grid and not state.dragging and state.drag_pos is not None:
        dx = abs(event.pos[0] - state.drag_pos[0])
        dy = abs(event.pos[1] - state.drag_pos[1])
        if dx > 10 or dy > 10:
            state.dragging = True
            state.drag_pos = event.pos
    elif state.dragging:
        state.drag_pos = event.pos
    state.last_mouse_pos = event.pos


def _on_mouse_up(event, state):
    if state.dragging and state.drag_from_grid:
        x, y = event.pos
        if 0 <= x < state.grid_area and 0 <= y < state.grid_area:
            i, j = y // state.cell_size, x // state.cell_size
            if 0 <= i < GRID_SIZE and 0 <= j < GRID_SIZE:
                orig = state.drag_grid_pos or state.selected_grid_pos
                if orig is not None:
                    oi, oj = orig
                    if state.grid[i][j] is None:
                        state.grid[i][j] = state.drag_tile
                        state.grid[oi][oj] = None
                    else:
                        state.grid[i][j], state.grid[oi][oj] = state.grid[oi][oj], state.grid[i][j]
                    state.selected_grid_pos = (i, j)

    elif state.dragging and not state.drag_from_grid:
        x, y = event.pos
        if 0 <= x < state.grid_area and 0 <= y < state.grid_area:
            i, j = y // state.cell_size, x // state.cell_size
            if 0 <= i < GRID_SIZE and 0 <= j < GRID_SIZE and state.grid[i][j] is None:
                state.grid[i][j] = state.drag_tile
                state.tile_remaining[state.selected_tile] -= 1

    _clear_drag(state)


def _on_key_down(event, state):
    if event.key == pygame.K_r:
        if state.last_mouse_pos:
            x, y = state.last_mouse_pos
            if 0 <= x < state.grid_area and 0 <= y < state.grid_area:
                i, j = y // state.cell_size, x // state.cell_size
                if 0 <= i < GRID_SIZE and 0 <= j < GRID_SIZE and state.grid[i][j] is not None:
                    state.grid[i][j].rotate()

    elif event.key == pygame.K_SPACE:
        path = check_path(state)
        if path:
            state.animation_path = path
            state.animation_index = 0
            state.animating = True
            state.car_pos = path[0]
            if not state.is_solved:
                state.solve_time = time.time()
                state.is_solved = True
                state.score = calculate_score(state)
            state.message = f"Solved!  Score: {state.score}"
            state.message_timer = 300
        else:
            state.message = "No valid path."
            state.message_timer = 120

    elif pygame.K_0 <= event.key <= pygame.K_9:
        num = event.key - pygame.K_0
        if num < len(challenges[state.current_challenge]['available_tiles']):
            state.selected_tile = num

    elif event.key in (pygame.K_b, pygame.K_ESCAPE):
        state.in_menu = True
        reset_challenge(state)


def _clear_drag(state):
    state.dragging = False
    state.drag_tile = None
    state.drag_pos = None
    state.drag_grid_pos = None
    state.drag_from_grid = False
