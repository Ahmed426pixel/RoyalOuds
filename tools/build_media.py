"""Turns the product films and photos into everything the site shows.

    python tools/build_media.py SOURCE_DIR

SOURCE_DIR holds the seven films and seven photos, named by slug: sandal-oud.mp4 + sandal-oud.jpg, and so on
(see SLUGS below). Needs ffmpeg and Pillow (pip install pillow numpy).

Writes, for every product:
    public/static/frames/<slug>/d-001.jpg ... d-240.jpg   the film, frame by frame, for laptops (16:9 or 9:16, as filmed)
    public/static/frames/<slug>/p-001.jpg ... p-120.jpg   every second frame cut upright (9:16) for phones
    public/static/img/<slug>-card.webp / -card-sm.webp    the photo cut upright for the collection
    public/static/img/<slug>-wide.webp                    the photo for the close-up on large screens
and the house film (public/static/frames/house/), cut from the seven films, palest oil to darkest.
"""
import os, sys, glob, shutil, subprocess, tempfile
import numpy as np
from PIL import Image, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATIC = os.path.join(ROOT, "public", "static") if os.path.isdir(os.path.join(ROOT, "public", "static")) \
    else os.path.join(ROOT, "static")
SLUGS = ["french-jasmine", "sandal-oud", "ceylon-oud", "iranian-zafran", "silani-oud", "oud-cambodi", "oud-kinam"]
# The house film: (slug, start second) for each scene, in this order. Each scene is 34 frames (about 1.4 s).
HOUSE = [("french-jasmine", 4.0), ("sandal-oud", 6.4), ("ceylon-oud", 3.0), ("iranian-zafran", 4.0),
         ("silani-oud", 3.0), ("oud-cambodi", 2.0), ("oud-kinam", 6.0)]
SCENE, FADE = 34, 8
D_LAND, D_PORT, PHONE = (1280, 720), (720, 1280), (540, 960)


def run(*a):
    subprocess.run(a, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def size_of(path):
    out = subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                                   "stream=width,height", "-of", "csv=p=0", path]).decode().strip().split(",")
    return int(out[0]), int(out[1])


def dump(src, out_dir, w, h, crop_portrait):
    """Every frame of the film at w x h, as high-quality JPEGs (frame 1 is f-001.jpg)."""
    os.makedirs(out_dir, exist_ok=True)
    vf = (f"crop='min(iw,ih*9/16)':ih," if crop_portrait else "") + f"scale={w}:{h}:flags=lanczos,unsharp=5:5:0.35"
    run("ffmpeg", "-y", "-i", src, "-vf", vf, "-frames:v", "240", "-q:v", "2", os.path.join(out_dir, "f-%03d.jpg"))
    fs = sorted(glob.glob(os.path.join(out_dir, "f-*.jpg")))
    while len(fs) < 240:                                         # pad short films with their last frame
        p = os.path.join(out_dir, f"f-{len(fs) + 1:03d}.jpg"); shutil.copy(fs[-1], p); fs.append(p)
    return fs[:240]


def save(img, path, q):
    img.save(path, "JPEG", quality=q, optimize=True, progressive=True, subsampling="4:2:0")


def letterbox(img, W, H):
    """An upright frame on a wide canvas: the frame in the middle, a blurred, darkened copy of itself behind."""
    bg = img.resize((W, int(W * img.height / img.width)), Image.BILINEAR)
    top = (bg.height - H) // 2
    bg = bg.crop((0, top, W, top + H)).filter(ImageFilter.GaussianBlur(40))
    bg = Image.fromarray((np.asarray(bg).astype(np.float32) * .32).astype(np.uint8))
    fg = img.resize((int(H * img.width / img.height), H), Image.LANCZOS)
    x = (W - fg.width) // 2
    mask = np.ones((H, fg.width), np.float32)
    feather = int(fg.width * .14)
    ramp = np.linspace(0, 1, feather)
    mask[:, :feather] *= ramp; mask[:, -feather:] *= ramp[::-1]
    bg.paste(fg, (x, 0), Image.fromarray((mask * 255).astype(np.uint8)))
    return bg


def main(src_dir):
    tmp = tempfile.mkdtemp()
    raw = {}
    for slug in SLUGS:
        film = os.path.join(src_dir, slug + ".mp4")
        w, h = size_of(film)
        portrait = h > w
        print(slug, f"{w}x{h}")
        dw, dh = D_PORT if portrait else D_LAND
        d = dump(film, os.path.join(tmp, slug, "d"), dw, dh, False)
        p = dump(film, os.path.join(tmp, slug, "p"), *PHONE, not portrait)
        raw[slug] = (d, p, portrait)
        out = os.path.join(STATIC, "frames", slug)
        shutil.rmtree(out, ignore_errors=True); os.makedirs(out)
        for k, f in enumerate(d):
            save(Image.open(f), os.path.join(out, f"d-{k + 1:03d}.jpg"), 80)
        for k, f in enumerate(p[1::2]):
            save(Image.open(f), os.path.join(out, f"p-{k + 1:03d}.jpg"), 78)

        # the photo: upright card for the collection, wide picture for the close-up
        ph = Image.open(os.path.join(src_dir, slug + ".jpg")).convert("RGB")
        os.makedirs(os.path.join(STATIC, "img"), exist_ok=True)
        cw = min(ph.width, int(ph.height * 3 / 4)); x = (ph.width - cw) // 2
        card = ph.crop((x, 0, x + cw, ph.height))
        card.resize((900, 1200), Image.LANCZOS).save(os.path.join(STATIC, "img", f"{slug}-card.webp"), quality=84, method=6)
        card.resize((480, 640), Image.LANCZOS).save(os.path.join(STATIC, "img", f"{slug}-card-sm.webp"), quality=80, method=6)
        big = ph.copy(); big.thumbnail((1800, 1800), Image.LANCZOS)
        big.save(os.path.join(STATIC, "img", f"{slug}-wide.webp"), quality=84, method=6)

    # the house film: one scene from each film, cross-fading into the next
    out = os.path.join(STATIC, "frames", "house")
    shutil.rmtree(out, ignore_errors=True); os.makedirs(out)
    def scene(slug, start, which):
        d, p, portrait = raw[slug]
        i0 = int(round(start * 24))
        fs = (d if which == "d" else p)[i0:i0 + SCENE + FADE]
        imgs = [Image.open(f).convert("RGB") for f in fs]
        if which == "d" and portrait:
            imgs = [letterbox(im, *D_LAND) for im in imgs]
        return [np.asarray(im).astype(np.float32) for im in imgs]
    for which, q in (("d", 80), ("p", 78)):
        seq = []
        for k, (slug, start) in enumerate(HOUSE):
            fr = scene(slug, start, which)
            if seq:                                              # blend the tail of the last scene into this one
                for j in range(FADE):
                    t = (j + 1) / (FADE + 1); t = t * t * (3 - 2 * t)
                    seq[-FADE + j] = seq[-FADE + j] * (1 - t) + fr[j] * t
                fr = fr[FADE:]
            seq += fr
        seq = seq[:240]
        while len(seq) < 240: seq.append(seq[-1])
        step = seq if which == "d" else seq[1::2]
        for k, a in enumerate(step):
            save(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)), os.path.join(out, f"{which}-{k + 1:03d}.jpg"), q)
    shutil.rmtree(tmp)
    write_film_list()
    print("done")


def write_film_list():
    """public/static/frames/films.json: the folders that hold a whole film. The site reads it online, where the
    frames are served by the CDN and are not inside the site's own code."""
    import json
    d = os.path.join(STATIC, "frames")
    films = sorted(f for f in os.listdir(d) if os.path.isfile(os.path.join(d, f, "d-001.jpg"))
                   and os.path.isfile(os.path.join(d, f, "p-001.jpg")))
    with open(os.path.join(d, "films.json"), "w", encoding="utf-8") as f:
        json.dump(films, f, indent=1)


if __name__ == "__main__":
    main(sys.argv[1])
