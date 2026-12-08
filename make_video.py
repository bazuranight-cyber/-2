python
import os
import json
import asyncio
import textwrap
from google import genai
import edge_tts
from PIL import Image, ImageDraw, ImageFont
from moviepy import AudioFileClip, ImageClip, concatenate_videoclips

# 設定
WIDTH, HEIGHT = 1080, 1920
FONT_PATH = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
VOICE = "ja-JP-NanamiNeural"  # 日本語女性ボイス（男性は ja-JP-KeitaNeural）

def generate_script(topic: str) -> list[dict]:
    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    prompt = f"""
    テーマ「{topic}」について、YouTubeショート・TikTok向けの30秒〜45秒の解説動画の台本を作成してください。
    以下のJSON配列形式のみを出力してください（マークダウン記法や余計な説明は不要）。
    スライドは4〜6枚程度に分け、1スライドあたりのナレーションは40〜60文字程度にしてください。
    [
      {{"title": "スライドの見出し（15文字以内）", "narration": "読み上げるセリフ", "subtitle": "画面に表示する要約テロップ（30文字以内）"}},
      ...
    ]
    """
    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt,
    )
    text = response.text.strip()
    if text.startswith("```"):
        text = text.split("\n", 1)[1].rsplit("```", 1)[0].strip()
    return json.loads(text)

async def generate_audio(text: str, output_path: str):
    communicate = edge_tts.Communicate(text, VOICE, rate="+15%")
    await communicate.save(output_path)

def create_slide_image(index: int, total: int, title: str, subtitle: str, output_path: str):
    # 背景色（落ち着いたダークグラデーション風単色）
    img = Image.new("RGB", (WIDTH, HEIGHT), color=(22, 27, 34))
    draw = ImageDraw.Draw(img)

    # 上部アクセントバー
    draw.rectangle([80, 220, 1000, 232], fill=(56, 189, 248))

    font_page = ImageFont.truetype(FONT_PATH, 42)
    font_title = ImageFont.truetype(FONT_PATH, 72)
    font_sub = ImageFont.truetype(FONT_PATH, 58)

    # ページ番号
    draw.text((80, 150), f"POINT {index + 1} / {total}", font=font_page, fill=(148, 163, 184))

    # タイトル描画（自動折り返し）
    wrapped_title = "\n".join(textwrap.wrap(title, width=13))
    draw.multiline_text((80, 300), wrapped_title, font=font_title, fill=(255, 255, 255), spacing=24)

    # テロップ背景ボックス
    box_top = 1150
    draw.rounded_rectangle([60, box_top, 1020, 1520], radius=30, fill=(30, 41, 59), outline=(56, 189, 248), width=4)

    # 字幕テキスト描画（中央揃え風）
    wrapped_sub = "\n".join(textwrap.wrap(subtitle, width=15))
    draw.multiline_text((110, box_top + 60), wrapped_sub, font=font_sub, fill=(248, 250, 252), spacing=22)

    img.save(output_path)

async def main():
    topic = os.environ.get("VIDEO_TOPIC", "知らないと損する睡眠の豆知識")
    print(f"テーマ: {topic}")

    scenes = generate_script(topic)
    clips = []

    for i, scene in enumerate(scenes):
        audio_file = f"audio_{i}.mp3"
        image_file = f"slide_{i}.png"

        await generate_audio(scene["narration"], audio_file)
        create_slide_image(i, len(scenes), scene["title"], scene["subtitle"], image_file)

        audio_clip = AudioFileClip(audio_file)
        # 音声の長さに少し余白(0.3秒)を足す
        duration = audio_clip.duration + 0.3
        image_clip = ImageClip(image_file).with_duration(duration).with_audio(audio_clip)
        clips.append(image_clip)

    final_video = concatenate_videoclips(clips, method="compose")
    final_video.write_videofile(
        "output_short.mp4",
        fps=30,
        codec="libx264",
        audio_codec="aac",
        preset="fast"
    )

if __name__ == "__main__":
    asyncio.run(main())
