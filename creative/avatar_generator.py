"""UGC Avatar Video Generator (Multi-scene Ken Burns motion + synced captions or Cloud Fal adapter)."""
import uuid
from pathlib import Path
from typing import Dict, Any, Optional
from config.settings import settings
from creative.video_editor import video_editor
from creative.motion_video import build_motion_ugc_video

class AvatarGenerator:
    @staticmethod
    def generate_avatar_video(
        script: Dict[str, Any],
        audio_info: Dict[str, Any],
        creator_image_path: Optional[str] = None,
        bgm_style: str = "upbeat_lofi",
        scene_plan: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Produces a dynamic multi-scene 9:16 UGC video with Ken Burns motion, burned-in captions, and waveform."""
        audio_path = audio_info["file_path"]
        video_id = uuid.uuid4().hex[:8]
        headline = script.get("headline") or "Watch How Fast This Works"
        spoken_text = (audio_info.get("cleaned_text") or script.get("full_spoken_script") or "").strip()

        # If Fal.ai API key is present, invoke Fal.ai lip-sync (LatentSync / SadTalker)
        if settings.FAL_KEY and creator_image_path:
            try:
                return AvatarGenerator._call_fal_avatar(creator_image_path, audio_path, video_id)
            except Exception as e:
                print(f"[AvatarGenerator] Fal cloud lip-sync failed: {e}. Falling back to local motion engine...")

        final_video_path = build_motion_ugc_video(
            ffmpeg_bin=video_editor.get_ffmpeg_binary(),
            video_id=video_id,
            audio_path=audio_path,
            headline=headline,
            spoken_script=spoken_text,
            out_path=settings.OUTPUT_DIR / "video" / f"ugc_final_{video_id}.mp4",
            portrait_path=creator_image_path,
            word_timestamps=audio_info.get("word_timestamps"),
            bgm_style=bgm_style,
            scene_plan=scene_plan,
            scene_queries=script.get("scene_queries")
        )

        return {
            "video_id": video_id,
            "creator_image": creator_image_path or str(settings.OUTPUT_DIR / "images" / "ugc_creator_bg.png"),
            "audio_path": audio_path,
            "video_path": final_video_path
        }

    @staticmethod
    def _call_fal_avatar(image_path: str, audio_path: str, video_id: str) -> Dict[str, Any]:
        """Submits portrait image + Edge-TTS audio to Fal.ai lip-sync endpoint when FAL_KEY is set."""
        import base64, requests
        headers = {"Authorization": f"Key {settings.FAL_KEY}", "Content-Type": "application/json"}
        img_b64 = base64.b64encode(Path(image_path).read_bytes()).decode("ascii")
        aud_b64 = base64.b64encode(Path(audio_path).read_bytes()).decode("ascii")
        payload = {
            "source_image_url": f"data:image/jpeg;base64,{img_b64}",
            "driven_audio_url": f"data:audio/mpeg;base64,{aud_b64}",
        }
        resp = requests.post("https://fal.run/fal-ai/sadtalker", json=payload, headers=headers, timeout=180)
        resp.raise_for_status()
        video_url = resp.json().get("video", {}).get("url")
        if not video_url:
            raise RuntimeError("Fal.ai response missing video.url")
        out_path = settings.OUTPUT_DIR / "video" / f"ugc_lipsync_{video_id}.mp4"
        out_path.write_bytes(requests.get(video_url, timeout=120).content)
        return {"video_id": video_id, "creator_image": image_path, "audio_path": audio_path, "video_path": str(out_path)}

avatar_generator = AvatarGenerator()

