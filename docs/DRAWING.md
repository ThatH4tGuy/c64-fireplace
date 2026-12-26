# Make a scene from your own drawing

You draw the picture, the generator adds logs, flames, sparks and sound. The result is a PRG for PAL and one for NTSC.

![From a drawing to the C64](images/drawing-steps.png)

## In short

1. Open [`drawings/template.svg`](../drawings/template.svg) in a vector program such as Inkscape. Draw in the layer `drawing`.
2. Run this in the root folder of the repo:

   ```bash
   make drawing FILE=drawings/my-scene.svg
   ```

3. Look at `build/drawing.png`. The left side is your drawing in C64 colours, the right side is the result.
4. Start `build/drawing-pal.prg` or `build/drawing-ntsc.prg` in an emulator.

It needs the [tools for the build](../README.md#building), but not Exomizer. For SVG files you also need one more package:

```bash
pip install resvg-py
```

You do not have to use SVG. A PNG file works as well, with 160 x 200, 320 x 200 or a multiple of 320 x 200 pixels. At 160 x 200 the pixels are twice as wide as high, like on the C64.

To see how it works before you draw anything, build one of the two finished drawings:

```bash
make drawing FILE=drawings/example.svg
```

```bash
make drawing FILE=drawings/campfire.svg
```

## Start from the campfire

[`drawings/campfire.svg`](../drawings/campfire.svg) is the campfire scene of this repo as a drawing. Nearly everything is a group with a name: the moon, Mount Fuji, the trees, the owl, the fox, the toadstools. Move them, recolour them, delete them, or copy them into a drawing of your own.

The fire in it is only there to look at. It is in the layer `guides`, and the generator adds the real one.

Some things differ from the scene in the release: the meadow does not continue in the bottom border, and a few pixels are not the same.

## The fire

| Command | Where the fire burns |
|---|---|
| `make drawing FILE=...` | a camp fire with a ring of stones, in front of your picture |
| `make drawing FILE=... FIRE=hearth` | a fire with big logs, in a black opening that covers the middle of your picture |

The layer `guides` of the template shows both places. It is never part of the result, so you can leave it in the file.

A camp fire looks best in front of something dark or in one colour. Behind the flames there is room for only one or two colours of the background per cell.

## Colours

The C64 has 16 fixed colours. They are next to the page in the template, and in [`drawings/fireplace.gpl`](../drawings/fireplace.gpl), a palette file for Inkscape, GIMP, Krita and others. These colours stay as they are.

All other colours, and gradients, are mixed from two of the 16 in a pattern of dots. If you do not like the dots:

```bash
make drawing FILE=drawings/my-scene.svg DRAWOPTIONS=--no-dither
```

### Animated colours

Some colours have a special meaning. Use exactly these values, without transparency:

| Colour | Becomes |
|---|---|
| `#ff0000`, `#ff4000`, `#ff8000` | candle light. Each of the three flickers in a rhythm of its own |
| `#ff0080`, `#ffff00`, `#00ffff`, `#ff00ff` | blinking lights in red, yellow, blue and white |
| `#8000ff`, `#800080` | a bright and a faint twinkling star |
| `#0000ff`, `#0040ff`, `#0080ff` | glittering water |
| `#eef6ff`, `#a8b8c8` | moonlight on the water, bright and dim |
| `#f0ff60`, `#081808` | an eye and its pupil. They blink now and then, with brown lids |
| `#a85a30` | orange firelight on something, brighter and darker with the fire |

They are meant for small things. If there are too many, the generator says so. Directly behind the flames they do not move.

Animated colours are never mixed with others, so gradients to or from them do not work. For a soft edge, fill the shape with a pattern of dots. `campfire.svg` has three for the firelight.

## What the C64 can show

- **Pixels are 2 x 1 units of the template.** Make lines at least 2 wide and 1 high, better twice that, or they may disappear.
- **Three colours and black per cell.** The grid in the template shows the cells, 8 x 8 units each. If there are more colours in one, the generator picks the three that fit best. Cells that lose something visible are marked in `build/drawing.png`. Often it helps to move an edge onto the grid.
- **The border has one colour per line.** The generator takes it from the left and right edge of your picture. Edges in plain colours, with the same colour on both sides, continue without a seam.

## Limits

- A drawing cannot become part of the cartridge yet, only a PRG.
- Walls that get brighter and darker with the fire, as in Inside and Dark, cannot be drawn.
- The logs, the flames and their place are always the same. They can be changed in [`src/generator/draw.py`](../src/generator/draw.py).
