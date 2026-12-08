import os
import glob
import wave
import random
import textwrap
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance, ImageOps
from moviepy import VideoClip, AudioFileClip

WIDTH, HEIGHT = 1080, 1920
FPS = 30
DURATION = 15.0  # 15秒無限ループ
FONT_PATH = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

# 海外視聴者の指を止め、コメント欄を盛り上げる厳選英語フック集
ENGLISH_HOOKS = [
    ("99% of people get fooled at first glance 👀", "Wait until your brain finally sees it..."),
    ("How long did it take your brain to process this? 🧠", "Look closer before the timer runs out..."),
    ("Your eyes are lying to you right now 🤯", "Keep staring... do you see the trick?"),
    ("Once you see it, you can't unsee it 👀", "Comment how many seconds it took you!"),
    ("Optical illusion test: Level 99 🔥", "Don't scroll until your brain figures it out..."),
]

def generate_light_catchy_bgm(filename: str, duration: float, sample_rate: int = 44100):
    """軽やかで脳裏に残る「オルゴール・マリンバ風ミニマルループBGM」（15秒完全ループ）"""
    t = np.linspace(0, duration, int(sample_rate * duration), endpoint=False)
    
    # 軽やかで温かいベース音（F3: 174.61Hz と C3: 130.81Hz の優しいコード感）
    pad = 0.08 * np.sin(2 * np.pi * 174.61 * t) + 0.06 * np.sin(2 * np.pi * 261.63 * t)
    
    # 軽快でキャッチーな反復メロディ（Fメジャーペンタトニック：3秒周期×5回＝15秒）
    # F4, A4, C5, D5, C5, A4, G4, A4 (0.375秒ずつ = 3.0秒ループ)
    notes = [349.23, 440.00, 523.25, 587.33, 523.25, 440.00, 392.00, 440.00]
    step_dur = 0.375
    melody = np.zeros_like(t)
    
    for i, start_t in enumerate(np.arange(0, duration, step_dur)):
        freq = notes[i % len(notes)]
        idx_start = int(start_t * sample_rate)
        idx_end = min(int((start_t + step_dur) * sample_rate), len(t))
        seg_t = t[idx_start:idx_end] - start_t
        
        # ポンッと軽やかに跳ねるマリンバ・オルゴール風エンベロープ
        env = np.exp(-8.5 * seg_t) * (1 - np.exp(-120 * seg_t))
        tone = (
            np.sin(2 * np.pi * freq * seg_t)
            + 0.30 * np.sin(2 * np.pi * (freq * 2) * seg_t)
            + 0.10 * np.sin(2 * np.pi * (freq * 3) * seg_t)
        )
        melody[idx_start:idx_end] += 0.22 * env * tone

    audio = pad + melody
    
    # 無限ループ時に継ぎ目ノイズが出ないフェード処理
    fade_len = int(0.1 * sample_rate)
    audio[:fade_len] *= np.linspace(0, 1, fade_len)
    audio[-fade_len:] *= np.linspace(1, 0, fade_len)
    
    audio = np.clip(audio, -1.0, 1.0)
    pcm = (audio * 32767).astype(np.int16)

    with wave.open(filename, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(pcm.tobytes())

def find_illusion_image() -> str:
    patterns = ["*.png", "*.jpg", "*.jpeg", "*.webp", "**/*.png", "**/*.jpg", "**/*.jpeg"]
    files = []
    for p in patterns:
        files.extend(glob.glob(p, recursive=True))
    valid = [f for f in files if not f.startswith(".") and "frame_" not in f and "output" not in f]
    if not valid:
        raise FileNotFoundError("画像が見つかりません。リポジトリに画像をアップロードしてください。")
    valid.sort(key=os.path.getmtime, reverse=True)
    return valid[0]

def draw_centered_text(draw, text: str, y: int, font, fill=(255, 255, 255), max_chars=26):
    wrapped = "\n".join(textwrap.wrap(text, width=max_chars))
    bbox = draw.multiline_textbbox((0, 0), wrapped, font=font, spacing=12)
    w = bbox[2] - bbox[0]
    x = (WIDTH - w) // 2
    draw.multiline_text(
        (x, y), wrapped, font=font, fill=fill, align="center",
        spacing=12, stroke_width=5, stroke_fill=(15, 23, 42)
    )

def main():
    img_path = find_illusion_image()
    print(f"使用画像: {img_path}")

    generate_light_catchy_bgm("bgm.wav", DURATION)
    top_text, bottom_text = random.choice(ENGLISH_HOOKS)

    base_img = Image.open(img_path).convert("RGB")
    
    # 1. 背景：同系色のブラー背景
    bg_img = base_img.resize((WIDTH, HEIGHT), Image.Resampling.LANCZOS).filter(ImageFilter.GaussianBlur(45))
    bg_array = (np.array(bg_img) * 0.35).astype(np.uint8)
    base_canvas = Image.fromarray(bg_array)

    # 2. メイン錯覚画像：横幅いっぱいに配置＋高精細シャープネス補正（画像は完全静止）
    aspect = base_img.height / base_img.width
    target_w = 1020
    target_h = min(int(target_w * aspect), 1250)
    main_illusion = base_img.resize((target_w, target_h), Image.Resampling.LANCZOS)
    main_illusion = main_illusion.filter(ImageFilter.UnsharpMask(radius=1.5, percent=130, threshold=3))
    main_illusion = ImageEnhance.Contrast(main_illusion).enhance(1.06)

    framed_illusion = ImageOps.expand(main_illusion, border=4, fill=(255, 255, 255))
    fw, fh = framed_illusion.size

    paste_x = (WIDTH - fw) // 2
    paste_y = (HEIGHT - fh) // 2 + 20
    base_canvas.paste(framed_illusion, (paste_x, paste_y))

    font_hook = ImageFont.truetype(FONT_PATH, 50)
    font_sub = ImageFont.truetype(FONT_PATH, 38)
    font_timer = ImageFont.truetype(FONT_PATH, 34)

    def make_frame(t):
        frame = base_canvas.copy()
        draw = ImageDraw.Draw(frame)

        # 上部：海外視聴者向け英語フックテロップ
        draw_centered_text(draw, top_text, 210, font_hook, fill=(255, 240, 80), max_chars=25)

        # 下部：動的プログレスバー＆カウントダウン（収益化対策：毎フレーム変化する映像要素）
        bar_x1, bar_y1, bar_x2, bar_y2 = 140, 1520, 940, 1542
        draw.rounded_rectangle([bar_x1, bar_y1, bar_x2, bar_y2], radius=11, fill=(51, 65, 85))
        progress = min(t / DURATION, 1.0)
        fill_w = int((bar_x2 - bar_x1) * progress)
        if fill_w > 10:
            draw.rounded_rectangle([bar_x1, bar_y1, bar_x1 + fill_w, bar_y2], radius=11, fill=(56, 189, 248))

        # 残り秒数＆ループ誘導テロップ
        rem_sec = max(0.0, DURATION - t)
        if t < DURATION - 3.5:
            draw_centered_text(draw, f"{bottom_text} ({rem_sec:.1f}s)", 1580, font_sub, fill=(248, 250, 252), max_chars=32)
        else:
            draw_centered_text(draw, "Did you catch it? Watch again! 🔁", 1580, font_sub, fill=(56, 189, 248), max_chars=30)

        return np.array(frame)

    video = VideoClip(make_frame, duration=DURATION)
    audio = AudioFileClip("bgm.wav")
    final = video.with_audio(audio)

    final.write_videofile(
        "output_short.mp4",
        fps=FPS,
        codec="libx264",
        audio_codec="aac",
        preset="fast"
    )

if __name__ == "__main__":
    main()
