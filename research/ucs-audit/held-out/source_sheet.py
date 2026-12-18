"""Generate time-labelled source-only contact sheets before running predictors."""
import argparse
import math
import subprocess
from pathlib import Path

import cv2
import numpy as np


def sheet(source, destination, times, columns):
    cells = []
    for time in times:
        frame = subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-ss", str(time),
                                "-i", str(source), "-vf", "scale=320:180", "-an", "-frames:v", "1",
                                "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], check=True,
                               capture_output=True).stdout
        if len(frame) != 320 * 180 * 3:
            raise RuntimeError(f"Cannot decode {source} at {time}")
        tile = np.zeros((215, 320, 3), np.uint8)
        tile[:180] = np.frombuffer(frame, np.uint8).reshape(180, 320, 3)
        for x in range(0, 320, 32):
            cv2.line(tile, (x, 175), (x, 184), (255, 255, 255), 1)
        cv2.putText(tile, f"{time:.2f}s", (6, 207), 0, .6, (255, 255, 255), 1)
        cells.append(tile)
    rows = math.ceil(len(cells) / columns)
    cells.extend([np.zeros_like(cells[0])] * (rows * columns - len(cells)))
    cv2.imwrite(str(destination), np.concatenate(
        [np.concatenate(cells[i:i+columns], axis=1) for i in range(0, len(cells), columns)]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    parser.add_argument("times", nargs="+", type=float)
    parser.add_argument("--columns", type=int, default=4)
    args = parser.parse_args()
    sheet(args.source, args.destination, args.times, args.columns)
