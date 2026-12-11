"""Reels & Short Video Maker: builds vertical/square videos from images with background sound."""
import subprocess
import uuid
from pathlib import Path
from typing import List, Dict, Any, Optional
from PIL import Image, ImageDraw
from config.settings import settings
from creative.video_editor import video_editor
from creative.static_generator import StaticAdGenerator
from creative.motion_video import _ensure_soft_bgm
from warehouse.repository import repo

BGM_PRESETS: Dict[str, str] = {
    "upbeat_lofi": "Upbeat Lo-Fi Beat (Built-in)",
    "tech_pulse": "Tech Pulse Synth (Built-in)",
    "warm_pad": "Warm Ambient Pad (Built-in)",
}


def list_reel_assets() -> Dict[str, List[str]]:
    """Lists available images (excluding temp scene frames) and audio files for the Reels Maker."""
    imgs = sorted(
        [p.name for p in (settings.OUTPUT_DIR / "images").glob("*")
         if p.suffix.lower() in (".jpg", ".jpeg", ".png") and not p.name.startswith("scene_") and not p.name.startswith("_")],
        key=lambda n: (settings.OUTPUT_DIR / "images" / n).stat().st_mtime,
        reverse=True,
    )
    auds = sorted(
        [p.name for p in (settings.OUTPUT_DIR / "audio").glob("*.mp3") if not p.name.startswith("_")],
        key=lambda n: (settings.OUTPUT_DIR / "audio" / n).stat().st_mtime,
        reverse=True,
    )
    return {"images": imgs[:24], "audios": auds[:20], "bgm_presets": BGM_PRESETS}


def _prepare_slide(src_path: Path, dst_path: Path, width: int, height: int, title: str = "") -> Path:
    """Fits source image cleanly onto a dark-slate canvas with optional headline overlay."""
    canvas = Image.new("RGB", (width, height), (15, 23, 42))
    pic = Image.open(src_path).convert("RGB")
    scale = min(width / pic.width, height / pic.height)
    nw, nh = max(1, int(pic.width * scale)), max(1, int(pic.height * scale))
    resized = pic.resize((nw, nh), Image.Resampling.LANCZOS)
    canvas.paste(resized, ((width - nw) // 2, (height - nh) // 2))

    if title.strip():
        draw = ImageDraw.Draw(canvas)
        font = StaticAdGenerator._load_font(36, bold=True)
        lines = StaticAdGenerator._wrap_text(title.strip(), max_chars=26, max_lines=2)
        banner_h = 34 + len(lines) * 44
        draw.rectangle([0, 0, width, banner_h], fill=(15, 23, 42))
        y = 18
        for line in lines:
            tw = draw.textlength(line, font=font)
            draw.text(((width - tw) / 2, y), line, font=font, fill=(248, 250, 252))
            y += 44

    canvas.save(str(dst_path), quality=94)
    return dst_path


def create_reel_from_images(
    image_names_or_paths: List[str],
    sound_choice: str = "upbeat_lofi",
    title_overlay: str = "",
    sec_per_image: float = 2.5,
    aspect_ratio: str = "9:16",
    bgm_volume: float = 0.65,
    brand_name: str = "Cursor",
) -> Dict[str, Any]:
    """Combines 1+ images with Ken Burns motion + background sound into a playable MP4 reel."""
    if not image_names_or_paths:
        raise ValueError("Select or upload at least 1 image to create a Reel.")

    ff = video_editor.get_ffmpeg_binary()
    reel_id = uuid.uuid4().hex[:8]
    w, h = (720, 720) if aspect_ratio == "1:1" else (720, 1280)
    fps = 15
    slide_dur = max(float(sec_per_image), 1.0)
    total_dur = slide_dur * len(image_names_or_paths)

    slides: List[Path] = []
    for idx, item in enumerate(image_names_or_paths[:8]):
        cand = Path(item)
        if not cand.exists():
            cand = settings.OUTPUT_DIR / "images" / item
        if not cand.exists():
            raise FileNotFoundError(f"Image not found: {item}")
        out_slide = settings.OUTPUT_DIR / "images" / f"scene_reel_{reel_id}_{idx}.jpg"
        slides.append(_prepare_slide(cand, out_slide, w, h, title=title_overlay if idx == 0 else ""))

    # Resolve background sound (built-in preset or existing/uploaded mp3)
    if sound_choice in BGM_PRESETS:
        audio_path = _ensure_soft_bgm(
            ff, settings.OUTPUT_DIR / "audio" / f"bgm_{sound_choice}.mp3", sound_choice, max(total_dur + 2.0, 20.0)
        )
    else:
        cand_a = Path(sound_choice)
        if not cand_a.exists():
            cand_a = settings.OUTPUT_DIR / "audio" / sound_choice
        if not cand_a.exists():
            raise FileNotFoundError(f"Background sound not found: {sound_choice}")
        audio_path = cand_a

    frames_per_slide = max(int(slide_dur * fps), 15)
    inputs: List[str] = []
    v_filters: List[str] = []
    v_labels: List[str] = []
    for idx, sp in enumerate(slides):
        inputs.extend(["-i", str(sp)])
        zoom_expr = "min(zoom+0.0015,1.12)" if idx % 2 == 0 else "if(lte(zoom,1.0),1.0,max(1.10-0.0015*on,1.0))"
        v_filters.append(
            f"[{idx}:v]scale={int(w*1.1)}:{int(h*1.1)},zoompan=z='{zoom_expr}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':"
            f"d={frames_per_slide}:s={w}x{h}:fps={fps},setsar=1[v{idx}]"
        )
        v_labels.append(f"[v{idx}]")

    a_idx = len(slides)
    inputs.extend(["-stream_loop", "-1", "-i", str(audio_path)])
    fade_out_st = max(total_dur - 0.8, 0.5)
    filter_complex = (
        ";".join(v_filters)
        + f";{''.join(v_labels)}concat=n={len(slides)}:v=1:a=0,format=yuv420p[vcat];"
        + f"[vcat]drawbox=x=0:y=0:w='iw*min(1,t/{total_dur:.2f})':h=6:color=0x38bdf8@0.9:t=fill,format=yuv420p[vout];"
        + f"[{a_idx}:a]volume={max(0.05, min(float(bgm_volume), 1.5)):.2f},afade=t=in:st=0:d=0.5,afade=t=out:st={fade_out_st:.2f}:d=0.8[aout]"
    )

    out_mp4 = settings.OUTPUT_DIR / "video" / f"reel_{reel_id}.mp4"
    cmd = [
        ff, "-y", *inputs,
        "-filter_complex", filter_complex,
        "-map", "[vout]", "-map", "[aout]",
        "-t", f"{total_dur:.2f}",
        "-c:v", "libx264", "-preset", "ultrafast", "-profile:v", "main", "-level", "3.1",
        "-threads", "1", "-pix_fmt", "yuv420p", "-color_range", "tv",
        "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
        "-c:a", "aac", "-ar", "44100", "-ac", "2", "-b:a", "128k",
        "-movflags", "+faststart", str(out_mp4)
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"Reels Maker FFmpeg failed ({proc.returncode}): {proc.stderr[-600:]}")

    cr_id = repo.save_creative(
        brand_name=brand_name,
        brand_url="",
        creative_type="reel_video",
        headline=title_overlay or f"Reel ({len(slides)} slides)",
        body_copy=f"Images: {', '.join(Path(x).name for x in image_names_or_paths[:4])} | Sound: {sound_choice}",
        angle_type=f"Reel {aspect_ratio}",
        file_path=str(out_mp4),
        prompt_used=f"{len(slides)} slides @ {slide_dur}s",
        quality_score=9.0,
        status="approved",
    )
    return {
        "creative_id": cr_id,
        "video_path": str(out_mp4),
        "duration_s": round(total_dur, 1),
        "slide_count": len(slides),
        "sound": sound_choice,
    }
