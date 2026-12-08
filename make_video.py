import os
import glob
import wave
import shutil
import random
import textwrap
from datetime import datetime
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance, ImageOps, ImageSequence
from moviepy import VideoClip, AudioFileClip, concatenate_videoclips

FPS = 30
FONT_PATH = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

GENRE_CONFIG = {
    "1_trick_art": {
        "label": "trick_art",
        "title_tag": "Impossible Trick Art",
        "short_sec": 7.0,
        "bgm": "mysterious",
        "hooks": [
            "Only 1% can spot what's hidden here 👀",
            "Look closer before the timer runs out 🔍",
            "Can your brain solve this visual puzzle? 🧠",
            "Once you see it, you can't unsee it 🤯",
        ],
        "hashtags": "#opticalillusion #trickart #brainteaser #mindblown #visualpuzzle #3dart #illusion #shorts",
    },
    "2_illusion": {
        "label": "illusion",
        "title_tag": "Mind-Bending Optical Illusions",
        "short_sec": 7.0,
        "bgm": "hypnotic",
        "hooks": [
            "Stare at the center until the bar ends 👀",
            "Your eyes are lying to you right now 🤯",
            "How long did it take your brain to see it? 🧠",
            "Optical illusion test: Level 99 🔥",
        ],
        "hashtags": "#opticalillusions #mindtrick #brainpower #trippy #illusion #eyes #viral #shorts",
    },
    "3_meme": {
        "label": "meme",
        "title_tag": "Funniest Internet Memes",
        "short_sec": 5.0,
        "bgm": "comical",
        "hooks": [
            "Wait for the last one 😂",
            "The final image caught me off guard 💀",
            "POV: Your brain at 3 AM 🤣",
            "Try not to laugh at #3 😭",
        ],
        "hashtags": "#memes #funny #relatable #comedy #trynottolaugh #viralmemes #humor #shorts",
    },
    "4_animal": {
        "label": "animal",
        "title_tag": "Unbelievable Animal Moments",
        "short_sec": 5.0,
        "bgm": "emotional",
        "hooks": [
            "Nature is truly unbelievable 🐾",
            "Caught at the exact right millisecond 📸",
            "Animals are way smarter than we think 🦁",
            "Wait until you see the last one 😲",
        ],
        "hashtags": "#animals #nature #wildlife #amazing #cuteanimals #naturelovers #viral #shorts",
    },
}

def generate_bgm(filename: str, duration: float, style: str, sample_rate: int = 44100):
    t = np.linspace(0, duration, int(sample_rate * duration), endpoint=False)
    if style == "mysterious":
        pad = 0.08 * np.sin(2 * np.pi * 174.61 * t) + 0.06 * np.sin(2 * np.pi * 261.63 * t)
        notes = [349.23, 415.30, 523.25, 587.33, 523.25, 415.30, 392.00, 415.30]
        step = 0.375
    elif style == "hypnotic":
        pad = 0.12 * np.sin(2 * np.pi * 110.00 * t) + 0.10 * np.sin(2 * np.pi * 110.80 * t)
        notes = [293.66, 349.23, 440.00, 523.25, 440.00, 349.23]
        step = 0.5
    elif style == "comical":
        pad = 0.07 * np.sin(2 * np.pi * 130.81 * t)
        notes = [261.63, 329.63, 392.00, 523.25, 392.00, 329.63, 293.66, 392.00]
        step = 0.25
    else:
        pad = 0.09 * np.sin(2 * np.pi * 196.00 * t) + 0.06 * np.sin(2 * np.pi * 293.66 * t)
        notes = [392.00, 493.88, 587.33, 659.25, 587.33, 493.88, 440.00, 493.88]
        step = 0.375

    melody = np.zeros_like(t)
    for i, start_t in enumerate(np.arange(0, duration, step)):
        freq = notes[i % len(notes)]
        s = int(start_t * sample_rate)
        e = min(int((start_t + step) * sample_rate), len(t))
        seg = t[s:e] - start_t
        env = np.exp(-8.0 * seg) * (1 - np.exp(-110 * seg))
        tone = np.sin(2 * np.pi * freq * seg) + 0.25 * np.sin(2 * np.pi * (freq * 2) * seg)
        melody[s:e] += 0.20 * env * tone

    audio = pad + melody
    fade = int(0.1 * sample_rate)
    audio[:fade] *= np.linspace(0, 1, fade)
    audio[-fade:] *= np.linspace(1, 0, fade)
    pcm = (np.clip(audio, -1.0, 1.0) * 32767).astype(np.int16)

    with wave.open(filename, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(pcm.tobytes())

def save_social_post_txt(txt_path: str, hook: str, title_tag: str, hashtags: str, is_long: bool, count: int):
    """YouTube / TikTok / X / Instagram コピペ用投稿テキストを生成"""
    if is_long:
        yt_title = f"{title_tag} Compilation ({count} Mind-Blowing Examples!)"
        yt_desc = (
            f"{hook}\n"
            f"Watch all {count} amazing moments in this full compilation! Which one surprised you the most? Let us know in the comments below!\n\n"
            f"Subscribe for daily visual puzzles, illusions, memes, and unbelievable moments!\n\n"
            f"{hashtags.replace('#shorts', '#compilation')}"
        )
    else:
        yt_title = f"{hook} | {title_tag} #shorts"
        yt_desc = (
            f"{hook}\n"
            f"Did you catch all {count} of them? Comment below! 👇\n\n"
            f"{hashtags}"
        )

    short_tags = " ".join(hashtags.split()[:5])
    content = f"""========================================
📁 対象動画ファイル: {os.path.basename(txt_path).replace('.txt', '.mp4')}
========================================

【1. YouTube タイトル】
{yt_title}

【2. YouTube 説明文】
{yt_desc}

----------------------------------------
【3. TikTok キャプション（そのままコピペ）】
{hook} Which one is your favorite? 👀👇 {hashtags}

----------------------------------------
【4. X (Twitter) 投稿文（そのままコピペ）】
{hook}

Wait until the end... 🔁
{short_tags}

----------------------------------------
【5. Instagram リール / 投稿キャプション】
{hook}
Double tap if your brain got tricked! 🧠✨
.
.
.
{hashtags}
"""
    with open(txt_path, "w", encoding="utf-8") as f:
        f.write(content)

def enhance_image(pil_img: Image.Image, target_w: int, target_h: int) -> Image.Image:
    img = pil_img.convert("RGB")
    img = img.filter(ImageFilter.SMOOTH_MORE)
    img = img.resize((target_w, target_h), Image.Resampling.LANCZOS)
    img = img.filter(ImageFilter.UnsharpMask(radius=1.6, percent=140, threshold=3))
    img = ImageEnhance.Contrast(img).enhance(1.07)
    img = ImageEnhance.Color(img).enhance(1.05)
    return img

def load_media_frames(path: str, width: int, height: int, is_long: bool):
    pil_obj = Image.open(path)
    raw_frames = []
    durations = []

    if getattr(pil_obj, "is_animated", False):
        for frame in ImageSequence.Iterator(pil_obj):
            raw_frames.append(frame.copy())
            durations.append(frame.info.get("duration", 100) / 1000.0)
    else:
        raw_frames.append(pil_obj.copy())
        durations.append(1.0)

    first_rgb = raw_frames[0].convert("RGB")
    bg_blur = first_rgb.resize((width, height), Image.Resampling.LANCZOS).filter(ImageFilter.GaussianBlur(45))
    bg_canvas = Image.fromarray((np.array(bg_blur) * 0.32).astype(np.uint8))

    orig_w, orig_h = first_rgb.size
    aspect = orig_h / orig_w

    if is_long:
        max_w, max_h = 1180, 820
        target_h = max_h
        target_w = int(target_h / aspect)
        if target_w > max_w:
            target_w = max_w
            target_h = int(target_w * aspect)
        paste_x = (width - target_w) // 2
        paste_y = (height - target_h) // 2 + 25
    else:
        max_w, max_h = 1010, 1180
        target_w = max_w
        target_h = int(target_w * aspect)
        if target_h > max_h:
            target_h = max_h
            target_w = int(target_h / aspect)
        paste_x = (width - target_w) // 2
        paste_y = (height - target_h) // 2 + 15

    composed_frames = []
    for rf in raw_frames:
        enhanced = enhance_image(rf, target_w, target_h)
        framed = ImageOps.expand(enhanced, border=4, fill=(255, 255, 255))
        canvas = bg_canvas.copy()
        canvas.paste(framed, (paste_x - 4, paste_y - 4))
        composed_frames.append(canvas)

    total_gif_dur = sum(durations) if sum(durations) > 0 else 1.0
    cum_durations = np.cumsum(durations)
    return composed_frames, cum_durations, total_gif_dur

def draw_text_center(draw, text: str, y: int, font, width: int, fill=(255, 255, 255), max_chars=28):
    wrapped = "\n".join(textwrap.wrap(text, width=max_chars))
    bbox = draw.multiline_textbbox((0, 0), wrapped, font=font, spacing=10)
    w = bbox[2] - bbox[0]
    x = (width - w) // 2
    draw.multiline_text(
        (x, y), wrapped, font=font, fill=fill, align="center",
        spacing=10, stroke_width=5, stroke_fill=(15, 23, 42)
    )

def build_slide_clip(path: str, slide_dur: float, slide_idx: int, total_slides: int, hook_text: str, is_long: bool):
    width, height = (1920, 1080) if is_long else (1080, 1920)
    frames, cum_durs, gif_dur = load_media_frames(path, width, height, is_long)

    font_hook = ImageFont.truetype(FONT_PATH, 46 if is_long else 48)
    font_badge = ImageFont.truetype(FONT_PATH, 34 if is_long else 38)
    font_sub = ImageFont.truetype(FONT_PATH, 32 if is_long else 36)

    def make_frame(t):
        if len(frames) == 1:
            base = frames[0].copy()
        else:
            loop_t = t % gif_dur
            idx = int(np.searchsorted(cum_durs, loop_t))
            idx = min(idx, len(frames) - 1)
            base = frames[idx].copy()

        draw = ImageDraw.Draw(base)

        if is_long:
            draw.text((60, 45), f"#{slide_idx + 1} / {total_slides}", font=font_badge, fill=(56, 189, 248), stroke_width=4, stroke_fill=(0, 0, 0))
            draw_text_center(draw, hook_text, 40, font_hook, width, fill=(255, 240, 80), max_chars=45)
            
            bx1, by1, bx2, by2 = 260, 995, 1660, 1015
            draw.rounded_rectangle([bx1, by1, bx2, by2], radius=10, fill=(51, 65, 85))
            fw = int((bx2 - bx1) * min(t / slide_dur, 1.0))
            if fw > 8:
                draw.rounded_rectangle([bx1, by1, bx1 + fw, by2], radius=10, fill=(56, 189, 248))
            rem = max(0.0, slide_dur - t)
