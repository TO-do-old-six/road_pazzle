import pygame
from game import GRID_SIZE, save_custom_level
from render import get_editor_layout, get_editor_name_rect


def handle_editor_event(event, state):
    if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
        x, y = event.pos
        back_rect = pygame.Rect(state.screen_width - 80, 8, 68, 26)
        avail_rects, sel_rows, save_rect = get_editor_layout(state)
        name_rect = get_editor_name_rect(state)

        if back_rect.collidepoint(x, y):
            _exit_editor(state)
        elif name_rect.collidepoint(x, y):
            state.editor_name_active = True
        elif save_rect.collidepoint(x, y):
            state.editor_name_active = False
            if state.editor_start and state.editor_end and state.editor_selected_tiles:
                save_custom_level(state)
                state.message = "Level saved!"
                state.message_timer = 180
        elif 0 <= x < state.grid_area and 0 <= y < state.grid_area:
            state.editor_name_active = False
            i, j = y // state.cell_size, x // state.cell_size
            if 0 <= i < GRID_SIZE and 0 <= j < GRID_SIZE:
                if state.editor_start is None:
                    state.editor_start = (i, j)
                elif state.editor_end is None and (i, j) != state.editor_start:
                    state.editor_end = (i, j)
        else:
            state.editor_name_active = False
            for tile_id, rect in avail_rects.items():
                if rect.collidepoint(x, y):
                    if tile_id in state.editor_selected_tiles:
                        state.editor_selected_tiles.remove(tile_id)
                        state.editor_tile_counts.pop(tile_id, None)
                    else:
                        state.editor_selected_tiles.append(tile_id)
                        state.editor_tile_counts[tile_id] = 1
                    break
            for tile_id, _, minus_rect, plus_rect, remove_rect in sel_rows:
                if minus_rect.collidepoint(x, y):
                    state.editor_tile_counts[tile_id] = max(1, state.editor_tile_counts.get(tile_id, 1) - 1)
                    break
                if plus_rect.collidepoint(x, y):
                    state.editor_tile_counts[tile_id] = min(9, state.editor_tile_counts.get(tile_id, 1) + 1)
                    break
                if remove_rect.collidepoint(x, y):
                    state.editor_selected_tiles.remove(tile_id)
                    state.editor_tile_counts.pop(tile_id, None)
                    break

    elif event.type == pygame.KEYDOWN:
        if state.editor_name_active:
            if event.key == pygame.K_RETURN:
                state.editor_name_active = False
            elif event.key == pygame.K_ESCAPE:
                state.editor_name_active = False
            elif event.key == pygame.K_BACKSPACE:
                state.editor_level_name = state.editor_level_name[:-1]
            elif event.unicode and event.unicode.isprintable() and len(state.editor_level_name) < 28:
                state.editor_level_name += event.unicode
        else:
            if event.key in (pygame.K_ESCAPE, pygame.K_b):
                _exit_editor(state)


def _exit_editor(state):
    state.in_editor = False
    state.in_menu = True
    state.editor_start = None
    state.editor_end = None
    state.editor_selected_tiles = []
    state.editor_tile_counts = {}
    state.editor_level_name = "Custom Level"
    state.editor_name_active = False
