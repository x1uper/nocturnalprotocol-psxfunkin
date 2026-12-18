#!/usr/bin/env python3
"""
build_cr7.py - Converts the Psych Engine mod "CR7 / SIU" into assets for this PSXFunkin (Potage) tree.

Run from the repo root:
    python3 tools_port/build_cr7.py <extracted Cr7/SIU folder>

Needs Python 3.8+, Pillow, numpy.  Generates:
    iso/images/characters/cristiano/*.png (+ .png.txt)   8bpp sprites (opponent VRAM slot)
    iso/data/characters/cristiano.json                   character definition (-> .chr)
    iso/images/stages/cr7/back0.png (+ .png.txt)         stadium (8bpp)
    iso/images/hud1.png                                  adds the Cristiano health icon (slot 8)
    iso/data/songs/cr7/cr7.json                          chart + supported events
    iso/songs/cr7/Inst.ogg, Voices.ogg, iso/songs/week5a.mus.txt
"""
import json, os, re, shutil, sys
from PIL import Image
import numpy as np

SRC = sys.argv[1] if len(sys.argv) > 1 else "Cr7/SIU"
MODS = os.path.join(SRC, "mods")
ASSETS = os.path.join(SRC, "assets")
SCALE = 0.42          # sprite scale (BF is ~100 px tall in this engine)
ICON_SLOT = 8         # health_index used by Cristiano in hud1.png (free slot: row 2, col 2)
ICON_SIZE = 38

def crlf_write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", newline="") as f:
        f.write(text.replace("\r\n", "\n").replace("\n", "\r\n"))

def snap5(a):
    return (a & 0xF8).astype(np.uint8)

def quantize_rgba(img, ncolors, dither=Image.Dither.FLOYDSTEINBERG):
    """<= ncolors-1 opaque colours (5-bit precision, like funkintimpak) + transparent."""
    a = np.array(img.convert("RGBA"))
    mask = a[..., 3] >= 128
    out = np.zeros_like(a)
    if mask.sum() == 0:
        return Image.fromarray(out, "RGBA")
    rgb = snap5(a[..., :3])
    strip = Image.fromarray(rgb[mask].reshape(-1, 1, 3), "RGB")
    pal_img = strip.quantize(colors=ncolors - 1, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    full = Image.fromarray(rgb, "RGB").quantize(palette=pal_img, dither=dither)
    pal = np.array(full.getpalette()[:768], dtype=np.uint8).reshape(-1, 3)
    out[..., :3] = snap5(pal[np.array(full)])
    out[..., 3] = np.where(mask, 255, 0)
    out[~mask, :3] = 0
    return Image.fromarray(out, "RGBA")

def write_txt(png, x, y, px, py, bpp):
    crlf_write(png + ".txt", "%d %d %d %d %d\n" % (x, y, px, py, bpp))

# ----------------------------------------------------------------- Cristiano
def convert_cristiano():
    xml = open(os.path.join(MODS, "images/characters/Cristiano.xml"), encoding="utf-8").read()
    atlas = Image.open(os.path.join(MODS, "images/characters/Cristiano.png")).convert("RGBA")
    subs = []
    for s in re.findall(r"<SubTexture ([^>]*)/>", xml):
        d = dict(re.findall(r'(\w+)="([^"]*)"', s))
        subs.append((d["name"], int(d["x"]), int(d["y"]), int(d["width"]), int(d["height"]),
                     int(d.get("frameX", 0)), int(d.get("frameY", 0)),
                     int(d.get("frameWidth", d["width"])), int(d.get("frameHeight", d["height"]))))
    anims = {}
    for n, *rest in subs:
        anims.setdefault(re.sub(r"\d+$", "", n), []).append(tuple(rest))

    uniq, frames, seqs = {}, [], {}
    for anim in ("idle", "left", "down", "up", "right"):
        seq = []
        for key in anims[anim]:
            if key not in uniq:
                x, y, w, h, fx, fy, fw, fh = key
                canvas = Image.new("RGBA", (fw, fh), (0, 0, 0, 0))
                canvas.paste(atlas.crop((x, y, x + w, y + h)), (-fx, -fy))
                sw, sh = max(1, round(fw * SCALE)), max(1, round(fh * SCALE))
                small = canvas.resize((sw, sh), Image.LANCZOS)
                al = np.array(small)[..., 3] >= 128
                ys, xs = np.where(al)
                x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
                uniq[key] = len(frames)
                frames.append(dict(anim=anim, img=small.crop((int(x0), int(y0), int(x1), int(y1))), anchor=(int(sw // 2 - x0), int(sh - y0))))
            seq.append(uniq[key])
        seqs[anim] = seq

    outdir = "iso/images/characters/cristiano"
    shutil.rmtree(outdir, ignore_errors=True)
    os.makedirs(outdir)

    # shelf-pack each animation into 256x256 pages
    pages, placed = [], {}
    for anim in ("idle", "left", "down", "up", "right"):
        ids = []
        [ids.append(i) for i in seqs[anim] if i not in ids]
        cur, n = None, 0
        for fid in ids:
            w, h = frames[fid]["img"].size
            while True:
                if cur is None:
                    name = anim + (str(n) if anim == "idle" else "")
                    n += 1
                    cur = dict(name=name, ids=[], sy=0, sh=0, x=0)
                    pages.append(cur)
                if cur["x"] + w > 256:
                    cur["sy"] += cur["sh"]; cur["sh"] = 0; cur["x"] = 0
                if cur["sy"] + h > 256:
                    cur = None; continue
                placed[fid] = (len(pages) - 1 if cur is pages[-1] else pages.index(cur), cur["x"], cur["sy"])
                cur["ids"].append(fid); cur["x"] += w; cur["sh"] = max(cur["sh"], h)
                break
    for pg in pages:
        H = pg["sy"] + pg["sh"]
        W = max(placed[f][1] + frames[f]["img"].size[0] for f in pg["ids"]); W += W & 1
        sheet = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        for f in pg["ids"]:
            sheet.paste(frames[f]["img"], (placed[f][1], placed[f][2]))
        path = "%s/%s.png" % (outdir, pg["name"])
        quantize_rgba(sheet, 256).save(path)
        write_txt(path, 448, 256, 0, 483, 8)   # opponent slot, 8bpp palette on its own row (483)

    # animation scripts (1 tick = 1/24 s)
    def runs(seq):
        out = []
        for i in seq:
            if out and out[-1][0] == i: out[-1][1] += 1
            else: out.append([i, 1])
        return out
    def script(seq, idle=False):
        r = runs(seq); body = []
        for k, (i, c) in enumerate(r):
            last = k == len(r) - 1
            body += [i] * (min(c, 6) if idle else (1 if last else min(c, 2)))
        return body + ["back", 1]
    idle = [1, script(seqs["idle"], True)]
    sing = {a: [1, script(seqs[a])] for a in ("left", "down", "up", "right")}
    back = [0, ["chgani", 0]]
    anim_list = [
        idle,
        sing["left"], back, sing["down"], back, sing["up"], back, sing["right"], back,
        [1, [0, "back", 1]], [1, [0, "back", 1]], back,
        sing["left"], sing["down"], sing["up"], sing["right"],     # miss slots (unused, flag off)
    ]
    frame_list = []
    for fid, f in enumerate(frames):
        pidx, x, y = placed[fid]
        w, h = f["img"].size
        frame_list.append([pidx, [x, y, w, h], [f["anchor"][0], f["anchor"][1]]])
    data = {
        "frames": frame_list,
        "animations": anim_list,
        "flags": {"is_player": False, "miss_animation": False, "gf_dance": False, "spooky_dance": False},
        "path": [p["name"] + ".tim" for p in pages],
        "archive_path": "\\CHAR\\CRISTIANO.ARC;1",
        "health_index": ICON_SLOT,
        "healthbar_color": "0xFFFFFF",
        "camera_position": {"x": 45, "y": -90, "zoom": 1.0},
        "scale": 1.0,
    }
    crlf_write("iso/data/characters/cristiano.json", json.dumps(data, indent=1) + "\n")
    return pages

# ----------------------------------------------------------------- Stadium
def convert_stage():
    im = Image.open(os.path.join(MODS, "images/stadio.png")).convert("RGBA").resize((256, 256), Image.LANCZOS)
    os.makedirs("iso/images/stages/cr7", exist_ok=True)
    quantize_rgba(im, 256).save("iso/images/stages/cr7/back0.png")
    write_txt("iso/images/stages/cr7/back0.png", 640, 0, 0, 487, 8)   # same slot as the other mod stages

# ----------------------------------------------------------------- HUD icon
def decode_tim(path):
    """Decode an 8bpp PSX TIM (as written by funkintimpak) to RGBA."""
    import struct
    d = open(path, "rb").read()
    off = 8
    clen = struct.unpack("<I", d[off:off + 4])[0]
    clut = d[off + 12:off + clen]; off += clen
    ilen = struct.unpack("<I", d[off:off + 4])[0]
    w, h = struct.unpack("<HH", d[off + 8:off + 12])
    pix = np.frombuffer(d[off + 12:off + ilen], dtype=np.uint8)
    pal = np.frombuffer(clut, dtype="<u2").astype(np.uint32)
    v = pal[pix]
    out = np.zeros((h, w * 2, 4), dtype=np.uint8)
    v = v.reshape(h, w * 2)
    out[..., 0] = (v & 31) << 3
    out[..., 1] = ((v >> 5) & 31) << 3
    out[..., 2] = ((v >> 10) & 31) << 3
    out[..., 3] = np.where(v == 0, 0, 255)
    return Image.fromarray(out, "RGBA")

def convert_hud():
    # The committed hud1.tim can be newer than hud1.png, so prefer decoding the .tim: that keeps every
    # existing icon exactly as it is in the game and only adds ours.
    if os.path.exists("iso/images/hud1.tim"):
        hud = decode_tim("iso/images/hud1.tim")
    else:
        hud = Image.open("iso/images/hud1.png").convert("RGBA")
    a = np.array(hud)
    x0 = (ICON_SLOT % 3) * ICON_SIZE * 2
    y0 = (ICON_SLOT // 3) * ICON_SIZE
    if (a[y0:y0 + ICON_SIZE, x0:x0 + 2 * ICON_SIZE, 3] > 0).sum() != 0:
        return print("hud1: icon slot %d already has art, skipping (nothing changed)" % ICON_SLOT)
    ic = Image.open(os.path.join(MODS, "images/icons/icon-cristiano.png")).convert("RGBA")
    half = ic.width // 2
    sheet = Image.new("RGBA", hud.size, (0, 0, 0, 0))
    for i in range(2):
        part = ic.crop((i * half, 0, (i + 1) * half, ic.height))
        part = part.crop(part.getbbox())
        part.thumbnail((ICON_SIZE - 2, ICON_SIZE - 2), Image.LANCZOS)
        tile = Image.new("RGBA", (ICON_SIZE, ICON_SIZE), (0, 0, 0, 0))
        tile.paste(part, ((ICON_SIZE - part.width) // 2, (ICON_SIZE - part.height) // 2), part)
        sheet.paste(tile, (x0 + i * ICON_SIZE, y0))
    used = {tuple(c[:3] >> 3) for c in a.reshape(-1, 4) if c[3] >= 128}
    q = np.array(quantize_rgba(sheet, min(255 - len(used), 64) + 1, Image.Dither.NONE))
    m = q[..., 3] >= 128
    a[m] = q[m]
    cols = {tuple(c[:3] >> 3) for c in a.reshape(-1, 4) if c[3] >= 128}
    assert len(cols) <= 255, len(cols)
    Image.fromarray(a, "RGBA").save("iso/images/hud1.png")

# ----------------------------------------------------------------- Chart + audio
SUPPORTED_EVENTS = ("Add Camera Zoom", "Change Scroll Speed", "Set GF Speed")

def convert_chart_audio():
    chart = json.load(open(os.path.join(MODS, "data/cr7/cr7.json"), encoding="utf-8-sig"))
    ev = json.load(open(os.path.join(MODS, "data/cr7/events.json"), encoding="utf-8-sig"))["song"]["events"]
    kept = []
    for t, lst in ev:
        l = [e for e in lst if e[0] in SUPPORTED_EVENTS]
        if l: kept.append([t, l])
    chart["song"]["events"] = kept
    os.makedirs("iso/data/songs/cr7", exist_ok=True)
    with open("iso/data/songs/cr7/cr7.json", "w", newline="") as f:
        f.write(json.dumps(chart).replace("\n", "\r\n"))
    os.makedirs("iso/songs/cr7", exist_ok=True)
    for n in ("Inst.ogg", "Voices.ogg"):
        shutil.copy(os.path.join(MODS, "songs/cr7", n), "iso/songs/cr7/" + n)
    crlf_write("iso/songs/week5a.mus.txt", "1 xa cr7/Inst.xa 1 0\n1 xa cr7/Voices.xa 1 1\n1 null\n1 null\n")
    return len(kept)

if __name__ == "__main__":
    pages = convert_cristiano()
    for p in pages: print("page", p["name"], len(p["ids"]), "frames")
    convert_stage(); convert_hud()
    print("events kept:", convert_chart_audio())
    print("done")
