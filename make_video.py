import os
import glob
import wave
import numpy as np
from PIL import Image, ImageFilter, ImageEnhance, ImageOps
from moviepy import ImageClip, AudioFileClip

WIDTH, HEIGHT = 1080, 1920
FPS = 30
DURATION = 15.0  # 15秒無限ループ

def generate_abyss_ambient_bgm(filename: str, duration: float, sample_rate: int = 44100):
    """「深い穴・錯覚」に合う、脳裏に残るミステリアスなアンビエントBGM（15秒完全ループ）"""
    t = np.linspace(0, duration, int(sample_rate * duration), endpoint=False)
    
    # 重厚な低音ドローン（C2: 65.41Hz + 66.10Hz の微細なうなり）
    drone1 = 0.28 * np.sin(2 * np.pi * 65.41 * t)
    drone2 = 0.22 * np.sin(2 * np.pi * 66.10 * t)
    sub_fifth = 0.14 * np.sin(2 * np.pi * 98.00 * t)
    
    # 脳裏に焼き付くミニマル反復フレーズ（3秒周期×5回＝15秒）
    notes = [261.63, 311.13, 392.00, 415.30, 392.00, 311.13]
    step_dur = 0.5
    melody = np.zeros_like(t)
    
    for i, start_t in enumerate(np.arange(0, duration, step_dur)):
        freq = notes[i % len(notes)]
        idx_start = int(start_t * sample_rate)
        idx_end = min(int((start_t + step_dur) * sample_rate), len(t))
        seg_t = t[idx_start:idx_end] - start_t
        env = np.exp(-4.8 * seg_t) * (1 - np.exp(-60 * seg_t))
        tone = np.sin(2 * np.pi * freq * seg_t) + 0.25 * np.sin(2 * np.pi * (freq * 2) * seg_t)
        melody[idx_start:idx_end] += 0.13 * env * tone

    audio = drone1 + drone2 + sub_fifth + melody
    
    # 無限ループ時に継ぎ目ノイズが一切出ないフェード処理
    fade_len = int(0.15 * sample_rate)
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

def main():
    img_path = find_illusion_image()
    print(f"使用画像: {img_path}")

    generate_abyss_ambient_bgm("bgm.wav", DURATION)

    base_img = Image.open(img_path).convert("RGB")
    
    # 1. 背景：同系色の深いダークブラー
    bg_img = base_img.resize((WIDTH, HEIGHT), Image.Resampling.LANCZOS).filter(ImageFilter.GaussianBlur(45))
    bg_array = (np.array(bg_img) * 0.30).astype(np.uint8)
    frame = Image.fromarray(bg_array)

    # 2. メイン錯覚画像：横幅いっぱいに拡大＋高精細シャープネス＆コントラスト補正
    aspect = base_img.height / base_img.width
    target_w = 1040
    target_h = min(int(target_w * aspect), 1550)
    main_illusion = base_img.resize((target_w, target_h), Image.Resampling.LANCZOS)
    main_illusion = main_illusion.filter(ImageFilter.UnsharpMask(radius=1.5, percent=130, threshold=3))
    main_illusion = ImageEnhance.Contrast(main_illusion).enhance(1.08)

    # 3. 立体感を引き立てる極細のダークフレーム枠を追加
    framed_illusion = ImageOps.expand(main_illusion, border=4, fill=(35, 40, 48))
    fw, fh = framed_illusion.size

    # 完全中央に静止配置
    paste_x = (WIDTH - fw) // 2
    paste_y = (HEIGHT - fh) // 2
    frame.paste(framed_illusion, (paste_x, paste_y))

    video = ImageClip(np.array(frame)).with_duration(DURATION)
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
