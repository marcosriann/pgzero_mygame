from pgzero.actor import Actor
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
            return self.points
        return 0


class Enemy:
    pass


class Player:
    pass


class Level:
    def __init__(self, base_path, tile_size = TILE_SIZE):
        # base_path like "tiled/map_01/"
        self.base_path = base_path
        self.tile_size = tile_size

        # data files expected
        self.background_file = base_path + "map_01_background.csv"
        self.blocks_file = base_path + "map_01_blocks.csv"
        self.decoration_complements_file = base_path + "map_01_decoration_complements.csv"
        self.decorations_file = base_path + "map_01_decoration.csv"
        self.platforms_file = base_path + "map_01_platforms.csv"
        self.traps_file = base_path + "map_01_traps.csv"
        self.items_file = base_path + "map_01_itens.csv"
        self.win_file = base_path + "map_01_win.csv"

        # containers
        self.background = []
        self.blocks = []
        self.decoration_complements = []
        self.decorations = []
        self.platforms = []
        self.traps = []
        self.items = []
        self.win = []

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

            screen.draw.text("Made by Marcos Rian", center=(WIDTH // 2, HEIGHT // 2 + 150), color="white", fontsize=18)

    def update_sound_button(self, on):
        self.sound_btn.image = "button_sound_on" if on else "button_sound_off"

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


class Game:
    def __init__(self):
        # Menu
        self.state = "menu" # state: 'menu', 'playing', 'gameover'
        self.sound_on = True
        self.menu = Menu()

        # Level
        self.level_paths = ["tiled/map_01/"]  # add more paths for more levels
        self.level_index = 0
        self.current_level = None

        # Player

        # Load First Level
        self.load_level(self.level_index)

    def load_level(self, index):
        # reset player, load level data and build
        self.level_index = index % len(self.level_paths)
        level_path = self.level_paths[self.level_index]
        self.current_level = Level(level_path)
        self.current_level.build()


    # todo: teste
    def update(self):
        if self.state == "menu":
            return
        if self.state == "playing":
            return



    # todo: teste
    def draw(self):
        if self.state == "menu":
            self.menu.draw()
            return
        if self.state in ("playing", "gameover"):
            screen.clear()
            screen.fill("skyblue")
            # draw level
            self.current_level.draw()

            if self.state == "gameover":
                screen.draw.text("Game Over", center=(WIDTH // 2, HEIGHT // 2), fontsize=48,
                                 color="white")


# create the game instance
game = Game()

# ---------------- Starts game ----------------
def draw():
    game.draw()


def update():
    pass

def on_mouse_down(pos):
    if game.state == "menu":
        action = game.menu.on_mouse_down(pos)
        if action == "start":
            game.state = "playing"
        elif action == "toggle_sound":
            game.toggle_sound()
        elif action == "quit":
            raise SystemExit


def on_key_down(key):
    if key == keys.ESCAPE:
        if game.state == "playing":
            game.state = "menu"
        else:
            game.state = "playing"