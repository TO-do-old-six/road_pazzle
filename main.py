import pygame
import sys

from game import GameState, WHITE, load_custom_levels, PALETTE_WIDTH, GRID_SIZE
from input_handler import handle_events
from render import draw_grid, draw_start_end, draw_car, render_hud, draw_editor, draw_completion_screen
from render_menu_map import draw_menu_map
from render_start import draw_start_screen

pygame.init()
load_custom_levels()

state = GameState()
# Derive cell_size from initial window so grid fits correctly
state.grid_area = min(state.screen_width - PALETTE_WIDTH, state.screen_height)
state.cell_size = max(1, state.grid_area // GRID_SIZE)
state.screen_width = state.grid_area + PALETTE_WIDTH
screen = pygame.display.set_mode((state.screen_width, state.screen_height), pygame.RESIZABLE)
pygame.display.set_caption("Logic Road Construction Game")

clock = pygame.time.Clock()
running = True

while running:
    dt = clock.tick(60)
    font_size = max(12, state.cell_size // 10)
    # Try to use a font that supports Chinese
    try:
        font = pygame.font.SysFont("PingFang SC", font_size)  # macOS Chinese font
    except:
        try:
            font = pygame.font.SysFont("Microsoft YaHei", font_size)  # Windows
        except:
            try:
                font = pygame.font.SysFont("SimHei", font_size)  # Windows
            except:
                font = pygame.font.SysFont(None, font_size)  # Fallback
    
    if state.in_start_screen:
        draw_start_screen(screen, state)
    elif state.in_menu:
        draw_menu_map(screen, state, font)
    elif state.in_editor:
        draw_editor(screen, state, font)
    else:
        screen.fill(WHITE)
        draw_grid(screen, state)
        draw_start_end(screen, state)
        draw_car(screen, state)
        render_hud(screen, state, font)
        if state.show_completion:
            draw_completion_screen(screen, state, font)

    screen, running = handle_events(screen, state)

    if state.in_menu and state.menu_car_animating:
        state.menu_car_t = min(1.0, state.menu_car_t + 0.07)
        if state.menu_car_t >= 1.0:
            state.menu_car_animating = False

    if not state.in_menu and not state.in_editor and state.animating:
        state.animation_elapsed_ms += dt
        if state.animation_elapsed_ms >= state.animation_delay_ms:
            from game import animate_car
            animate_car(state)
            state.animation_elapsed_ms %= state.animation_delay_ms

    pygame.display.flip()
