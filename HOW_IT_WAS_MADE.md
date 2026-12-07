# How it was made

The code was written by Claude, an AI model, from [this prompt](README.md#the-prompt). Claude tested it by rendering still frames, looking at them, fixing what looked wrong and repeating. Nothing was modelled, painted or recorded by hand.

![The plaza at the end of the walk](preview-plaza.jpg)

## 1. Building the city

Python drives Blender directly, with no manual modelling. The whole city takes about 10 seconds to generate.

- **Street.** Cobbles near the camera are separate pieces of geometry, each with its own size, tilt and color. Puddles are a thin sheet of water that shows wherever the bumpy road dips below it.
- **Buildings.** A facade generator takes a short recipe (length, floors, window styles, roof, shops) and adds walls, window frames, curtains, rooms, cornices and chimneys.
- **Machinery.** Gears have real teeth, and meshing gears turn at matching speeds.
- **Skyline.** Roughly 430 distant buildings are placed from 18 generated designs, with the spire, viaduct, train, airships and floating islands added by hand-written code.
- **Materials.** Every surface is a procedural shader. Layers of noise add stains, worn edges, soot, rain streaks and tarnish, so nothing repeats like a tiled texture.
- **Steam.** Plumes are true 3D volumes, so sunlight scatters through them.

## 2. Sky and light

A single low sun (13.5 degrees above the horizon) shines almost straight down the street. That gives long shadows, glinting cobbles and glowing steam.

The clouds are simulated. `clouds.py` marches rays through a 3D cloud field, works out how much sunlight reaches each point, and saves the result as a sky image.

## 3. The walk

![Walking past the steam carriage](preview.jpg)

The camera is at eye height (1.66 m) with a wide 25 mm lens and moves at 1.38 m/s. Each step adds a small dip, sway and tilt, 1.86 steps a second. Slow drift and look-around are layered on top so it feels handheld.

## 4. Rendering

- Blender 5.3 with Cycles (path tracing, OptiX)
- 2560x1440, 390 frames, 30 fps
- Up to 72 samples per pixel, then Open Image Denoise
- Three NVIDIA L4 GPUs, about 13 to 20 seconds per frame
- Real motion blur

Frames are saved as high-dynamic-range EXR files along with the distance to every pixel.

## 5. The camera look

`post.py` treats each frame like raw footage:

1. Adds distance haze that glows toward the sun
2. Adds light shafts and sun glare, dimming when something blocks the sun
3. Adds bloom, faint lens ghosts, color fringing and vignetting
4. Maps the huge brightness range to a screen using the AgX film curve
5. Adds a little sharpening and film grain

## 6. The sound

`audio.py` generates everything mathematically.

- Footsteps use the same step timing as the camera.
- Sounds with a place in the scene, such as the carriage, gears and songbird shop, get louder, quieter and pan as you walk past.
- Reverb imitates a stone street, with a longer one for the distant bell and train whistle.

## Fixes that mattered

- **White speckles on glass.** The distance data was noisy behind windows, which turned into blotches of fog. Clear glass and a shorter distance range fixed it.
- **Sunlight never reached the street.** The first version's hill blocked the sun, so the skyline was lowered.
- **Everything looked hazy.** Cutting the fog and the brightness near the sun brought back depth.
- **Pretty but fake.** Glowing crystals and potions were far too bright for daylight. Dimming them helped more than adding detail.
