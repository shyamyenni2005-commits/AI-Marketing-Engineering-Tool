"""Dynamic multi-scene Ken Burns motion video builder with word-synced captions, lip-activity pulse, and waveform."""
import math
import subprocess
from pathlib import Path
from typing import Dict, Any, List, Optional
from PIL import Image, ImageDraw
from config.settings import settings
from creative.static_generator import StaticAdGenerator
from creative.scene_fetcher import fetch_topic_scene_images


def get_audio_duration(ffmpeg_bin: str, audio_path: str) -> float:
    """Extracts audio duration in seconds from FFmpeg stderr."""
    import re
    proc = subprocess.run([ffmpeg_bin, "-i", str(audio_path)], capture_output=True, text=True)
    m = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", proc.stderr)
    if not m:
        return 15.0
    return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))


def _ensure_soft_bgm(ffmpeg_bin: str, out_path: Path, style: str = "upbeat_lofi", duration_s: float = 45.0) -> Path:
    """Synthesizes a clean, royalty-free ambient background music bed locally via FFmpeg."""
    if out_path.exists() and out_path.stat().st_size > 10_000:
        return out_path
    out_path.parent.mkdir(parents=True, exist_ok=True)
    # Warm harmonic chord bed using pure FFmpeg sine synthesis + gentle lowpass
    if style == "tech_pulse":
        expr = "0.18*sin(2*PI*110*t)*(0.6+0.4*sin(2*PI*4*t))+0.12*sin(2*PI*220*t)+0.08*sin(2*PI*330*t)"
    elif style == "warm_pad":
        expr = "0.18*sin(2*PI*130.81*t)+0.14*sin(2*PI*196.00*t)+0.10*sin(2*PI*261.63*t)"
    else:
        expr = "0.16*sin(2*PI*146.83*t)+0.12*sin(2*PI*220.00*t)+0.10*sin(2*PI*293.66*t)*(0.7+0.3*sin(2*PI*2*t))"
    cmd = [
        ffmpeg_bin, "-y",
        "-f", "lavfi", "-i", f"aevalsrc='{expr}':s=44100:d={duration_s}",
        "-af", "lowpass=f=900,afade=t=in:st=0:d=1.5",
        "-c:a", "libmp3lame", "-b:a", "128k",
        str(out_path)
    ]
    subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
    return out_path


def _build_scene_image(
    out_path: Path,
    width: int,
    height: int,
    bg_rgb_top: tuple,
    bg_rgb_bot: tuple,
    accent: tuple,
    badge: str,
    title: str,
    subtitle: str,
    portrait_path: Optional[Path] = None,
    is_cta: bool = False
) -> Path:
    """Renders a crisp 720x1280 scene frame (gradient or portrait-backed with dark scrim)."""
    img = Image.new("RGB", (width, height), bg_rgb_top)
    draw = ImageDraw.Draw(img)

    if portrait_path and portrait_path.exists():
        pic = Image.open(portrait_path).convert("RGB")
        src_r, dst_r = pic.width / pic.height, width / height
        if src_r > dst_r:
            new_w = int(pic.height * dst_r)
            left = (pic.width - new_w) // 2
            pic = pic.crop((left, 0, left + new_w, pic.height))
        else:
            new_h = int(pic.width / dst_r)
            top = (pic.height - new_h) // 2
            pic = pic.crop((0, top, pic.width, top + new_h))
        img = pic.resize((width, height), Image.Resampling.LANCZOS)
        scrim = Image.new("RGBA", (width, height), (0, 0, 0, 0))
        sd = ImageDraw.Draw(scrim)
        for y in range(height):
            alpha = int(175 * (1 - y / 260)) if y < 260 else (int(215 * ((y - (height - 520)) / 520)) if y > height - 520 else 0)
            if alpha:
                sd.line([(0, y), (width, y)], fill=(8, 15, 32, alpha))
        img = Image.alpha_composite(img.convert("RGBA"), scrim).convert("RGB")
        draw = ImageDraw.Draw(img)
    else:
        for y in range(height):
            t = y / max(height - 1, 1)
            r = int(bg_rgb_top[0] * (1 - t) + bg_rgb_bot[0] * t)
            g = int(bg_rgb_top[1] * (1 - t) + bg_rgb_bot[1] * t)
            b = int(bg_rgb_top[2] * (1 - t) + bg_rgb_bot[2] * t)
            draw.line([(0, y), (width, y)], fill=(r, g, b))
        draw.ellipse([width - 320, -140, width + 180, 360], outline=accent, width=4)
        draw.ellipse([-160, height - 420, 300, height + 40], outline=accent, width=3)

    badge_font = StaticAdGenerator._load_font(26, bold=True)
    title_font = StaticAdGenerator._load_font(54, bold=True)
    sub_font = StaticAdGenerator._load_font(30, bold=False)
    cta_font = StaticAdGenerator._load_font(36, bold=True)

    bw = max(int(draw.textlength(badge, font=badge_font)) + 52, 180)
    draw.rounded_rectangle([48, 56, 48 + bw, 110], radius=16, fill=accent)
    draw.text((74, 68), badge, font=badge_font, fill=(255, 255, 255))

    if portrait_path and portrait_path.exists():
        ty = 138
        for line in StaticAdGenerator._wrap_text(title, max_chars=24, max_lines=2):
            draw.text((50, ty), line, font=title_font, fill=(255, 255, 255))
            ty += 64
    else:
        ty = 250
        for line in StaticAdGenerator._wrap_text(title, max_chars=21, max_lines=4):
            draw.text((52, ty), line, font=title_font, fill=(248, 250, 252))
            ty += 66
        ty += 24
        for line in StaticAdGenerator._wrap_text(subtitle, max_chars=32, max_lines=5):
            draw.text((52, ty), line, font=sub_font, fill=(203, 213, 225))
            ty += 42

    if is_cta:
        cta_txt = "TRY FREE NOW →"
        cw = max(int(draw.textlength(cta_txt, font=cta_font)) + 84, 340)
        cx = (width - cw) // 2
        cy = height - 420
        draw.rounded_rectangle([cx, cy, cx + cw, cy + 92], radius=24, fill=accent)
        draw.text((cx + 42, cy + 25), cta_txt, font=cta_font, fill=(255, 255, 255))

    img.save(str(out_path), quality=94)
    return out_path


def _write_synced_srt(
    spoken_text: str,
    duration_s: float,
    srt_path: Path,
    word_timestamps: Optional[List[Dict[str, Any]]] = None,
    words_per_chunk: int = 4
) -> None:
    """Creates exact word-timestamp-synced SRT captions when Edge-TTS boundaries exist, else even-timed chunks."""
    def fmt(t: float) -> str:
        t = max(0.0, t)
        h, m = int(t // 3600), int((t % 3600) // 60)
        s, ms = int(t % 60), int((t - int(t)) * 1000)
        return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"

    lines = []
    if word_timestamps and len(word_timestamps) >= 2:
        for idx, i in enumerate(range(0, len(word_timestamps), words_per_chunk), 1):
            group = word_timestamps[i:i + words_per_chunk]
            start_s = group[0]["offset_ms"] / 1000.0
            end_s = (group[-1]["offset_ms"] + max(group[-1].get("duration_ms", 250), 220)) / 1000.0
            text = " ".join(w["text"] for w in group)
            lines.append(f"{idx}\n{fmt(start_s)} --> {fmt(min(end_s, duration_s))}\n{text}\n")
    else:
        words = (spoken_text or "Watch how fast this works").split()
        chunks = [" ".join(words[i:i + words_per_chunk]) for i in range(0, len(words), words_per_chunk)] or ["Watch this"]
        seg = max(duration_s / len(chunks), 0.6)
        for idx, text in enumerate(chunks, 1):
            lines.append(f"{idx}\n{fmt((idx - 1) * seg)} --> {fmt(min(idx * seg, duration_s))}\n{text}\n")
    srt_path.write_text("\n".join(lines), encoding="utf-8")


def build_motion_ugc_video(
    ffmpeg_bin: str,
    video_id: str,
    audio_path: str,
    headline: str,
    spoken_script: str,
    out_path: Path,
    portrait_path: Optional[str] = None,
    word_timestamps: Optional[List[Dict[str, Any]]] = None,
    add_bgm: bool = True,
    bgm_style: str = "upbeat_lofi",
    scene_plan: Optional[Dict[str, Any]] = None,
    scene_queries: Optional[List[str]] = None
) -> str:
    """Builds an eye-catching 3-scene motion UGC MP4 with topic-matched images, synced captions & BGM."""
    w, h, fps = 720, 1280, 15
    duration = max(get_audio_duration(ffmpeg_bin, audio_path), 6.0)
    d1, d2 = max(duration * 0.36, 2.2), max(duration * 0.40, 2.5)
    d3 = max(duration - d1 - d2, 2.0)

    plan = scene_plan or {}
    accent = tuple(plan.get("accent_rgb", (37, 99, 235)))
    s2_top = tuple(plan.get("s2_top", (10, 25, 47)))
    s2_bot = tuple(plan.get("s2_bot", (17, 94, 89)))
    s3_top = tuple(plan.get("s3_top", (17, 24, 39)))
    s3_bot = tuple(plan.get("s3_bot", (55, 48, 163)))

    queries = scene_queries or [headline or "modern lifestyle", f"{headline} product", f"{headline} happy customer"]
    fetched_imgs = fetch_topic_scene_images(queries, video_id)

    portrait = Path(portrait_path) if portrait_path and Path(portrait_path).exists() else None
    default_portrait = settings.OUTPUT_DIR / "images" / "ugc_creator_bg.png"
    s1_img = fetched_imgs[0] or portrait or (default_portrait if default_portrait.exists() else None)
    s2_img = fetched_imgs[1]
    s3_img = fetched_imgs[2]

    s1 = _build_scene_image(
        settings.OUTPUT_DIR / "images" / f"scene_{video_id}_1.jpg", w, h,
        (15, 23, 42), (30, 58, 138), accent,
        plan.get("s1_badge", "UGC VIDEO AD"), headline or "Watch This", spoken_script[:160],
        portrait_path=s1_img, is_cta=False
    )
    s2 = _build_scene_image(
        settings.OUTPUT_DIR / "images" / f"scene_{video_id}_2.jpg", w, h,
        s2_top, s2_bot, accent,
        plan.get("s2_badge", "HOW IT WORKS"),
        plan.get("s2_title", "See It In Action"),
        plan.get("s2_subtitle", "Built to deliver faster results every day."),
        portrait_path=s2_img, is_cta=False
    )
    s3 = _build_scene_image(
        settings.OUTPUT_DIR / "images" / f"scene_{video_id}_3.jpg", w, h,
        s3_top, s3_bot, accent,
        plan.get("s3_badge", "GET STARTED"),
        plan.get("s3_title", "Try It Free Today"),
        plan.get("s3_subtitle", "Click below to get started immediately."),
        portrait_path=s3_img, is_cta=True
    )

    srt_path = settings.OUTPUT_DIR / "video" / f"captions_{video_id}.srt"
    _write_synced_srt(spoken_script, duration, srt_path, word_timestamps=word_timestamps)
    srt_ff = str(srt_path).replace("\\", "/").replace(":", "\\:")

    use_bgm = add_bgm and bgm_style != "none"
    chosen_bgm = bgm_style if bgm_style in ("upbeat_lofi", "tech_pulse", "warm_pad") else "upbeat_lofi"
    bgm_path = _ensure_soft_bgm(ffmpeg_bin, settings.OUTPUT_DIR / "audio" / f"bgm_{chosen_bgm}.mp3", chosen_bgm, duration + 2.0) if use_bgm else None

    f1, f2, f3 = int(d1 * fps), int(d2 * fps), int(d3 * fps)
    # Smooth Ken Burns + top progress bar + voice-synced lip/speaking waveform + synced word captions
    filter_parts = [
        f"[0:v]scale=792:1408,zoompan=z='min(zoom+0.0014,1.12)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={f1}:s={w}x{h}:fps={fps},setsar=1[v0]",
        f"[1:v]scale=792:1408,zoompan=z='1.06':x='(iw-iw/zoom)*on/{max(f2,1)}':y='ih/2-(ih/zoom/2)':d={f2}:s={w}x{h}:fps={fps},setsar=1[v1]",
        f"[2:v]scale=792:1408,zoompan=z='if(lte(zoom,1.0),1.0,max(1.08-0.0012*on,1.0))':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={f3}:s={w}x{h}:fps={fps},setsar=1[v2]",
        "[v0][v1][v2]concat=n=3:v=1:a=0,format=yuv420p[cat]",
        f"[cat]drawbox=x=0:y=0:w='iw*min(1,t/{duration:.2f})':h=8:color=0x38bdf8@0.95:t=fill[prog]",
        f"[3:a]showwaves=s=600x92:mode=cline:colors=0x38bdf8:rate={fps}[wave]",
        "[prog][wave]overlay=60:1110:shortest=1[wv]",
        f"[wv]subtitles='{srt_ff}':force_style='FontName=Arial,FontSize=13,Bold=1,PrimaryColour=&H0000FFFF,OutlineColour=&H00000000,BorderStyle=1,Outline=2,Alignment=2,MarginV=48,MarginL=18,MarginR=18',format=yuv420p[vout]",
    ]
    inputs = ["-i", str(s1), "-i", str(s2), "-i", str(s3), "-i", str(audio_path)]
    if bgm_path and bgm_path.exists():
        inputs.extend(["-stream_loop", "-1", "-i", str(bgm_path)])
        filter_parts.append("[3:a]volume=1.0[vo];[4:a]volume=0.14[bgm];[vo][bgm]amix=inputs=2:duration=first:dropout_transition=2[aout]")
        audio_map = "[aout]"
    else:
        audio_map = "3:a"

    cmd = [
        ffmpeg_bin, "-y", *inputs,
        "-filter_complex", ";".join(filter_parts),
        "-map", "[vout]", "-map", audio_map,
        "-c:v", "libx264", "-preset", "ultrafast", "-profile:v", "main", "-level", "3.1",
        "-threads", "1", "-pix_fmt", "yuv420p", "-color_range", "tv",
        "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
        "-c:a", "aac", "-ar", "44100", "-ac", "2", "-b:a", "128k",
        "-movflags", "+faststart", "-shortest", str(out_path)
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"FFmpeg motion render failed ({proc.returncode}): {proc.stderr[-600:]}")
    return str(out_path)
