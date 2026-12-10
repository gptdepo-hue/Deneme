#!/usr/bin/env python3
"""Depo içi taşıma tanıtım filmi derleyici.

Kullanım (proje kökünden):
    python3 promo/build/build.py

Ortam değişkeni SOURCE_DIR verilirse orijinal .mov klasörü onunla değiştirilir.
Metinler: promo/content/metinler.json
Çıktı:    promo/cikti/tanitim_filmi.mp4  (1920x1080, H.264, 30 fps, ses yok)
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
OUT = ROOT / "cikti" / "tanitim_filmi.mp4"
W, H, FPS = 1920, 1080, 30
XFADE_D = 0.5          # standart geçiş süresi (sn)
OPEN_XFADE_D = 0.6     # açılıştan ilk yatay plana kaydırma geçişi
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
    """Alt bilgi kutusu: sol altta, yarı saydam koyu zemin, sarı vurgu çizgisi."""
    img = canvas()
    d = ImageDraw.Draw(img)
    f = load_font("semibold", 60)
    lines = wrap(text, f, 1200)
    pad_x, pad_y, lh = 44, 30, 78
    box_w = max(f.getlength(l) for l in lines) + pad_x * 2 + 12
    box_h = lh * len(lines) + pad_y * 2 - 14
    x0, y0 = 130, H - 150 - box_h
    d.rectangle([x0, y0, x0 + box_w, y0 + box_h], fill=(*BG, 215))
    d.rectangle([x0, y0, x0 + 12, y0 + box_h], fill=(*ACC, 255))
    for i, l in enumerate(lines):
        d.text((x0 + pad_x + 12, y0 + pad_y + i * lh - 6), l, font=f, fill=(*FG, 255))
    img.save(path)


def opening_overlay(path, baslik, alt):
    """Açılış: dikey görüntünün sağında başlık alanı (zemin şeffaf; altta koyu arka plan + video)."""
    img = canvas()
    d = ImageDraw.Draw(img)
    x = 930
    d.rectangle([x, 380, x + 96, 388], fill=(*ACC, 255))
    f1 = load_font("bold", 124)
    f2 = load_font("regular", 52)
    lines = wrap(baslik, f1, W - x - 120)
    y = 420
    for l in lines:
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
    f1 = load_font("bold", 150)
    f2 = load_font("regular", 54)
    t_w = f1.getlength(baslik)
    x = (W - t_w) / 2
    d.text((x, 420), baslik, font=f1, fill=(*FG, 255))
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


def fade_chain(idx, dur):
    return (f"[{idx}:v]format=rgba,fade=t=in:st=0.5:d={TEXT_FADE}:alpha=1,"
            f"fade=t=out:st={max(dur - 0.9, 0.6):.3f}:d={TEXT_FADE}:alpha=1[t]")


def render_segment(s, idx):
    """Her sahneyi 1920x1080, 30 fps ara dosya olarak üretir."""
    out = WORK / f"seg_{idx:02d}_{s['id']}.mp4"
    dur = float(s["sure"])
    common = ["-y", "-v", "error"]
    enc = ["-c:v", "libx264", "-crf", "17", "-preset", "medium",
           "-pix_fmt", "yuv420p", "-r", str(FPS), "-an", str(out)]

    if s["tip"] == "kapanis":
        ov = WORK / f"ov_{s['id']}.png"
        closing_overlay(ov, s["baslik"], s["alt_baslik"])
        fc = (f"color=c=0x{COL['arka_plan'].lstrip('#')}:s={W}x{H}:r={FPS}:d={dur}[bg];"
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
        fc = (f"[0:v]{HDR_TO_SDR},scale=608:1080:flags=lanczos,setsar=1[v];"
              f"color=c=0x{COL['arka_plan'].lstrip('#')}:s={W}x{H}:r={FPS}:d={dur}[bg];"
              f"[bg][v]overlay=200:0[b];"
              f"[1:v]format=rgba,fade=t=in:st=0.3:d={TEXT_FADE}:alpha=1,"
              f"fade=t=out:st={dur - 0.7:.3f}:d=0.4:alpha=1[t];"
              f"[b][t]overlay=0:0,format=yuv420p[o]")
        run(["ffmpeg", *common, "-ss", f"{ss}", "-i", str(src),
             "-loop", "1", "-framerate", str(FPS), "-i", str(ov),
             "-filter_complex", fc, "-map", "[o]", "-t", str(dur), *enc])
        return out

    # tam_kadraj: dikey kaynaktan 16:9 bant kırpılır, 1920x1080'e ölçeklenir
    y = int(s.get("kirpma_y", 880))
    ov = WORK / f"ov_{s['id']}.png"
    caption_overlay(ov, s["metin"])
    fc = (f"[0:v]{HDR_TO_SDR},crop=1080:608:0:{y},"
          f"scale={W}:{H}:flags=lanczos,unsharp=5:5:0.5:5:5:0.0,"
          f"eq=contrast=1.03:saturation=1.04,format=yuv420p[v];"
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
        if i == 1:
            trans.append((OPEN_XFADE_D, "slideleft"))
        else:
            trans.append((XFADE_D, "fade"))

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
    if len(segs) == 1:
        parts.append("[0:v]null[vout]")
    fc = ";".join(parts)

    run(["ffmpeg", "-y", "-v", "error", *inputs, "-filter_complex", fc,
         "-map", "[vout]", "-c:v", "libx264", "-crf", "18", "-preset", "slow",
         "-pix_fmt", "yuv420p", "-r", str(FPS), "-movflags", "+faststart", "-an",
         str(OUT)])

    total_expected = sum(durs) - sum(t[0] for t in trans)
    print(f"Tamamlandı: {OUT}")
    print(f"Beklenen süre: {total_expected:.2f}s, gerçek: {probe_duration(OUT):.2f}s")


if __name__ == "__main__":
    main()
