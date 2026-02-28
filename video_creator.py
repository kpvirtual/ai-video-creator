"""
video_creator.py — Generates a video from the script.

Pipeline:
  1. Parse script into sections
  2. Generate TTS audio per section using edge-tts (free, Microsoft Neural voices)
  3. Create slide images per section using Pillow
  4. Combine audio + image into video clips with moviepy
  5. Concatenate all clips → final MP4

Requirements:
  pip install edge-tts moviepy pillow
"""

import asyncio
import os
import re
import textwrap
from pathlib import Path
from typing import Optional

# ── Configuration ─────────────────────────────────────────────────────────────
OUTPUT_DIR = Path(__file__).parent / "output"
FONT_COLOR = (255, 255, 255)          # White text
BG_GRADIENT_TOP = (10, 10, 30)        # Dark navy
BG_GRADIENT_BOTTOM = (5, 20, 60)      # Deep blue
ACCENT_COLOR = (100, 180, 255)        # Light blue accent
SLIDE_SIZE = (1920, 1080)             # Full HD
TTS_VOICE = "en-US-AndrewNeural"      # Microsoft Neural Voice (male)
TTS_VOICE_ALT = "en-US-JennyNeural"  # Female alternative

# Section emoji → icon label map for slides
SECTION_ICONS = {
    "HOOK": "🎬",
    "INTRO": "👋",
    "SEGMENT": "📰",
    "BIG PICTURE": "🔮",
    "OUTRO": "👊",
}


# ── Script Parser ─────────────────────────────────────────────────────────────
def parse_script_sections(script: str) -> list[dict]:
    """
    Parse ## heading-based script into sections.

    Returns:
        List of {heading, content, icon} dicts.
    """
    sections = []
    pattern = re.compile(r"^##\s+(.+)$", re.MULTILINE)
    matches = list(pattern.finditer(script))

    for i, match in enumerate(matches):
        heading = match.group(1).strip()
        start = match.end()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(script)
        content = script[start:end].strip()

        # Clean delivery markers for TTS
        tts_text = re.sub(r"\[PAUSE\]", ". ", content)
        tts_text = re.sub(r"\[TEXT:[^\]]*\]", "", tts_text)
        tts_text = re.sub(r"\(.*?\)", "", tts_text)           # Remove b-roll cues
        tts_text = re.sub(r"#{1,6}\s*", "", tts_text)
        tts_text = re.sub(r"\*+", "", tts_text)
        tts_text = re.sub(r"\s+", " ", tts_text).strip()

        icon = "🎙️"
        for key, emj in SECTION_ICONS.items():
            if key in heading.upper():
                icon = emj
                break

        sections.append({
            "heading": heading,
            "content": content,
            "tts_text": tts_text,
            "icon": icon,
        })

    return sections if sections else [{"heading": "Script", "content": script, "tts_text": script, "icon": "🎙️"}]


# ── TTS Generation (edge-tts) ─────────────────────────────────────────────────
async def _generate_tts_async(text: str, output_path: str, voice: str = TTS_VOICE) -> None:
    """Generate TTS audio using edge-tts."""
    import edge_tts
    communicate = edge_tts.Communicate(text, voice)
    await communicate.save(output_path)


def generate_tts(text: str, output_path: str, voice: str = TTS_VOICE) -> str:
    """Sync wrapper for async TTS generation."""
    try:
        asyncio.run(_generate_tts_async(text, output_path, voice))
        return output_path
    except Exception as e:
        print(f"[TTS] Error: {e}")
        return ""


# ── Slide Image Generation (Pillow) ──────────────────────────────────────────
def _make_gradient_bg(draw, width: int, height: int) -> None:
    """Draw a vertical gradient background."""
    from PIL import ImageDraw
    for y in range(height):
        t = y / height
        r = int(BG_GRADIENT_TOP[0] * (1 - t) + BG_GRADIENT_BOTTOM[0] * t)
        g = int(BG_GRADIENT_TOP[1] * (1 - t) + BG_GRADIENT_BOTTOM[1] * t)
        b = int(BG_GRADIENT_TOP[2] * (1 - t) + BG_GRADIENT_BOTTOM[2] * t)
        draw.line([(0, y), (width, y)], fill=(r, g, b))


def create_slide_image(
    heading: str,
    content: str,
    icon: str,
    output_path: str,
    section_num: int = 1,
    total_sections: int = 1,
) -> str:
    """
    Generate a 1920x1080 slide image for a script section.

    Returns the output path.
    """
    try:
        from PIL import Image, ImageDraw, ImageFont
        import urllib.request

        img = Image.new("RGB", SLIDE_SIZE, BG_GRADIENT_TOP)
        draw = ImageDraw.Draw(img)

        # Gradient background
        _make_gradient_bg(draw, *SLIDE_SIZE)

        # Decorative top bar
        draw.rectangle([(0, 0), (SLIDE_SIZE[0], 8)], fill=ACCENT_COLOR)

        # Section progress dots
        dot_r = 8
        dot_spacing = 24
        total_width = total_sections * dot_spacing
        start_x = (SLIDE_SIZE[0] - total_width) // 2
        for i in range(total_sections):
            cx = start_x + i * dot_spacing + dot_r
            cy = 30
            color = ACCENT_COLOR if i == section_num - 1 else (60, 80, 120)
            draw.ellipse([(cx - dot_r, cy - dot_r), (cx + dot_r, cy + dot_r)], fill=color)

        # Try to load a font, fallback to default
        try:
            title_font = ImageFont.truetype("arial.ttf", 72)
            body_font = ImageFont.truetype("arial.ttf", 36)
            small_font = ImageFont.truetype("arial.ttf", 28)
        except Exception:
            title_font = ImageFont.load_default()
            body_font = title_font
            small_font = title_font

        # Heading (icon + text)
        heading_display = f"{icon}  {heading}"
        draw.text((80, 120), heading_display, font=title_font, fill=ACCENT_COLOR)

        # Underline
        draw.rectangle([(80, 210), (SLIDE_SIZE[0] - 80, 216)], fill=(*ACCENT_COLOR, 80))

        # Content preview (first ~200 chars, word-wrapped)
        preview = re.sub(r"\[.*?\]|\(.*?\)|\*+|#{1,6}\s*", "", content)[:280].strip()
        wrapped = textwrap.wrap(preview, width=70)
        y_text = 280
        for line in wrapped[:8]:
            draw.text((80, y_text), line, font=body_font, fill=FONT_COLOR)
            y_text += 52

        # Bottom bar with channel branding
        draw.rectangle([(0, SLIDE_SIZE[1] - 70), (SLIDE_SIZE[0], SLIDE_SIZE[1])], fill=(5, 10, 30))
        draw.text((80, SLIDE_SIZE[1] - 50), "AI Tech Weekly  •  Subscribe for more", font=small_font, fill=ACCENT_COLOR)

        img.save(output_path, "PNG")
        return output_path
    except ImportError:
        print("[Slides] Pillow not installed. pip install Pillow")
        return ""
    except Exception as e:
        print(f"[Slides] Error creating slide: {e}")
        return ""


# ── Thumbnail Generator ───────────────────────────────────────────────────────
def create_thumbnail(
    title: str,
    thumbnail_text: str,
    companies: list[str],
    output_path: str,
) -> str:
    """Generate a YouTube-style thumbnail."""
    try:
        from PIL import Image, ImageDraw, ImageFont

        img = Image.new("RGB", (1280, 720), (10, 10, 30))
        draw = ImageDraw.Draw(img)
        _make_gradient_bg(draw, 1280, 720)

        # Bold accent strip
        draw.rectangle([(0, 0), (1280, 12)], fill=(255, 80, 0))
        draw.rectangle([(0, 708), (1280, 720)], fill=(255, 80, 0))

        try:
            big_font = ImageFont.truetype("arialbd.ttf", 90)
            med_font = ImageFont.truetype("arial.ttf", 45)
            sm_font = ImageFont.truetype("arial.ttf", 32)
        except Exception:
            big_font = ImageFont.load_default()
            med_font = big_font
            sm_font = big_font

        # Main text
        lines = textwrap.wrap(thumbnail_text.upper(), width=18)
        y = 100
        for line in lines[:3]:
            draw.text((60, y), line, font=big_font, fill=(255, 230, 0))
            y += 110

        # Company badges
        badge_y = y + 30
        x = 60
        for comp in companies[:4]:
            short = comp.split("/")[0].strip()[:10]
            badge_w = len(short) * 22 + 30
            draw.rectangle([(x, badge_y), (x + badge_w, badge_y + 52)], fill=ACCENT_COLOR)
            draw.text((x + 10, badge_y + 8), short, font=sm_font, fill=(10, 10, 30))
            x += badge_w + 16

        img.save(output_path, "JPEG", quality=95)
        return output_path
    except Exception as e:
        print(f"[Thumbnail] Error: {e}")
        return ""


# ── Video Assembly ─────────────────────────────────────────────────────────────
def create_video(
    sections: list[dict],
    output_path: str,
    voice: str = TTS_VOICE,
    progress_callback=None,
) -> str:
    """
    Assemble a full video from script sections.

    Pipeline per section:
      slide image → TTS audio → ImageClip + AudioFileClip → concatenate

    Returns:
        Path to final MP4 file, or "" on failure.
    """
    try:
        from moviepy.editor import ImageClip, AudioFileClip, concatenate_videoclips
    except ImportError:
        print("[Video] moviepy not installed. pip install moviepy")
        return ""

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    clips = []
    total = len(sections)

    for i, section in enumerate(sections):
        step = i + 1
        if progress_callback:
            progress_callback(step, total, f"Processing: {section['heading']}")
        else:
            print(f"  [{step}/{total}] {section['heading']}")

        # 1. Generate slide image
        slide_path = str(OUTPUT_DIR / f"slide_{i:02d}.png")
        img_ok = create_slide_image(
            heading=section["heading"],
            content=section["content"],
            icon=section["icon"],
            output_path=slide_path,
            section_num=step,
            total_sections=total,
        )

        # 2. Generate TTS audio
        tts_path = str(OUTPUT_DIR / f"tts_{i:02d}.mp3")
        tts_text = section["tts_text"]
        if not tts_text.strip():
            tts_text = section["heading"]
        audio_ok = generate_tts(tts_text, tts_path, voice)

        if not img_ok or not audio_ok or not os.path.exists(tts_path):
            print(f"  [Video] Skipping section {step} — missing slide or audio")
            continue

        try:
            audio_clip = AudioFileClip(tts_path)
            duration = audio_clip.duration

            image_clip = (
                ImageClip(slide_path)
                .set_duration(duration)
                .set_audio(audio_clip)
            )
            clips.append(image_clip)
        except Exception as e:
            print(f"  [Video] Error building clip for section {step}: {e}")
            continue

    if not clips:
        print("[Video] No clips were generated.")
        return ""

    print(f"  [Video] Concatenating {len(clips)} clips …")
    try:
        final = concatenate_videoclips(clips, method="compose")
        final.write_videofile(
            output_path,
            fps=24,
            codec="libx264",
            audio_codec="aac",
            logger=None,
        )
        print(f"  [Video] Saved to: {output_path}")
        return output_path
    except Exception as e:
        print(f"  [Video] Error writing final video: {e}")
        return ""


# ── Cleanup ───────────────────────────────────────────────────────────────────
def cleanup_temp_files() -> None:
    """Remove intermediate slide/audio files."""
    for pattern in ["slide_*.png", "tts_*.mp3"]:
        for f in OUTPUT_DIR.glob(pattern):
            try:
                f.unlink()
            except Exception:
                pass


# ── Standalone test ───────────────────────────────────────────────────────────
if __name__ == "__main__":
    test_script = """
## 🎬 HOOK (0:00 - 0:30)
[PAUSE] OpenAI just dropped something massive. [PAUSE] And you probably missed it.

## 👋 INTRO (0:30 - 1:00)
Hey everyone, welcome back. Today we're covering the biggest AI stories of the week.

## 📰 SEGMENT 1 — OpenAI / GPT (1:00 - 3:00)
OpenAI has released GPT-5 with vision capabilities that blow the competition away.
"""
    sections = parse_script_sections(test_script)
    print(f"Parsed {len(sections)} sections")
    for s in sections:
        print(f"  → {s['heading']}")
