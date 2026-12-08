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
draw_text_center(draw, f"Next in {rem:.0f}s...", 1028, font_sub, width, fill=(241, 245, 249), max_chars=40)
else:
draw_text_center(draw, f"[ {slide_idx + 1} / {total_slides} ]", 145, font_badge, width, fill=(56, 189, 248), max_chars=20)
draw_text_center(draw, hook_text, 215, font_hook, width, fill=(255, 240, 80), max_chars=24)
bx1, by1, bx2, by2 = 140, 1545, 940, 1567
draw.rounded_rectangle([bx1, by1, bx2, by2], radius=11, fill=(51, 65, 85))
fw = int((bx2 - bx1) * min(t / slide_dur, 1.0))
if fw > 8:
draw.rounded_rectangle([bx1, by1, bx1 + fw, by2], radius=11, fill=(56, 189, 248))
rem = max(0.0, slide_dur - t)
if slide_idx == total_slides - 1 and t >= slide_dur - 2.5:
footer = "Did you catch all 3? Watch again! 🔁"
f_color = (56, 189, 248)
else:
footer = f"Keep watching... ({rem:.1f}s)"
f_color = (248, 250, 252)
draw_text_center(draw, footer, 1605, font_sub, width, fill=f_color, max_chars=30)
return np.array(base)
return VideoClip(make_frame, duration=slide_dur)
def get_images(folder: str, include_done: bool = False):
exts = (".png", ".jpg", ".jpeg", ".webp", "*.gif")
files = []
for ext in exts:
files.extend(glob.glob(os.path.join(folder, ext)))
if include_done:
files.extend(glob.glob(os.path.join(folder, "done", ext)))
files.sort()
return files
def move_to_done(file_paths: list[str]):
"""使用済み画像を各フォルダ内の done/ に移動"""
for p in file_paths:
parent = os.path.dirname(p)
if os.path.basename(parent) == "done":
continue
done_dir = os.path.join(parent, "done")
os.makedirs(done_dir, exist_ok=True)
dest = os.path.join(done_dir, os.path.basename(p))
if os.path.exists(dest):
base, ext = os.path.splitext(os.path.basename(p))
dest = os.path.join(done_dir, f"{base}_{datetime.now().strftime('%H%M%S')}{ext}")
shutil.move(p, dest)
def main():
mode = os.environ.get("VIDEO_MODE", "short")  # "short", "long", "mega_long"
long_sec = float(os.environ.get("LONG_SEC_PER_IMAGE", "25"))
include_done = os.environ.get("INCLUDE_DONE", "false").lower() == "true"
os.makedirs("outputs", exist_ok=True)
date_tag = datetime.now().strftime("%Y%m%d_%H%M")
generated_count = 0
used_files_to_move = []
if mode == "mega_long":
# 全4ジャンルミックス特大まとめロング動画（16:9）
mixed_items = []
for folder, cfg in GENRE_CONFIG.items():
if not os.path.isdir(folder):
continue
for p in get_images(folder, include_done=include_done):
mixed_items.append((p, cfg))
if not mixed_items:
raise RuntimeError("特大まとめ動画用の画像が見つかりませんでした。")
random.shuffle(mixed_items)
clips = []
for idx, (p, cfg) in enumerate(mixed_items):
hook = random.choice(cfg["hooks"])
clip = build_slide_clip(p, long_sec, idx, len(mixed_items), hook, is_long=True)
bgm_seg = f"bgm_mix_{idx}.wav"
generate_bgm(bgm_seg, long_sec, cfg["bgm"])
clips.append(clip.with_audio(AudioFileClip(bgm_seg)))
used_files_to_move.append(p)
final = concatenate_videoclips(clips, method="compose")
base_out = f"outputs/MEGALONG16x9_ALL_MIX_{date_tag}"
final.write_videofile(f"{base_out}.mp4", fps=FPS, codec="libx264", audio_codec="aac", preset="fast")
all_tags = "#opticalillusion #trickart #memes #animals #brainteaser #mindblown #compilation #viral"
save_social_post_txt(
f"{base_out}.txt",
"Ultimate Brain-Bending Illusions, Trick Art, Memes & Amazing Animals! 🤯",
"Ultimate Visual & Meme Compilation",
all_tags,
is_long=True,
count=len(mixed_items)
)
generated_count += 1
else:
is_long = (mode == "long")
for folder, cfg in GENRE_CONFIG.items():
if not os.path.isdir(folder):
continue
files = get_images(folder, include_done=include_done)
if not files:
continue
label = cfg["label"]
hook = random.choice(cfg["hooks"])
if not is_long:
chunks = [files[i:i + 3] for i in range(0, len(files), 3)]
slide_dur = cfg["short_sec"]
for idx, chunk in enumerate(chunks, start=1):
clips = [
build_slide_clip(p, slide_dur, i, len(chunk), hook, is_long=False)
for i, p in enumerate(chunk)
]
video = concatenate_videoclips(clips, method="compose")
bgm_path = f"bgm_{label}_{idx}.wav"
generate_bgm(bgm_path, video.duration, cfg["bgm"])
final = video.with_audio(AudioFileClip(bgm_path))
base_out = f"outputs/SHORT_{label}{date_tag}{idx:02d}"
final.write_videofile(f"{base_out}.mp4", fps=FPS, codec="libx264", audio_codec="aac", preset="fast")
save_social_post_txt(f"{base_out}.txt", hook, cfg["title_tag"], cfg["hashtags"], is_long=False, count=len(chunk))
used_files_to_move.extend(chunk)
generated_count += 1
else:
clips = [
build_slide_clip(p, long_sec, i, len(files), hook, is_long=True)
for i, p in enumerate(files)
]
video = concatenate_videoclips(clips, method="compose")
bgm_path = f"bgm_long_{label}.wav"
generate_bgm(bgm_path, video.duration, cfg["bgm"])
final = video.with_audio(AudioFileClip(bgm_path))
base_out = f"outputs/LONG16x9_{label}_{date_tag}"
final.write_videofile(f"{base_out}.mp4", fps=FPS, codec="libx264", audio_codec="aac", preset="fast")
save_social_post_txt(f"{base_out}.txt", hook, cfg["title_tag"], cfg["hashtags"], is_long=True, count=len(files))
used_files_to_move.extend(files)
generated_count += 1
if generated_count == 0:
raise RuntimeError("未使用の画像が見つかりませんでした。各フォルダに画像をアップロードするか、include_done を true にしてください。")
# 使用済み画像を done/ フォルダへ移動
move_to_done(used_files_to_move)
print(f"合計 {generated_count} 本の動画と投稿テキストを生成し、使用済み画像を done/ に移動しました！")
if name == "main":
main()
