from pgzero import music
from pgzero.actor import Actor
from pgzero.loaders import sounds
from pygame import Rect

# -------------- Window / Tile config --------
TILE_SIZE = 36
COLS = 26
ROWS = 15
WIDTH = TILE_SIZE * COLS
HEIGHT = TILE_SIZE * ROWS
TITLE = "Platform Game"

# ------------- Physics constants ----------
GRAVITY = 0.5
JUMP_FORCE = -9
PLAYER_SPEED = 3

# ------------ Player start ---------------
PLAYER_START_POSITION = TILE_SIZE, HEIGHT / 2


# ---------------- Load csv Map -------------------
# Load a CSV map file into a 2D int matrix.
def load_csv_map(filename):
    # Opening the file
    with open(filename, "r") as file:
        # Extracting content and breaking lines
        contents = file.read().splitlines()

    # breaking the lines and creating a matrix
    matrix = [line.split(",") for line in contents if line.strip() != ""]

    for row_idx, row in enumerate(matrix):
        for col_idx, val in enumerate(row):
            # validated each position of the matrix
            if val.isdigit() or (val and val[0] == "-" and val[1:].isdigit()):
                # converting to int
                matrix[row_idx][col_idx] = int(val)
            else:
                matrix[row_idx][col_idx] = -1

    return matrix

# ---------------- Classes -------------------
class Platform:
    def __init__(self, tile_name, position):
        self.actor = Actor(tile_name)
        self.actor.topleft = position
        self.rect = Rect(self.actor.left, self.actor.top, self.actor.width, self.actor.height)

    def draw(self):
        self.actor.draw()

    def update_rect(self):
        self.rect.topleft = (self.actor.left, self.actor.top)


class Item:
    def __init__(self, tile_name, position, points=1):
        self.actor = Actor(tile_name)
        self.actor.topleft = position

        self.collected = False
        self.points = points

    def draw(self):
        if not self.collected:
            self.actor.draw()

    def collect(self):
        if not self.collected:
            self.collected = True
            if game.sound_on:
                sounds.coin.play()
            return self.points
        return 0

    def reset(self):
        self.collected = False


class EnemyBat:
    def __init__(self, right_frames, left_frames, pos, speed=2):
        self.right_frames = right_frames[:]
        self.left_frames = left_frames[:]
        self.actor = Actor(self.right_frames[0])
        self.actor.pos = pos
        self.speed = speed
        self.direction = 1  # 1 = right, -1 = left
        self.frame_index = 0
        self.animation_timer = 0

    @property
    def rect(self):
        return Rect(self.actor.left, self.actor.top, self.actor.width, self.actor.height)

    def update(self, blocks):
        # Move horizontally, invert direction when hitting screen edges or a blocks
        self.actor.x += self.speed * self.direction

        # screen edges collision
        if self.actor.right >= WIDTH:
            self.actor.right = WIDTH
            self.direction = -1
        elif self.actor.left <= 0:
            self.actor.left = 0
            self.direction = 1

        # blocks collision
        for tile_list in blocks:
            for tile in tile_list:
                if self.rect.colliderect(tile.rect):
                    if self.direction > 0:
                        self.actor.right = tile.rect.left
                    elif self.direction < 0:
                        self.actor.left = tile.rect.right
                    self.direction *= -1
                    break

        # animation
        self.animation_timer += 1
        if self.animation_timer > 6:
            self.animation_timer = 0
            self.frame_index = (self.frame_index + 1) % len(self.right_frames)
            if self.direction > 0:
                self.actor.image = self.right_frames[self.frame_index]
            else:
                self.actor.image = self.left_frames[self.frame_index]

    def draw(self):
        self.actor.draw()


class Player:
    def __init__(self, idle_frames, run_frames, pos):
        self.idle_frames = idle_frames[:]
        self.run_frames = run_frames[:]
        self.actor = Actor(self.idle_frames[0])
        self.actor.pos = pos
        self.vx = 0
        self.vy = 0
        self.on_ground = False
        self.animation_timer = 0
        self.frame_index = 0
        self.facing_right = True
        self.lives = 3
        self.score = 0
        self.invulnerable_timer = 0  # small timer after hit

    @property
    def rect(self):
        return Rect(self.actor.left, self.actor.top, self.actor.width, self.actor.height)

    def update(self):
        # apply gravity
        self.vy += GRAVITY
        self.actor.y += self.vy

        # vertical collisions with platforms
        platform_under, platform_over = game.check_vertical_collisions(self)
        self.on_ground = platform_under

        # jumping
        if (keyboard.space or keyboard.up) and self.on_ground:
            self.vy = JUMP_FORCE
            if game.sound_on:
                try:
                    sounds.jump.play()
                except Exception:
                    pass

        # horizontal movement
        self.vx = 0
        if keyboard.left:
            self.vx = -PLAYER_SPEED
            self.facing_right = False
        if keyboard.right:
            self.vx = PLAYER_SPEED
            self.facing_right = True
        self.actor.x += self.vx

        # horizontal collisions
        left_touch, right_touch = game.check_horizontal_collisions(self)

        # constrain to screen
        if self.actor.left < 0:
            self.actor.left = 0
        if self.actor.right > WIDTH:
            self.actor.right = WIDTH

        # animation update
        self.animation_timer += 1
        if self.animation_timer > 5:
            self.animation_timer = 0
            if abs(self.vx) > 0.1:
                self.frame_index = (self.frame_index + 1) % len(self.run_frames)
                self.actor.image = self.run_frames[self.frame_index]
            else:
                self.frame_index = (self.frame_index + 1) % len(self.idle_frames)
                self.actor.image = self.idle_frames[self.frame_index]

        self.actor.flip_x = not self.facing_right

        # invulnerability countdown
        if self.invulnerable_timer > 0:
            self.invulnerable_timer -= 1

    def draw(self):
        # hit invulnerable effect
        if self.invulnerable_timer > 0 and (self.invulnerable_timer // 8) % 2 == 0:
            return
        self.actor.draw()

    def hit(self):
        if self.invulnerable_timer <= 0:
            self.lives -= 1
            self.invulnerable_timer = 60 * 1.5  # 60 = 1 second at 60 fps
            if game.sound_on:
                try:
                    sounds.hurt.play()
                except Exception:
                    print("Error - try play sound")
                    pass
            if self.lives <= 0:
                game.on_player_death()

    def add_score(self, pts):
        self.score += pts

    def reset(self, pos):
        self.actor.pos = pos
        self.vx = 0
        self.vy = 0
        self.lives = 3
        self.score = 0
        self.invulnerable_timer = 0


class Level:
    def __init__(self, base_path, tile_size = TILE_SIZE):
        # base_path like "tiled/map_01/"
        self.base_path = base_path
        self.tile_size = tile_size

        # data files expected
        self.background_file = base_path + "background.csv"
        self.blocks_file = base_path + "blocks.csv"
        self.decoration_complements_file = base_path + "decoration_complements.csv"
        self.decorations_file = base_path + "decoration.csv"
        self.platforms_file = base_path + "platforms.csv"
        self.traps_file = base_path + "traps.csv"
        self.items_file = base_path + "itens.csv"
        self.win_file = base_path + "win.csv"
        self.bats_file = base_path + "bats.csv"

        # containers
        self.background = []
        self.blocks = []
        self.decoration_complements = []
        self.decorations = []
        self.platforms = []
        self.traps = []
        self.items = []
        self.win = []
        self.bats = []

    def build(self):
        # Build layers from CSVs files
        def build_layer(file_path):
            try:
                matrix = load_csv_map(file_path)
            except Exception:
                print("Level Error reading CVS file")
                return []

            tiles_list = []

            for row in range(len(matrix)):
                for col in range(len(matrix[0])):
                    tile_num = matrix[row][col]
                    if tile_num != -1:
                        tile_name = f"tiles/tile_{tile_num:04d}"
                        position = (self.tile_size * col, self.tile_size * row)
                        tiles_list.append(Platform(tile_name, position))

            return tiles_list

        self.background = build_layer(self.background_file)
        self.blocks = build_layer(self.blocks_file)
        self.decoration_complements = build_layer(self.decoration_complements_file)
        self.decorations = build_layer(self.decorations_file)
        self.platforms = build_layer(self.platforms_file)
        self.traps = build_layer(self.traps_file)
        self.win = build_layer(self.win_file)

        items_platform = build_layer(self.items_file)
        self.items = [Item("tiles/tile_0067", (p.actor.left, p.actor.top), points=1) for p in items_platform]

        # build bats (enemies)
        bats_matrix = load_csv_map(self.bats_file)
        self.bats = []
        for row in range(len(bats_matrix)):
            for col in range(len(bats_matrix[0])):
                tile_num = bats_matrix[row][col]
                if tile_num != -1:
                    position = (self.tile_size * col, self.tile_size * row)
                    # Cria um morcego
                    bat = EnemyBat(
                        right_frames=["enemy_004", "enemy_005", "enemy_006"],
                        left_frames=["enemy_001", "enemy_002", "enemy_003"],
                        pos=position,
                        speed=2
                    )
                    self.bats.append(bat)

    # drawing
    def draw(self):
        for bg in self.background:
            bg.draw()

        for block in self.blocks:
            block.draw()

        for decoration_comp in self.decoration_complements:
            decoration_comp.draw()

        for decoration in self.decorations:
            decoration.draw()

        for platform in self.platforms:
            platform.draw()

        for trap in self.traps:
            trap.draw()

        for item in self.items:
            item.draw()

        for w in self.win:
            w.draw()

        for bat in self.bats:
            bat.draw()

    def reset(self):
        for item in self.items:
            item.reset()


class Menu:
    def __init__(self):
        self.start_btn = Actor("ui/button_green")
        self.sound_btn = Actor("ui/button_yellow")
        self.quit_btn = Actor("ui/button_red")
        self.level_background = Level("tiled/map_01/")
        # place
        self.start_btn.center = (WIDTH // 2, HEIGHT // 2 - 40)
        self.sound_btn.center = (WIDTH // 2, HEIGHT // 2 + 20)
        self.quit_btn.center = (WIDTH // 2, HEIGHT // 2 + 80)

        self.visible = True

    def draw(self):
        if self.visible:

            self.level_background.build()
            self.level_background.draw()

            screen.draw.filled_rect(Rect(312, 100, WIDTH-624, HEIGHT-200), (194, 230, 255))

            screen.draw.text("Platform Game", center=(WIDTH // 2, HEIGHT // 2 - 120), fontsize=48, color="black")

            self.start_btn.draw()
            screen.draw.text("Start", center=(WIDTH // 2, HEIGHT // 2 - 40), color="black")

            self.sound_btn.draw()
            screen.draw.text("Sound", center=(WIDTH // 2, HEIGHT // 2 + 20), color="black")

            self.quit_btn.draw()
            screen.draw.text("Exit", center=(WIDTH // 2, HEIGHT // 2 + 80), color="black")

            screen.draw.text("Developed by Marcos Rian", center=(WIDTH // 2, HEIGHT // 2 + 150), color="white", fontsize=18)

    # def update_sound_button(self, on):
    #     self.sound_btn.image = "button_sound_on" if on else "button_sound_off"

    def on_mouse_down(self, pos):
        if not self.visible:
            return None
        if self.start_btn.collidepoint(pos):
            return "start"
        if self.sound_btn.collidepoint(pos):
            return "toggle_sound"
        if self.quit_btn.collidepoint(pos):
            return "quit"
        return None


class GameOver:
    def __init__(self):
        self.start_btn = Actor("ui/button_green")
        self.menu_btn = Actor("ui/button_yellow")
        # place
        self.start_btn.center = (WIDTH // 2, HEIGHT // 2 - 40)
        self.menu_btn.center = (WIDTH // 2, HEIGHT // 2 + 20)

        self.visible = True

    def draw(self):
        if self.visible:

            screen.draw.filled_rect(Rect(312, 100, WIDTH-624, HEIGHT-200), (194, 230, 255))
            screen.draw.text("Game Over", center=(WIDTH // 2, HEIGHT // 2 - 120), fontsize=48, color="black")

            self.start_btn.draw()
            screen.draw.text("Start", center=(WIDTH // 2, HEIGHT // 2 - 40), color="black")

            self.menu_btn.draw()
            screen.draw.text("Menu", center=(WIDTH // 2, HEIGHT // 2 + 20), color="black")

            screen.draw.text("Developed by Marcos Rian", center=(WIDTH // 2, HEIGHT // 2 + 150), color="white", fontsize=18)

    def on_mouse_down(self, pos):
        if not self.visible:
            return None
        if self.start_btn.collidepoint(pos):
            return "start"
        if self.menu_btn.collidepoint(pos):
            return "menu"
        return None


class YouWin:
    def __init__(self):
        self.menu_btn = Actor("ui/button_green")
        self.menu_btn.center = (WIDTH // 2, HEIGHT // 2 + 20)
        self.visible = True

    def draw(self):
        if self.visible:
            screen.draw.filled_rect(Rect(312, 100, WIDTH - 624, HEIGHT - 200), (230, 255, 230))
            screen.draw.text("YOU WIN!", center=(WIDTH // 2, HEIGHT // 2 - 120), fontsize=48, color="black")

            self.menu_btn.draw()
            screen.draw.text("Menu", center=(WIDTH // 2, HEIGHT // 2 + 20), color="black")

            screen.draw.text("Developed by Marcos Rian", center=(WIDTH // 2, HEIGHT // 2 + 150),
                             color="black", fontsize=18)

    def on_mouse_down(self, pos):
        if not self.visible:
            return None
        if self.menu_btn.collidepoint(pos):
            return "menu"
        return None


class Game:
    def __init__(self):
        # Menu
        self.state = "menu" # state: 'menu', 'playing', 'gameover'
        self.sound_on = True
        self.menu = Menu()

        self.game_over_screen = GameOver()
        self.you_win_screen = YouWin()

        # Level
        self.level_paths = ["tiled/map_01/", "tiled/map_02/"]  # add more paths for more levels
        self.level_index = 0
        self.current_level = None

        player_idle = ["player_idle_0", "player_idle_1", "player_idle_2", "player_idle_3"]
        player_run = ["player_run_0", "player_run_1", "player_run_2", "player_run_3", "player_run_4", "player_run_5", "player_run_6", "player_run_7"]
        self.player = Player(player_idle, player_run, PLAYER_START_POSITION)
        self.font = None

        # Load First Level
        self.load_level(self.level_index)

    def load_level(self, index):
        # reset player, load level data and build
        self.level_index = index % len(self.level_paths)
        level_path = self.level_paths[self.level_index]
        self.current_level = Level(level_path)
        self.current_level.build()

        # place player at start
        self.player.reset(PLAYER_START_POSITION)

        # background music
        if self.sound_on:
            try:
                music.play("menu_music")
                music.set_volume(0.5)
            except Exception:
                print("Error - music")
                pass

    def toggle_sound(self):
        self.sound_on = not self.sound_on
        # self.menu.update_sound_button(self.sound_on)
        if self.sound_on:
            try:
                music.play("menu_music")
                music.set_volume(0.5)
            except Exception:
                print("Error - music")
                pass
        else:
            try:
                music.stop()
            except Exception:
                print("Error - stop music")
                pass

    def update(self):
        if self.state == "menu":
            return
        if self.state == "playing":
            self.player.update()

            # bats (enemies)
            for bat in self.current_level.bats:
                bat.update([self.current_level.blocks, self.current_level.platforms, self.current_level.decorations])
                if self.player.actor.colliderect(bat.actor):
                    self.player.hit()
                    if self.player.lives <= 0:
                        break

            # items collection
            for item in self.current_level.items:
                if not item.collected and self.player.actor.colliderect(item.actor):
                    pts = item.collect()
                    self.player.add_score(pts)

            # traps collision => reset to start and lose life
            for trap in self.current_level.traps:
                if self.player.actor.colliderect(trap.actor):
                    self.player.hit()
                    self.player.actor.pos = PLAYER_START_POSITION
                    if self.player.lives <= 0:
                        break

            # win / next level
            for w in self.current_level.win:
                if self.player.actor.colliderect(w.actor):
                    # play win sound and advance
                    if self.sound_on:
                        try:
                            sounds.win.play()
                        except Exception:
                            pass
                    # next level (if exists)
                    self.level_index += 1
                    if self.level_index >= len(self.level_paths):
                        self.state = "youwin"
                        if self.sound_on:
                            try:
                                music.stop()
                                music.play("game_music")
                                sounds.win.play()
                            except Exception:
                                pass
                    else:
                        self.load_level(self.level_index)

    def draw(self):
        if self.state == "menu":
            self.menu.draw()
            return
        if self.state in ("playing", "gameover"):
            screen.clear()
            screen.fill("skyblue")
            # draw level
            self.current_level.draw()
            self.player.draw()
            self.draw_hud()

            if self.state == "gameover":
                self.game_over_screen.draw()

        if self.state == "youwin":
            self.you_win_screen.draw()

    def draw_hud(self):
        life_text = f"Lives: {self.player.lives}"
        score_text = f"Score: {self.player.score}"
        screen.draw.text(life_text, (10, 10), fontsize=28, color="white")
        screen.draw.text(score_text, (10, 40), fontsize=24, color="white")

    def check_vertical_collisions(self, player_obj):
        platform_under = False
        platform_over = False

        for tile in self.current_level.platforms:
            if player_obj.actor.colliderect(tile.actor):
                # falling
                if player_obj.vy > 0:
                    player_obj.actor.bottom = tile.actor.top
                    player_obj.vy = 0
                    platform_under = True
                # rising
                elif player_obj.vy < 0:
                    player_obj.actor.top = tile.actor.bottom
                    player_obj.vy = 0
                    platform_over = True

        return platform_under, platform_over

    def check_horizontal_collisions(self, player_obj):
        platform_left = False
        platform_right = False

        for tile in self.current_level.platforms:
            if player_obj.actor.colliderect(tile.actor):
                if player_obj.vx < 0:
                    player_obj.actor.left = tile.actor.right + 2
                    platform_left = True
                elif player_obj.vx > 0:
                    player_obj.actor.right = tile.actor.left - 2
                    platform_right = True

        return platform_left, platform_right

    def on_player_death(self):
        self.state = "gameover"
        # player reset
        self.player.reset(PLAYER_START_POSITION)
        # trap reset
        if self.current_level is not None:
            self.current_level.reset()

        if self.sound_on:
            try:
                music.stop()
                sounds.game_over.play()
            except Exception:
                print("Error - game over sound")
                pass


# create the game instance
game = Game()

# ---------------- Starts game ----------------
def draw():
    game.draw()


def update(dt):
    if game.state == "playing":
        game.update()

def on_mouse_down(pos):
    action = ""

    if game.state == "menu":
        action = game.menu.on_mouse_down(pos)

    if game.state == "gameover":
        action = game.game_over_screen.on_mouse_down(pos)

    if action == "start":
        game.state = "playing"
        if game.sound_on:
            music.stop()
            music.play("game_music")
            music.set_volume(0.5)
    elif action == "toggle_sound":
        game.toggle_sound()
    elif action == "menu":
        game.state = "menu"
    elif action == "quit":
        raise SystemExit

    if game.state == "youwin":
        action = game.you_win_screen.on_mouse_down(pos)
        game.level_index = 0
        game.load_level(game.level_index)
        if action == "menu":
            game.state = "menu"
            if game.sound_on:
                music.stop()
                music.play("menu_music")
                music.set_volume(0.5)


def on_key_down(key):
    if key == keys.ESCAPE:
        if game.state == "playing":
            game.state = "menu"
            if game.sound_on:
                music.stop()
                music.play("menu_music")
                music.set_volume(0.5)
        else:
            game.state = "playing"
            if game.sound_on:
                music.stop()
                music.play("game_music")
                music.set_volume(0.5)
    if key == keys.M:
        game.toggle_sound()