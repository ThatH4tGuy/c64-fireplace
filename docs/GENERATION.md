# How the pictures are made

There are no image files behind the scenes of Fireplace. No pixel was drawn by hand, and nothing was converted from a photo or a painting. Every scene is a Python program that paints with formulas, and the result is data that a C64 can show.

This page follows two scenes on that way. The [README](../README.md) describes the rest of the build, up to the finished cartridge and disk.

![The study in three steps](images/study-steps.png)

![The campfire in three steps](images/campfire-steps.png)

## Step 1: The formulas

A scene is a list of simple shapes, painted one over the other: rectangles, ellipses, polygons and thick lines. The cat is a handful of ellipses and lines, with triangles for its ears. Here is its body with the stripes, from [`study.py`](../src/generator/scenes/study.py):

```python
canvas.ellipse(x, y, 33, 15, BLACK)
canvas.ellipse(x, y, 31, 13.6, LIGHT_GREY)
for dx in (-19, -10, -1):
    canvas.line(x + dx, y - 14 + abs(dx + 8) * 0.25, x + dx - 3, y - 3, 1.6, DARK_GREY)
```

Everything that should look natural gets some *noise*, a random pattern without hard edges. Stretched along a log it becomes bark, stretched along the mantelpiece it becomes wood grain, and stretched down the slopes of Mount Fuji it becomes streaks of snow.

Light is a formula too. A brick gets darker the further it is from the fire, with a little noise and a random value of its own, so that no two look the same.

| Study | Campfire |
|---|---|
| ![Study, formulas](images/study-1-formulas.png) | ![Campfire, formulas](images/campfire-1-formulas.png) |

**The generator never makes these pictures.** They are an experiment that shows what the formulas describe: the same painting code, evaluated at 1920 x 1200 pixels and with smooth shading. Some things look blocky even here, such as the bricks, the stars and the ripples on the lake. They were designed on the pixel grid of the C64 from the start.

## Step 2: The canvas

This is what the generator really paints: 160 x 200 pixels that are twice as wide as high, in the 16 fixed colours of the C64. The formulas are evaluated once for every pixel, so there is no large picture that has to be scaled down.

| Study | Campfire |
|---|---|
| ![Study, canvas](images/study-2-canvas.png) | ![Campfire, canvas](images/campfire-2-canvas.png) |

**Dots replace shades.** The evening sky is only black, blue and light blue. Where the formula asks for something in between, the pixels take turns: the closer the value is to the next colour, the more of them get it. This is called ordered dithering.

**Small things can get lost.** The formulas describe three orange bulrushes on the right side of the lake, but the canvas has only one. The other two are so thin that they fall exactly between two pixels.

**The fireplace is empty.** The logs are kept on a layer of their own, because the flames have to know where they are. The fire is added in the next step.

**Some colours are more than a colour.** Candle flames, the cat's eyes, the stars and the water are painted in special colours, which stand for a sequence of eight. The C64 later steps through them. The pictures here show just one moment.

## Step 3: The C64 picture

| Study | Campfire |
|---|---|
| ![Study on the C64](images/study-3-c64.png) | ![Campfire on the C64](images/campfire-3-c64.png) |

### Three colours per cell

The C64 cannot give every pixel any colour. The screen is divided into 40 x 25 cells of 4 x 8 pixels, and each cell has black and three colours of its own. The generator tries all combinations and keeps the one that comes closest.

That hardly shows, because the art was made with this limit in mind. Outside the area of the flames, only 45 of 22,400 pixels change in the study, and 148 of 28,608 in the campfire. The wicks of the candles in the study are one example: they are orange on the canvas and grey on the C64.

### The fire

The flames are a formula as well. Nine tongues of fire, each with its own place, size and rhythm, are bent and torn by three layers of noise that rise through them. The result is a heat for every pixel. It becomes black, red, orange or yellow, again with a few dots at the edges.

Everything that moves completes a whole number of cycles in one loop. So the last frame leads back to the first one without a jump.

At the campfire, the lake has to show through between the flames. Cells that hardly need yellow give it up and get blue instead.

### Making it fit

The study has 90 flame frames on the cartridge. As plain graphics they would need more than 270 KB. So the generator looks for the 256 small tiles of 4 x 4 pixels from which all frames can be put together best, for each of three zones of the picture. A frame is then only a list of tile numbers, a quarter of the size.

This is why the flames look a little rougher than the formula. In motion, at almost 17 frames per second, you do not notice it.

## Where to find it in the code

| Step | Files in `src/generator/` |
|---|---|
| Formulas and canvas | `scenes/`, with the tools in `painting/` |
| Dithering | `painting/canvas.py` |
| Colours per cell | `convert/cells.py` |
| Flames | `fire/flames.py` |
| Background behind the flames | `fire/blending.py` |
| Tiles | `fire/tiles.py` |
| Colours that change | `painting/colours.py`, `convert/recolour.py` |
