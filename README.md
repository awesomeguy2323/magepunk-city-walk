# Magepunk City Walk

A 13-second, first-person walk through a steampunk and magic city, made entirely from code.

[![A clip of the walk](preview.webp)](magepunk-city-walk.mp4)

**[Watch the full video with sound](magepunk-city-walk.mp4)**

There are no downloaded models, textures, skies, photos or sound recordings, and no image or video generators. Python scripts build the city, Blender's path tracer renders it, and more Python makes the sound.

For the full story, read [HOW_IT_WAS_MADE.md](HOW_IT_WAS_MADE.md).

## The prompt

This is the prompt that started it:

> Make a beautiful 13-second video with audio of walking through a Steampunk--Magepunkish city, first-person POV, as if seen through a camera. Use image references for anything is needed. My own body is never visible. The sun is in the sky, and there are no people up close. Everything is ultra-realistic and looks exactly like real life. The models, lighting, movement, audio, textures, effects, and every other detail is perfect. It genuinely looks amazing, and like real life. Beautiful, fantastical scene. No video or image generators, and no directing using external assets.

## Run it

You need Python 3.13, [FFmpeg](https://ffmpeg.org) and, realistically, an NVIDIA RTX-class GPU.

```bash
pip install -r requirements.txt
./render.sh
```

The finished video lands in `build/city_walk.mp4`. On one NVIDIA L4, the 390 frames take about two hours.

To try a single small frame first (this works without a GPU):

```bash
python src/clouds.py scale=0.05
python src/main.py frames=196 res=640x360 spp=8
python src/grade.py
```

The picture is saved as `build/graded/0196.png`.

### Several GPUs

Give each machine its own share of the frames, then put all the files in one `build/frames` folder:

```bash
python src/main.py frames=1-390:3 res=2560x1440 spp=72   # machine 1
python src/main.py frames=2-390:3 res=2560x1440 spp=72   # machine 2
python src/main.py frames=3-390:3 res=2560x1440 spp=72   # machine 3
```

## What's in here

| File | What it does |
| --- | --- |
| `src/main.py` | Puts the scene together, moves the camera and renders frames |
| `src/city.py` | Lays out the street, plaza, skyline, steam, airships and birds |
| `src/props.py` | Builds shops, the carriage, gears, the bridge, lamps, the spire and islands |
| `src/arch.py` | Building kit: facades, windows, mouldings, railings, gears and plants |
| `src/mats.py` | Every material, from wet cobbles to tarnished brass |
| `src/util.py` | Mesh-building and shader helpers |
| `src/clouds.py` | Generates the cloudscape |
| `src/post.py`, `src/grade.py` | Haze, sun glare, lens effects, color and grain |
| `src/audio.py` | Synthesizes the soundtrack |
