"""Makes the films that play by themselves on phones and tablets, from the frames in static/frames/.

    python tools/build_videos.py            all of them
    python tools/build_videos.py oud-kinam  only these

Computers play a film picture by picture as you scroll (see build_media.py). Phones and tablets play these instead:
    public/films/<slug>-p.mp4   upright, 540 x 960     public/films/<slug>-w.mp4   wide, 1280 x 720
and house-p.mp4 / house-w.mp4: the home film, the same seven scenes as the scroll film but held longer, so each name
can be read. The seconds at which each scene starts are HOUSE_VIDEO in catalog.py; change both together.
Needs ffmpeg and opencv-python.
"""
import os, subprocess, sys
import cv2
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FRAMES = next(p for p in (os.path.join(ROOT, "public", "static", "frames"), os.path.join(ROOT, "static", "frames")) if os.path.isdir(p))
OUT = os.path.join(ROOT, "public", "films")
FPS, FADE = 24, 10
SLUGS = ["french-jasmine", "sandal-oud", "ceylon-oud", "iranian-zafran", "silani-oud", "oud-cambodi", "oud-kinam"]
# (slug, first frame, how many frames it adds to the film)
HOUSE = [("french-jasmine", 97, 120), ("sandal-oud", 151, 66), ("ceylon-oud", 73, 66), ("iranian-zafran", 97, 66),
         ("silani-oud", 73, 66), ("oud-cambodi", 49, 66), ("oud-kinam", 121, 120)]


def frame(slug, k, shape):
    im = cv2.imread(os.path.join(FRAMES, slug, f"d-{min(max(k, 1), 240):03d}.jpg"))
    h, w = im.shape[:2]
    if shape == "p":
        if w > h:
            cw = int(round(h * 9 / 16)); x = (w - cw) // 2
            im = im[:, x:x + cw]
        return cv2.resize(im, (540, 960), interpolation=cv2.INTER_CUBIC if im.shape[0] < 960 else cv2.INTER_AREA)
    if w > h:
        return im
    bg = cv2.resize(im, (320, int(320 * h / w))); t = (bg.shape[0] - 180) // 2        # an upright film on a wide screen
    bg = cv2.GaussianBlur(bg[t:t + 180], (0, 0), 10)
    bg = cv2.convertScaleAbs(cv2.resize(bg, (1280, 720), interpolation=cv2.INTER_LINEAR), alpha=.32)
    fg = cv2.resize(im, (int(720 * w / h), 720), interpolation=cv2.INTER_AREA); fw = fg.shape[1]; x = (1280 - fw) // 2
    n = int(fw * .14); m = np.ones(fw, np.float32); m[:n] = np.linspace(0, 1, n); m[-n:] = m[:n][::-1]
    m = np.repeat(m[None, :], 720, 0)
    bg[:, x:x + fw] = cv2.blendLinear(fg, bg[:, x:x + fw].copy(), m, 1 - m)
    return bg


def encode(name, shape, frames):
    long = name == "house"                                       # 24 seconds: a little lighter, to start fast
    w, h = (540, 960) if shape == "p" else (1280, 720)
    os.makedirs(OUT, exist_ok=True)
    out = os.path.join(OUT, f"{name}-{shape}.mp4")
    p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", str(FPS),
                          "-i", "-", "-an", "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p",
                          "-c:v", "libx264", "-preset", "slow", "-crf", "25" if long else "23", "-maxrate", "1200k" if long else "2600k", "-bufsize", "2400k" if long else "4000k", "-profile:v", "high", "-level", "4.0",
                          "-g", "48", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
                          "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    n = 0
    for f in frames:
        p.stdin.write(cv2.cvtColor(f, cv2.COLOR_BGR2RGB).tobytes()); n += 1
    p.stdin.close()
    if p.wait():
        raise SystemExit("ffmpeg failed")
    print(f"{os.path.basename(out)}  {n / FPS:.2f} s  {os.path.getsize(out) / 1e6:.2f} MB", flush=True)


def house(shape):
    """The scenes one after another; each fades into the next, and the last fades into the first, so it can loop."""
    held = []                                                    # the fade from the last scene into the first goes last
    for i, (slug, a, n) in enumerate(HOUSE):
        pslug, pa, pn = HOUSE[i - 1]
        for k in range(n):
            im = frame(slug, a + k, shape)
            if k < FADE:
                t = (k + 1) / (FADE + 1); t = t * t * (3 - 2 * t)
                im = cv2.addWeighted(im, t, frame(pslug, pa + pn + k, shape), 1 - t, 0)
            if i == 0 and k < FADE:
                held.append(im)
            else:
                yield im
    yield from held


if __name__ == "__main__":
    want = sys.argv[1:] or ["house"] + SLUGS
    for s in want:
        for shape in "pw":
            encode(s, shape, house(shape) if s == "house" else (frame(s, k, shape) for k in range(1, 241)))
