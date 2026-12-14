"""Box Math - a math platformer made with Pygame Zero.

Jump across the platforms and touch the block with the right answer
before the timer runs out. Avoid slimes and bats. Spend coins in the shop.
"""
import math
import random

import pgzrun
from pgzero.builtins import Actor, exit, keyboard, keys, music, sounds
from pygame import Rect

WIDTH = 800
HEIGHT = 600
TITLE = "Box Math"

TOTAL_LEVELS = 20
START_LIVES = 1
LIFE_PRICE = 3
DOUBLE_COINS_PRICE = 5
SKIP_MODE_PRICE = 8

GRAVITY = 1400
JUMP_SPEED = 620
HERO_SPEED = 220
FRAME_TIME = 0.12
ENEMY_PAUSE_TIME = 1.0
HIT_COOLDOWN = 1.5
HERO_SPAWN = (40, 540)

PLATFORM_WIDTH = 150
PLATFORM_HEIGHT = 20
GROUND = Rect(0, 560, WIDTH, 40)
LEVEL_LAYOUTS = [
    {"platforms": [(60, 450), (300, 340), (560, 450), (540, 230)],
     "bat_x": 255},
    {"platforms": [(320, 450), (80, 340), (560, 340), (320, 230)],
     "bat_x": 275},
    {"platforms": [(180, 450), (420, 360), (640, 450), (180, 250)],
     "bat_x": 600},
]

FONT = "pressstart2p"
BLACK = (0, 0, 0)
DARK = (55, 55, 55)
GRAY = (125, 125, 125)
WHITE = (255, 255, 255)
BORDER = 4


def draw_text(text, size, color=WHITE, **position):
    screen.draw.text(text, fontname=FONT, fontsize=size, color=color,
                     **position)


def draw_box(rect, fill):
    """Draw a pixel-style box with a thick white border."""
    screen.draw.filled_rect(rect, WHITE)
    screen.draw.filled_rect(rect.inflate(-BORDER * 2, -BORDER * 2), fill)


def draw_counters(coins, lives):
    """Coin and heart counters in the top right corner."""
    for icon, value, x in (("icon_coin", coins, WIDTH - 230),
                           ("icon_heart", lives, WIDTH - 110)):
        screen.blit(icon, (x, 16))
        draw_text(str(value), 16, midleft=(x + 44, 32))


class Button:
    """A clickable pixel-style button with a text label."""

    def __init__(self, text, center, action, size=(320, 54)):
        self.text = text
        self.action = action
        self.rect = Rect((0, 0), size)
        self.rect.center = center

    def is_hovered(self, mouse_position):
        return self.rect.collidepoint(mouse_position)

    def draw(self, mouse_position):
        hovered = self.is_hovered(mouse_position)
        draw_box(self.rect, WHITE if hovered else BLACK)
        draw_text(self.text, 16, BLACK if hovered else WHITE,
                  center=self.rect.center)

    def handle_click(self, position):
        if self.rect.collidepoint(position):
            self.action()


class PowerUpCard(Button):
    """A shop card with a big icon, a name, a hint and a price."""

    def __init__(self, icon, name, hint, center, action):
        super().__init__(name, center, action, size=(210, 230))
        self.icon = icon
        self.hint = hint
        self.price = 0
        self.sold = False

    def draw(self, mouse_position):
        hovered = self.is_hovered(mouse_position) and not self.sold
        draw_box(self.rect, DARK if hovered else BLACK)
        color = GRAY if self.sold else WHITE
        center_x, top = self.rect.centerx, self.rect.top
        screen.blit(self.icon, (center_x - 32, top + 22))
        draw_text(self.text, 20, color, center=(center_x, top + 118))
        draw_text(self.hint, 10, GRAY, center=(center_x, top + 148))
        if self.sold:
            draw_text("SOLD", 16, GRAY, center=(center_x, top + 192))
        else:
            screen.blit("icon_coin", (center_x - 38, top + 176))
            draw_text(str(self.price), 16, midleft=(center_x + 6, top + 193))


class AnimatedSprite(Actor):
    """An Actor that cycles through the frames of its current animation."""

    def __init__(self, animations, start_animation, position):
        super().__init__(animations[start_animation][0], position)
        self.animations = animations
        self.animation = start_animation
        self.frame_index = 0
        self.frame_timer = 0

    def play(self, animation):
        if animation != self.animation:
            self.animation = animation
            self.frame_index = 0
            self.frame_timer = 0
            self.image = self.animations[animation][0]

    def animate(self, dt):
        self.frame_timer += dt
        if self.frame_timer >= FRAME_TIME:
            self.frame_timer -= FRAME_TIME
            frames = self.animations[self.animation]
            self.frame_index = (self.frame_index + 1) % len(frames)
            self.image = frames[self.frame_index]


class Hero(AnimatedSprite):
    """The cute box controlled by the player."""

    def __init__(self):
        animations = {}
        for facing in ("left", "right"):
            animations[f"idle_{facing}"] = [
                f"hero_idle_{facing}_{i}" for i in range(2)]
            animations[f"walk_{facing}"] = [
                f"hero_walk_{facing}_{i}" for i in range(4)]
        super().__init__(animations, "idle_right", HERO_SPAWN)
        self.facing = "right"
        self.velocity_y = 0
        self.on_ground = False
        self.hit_timer = 0

    def respawn(self):
        self.pos = HERO_SPAWN
        self.velocity_y = 0
        self.hit_timer = HIT_COOLDOWN

    def jump(self, sound_player):
        if self.on_ground:
            self.velocity_y = -JUMP_SPEED
            sound_player("jump")

    def update(self, dt, platforms):
        direction = 0
        if keyboard.left or keyboard.a:
            direction -= 1
        if keyboard.right or keyboard.d:
            direction += 1
        if direction:
            self.facing = "left" if direction < 0 else "right"
        half_width = self.width / 2
        self.x = max(half_width, min(WIDTH - half_width,
                                     self.x + direction * HERO_SPEED * dt))
        self.fall(dt, platforms)
        state = "walk" if direction else "idle"
        self.play(f"{state}_{self.facing}")
        self.animate(dt)
        self.hit_timer = max(0, self.hit_timer - dt)

    def fall(self, dt, platforms):
        """Apply gravity and land on one-way platforms."""
        self.velocity_y += GRAVITY * dt
        previous_bottom = self.bottom
        self.y += self.velocity_y * dt
        self.on_ground = False
        if self.velocity_y < 0:
            return
        for platform in platforms:
            crossed_top = previous_bottom <= platform.top <= self.bottom
            overlaps_x = (self.right > platform.left
                          and self.left < platform.right)
            if crossed_top and overlaps_x:
                self.bottom = platform.top
                self.velocity_y = 0
                self.on_ground = True
                return

    def is_visible(self):
        """Blink while invincible after being hit."""
        return self.hit_timer == 0 or int(self.hit_timer * 10) % 2 == 0


class PatrolEnemy(AnimatedSprite):
    """An enemy that walks between two points and rests at each end."""

    def __init__(self, name, start, end, speed):
        animations = {
            "move": [f"{name}_move_{i}" for i in range(4)],
            "idle": [f"{name}_idle_{i}" for i in range(2)],
        }
        super().__init__(animations, "move", start)
        self.start = start
        self.end = end
        self.target = end
        self.speed = speed
        self.pause_timer = 0

    def update(self, dt):
        if self.pause_timer > 0:
            self.pause_timer -= dt
            self.play("idle")
        else:
            self.play("move")
            self.move_to_target(dt)
        self.animate(dt)

    def move_to_target(self, dt):
        dx = self.target[0] - self.x
        dy = self.target[1] - self.y
        distance = math.hypot(dx, dy)
        step = self.speed * dt
        if distance <= step:
            self.pos = self.target
            self.target = self.start if self.target == self.end else self.end
            self.pause_timer = ENEMY_PAUSE_TIME
        else:
            self.x += dx / distance * step
            self.y += dy / distance * step


class Slime(PatrolEnemy):
    """Crawls left and right along a platform."""

    def __init__(self, platform, speed):
        y = platform.top - 16
        super().__init__("slime", (platform.left + 24, y),
                         (platform.right - 24, y), speed)


class Bat(PatrolEnemy):
    """Flies up and down inside its own column."""

    def __init__(self, x, speed):
        super().__init__("bat", (x, 130), (x, 470), speed)


class AnswerBlock(Actor):
    """A block standing on a platform that shows one possible answer."""

    def __init__(self, value, platform):
        super().__init__("answer_block")
        self.midbottom = platform.midtop
        self.value = value

    def draw(self):
        super().draw()
        size = 18 if self.value >= 100 else 22
        draw_text(str(self.value), size, center=self.center)


def make_question(level):
    """Return the question text and its answer; harder as levels go up."""
    if level <= 5:
        first, second = (random.randint(1, 4 + level * 2) for _ in range(2))
        return f"{first} + {second}", first + second
    if level <= 10:
        first = random.randint(10, 10 + level * 3)
        second = random.randint(1, first)
        return f"{first} - {second}", first - second
    if level <= 15:
        first, second = random.randint(2, level - 3), random.randint(2, 9)
        return f"{first} x {second}", first * second
    divisor, answer = random.randint(2, 12), random.randint(2, level - 4)
    return f"{divisor * answer} / {divisor}", answer


def make_choices(answer):
    """Return the right answer plus two different wrong ones, shuffled."""
    wrong = [answer + offset for offset in range(-5, 6)
             if offset != 0 and answer + offset >= 0]
    choices = random.sample(wrong, 2) + [answer]
    random.shuffle(choices)
    return choices


class Game:
    """Holds the game state and switches between screens."""

    def __init__(self):
        self.state = "menu"
        self.sound_on = True
        self.mouse_position = (0, 0)
        self.message = ""
        self.sound_button = Button("SOUND: ON", (400, 330), self.toggle_sound)
        self.menu_buttons = [
            Button("START GAME", (400, 260), self.start_game),
            self.sound_button,
            Button("EXIT", (400, 400), exit),
        ]
        self.end_buttons = [Button("MENU", (400, 400), self.to_menu)]
        self.make_shop_buttons()
        self.reset()
        self.start_music()

    def reset(self):
        self.level = 1
        self.lives = START_LIVES
        self.coins = 0
        self.coins_per_level = 1
        self.double_bought = False
        self.skip_bought = False
        self.hero = Hero()

    def play_sound(self, name):
        if self.sound_on:
            getattr(sounds, name).play()

    def start_music(self):
        if self.sound_on:
            music.play("background")
            music.set_volume(0.4)

    def toggle_sound(self):
        self.sound_on = not self.sound_on
        self.sound_button.text = f"SOUND: {'ON' if self.sound_on else 'OFF'}"
        if self.sound_on:
            self.start_music()
        else:
            music.stop()

    def to_menu(self):
        self.state = "menu"
        self.start_music()

    def start_game(self):
        self.reset()
        self.start_level()

    def start_level(self):
        layout = random.choice(LEVEL_LAYOUTS)
        self.platforms = [Rect(x, y, PLATFORM_WIDTH, PLATFORM_HEIGHT)
                          for x, y in layout["platforms"]]
        self.question, self.answer = make_question(self.level)
        block_platforms = random.sample(self.platforms, 3)
        self.blocks = [AnswerBlock(value, platform) for value, platform
                       in zip(make_choices(self.answer), block_platforms)]
        speed = 60 + self.level * 4
        ground_patrol = Rect(300, GROUND.top, 440, GROUND.height)
        self.enemies = [Slime(ground_patrol, speed),
                        Bat(layout["bat_x"], speed)]
        if self.level >= 10:
            free = [p for p in self.platforms if p not in block_platforms]
            self.enemies.append(Slime(free[0], speed))
        self.time_left = max(10, 32 - self.level)
        self.hero.respawn()
        self.hero.hit_timer = 0
        self.state = "playing"

    def lose_life(self):
        self.lives -= 1
        self.play_sound("hit")
        if self.lives <= 0:
            self.finish(won=False)

    def finish(self, won):
        self.state = "won" if won else "lost"
        music.stop()
        self.play_sound("win" if won else "lose")

    def complete_level(self):
        self.coins += self.coins_per_level
        self.play_sound("coin")
        if self.level == TOTAL_LEVELS:
            self.finish(won=True)
            return
        step = 2 if self.skip_bought else 1
        self.level = min(self.level + step, TOTAL_LEVELS)
        self.message = ""
        self.state = "shop"
        self.refresh_shop()

    def make_shop_buttons(self):
        self.life_card = PowerUpCard("card_heart", "+1", "EXTRA LIFE",
                                     (165, 250), self.buy_life)
        self.double_card = PowerUpCard("card_double", "X2", "2 COINS/LEVEL",
                                       (400, 250), self.buy_double)
        self.skip_card = PowerUpCard("card_skip", "SKIP", "LEVELS 1,3,5..",
                                     (635, 250), self.buy_skip)
        self.life_card.price = LIFE_PRICE
        self.double_card.price = DOUBLE_COINS_PRICE
        self.skip_card.price = SKIP_MODE_PRICE
        self.shop_buttons = [
            self.life_card, self.double_card, self.skip_card,
            Button("NEXT LEVEL", (400, 470), self.start_level),
        ]

    def refresh_shop(self):
        self.double_card.sold = self.double_bought
        self.skip_card.sold = self.skip_bought

    def pay(self, price):
        if self.coins < price:
            self.message = "NOT ENOUGH COINS"
            return False
        self.coins -= price
        self.message = ""
        self.play_sound("buy")
        return True

    def buy_life(self):
        if self.pay(LIFE_PRICE):
            self.lives += 1
        self.refresh_shop()

    def buy_double(self):
        if not self.double_bought and self.pay(DOUBLE_COINS_PRICE):
            self.double_bought = True
            self.coins_per_level = 2
        self.refresh_shop()

    def buy_skip(self):
        if not self.skip_bought and self.pay(SKIP_MODE_PRICE):
            self.skip_bought = True
        self.refresh_shop()

    def current_buttons(self):
        if self.state == "menu":
            return self.menu_buttons
        if self.state == "shop":
            return self.shop_buttons
        if self.state in ("won", "lost"):
            return self.end_buttons
        return []

    def update(self, dt):
        if self.state != "playing":
            return
        self.hero.update(dt, self.platforms + [GROUND])
        for enemy in self.enemies:
            enemy.update(dt)
        self.check_collisions()
        self.time_left -= dt
        if self.state == "playing" and self.time_left <= 0:
            self.lose_life()
            if self.state == "playing":
                self.start_level()

    def check_collisions(self):
        for block in self.blocks:
            if self.hero.colliderect(block):
                if block.value == self.answer:
                    self.complete_level()
                    return
                self.blocks.remove(block)
                self.lose_life()
                return
        if self.hero.hit_timer > 0:
            return
        for enemy in self.enemies:
            if self.hero.colliderect(enemy):
                self.lose_life()
                self.hero.respawn()
                return

    def draw(self):
        screen.blit("background", (0, 0))
        if self.state == "playing":
            self.draw_level()
        else:
            self.draw_screen()
        for button in self.current_buttons():
            button.draw(self.mouse_position)

    def draw_level(self):
        for platform in self.platforms + [GROUND]:
            screen.draw.filled_rect(platform, DARK)
            top = Rect(platform.left, platform.top, platform.width, 4)
            screen.draw.filled_rect(top, WHITE)
        for block in self.blocks:
            block.draw()
        for enemy in self.enemies:
            enemy.draw()
        if self.hero.is_visible():
            self.hero.draw()
        draw_text(f"LV {self.level}/{TOTAL_LEVELS}", 16, midleft=(20, 29))
        time_color = WHITE if self.time_left > 5 else GRAY
        draw_text(f"TIME {math.ceil(self.time_left)}", 16, time_color,
                  center=(400, 29))
        draw_counters(self.coins, self.lives)
        draw_text(f"{self.question} = ?", 32, center=(400, 82))

    def draw_screen(self):
        if self.state == "menu":
            draw_text("BOX MATH", 48, center=(400, 140))
            draw_text("ARROWS/A D MOVE  SPACE JUMP", 12, GRAY,
                      center=(400, 500))
        elif self.state == "shop":
            draw_text("SHOP", 24, midleft=(20, 30))
            draw_counters(self.coins, self.lives)
            draw_text(f"NEXT: LEVEL {self.level}", 12, GRAY,
                      center=(400, 90))
            draw_text(self.message, 12, center=(400, 540))
        else:
            won = self.state == "won"
            draw_text("YOU WIN!" if won else "GAME OVER", 40,
                      center=(400, 200))
            detail = (f"ALL {TOTAL_LEVELS} LEVELS SOLVED" if won
                      else f"YOU REACHED LEVEL {self.level}")
            draw_text(detail, 14, GRAY, center=(400, 280))


game = Game()


def update(dt):
    game.update(dt)


def draw():
    game.draw()


def on_key_down(key):
    jump_keys = (keys.SPACE, keys.UP, keys.W)
    if game.state == "playing" and key in jump_keys:
        game.hero.jump(game.play_sound)


def on_mouse_move(pos):
    game.mouse_position = pos


def on_mouse_down(pos):
    for button in game.current_buttons():
        button.handle_click(pos)


pgzrun.go()