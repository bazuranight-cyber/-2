import os, glob, json, wave, random, shutil, textwrap
from datetime import datetime, timedelta, timezone
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance, ImageOps, ImageSequence
from moviepy import VideoClip, AudioFileClip, concatenate_videoclips

FPS, FONT = 30, "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
AFF_LINK = os.environ.get("AMAZON_AFFILIATE_URL", "")
YT_LONG_LINK = os.environ.get("YOUTUBE_LONG_URL", "")

GENRES = {
    "1_trick_art": ("trick_art", "1", "#opticalillusion #trickart #brainteaser", ["Only 1% can spot what's hidden here 👀 Comment what you see!"]),
    "2_illusion": ("illusion", "1", "#illusion #visualillusion #eyetest", ["Stare at the center until the bar ends 👀 What happened?"]),
    "3_meme": ("meme", "6", "#memes #funny #relatable", ["Wait for the last one 😂 Which one is your favorite?"]),
    "4_animal": ("animal", "2", "#animals #nature #wildlife", ["Nature is truly unbelievable 🐾 Which shot amazed you most?"]),
    "5_creepy": ("creepy", "5", "#scary #creepy #uncanny", ["Once you notice it, you'll get chills 😱 Comment when you see it!"]),
    "6_lifehack": ("lifehack", "4", "#lifehacks #facts #tips", ["Save this before you forget! 💡 Which trick will you try?"]),
    "7_before_after": ("before_after", "4", "#beforeandafter #transformation #satisfying", ["Wait until you see the transformation 🤯 Rate this 1-10!"]),
    "8_satisfying": ("satisfying", "2", "#oddlysatisfying #perfectfit #amazing", ["My heart stopped for a second 😱 Watch till the end!"]),
    "9_megalophobia": ("megalophobia", "5", "#megalophobia #space #nature", ["This makes you realize how small we really are 🌌👀"]),
    "10_real_or_ai": ("real_or_ai", "1", "#realorai #aiart #quiz #brainteaser", ["REAL or AI? 🤖📸 Test your eyes! (Answer in comments in 3 days 👇)"]),
}

def make_bgm(path, dur, tid, sr=44100):
    t = np.linspace(0, dur, int(sr * dur), endpoint=False)
    CP = [[349.23,440.00,523.25],[392.00,493.88,587.33],[329.63,392.00,493.88],[440.00,523.25,659.25]]
    CS = [[261.63,329.63,392.00],[392.00,493.88,587.33],[440.00,523.25,659.25],[349.23,440.00,523.25]]
    TR = {
        "1": ([659.25,783.99,880.00,783.99,783.99,880.00,987.77,880.00,783.99,659.25,587.33,659.25,880.00,783.99,659.25,0], CP, 0.25, "b"),
        "2": ([523.25,659.25,783.99,1046.50,987.77,783.99,587.33,783.99,880.00,659.25,523.25,659.25,698.46,880.00,783.99,659.25], CS, 0.25, "b"),
        "4": ([523.25,523.25,659.25,783.99,587.33,587.33,783.99,987.77,659.25,659.25,880.00,1046.50,880.00,783.99,659.25,587.33], CP, 0.25, "b"),
        "5": ([783.99,659.25,523.25,659.25,880.00,783.99,659.25,783.99,987.77,880.00,783.99,659.25,1046.50,880.00,783.99,0], CP, 0.375, "s"),
        "6": ([783.99,880.00,1046.50,880.00,783.99,659.25,783.99,0,880.00,987.77,1046.50,1174.66,1046.50,880.00,783.99,0], CS, 0.25, "b"),
    }
    mel, chs, stp, bt = TR.get(tid, TR["1"])
    au, bl = np.zeros_like(t), stp * 4
    for bi, st in enumerate(np.arange(0, dur, bl)):
        ch = chs[bi % len(chs)]; s, e = int(st * sr), min(int((st + bl) * sr), len(t)); seg = t[s:e] - st
        for cf in ch: au[s:e] += 0.032 * np.sin(2 * np.pi * cf * seg)
        au[s:e] += 0.07 * ((np.abs(np.sin(np.pi * seg / stp)) ** 0.5) if bt == "b" else np.exp(-1.5 * seg)) * np.sin(np.pi * ch[0] * seg)
    for i, st in enumerate(np.arange(0, dur, stp)):
        f = mel[i % len(mel)]
        if f == 0: continue
        s, e = int(st * sr), min(int((st + stp) * sr), len(t)); seg = t[s:e] - st
        au[s:e] += 0.16 * (np.exp(-6*seg)*(1-np.exp(-80*seg))) * (np.sin(2*np.pi*f*seg)+0.3*np.sin(4*np.pi*f*seg))
    fd = int(0.1 * sr); au[:fd] *= np.linspace(0, 1, fd); au[-fd:] *= np.linspace(1, 0, fd)
    with wave.open(path, "wb") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(sr); wf.writeframes((np.clip(au, -1, 1) * 32767).astype(np.int16).tobytes())

def draw_c(d, txt, y, fnt, w, fill=(255,255,255), mc=26):
    wr = "\n".join(textwrap.wrap(txt, width=mc)); b = d.multiline_textbbox((0, 0), wr, font=fnt, spacing=10)
    d.multiline_text(((w-(b[2]-b[0]))//2, y), wr, font=fnt, fill=fill, align="center", spacing=10, stroke_width=5, stroke_fill=(15,23,42))

def build_clip(path, dur, idx, tot, hook, is_long):
    W, H = (1920, 1080) if is_long else (1080, 1920); im = Image.open(path)
    raw = [f.copy() for f in ImageSequence.Iterator(im)] if getattr(im, "is_animated", False) else [im.copy()]
    durs = [f.info.get("duration", 100)/1000.0 for f in raw] if len(raw) > 1 else [1.0]; f0 = raw[0].convert("RGB")
    bg = Image.fromarray((np.array(f0.resize((W, H), Image.Resampling.LANCZOS).filter(ImageFilter.GaussianBlur(45))) * 0.32).astype(np.uint8))
    asp = f0.height / f0.width; mw, mh = (1180, 820) if is_long else (1010, 1180)
    tw, th = (mw, int(mw*asp)) if int(mw*asp) <= mh else (int(mh/asp), mh); px, py = (W-tw)//2, (H-th)//2+(25 if is_long else 15)
    frames = [bg.copy() for _ in raw]
    for i, rf in enumerate(raw):
        x = ImageEnhance.Contrast(rf.convert("RGB").filter(ImageFilter.SMOOTH_MORE).resize((tw, th), Image.Resampling.LANCZOS).filter(ImageFilter.UnsharpMask(1.6, 140, 3))).enhance(1.07)
        frames[i].paste(ImageOps.expand(x, 4, (255,255,255)), (px-4, py-4))
    cum, gdur = np.cumsum(durs), max(sum(durs), 0.1)
    fh, fb, fs = ImageFont.truetype(FONT, 46), ImageFont.truetype(FONT, 36), ImageFont.truetype(FONT, 34)
    def fn(t):
        b = frames[0].copy() if len(frames) == 1 else frames[min(int(np.searchsorted(cum, t % gdur)), len(frames)-1)].copy(); d = ImageDraw.Draw(b)
        if is_long:
            d.text((60, 45), f"#{idx+1}/{tot}", font=fb, fill=(56,189,248), stroke_width=4, stroke_fill=(0,0,0)); draw_c(d, hook, 40, fh, W, (255,240,80), 45)
            d.rounded_rectangle([260, 995, 1660, 1015], 10, fill=(51,65,85)); fw = int(1400 * min(t/dur, 1.0))
            if fw > 8: d.rounded_rectangle([260, 995, 260+fw, 1015], 10, fill=(56,189,248))
        else:
            draw_c(d, f"[ {idx+1} / {tot} ]", 145, fb, W, (56,189,248), 20); draw_c(d, hook, 215, fh, W, (255,240,80), 24)
            d.rounded_rectangle([140, 1545, 940, 1567], 11, fill=(51,65,85)); fw = int(800 * min(t/dur, 1.0))
            if fw > 8: d.rounded_rectangle([140, 1545, 140+fw, 1567], 11, fill=(56,189,248))
            ft = "Answer posted in comments in 3 days! 👇" if "REAL or AI" in hook else ("Comment what you saw first! 👇🔁" if (idx == tot-1 and t >= dur-2.5) else f"Keep watching... ({max(0.0, dur-t):.1f}s)")
            draw_c(d, ft, 1605, fs, W, (56,189,248) if "👇" in ft else (248,250,252), 30)
        return np.array(b)
    return VideoClip(fn, duration=dur)

def exp(v, bname, bid, hk, tg, ans_list=None):
    make_bgm("b.wav", v.duration, bid); v.with_audio(AudioFileClip("b.wav")).write_videofile(f"{bname}.mp4", fps=FPS, codec="libx264", audio_codec="aac", preset="fast")
    extra = "\n📌 Correct answer will be posted in the comments in 3 days!" if ans_list else ""
    pin_link = AFF_LINK or YT_LONG_LINK
    with open(f"{bname}.txt", "w", encoding="utf-8") as f:
        f.write(f"{hk}{extra}\n{tg} #shorts #viral\nLINK:{pin_link}\n")
    if ans_list:
        q = json.load(open("quiz_queue.json")) if os.path.exists("quiz_queue.json") else []
        reveal_at = (datetime.now(timezone.utc) + timedelta(days=3)).isoformat()
        q.append({"video_base": os.path.basename(bname), "reveal_at": reveal_at, "answer_text": "🚨 ANSWER REVEAL 🚨\n" + " | ".join(ans_list) + "\nHow many did you get right? 👇", "posted": {}})
        json.dump(q, open("quiz_queue.json", "w"), indent=2)

def main():
    mode, ssec, lsec = os.environ.get("VIDEO_MODE", "short"), float(os.environ.get("SHORT_SEC_PER_IMAGE", "8")), float(os.environ.get("LONG_SEC_PER_IMAGE", "25"))
    os.makedirs("outputs", exist_ok=True); os.makedirs("used", exist_ok=True); dt = datetime.now().strftime("%Y%m%d_%H%M"); used_files = []
    for fld, (lbl, bid, tg, hks) in GENRES.items():
        if not os.path.isdir(fld): continue
        fls = sorted([f for e in ("*.png","*.jpg","*.jpeg","*.webp","*.gif") for f in glob.glob(os.path.join(fld, e))])
        if not fls: continue
        hk = random.choice(hks)
        if mode in ("short", "tiktok_1min"):
            cnt_need = 3 if mode == "short" else max(1, int(62 // ssec) + 1)
            ch = fls[:cnt_need]; prefix = "SHORT" if mode == "short" else "TIKTOK1MIN"
            ans = [f"#{k+1}: {'AI Generated 🤖' if os.path.basename(p).startswith('AI_') else 'Real Photo 📸'}" for k, p in enumerate(ch)] if fld == "10_real_or_ai" else None
            exp(concatenate_videoclips([build_clip(p, ssec, k, len(ch), hk, False) for k, p in enumerate(ch)], method="compose"), f"outputs/{prefix}_{lbl}_{dt}", bid, hk, tg, ans)
            used_files.extend(ch)
        elif mode == "long_each":
            exp(concatenate_videoclips([build_clip(p, lsec, k, len(fls), hk, True) for k, p in enumerate(fls)], method="compose"), f"outputs/LONG16x9_{lbl}_{dt}", bid, hk, tg)
    if os.environ.get("ARCHIVE_USED", "false") == "true":
        for p in used_files: shutil.move(p, os.path.join("used", os.path.basename(p)))

if __name__ == "__main__": main()
