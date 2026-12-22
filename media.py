"""Where uploaded pictures (product photos, the courier logo) are kept.

Online (Vercel), the site's own files cannot be changed, so uploads go to Vercel Blob: connecting a Blob store to the
project sets BLOB_READ_WRITE_TOKEN (or BLOB_STORE_ID) and pictures are saved there, each with its own web address.
On your computer, with no Blob store, they are saved in public/static/uploads/ as before.
"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
UPLOADS = os.path.join(HERE, "public", "static", "uploads") if os.path.isdir(os.path.join(HERE, "public", "static")) \
    else os.path.join(HERE, "static", "uploads")
TYPES = {".png": "image/png", ".webp": "image/webp", ".jpg": "image/jpeg"}


def blob_ready():
    return bool(os.environ.get("BLOB_READ_WRITE_TOKEN") or os.environ.get("VERCEL_BLOB_READ_WRITE_TOKEN")
                or os.environ.get("BLOB_STORE_ID"))


def save(name, data):
    """Keeps the picture `data` (bytes) under the file name `name`. Returns what the database stores for it: a full
    https address for Blob, or uploads/<name> (under public/static) on this computer."""
    if blob_ready():
        from vercel.blob.sync import put_blob
        try:
            r = put_blob(f"uploads/{name}", data, access="public",
                         content_type=TYPES.get(os.path.splitext(name)[1].lower(), "application/octet-stream"),
                         allow_overwrite=False, add_random_suffix=False, cache_control_max_age=31536000)
        except Exception as e:                                  # shown to the owner in the admin, never a crash
            raise ValueError(f"The picture could not be saved to Vercel Blob ({type(e).__name__}). "
                             "Check that the Blob store is connected and set to Public, then try again.")
        return r.url
    if os.environ.get("VERCEL"):
        raise ValueError("To upload pictures online, connect a Vercel Blob store to this project "
                         "(Vercel → Storage → Blob → Connect), then redeploy.")
    os.makedirs(UPLOADS, exist_ok=True)
    with open(os.path.join(UPLOADS, name), "wb") as f:
        f.write(data)
    return f"uploads/{name}"
