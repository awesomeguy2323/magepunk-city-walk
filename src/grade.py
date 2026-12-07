"""Run the camera finishing in post.py over every rendered frame, in parallel."""

import glob
import json
import os
import sys
from multiprocessing import Pool

import post

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "build", "frames")
DST = os.path.join(ROOT, "build", "graded")


def one(path):
    frame = int(os.path.basename(path)[1:5])
    with open(path[:-4] + ".json") as f:
        info = json.load(f)
    post.process(path, os.path.join(DST, "%04d.png" % frame), info, frame, exp=1.45)
    return frame


if __name__ == "__main__":
    os.makedirs(DST, exist_ok=True)
    workers = int(sys.argv[1]) if len(sys.argv) > 1 else os.cpu_count()
    frames = sorted(glob.glob(os.path.join(SRC, "f????.exr")))
    with Pool(workers, maxtasksperchild=20) as pool:
        done = pool.map(one, frames, chunksize=2)
    print("graded", len(done), "frames")
