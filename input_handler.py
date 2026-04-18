import pygame
from game import PALETTE_WIDTH, MIN_GRID_AREA, GRID_SIZE
from input_editor import handle_editor_event
from input_menu import handle_menu_event
from input_gameplay import handle_gameplay_event


def handle_events(screen, state):
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            return screen, False
        elif state.in_start_screen:
            if event.type in (pygame.KEYDOWN, pygame.MOUSEBUTTONDOWN):
                state.in_start_screen = False
                state.in_menu = True
            continue
        elif event.type == pygame.VIDEORESIZE:
            state.screen_width = max(event.w, PALETTE_WIDTH + MIN_GRID_AREA)
            state.screen_height = max(event.h, MIN_GRID_AREA)
            state.grid_area = min(state.screen_width - PALETTE_WIDTH, state.screen_height)
            state.cell_size = max(1, state.grid_area // GRID_SIZE)
            state.screen_width = state.grid_area + PALETTE_WIDTH
            screen = pygame.display.set_mode((state.screen_width, state.screen_height), pygame.RESIZABLE)
        elif state.in_editor:
            handle_editor_event(event, state)
        elif state.in_menu:
            handle_menu_event(event, state)
        else:
            handle_gameplay_event(event, state)
    return screen, True
