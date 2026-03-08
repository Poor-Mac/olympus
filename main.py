"""Entry point for Calcio Storico Fiorentino."""

import pygame
from calico.game import Game


def main():
    pygame.init()
    game = Game()
    game.run()
    pygame.quit()


if __name__ == "__main__":
    main()
