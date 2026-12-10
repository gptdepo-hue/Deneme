#!/usr/bin/env python3
"""Depo içi taşıma tanıtım filmi derleyici.

Kullanım (proje kökünden):
    python3 promo/build/build.py          # yatay 1920x1080 -> cikti/tanitim_filmi.mp4
    python3 promo/build/build.py dikey    # dikey 1080x1920 -> cikti/tanitim_filmi_dikey.mp4

Ortam değişkeni SOURCE_DIR verilirse orijinal .mov klasörü onunla değiştirilir.
Metinler: promo/content/metinler.json
Ses yok; H.264, yuv420p, 30 fps.
"""
import json
import os
import pathlib
import shutil
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

ROOT = pathlib.Path(__file__).resolve().parent.parent
CONTENT = json.loads((ROOT / "content" / "metinler.json").read_text(encoding="utf-8"))
SRC = pathlib.Path(os.environ.get("SOURCE_DIR", CONTENT["kaynak_klasoru"]))
WORK = ROOT / "build" / "_work"

FORMAT = sys.argv[1] if len(sys.argv) > 1 else "yatay"
if FORMAT not in ("yatay", "dikey"):
    raise SystemExit("Biçim 'yatay' veya 'dikey' olmalı.")
DIKEY = FORMAT == "dikey"
W, H = (1080, 1920) if DIKEY else (1920, 1080)
OUT = ROOT / "cikti" / ("tanitim_filmi_dikey.mp4" if DIKEY else "tanitim_filmi.mp4")
FPS = 30
XFADE_D = 0.5          # standart geçiş süresi (sn)
OPEN_XFADE_D = 0.6     # açılıştan ilk plana kaydırma geçişi
TEXT_FADE = 0.45

FONT = CONTENT["font"]
COL = CONTENT["renk"]


def hex_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


BG = hex_rgb(COL["arka_plan"])
FG = hex_rgb(COL["metin"])
ACC = hex_rgb(COL["vurgu"])


def load_font(key, size):
    return ImageFont.truetype(FONT[key], size)


def wrap(text, font, max_w):
    words, lines, cur = text.split(), [], ""
    for w in words:
        trial = (cur + " " + w).strip()
        if font.getlength(trial) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def canvas(bg=None):
    return Image.new("RGBA", (W, H), bg if bg else (0, 0, 0, 0))


def caption_overlay(path, text):
    """Alt bilgi kutusu. Yatay: sol altta. Dikey: ortada, alt güvenli bölgenin üstünde."""
    img = canvas()
    d = ImageDraw.Draw(img)
    f = load_font("semibold", 64 if DIKEY else 60)
    lines = wrap(text, f, W - 260 if DIKEY else 1200)
    pad_x, pad_y = 44, 30
    lh = int(f.size * 1.3)
    box_w = max(f.getlength(l) for l in lines) + pad_x * 2 + 12
    box_h = lh * len(lines) + pad_y * 2 - 14
    x0 = (W - box_w) / 2 if DIKEY else 130
    y0 = H - 330 - box_h if DIKEY else H - 150 - box_h
    d.rectangle([x0, y0, x0 + box_w, y0 + box_h], fill=(*BG, 215))
    d.rectangle([x0, y0, x0 + 12, y0 + box_h], fill=(*ACC, 255))
    for i, l in enumerate(lines):
        d.text((x0 + pad_x + 12, y0 + pad_y + i * lh - 6), l, font=f, fill=(*FG, 255))
    img.save(path)


def opening_overlay(path, baslik, alt):
    """Açılış metni. Yatay: sağda başlık alanı. Dikey: alt bölgede koyu bant üstünde başlık."""
    img = canvas()
    d = ImageDraw.Draw(img)
    if DIKEY:
        band_top = H - 760
        d.rectangle([0, band_top, W, H], fill=(*BG, 205))
        x = 90
        d.rectangle([x, band_top + 110, x + 96, band_top + 118], fill=(*ACC, 255))
        f1 = load_font("bold", 120)
        f2 = load_font("regular", 56)
        y = band_top + 160
        for l in wrap(baslik, f1, W - 2 * x):
            d.text((x, y), l, font=f1, fill=(*FG, 255))
            y += 136
        y += 26
        for l in wrap(alt, f2, W - 2 * x):
            d.text((x, y), l, font=f2, fill=(*FG, 220))
            y += 72
    else:
        x = 930
        d.rectangle([x, 380, x + 96, 388], fill=(*ACC, 255))
        f1 = load_font("bold", 124)
        f2 = load_font("regular", 52)
        y = 420
        for l in wrap(baslik, f1, W - x - 120):
            d.text((x, y), l, font=f1, fill=(*FG, 255))
            y += 140
        y += 30
        for l in wrap(alt, f2, W - x - 120):
            d.text((x, y), l, font=f2, fill=(*FG, 220))
            y += 70
    img.save(path)


def closing_overlay(path, baslik, alt):
    img = canvas(BG + (255,))
    d = ImageDraw.Draw(img)
    if DIKEY:
        f1 = load_font("bold", 120)
        f2 = load_font("regular", 50)
        lines = wrap(baslik, f1, W - 160)
        lh = int(f1.size * 1.15)
        y = (H - lh * len(lines)) // 2 - 80
        for l in lines:
            d.text(((W - f1.getlength(l)) / 2, y), l, font=f1, fill=(*FG, 255))
            y += lh
        d.rectangle([W / 2 - 60, y + 30, W / 2 + 60, y + 38], fill=(*ACC, 255))
        y += 80
        for l in wrap(alt, f2, W - 200):
            d.text(((W - f2.getlength(l)) / 2, y), l, font=f2, fill=(*FG, 230))
            y += 66
    else:
        f1 = load_font("bold", 150)
        f2 = load_font("regular", 54)
        t_w = f1.getlength(baslik)
        d.text(((W - t_w) / 2, 420), baslik, font=f1, fill=(*FG, 255))
        d.rectangle([W / 2 - 60, 620, W / 2 + 60, 628], fill=(*ACC, 255))
        a_w = f2.getlength(alt)
        d.text(((W - a_w) / 2, 668), alt, font=f2, fill=(*FG, 230))
    img.save(path)


# HLG/HDR (bt2020, arib-std-b67) kaynağı SDR bt709'a dönüştürür.
HDR_TO_SDR = (
    "zscale=t=linear:npl=100,format=gbrpf32le,"
    "tonemap=hable:desat=0,"
    "zscale=p=bt709:t=bt709:m=bt709:r=tv,format=yuv420p"
)


def run(cmd):
    r = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if r.returncode != 0:
        sys.stderr.write(r.stderr[-3000:])
        raise SystemExit(f"ffmpeg başarısız: {' '.join(cmd[:6])} ...")


def render_segment(s, idx):
    """Her sahneyi W x H, 30 fps ara dosya olarak üretir."""
    out = WORK / f"seg_{idx:02d}_{s['id']}.mp4"
    dur = float(s["sure"])
    common = ["-y", "-v", "error"]
    enc = ["-c:v", "libx264", "-crf", "17", "-preset", "medium",
           "-pix_fmt", "yuv420p", "-r", str(FPS), "-an", str(out)]
    bg_hex = COL["arka_plan"].lstrip("#")

    if s["tip"] == "kapanis":
        ov = WORK / f"ov_{s['id']}.png"
        closing_overlay(ov, s["baslik"], s["alt_baslik"])
        fc = (f"color=c=0x{bg_hex}:s={W}x{H}:r={FPS}:d={dur}[bg];"
              f"[0:v]format=rgba,fade=t=in:st=0:d=0.8:alpha=1,"
              f"fade=t=out:st={dur - 0.8:.3f}:d=0.8:alpha=1[t];"
              f"[bg][t]overlay=0:0,format=yuv420p[o]")
        run(["ffmpeg", *common, "-loop", "1", "-framerate", str(FPS), "-i", str(ov),
             "-filter_complex", fc, "-map", "[o]", "-t", str(dur), *enc])
        return out

    src = SRC / s["dosya"]
    if not src.exists():
        raise SystemExit(f"Kaynak bulunamadı: {src}")
    ss = float(s["baslangic"])

    if s["tip"] == "dikey_acilis":
        ov = WORK / f"ov_{s['id']}.png"
        opening_overlay(ov, s["baslik"], s["alt_baslik"])
        if DIKEY:
            # Dikey kaynak tam kadraj; koyu bant ve metin üstte değil altta.
            fc = (f"[0:v]{HDR_TO_SDR},scale={W}:{H}:flags=lanczos,setsar=1[v];"
                  f"[1:v]format=rgba,fade=t=in:st=0.3:d={TEXT_FADE}:alpha=1,"
                  f"fade=t=out:st={dur - 0.7:.3f}:d=0.4:alpha=1[t];"
                  f"[v][t]overlay=0:0,format=yuv420p[o]")
        else:
            fc = (f"[0:v]{HDR_TO_SDR},scale=608:1080:flags=lanczos,setsar=1[v];"
                  f"color=c=0x{bg_hex}:s={W}x{H}:r={FPS}:d={dur}[bg];"
                  f"[bg][v]overlay=200:0[b];"
                  f"[1:v]format=rgba,fade=t=in:st=0.3:d={TEXT_FADE}:alpha=1,"
                  f"fade=t=out:st={dur - 0.7:.3f}:d=0.4:alpha=1[t];"
                  f"[b][t]overlay=0:0,format=yuv420p[o]")
        run(["ffmpeg", *common, "-ss", f"{ss}", "-i", str(src),
             "-loop", "1", "-framerate", str(FPS), "-i", str(ov),
             "-filter_complex", fc, "-map", "[o]", "-t", str(dur), *enc])
        return out

    # tam_kadraj
    ov = WORK / f"ov_{s['id']}.png"
    caption_overlay(ov, s["metin"])
    if DIKEY:
        # Dikey kaynak 1080x1920: kırpma ve büyütme yok
        video = (f"[0:v]{HDR_TO_SDR},scale={W}:{H}:flags=lanczos,"
                 f"unsharp=5:5:0.5:5:5:0.0,eq=contrast=1.03:saturation=1.04,format=yuv420p[v];")
    else:
        y = int(s.get("kirpma_y", 880))
        video = (f"[0:v]{HDR_TO_SDR},crop=1080:608:0:{y},"
                 f"scale={W}:{H}:flags=lanczos,unsharp=5:5:0.5:5:5:0.0,"
                 f"eq=contrast=1.03:saturation=1.04,format=yuv420p[v];")
    fc = (video +
          f"[1:v]format=rgba,fade=t=in:st=0.5:d={TEXT_FADE}:alpha=1,"
          f"fade=t=out:st={max(dur - 0.9, 0.6):.3f}:d={TEXT_FADE}:alpha=1[t];"
          f"[v][t]overlay=0:0,format=yuv420p[o]")
    run(["ffmpeg", *common, "-ss", f"{ss}", "-i", str(src),
         "-loop", "1", "-framerate", str(FPS), "-i", str(ov),
         "-filter_complex", fc, "-map", "[o]", "-t", str(dur), *enc])
    return out


def probe_duration(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                        "-of", "csv=p=0", str(path)], stdout=subprocess.PIPE, text=True)
    return float(r.stdout.strip())


def main():
    if WORK.exists():
        shutil.rmtree(WORK)
    WORK.mkdir(parents=True)
    OUT.parent.mkdir(parents=True, exist_ok=True)

    segs = []
    for i, s in enumerate(CONTENT["sahneler"]):
        print(f"[{i + 1}/{len(CONTENT['sahneler'])}] {s['id']}", flush=True)
        segs.append((render_segment(s, i), float(s["sure"])))

    # xfade zinciri. offset_i = sum(D_j, j<i) - sum(d_k, k<=i)
    durs = [d for _, d in segs]
    trans = []
    for i in range(1, len(segs)):
        trans.append((OPEN_XFADE_D, "slideleft") if i == 1 else (XFADE_D, "fade"))

    inputs = []
    for p, _ in segs:
        inputs += ["-i", str(p)]
    parts, cur = [], "[0:v]"
    for i in range(1, len(segs)):
        d, tr = trans[i - 1]
        off = sum(durs[:i]) - sum(t[0] for t in trans[:i])
        label = f"[x{i}]" if i < len(segs) - 1 else "[vout]"
        parts.append(f"{cur}[{i}:v]xfade=transition={tr}:duration={d}:offset={off:.3f}{label}")
        cur = label
    fc = ";".join(parts)

    run(["ffmpeg", "-y", "-v", "error", *inputs, "-filter_complex", fc,
         "-map", "[vout]", "-c:v", "libx264", "-crf", "18", "-preset", "slow",
         "-pix_fmt", "yuv420p", "-r", str(FPS), "-movflags", "+faststart", "-an",
         str(OUT)])

    total_expected = sum(durs) - sum(t[0] for t in trans)
    print(f"Tamamlandı: {OUT}")
    print(f"Biçim: {W}x{H}")
    print(f"Beklenen süre: {total_expected:.2f}s, gerçek: {probe_duration(OUT):.2f}s")


if __name__ == "__main__":
    main()
