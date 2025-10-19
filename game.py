from pgzero.actor import Actor

# tiles constants
TILE_SIZE = 36
COLS = 26
ROWS = 15

# window size
WIDTH = TILE_SIZE * COLS # ~936
HEIGHT = TILE_SIZE * ROWS # ~580
TITLE = "Platform game"

# Constants of physics
GRAVITY = 0.5
Y_SPEED_START = 0 # Vertical start speed
X_SPEED_START = 0 # Horizontal start speed
JUMP_FORCE = -9
X_SPEED = 3 # Player's horizontal speed.

# Initial position constants
PLAYER_START_POSITION = TILE_SIZE, HEIGHT / 2

# ----------- Player ---------------------------
# player = Actor("tiles/characters/tile_0000")
player = Actor("tile_t")
player.pos = PLAYER_START_POSITION
player.vy = Y_SPEED_START
player.vx = X_SPEED_START


# ----------  Map construtor ----------------
# Construct the elements before drawing
def build(filename, tile_size):
    # Opening the file as read only
    with open(filename, "r") as file:
        # Extracting content and breaking lines
        contents = file.read().splitlines()

    # breaking the lines and creating a matrix
    contents = [c.split(",") for c in contents]

    for row in range(len(contents)):
        for col in range(len(contents[0])):
            val = contents[row][col]
            # validated each position of the matrix
            if val.isdigit() or (val[0] == "-" and val[1:].isdigit()):
                # converting to int
                contents[row][col] = int(val)

    items = []

    for row in range(len(contents)):
        for col in range(len(contents[0])):
            tile_num = contents[row][col]
            # Check if the space is not empty (-1)
            if tile_num != -1:
                # Creating Actors for each tile
                item = Actor(f"tiles/tile_{tile_num:04d}")
                # Position the Actors
                item.topleft = (tile_size * col, tile_size * row)

                items.append(item)
    return items

# Reading platform and obstacle files
blocks = build("tiled/map_01/map_01_blocks.csv", TILE_SIZE)
decoration_complements = build("tiled/map_01/map_01_decoration_complements.csv", TILE_SIZE)
decorations = build("tiled/map_01/map_01_decoration.csv", TILE_SIZE)
platforms = build("tiled/map_01/map_01_platforms.csv", TILE_SIZE)
traps = build("tiled/map_01/map_01_traps.csv", TILE_SIZE)
itens = build("tiled/map_01/map_01_itens.csv", TILE_SIZE)
win = build("tiled/map_01/map_01_win.csv", TILE_SIZE)


# ----------------- collisions -----------------------
# horizontal collision with platforms
def collision_platform_x():

    # variables to check if the player is colliding on the left or right
    platform_left = False
    platform_right = False

    for tile in platforms:
        if player.colliderect(tile):
            # If player going left
            if player.vx < 0:
                # Place the player on the right side of the platform
                player.left = tile.right
                platform_left = True

            # If player going right
            elif player.vx > 0:
                # Place the player on the platform
                player.right = tile.left
                platform_right = True

    return platform_left, platform_right

# vertical collision with platforms
def collision_platform_y():

    # variables to check if the player is colliding
    platform_under = False # down
    platform_over = False # up

    for tile in platforms:
        if player.colliderect(tile):

            # If the player is falling (y velocity > 0)
            if player.vy > 0:
                # Place the player's base over the tile
                player.bottom = tile.top
                # player stops falling
                player.vy = 0
                platform_under = True

            # If not falling, it could still be rising or standing still
            # If the player is rising (y-speed < 0)
            elif player.vy < 0:
                # Place the player's head under the platform
                player.top = tile.bottom
                # player starts to fall
                player.vy = 0
                platform_over = True

    return platform_under, platform_over


def draw():
    screen.clear()
    screen.fill("skyblue")

    # Draw each platform element on the screen
    # -----------------------------------------
    for block in blocks:
        block.draw()

    for decoration_comp in decoration_complements:
        decoration_comp.draw()

    for decoration in decorations:
        decoration.draw()

    for platform in platforms:
        platform.draw()

    for trap in traps:
        trap.draw()

    for item in itens:
        item.draw()

    for w in win:
        w.draw()

    # -----------------------------------------

    player.draw()


def update():
    # ---------------- GRAVITY AND VERTICAL COLLISIONS ----------------------
    player.vy = player.vy + GRAVITY

    # player vertical update
    player.y = player.y + player.vy

    # verify vertical collisions
    platform_under, platform_over = collision_platform_y()

    # ---------------- player jump ----------------------------------------
    if keyboard.space or keyboard.up:
        if platform_under:
            # returns jump speed
            player.vy = JUMP_FORCE

    # player idle
    player.vx = 0

    # ---------------- Player Walk --------------------------------------
    if keyboard.left:
        player.vx = -X_SPEED

    if keyboard.right:
        player.vx = X_SPEED

    # player horizontal update
    player.x = player.x + player.vx

    # verify horizontal collisions
    platform_left, platform_right = collision_platform_x()

    # ---------------- COLLISION WITH SIDE EDGES OF THE SCREEN --------------------
    if player.left < 0:
        player.left = 0

    if player.right > WIDTH:
        player.right = WIDTH

    # ---------------- COLLISION WITH TRAPS ---------------------------
    for trap in traps:
        if player.colliderect(trap):
            player.pos = PLAYER_START_POSITION
            break