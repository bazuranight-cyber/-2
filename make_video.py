import os, glob, wave, random, textwrap
from datetime import datetime
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance, ImageOps, ImageSequence
from moviepy import VideoClip, AudioFileClip, concatenate_videoclips

FPS = 30
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

GENRES = {
    "1_trick_art": ("trick_art", "mysterious", "#opticalillusion #trickart #brainteaser #mindblown #fyp",
        ["Only 1% can spot what's hidden here 👀", "Look closer before the timer runs out 🔍", "Once you see it, you can't unsee it 🤯"]),
    "2_illusion": ("illusion", "hypnotic", "#illusion #visualillusion #eyetest #trippy #viral",
        ["Stare at the center until the bar ends 👀", "Your eyes are lying to you right now 🤯", "Optical illusion test: Level 99 🔥"]),
    "3_meme": ("meme", "comical", "#memes #funny #relatable #comedy #shorts",
        ["Wait for the last one 😂", "The final image caught me off guard 💀", "POV: Your brain at 3 AM 🤣"]),
    "4_animal": ("animal", "emotional", "#animals #nature #amazing #wildlife #cute",
        ["Nature is truly unbelievable 🐾", "Caught at the exact right millisecond 📸", "Wait until you see the last one 😲"]),
    "5_creepy": ("creepy", "creepy", "#scary #creepy #uncanny #spooky #disturbing",
        ["Once you notice it, you'll get chills 😱", "Looks normal at first glance... look closer 👀", "99% miss the creepy detail here 💀"]),
    "6_lifehack": ("lifehack", "smart", "#lifehacks #facts #tips #knowledge #useful",
        ["Save this before you forget! 💡", "3 genius tricks you wish you knew sooner 🧠", "Useful knowledge everyone needs 📌"]),
}

def make_bgm(path, dur, style, sr=44100):
    t = np.linspace(0, dur, int(sr * dur), endpoint=False)
    cfg = {
        "mysterious": (261.63, 392.00, [523.25, 493.88, 392.00, 329.63, 392.00, 493.88], 0.5),
        "hypnotic":   (220.00, 329.63, [440.00, 523.25, 659.25, 587.33, 523.25, 493.88], 0.5),
        "comical":    (261.63, 329.63, [523.25, 587.33, 659.25, 783.99, 659.25, 587.33], 0.375),
        "emotional":  (196.00, 293.66, [392.00, 493.88, 587.33, 659.25, 587.33, 493.88], 0.5),
        "creepy":     (220.00, 261.63, [440.00, 392.00, 329.63, 349.23, 392.00, 440.00], 0.5),
        "smart":      (261.63, 392.00, [523.25, 659.25, 783.99, 659.25, 587.33, 659.25], 0.5),
    }[style]
    pad = 0.05 * np.sin(2 * np.pi * cfg[0] * t) + 0.04 * np.sin(2 * np.pi * cfg[1] * t)
    mel = np.zeros_like(t)
    for i, st in enumerate(np.arange(0, dur, cfg[3])):
        f = cfg[2][i % len(cfg[2])]
        s, e = int(st * sr), min(int((st + cfg[3]) * sr), len(t))
        seg = t[s:e] - st
        env = np.exp(-5.0 * seg) * (1 - np.exp(-35 * seg))
        mel[s:e] += 0.14 * env * (np.sin(2 * np.pi * f * seg) + 0.15 * np.sin(2 * np.pi * f * 2 * seg))
    au = pad + mel
    fd = int(0.15 * sr)
    au[:fd] *= np.linspace(0, 1, fd)
    au[-fd:] *= np.linspace(1, 0, fd)
    pcm = (np.clip(au, -1, 1) * 32767).astype(np.int16)
    with wave.open(path, "wb") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(sr); wf.writeframes(pcm.tobytes())

def draw_c(draw, txt, y, font, w, fill=(255,255,255), mc=26):
    wr = "\n".join(textwrap.wrap(txt, width=mc))
    b = draw.multiline_textbbox((0, 0), wr, font=font, spacing=10)
    draw.multiline_text(((w - (b[2]-b[0])) // 2, y), wr, font=font, fill=fill, align="center", spacing=10, stroke_width=5, stroke_fill=(15,23,42))

def build_clip(path, dur, idx, total, hook, is_long):
    W, H = (1920, 1080) if is_long else (1080, 1920)
    im = Image.open(path)
    raw = [f.copy() for f in ImageSequence.Iterator(im)] if getattr(im, "is_animated", False) else [im.copy()]
    durs = [f.info.get("duration", 100) / 1000.0 for f in raw] if len(raw) > 1 else [1.0]
    f0 = raw[0].convert("RGB")
    bg = Image.fromarray((np.array(f0.resize((W, H), Image.Resampling.LANCZOS).filter(ImageFilter.GaussianBlur(45))) * 0.32).astype(np.uint8))
    asp = f0.height / f0.width
    mw, mh = (1180, 820) if is_long else (1010, 1180)
    tw, th = (mw, int(mw * asp)) if int(mw * asp) <= mh else (int(mh / asp), mh)
    px, py = (W - tw) // 2, (H - th) // 2 + (25 if is_long else 15)
    frames = []
    for rf in raw:
        x = rf.convert("RGB").filter(ImageFilter.SMOOTH_MORE).resize((tw, th), Image.Resampling.LANCZOS)
        x = ImageEnhance.Contrast(x.filter(ImageFilter.UnsharpMask(1.6, 140, 3))).enhance(1.07)
        c = bg.copy(); c.paste(ImageOps.expand(x, 4, (255,255,255)), (px-4, py-4))
        frames.append(c)
    cum, gdur = np.cumsum(durs), max(sum(durs), 0.1)
    fh, fb, fs = ImageFont.truetype(FONT, 46), ImageFont.truetype(FONT, 36), ImageFont.truetype(FONT, 34)

    def frame_fn(t):
        b = frames[0].copy() if len(frames) == 1 else frames[min(int(np.searchsorted(cum, t % gdur)), len(frames)-1)].copy()
        d = ImageDraw.Draw(b)
        if is_long:
            d.text((60, 45), f"#{idx+1}/{total}", font=fb, fill=(56,189,248), stroke_width=4, stroke_fill=(0,0,0))
            draw_c(d, hook, 40, fh, W, (255,240,80), 45)
            d.rounded_rectangle([260, 995, 1660, 1015], 10, fill=(51,65,85))
            fw = int(1400 * min(t / dur, 1.0))
            if fw > 8: d.rounded_rectangle([260, 995, 260+fw, 1015], 10, fill=(56,189,248))
            draw_c(d, f"Next in {max(0.0, dur-t):.0f}s...", 1028, fs, W, (241,245,249), 40)
        else:
            draw_c(d, f"[ {idx+1} / {total} ]", 145, fb, W, (56,189,248), 20)
            draw_c(d, hook, 215, fh, W, (255,240,80), 24)
            d.rounded_rectangle([140, 1545, 940, 1567], 11, fill=(51,65,85))
            fw = int(800 * min(t / dur, 1.0))
            if fw > 8: d.rounded_rectangle([140, 1545, 140+fw, 1567], 11, fill=(56,189,248))
            ft = "Did you catch them all? Watch again! 🔁" if (idx == total-1 and t >= dur-2.5) else f"Keep watching... ({max(0.0, dur-t):.1f}s)"
            draw_c(d, ft, 1605, fs, W, (56,189,248) if "🔁" in ft else (248,250,252), 30)
        return np.array(b)
    return VideoClip(frame_fn, duration=dur)

def save_txt(path, hook, tags):
    with open(path, "w", encoding="utf-8") as f:
        f.write(f"[Shorts / TikTok / Reels / X]\n{hook}\n\n{tags} #shorts #viral\n\n[YouTube Long Title]\n{hook} | Ultimate Compilation\n\n[Description]\nCan your brain handle these? Comment which one surprised you most!\n{tags}\n")

def main():
    mode = os.environ.get("VIDEO_MODE", "short")
    ssec = float(os.environ.get("SHORT_SEC_PER_IMAGE", "8"))
    lsec = float(os.environ.get("LONG_SEC_PER_IMAGE", "25"))
    os.makedirs("outputs", exist_ok=True)
    dt = datetime.now().strftime("%Y%m%d_%H%M")
    exts = ("*.png", "*.jpg", "*.jpeg", "*.webp", "*.gif")
    cnt, mix_items = 0, []

    for folder, (lbl, bgm_s, tags, hooks) in GENRES.items():
        if not os.path.isdir(folder): continue
        files = sorted([f for e in exts for f in glob.glob(os.path.join(folder, e))])
        if not files: continue
        hk = random.choice(hooks)
        mix_items.extend([(f, hk) for f in files])

        if mode == "short":
            for idx, ch in enumerate([files[i:i+3] for i in range(0, len(files), 3)], 1):
                v = concatenate_videoclips([build_clip(p, ssec, i, len(ch), hk, False) for i, p in enumerate(ch)], method="compose")
                make_bgm("b.wav", v.duration, bgm_s)
                base = f"outputs/SHORT_{lbl}_{dt}_{idx:02d}"
                v.with_audio(AudioFileClip("b.wav")).write_videofile(f"{base}.mp4", fps=FPS, codec="libx264", audio_codec="aac", preset="fast")
                save_txt(f"{base}.txt", hk, tags); cnt += 1
        elif mode == "tiktok_1min":
            # 61秒以上になるよう枚数を自動計算して縦型9:16の1分超え動画を作成
            need = max(1, int(62 // ssec) + 1)
            for idx, ch in enumerate([files[i:i+need] for i in range(0, len(files), need)], 1):
                v = concatenate_videoclips([build_clip(p, ssec, i, len(ch), hk, False) for i, p in enumerate(ch)], method="compose")
                make_bgm("b.wav", v.duration, bgm_s)
                base = f"outputs/TIKTOK1MIN_{lbl}_{dt}_{idx:02d}"
                v.with_audio(AudioFileClip("b.wav")).write_videofile(f"{base}.mp4", fps=FPS, codec="libx264", audio_codec="aac", preset="fast")
                save_txt(f"{base}.txt", hk, tags); cnt += 1
        elif mode == "long_each":
            v = concatenate_videoclips([build_clip(p, lsec, i, len(files), hk, True) for i, p in enumerate(files)], method="compose")
            make_bgm("b.wav", v.duration, bgm_s)
            base = f"outputs/LONG16x9_{lbl}_{dt}"
            v.with_audio(AudioFileClip("b.wav")).write_videofile(f"{base}.mp4", fps=FPS, codec="libx264", audio_codec="aac", preset="fast")
            save_txt(f"{base}.txt", hk, tags); cnt += 1

    if mode == "long_mix" and mix_items:
        random.shuffle(mix_items)
        v = concatenate_videoclips([build_clip(p, lsec, i, len(mix_items), hk, True) for i, (p, hk) in enumerate(mix_items)], method="compose")
        make_bgm("b.wav", v.duration, "mysterious")
        base = f"outputs/LONG16x9_ALL_MIX_{dt}"
        v.with_audio(AudioFileClip("b.wav")).write_videofile(f"{base}.mp4", fps=FPS, codec="libx264", audio_codec="aac", preset="fast")
        save_txt(f"{base}.txt", "Ultimate Optical Illusion, Scary Details, Lifehacks & Memes Compilation 🧠😱💡", "#opticalillusion #creepy #lifehacks #memes #compilation"); cnt += 1

    if cnt == 0: raise RuntimeError("画像が見つかりません。フォルダに画像を入れてください。")

if __name__ == "__main__":
    main()
