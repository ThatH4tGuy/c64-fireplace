"""The five scenes. Each module paints one and returns it as a Scene."""
from scenes import campfire, christmas, dark, inside, study

# Name used for files -> function that paints the scene
SCENES = {
    'study': study.paint,
    'camp': campfire.paint,
    'xmas': christmas.paint,
    'dark': dark.paint,
    'inside': inside.paint,
}
