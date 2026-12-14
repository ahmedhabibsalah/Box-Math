BOX MATH - a math platformer made with Pygame Zero
==================================================

Guide the little box across the platforms and touch the block that shows
the right answer before time runs out. Slimes and bats patrol the level -
touching them, picking a wrong answer, or running out of time costs a life.
Solve all 20 levels to win; lose all your lives and it's game over.

Every solved level gives you coins to spend in the shop:
  - +1 Life      (3 coins, buy as many as you like)
  - 2x Coins     (5 coins, one time: 2 coins per level)
  - Skip Mode    (8 coins, one time: levels go 1, 3, 5 ... the final
                  level can never be skipped)

Libraries used
--------------
  - Pygame Zero (pgzero)
  - pygame.Rect (the Rect class only)
  - math
  - random

How to run
----------
  1. Install Python 3.8 or newer.
  2. Install Pygame Zero:
         pip install pgzero
  3. From inside this folder, run:
         python main.py
     (or: pgzrun main.py)

Controls
--------
  Left / Right arrows or A / D   move
  Space, Up arrow or W           jump
  Mouse                          menu and shop buttons

Settings such as TOTAL_LEVELS and the shop prices are constants at the top
of main.py.

Credits
-------
  - Font: "Press Start 2P" by CodeMan38 (SIL Open Font License),
    fonts/pressstart2p.ttf
  - Pixel art, sounds and music: made for this project