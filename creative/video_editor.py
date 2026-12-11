"""FFmpeg video post-processing engine (upscaling, blur, audio splicing, captions)."""
import subprocess
from pathlib import Path
from typing import Optional, List, Dict, Any
from config.settings import settings

class FFmpegVideoEditor:
    @staticmethod
    def get_ffmpeg_binary() -> str:
        """Dynamically finds FFmpeg binary from imageio_ffmpeg or system path."""
        try:
            import imageio_ffmpeg
            return imageio_ffmpeg.get_ffmpeg_exe()
        except Exception:
            return "ffmpeg"

    @classmethod
    def create_video_with_audio_and_image(
        cls,
        image_path: str,
        audio_path: str,
        output_filename: str,
        duration: Optional[float] = None
    ) -> str:
        """Combines a creator reference image and audio MP3 into an MP4 video clip."""
        ffmpeg_bin = cls.get_ffmpeg_binary()
        out_path = settings.OUTPUT_DIR / "video" / output_filename
        
        # Compose 720x1280 (9:16) with live synced audio waveform overlay + universal H.264/AAC
        filter_complex = (
            "[0:v]scale=720:1280:force_original_aspect_ratio=decrease,"
            "pad=720:1280:(ow-iw)/2:(oh-ih)/2:color=0x0f172a,format=yuv420p[bg];"
            "[1:a]showwaves=s=580x110:mode=cline:colors=0x38bdf8:rate=15[wave];"
            "[bg][wave]overlay=70:1010:shortest=1,format=yuv420p[v]"
        )
        cmd = [
            ffmpeg_bin, "-y",
            "-loop", "1",
            "-r", "15",
            "-i", str(image_path),
            "-i", str(audio_path),
            "-filter_complex", filter_complex,
            "-map", "[v]",
            "-map", "1:a",
            "-c:v", "libx264",
            "-preset", "ultrafast",
            "-profile:v", "main",
            "-level", "3.1",
            "-threads", "1",
            "-pix_fmt", "yuv420p",
            "-color_range", "tv",
            "-colorspace", "bt709",
            "-color_primaries", "bt709",
            "-color_trc", "bt709",
            "-c:a", "aac",
            "-ar", "44100",
            "-ac", "2",
            "-b:a", "128k",
            "-movflags", "+faststart",
            "-shortest",
            str(out_path)
        ]
        subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
        return str(out_path)

    @classmethod
    def apply_upscale_and_blur(cls, input_video: str, output_video: str) -> str:
        """Applies subtle sharpen and ensures browser-compatible tv-range bt709 yuv420p MP4."""
        ffmpeg_bin = cls.get_ffmpeg_binary()
        out_path = settings.OUTPUT_DIR / "video" / output_video

        filter_complex = "scale=720:1280:flags=lanczos,unsharp=5:5:0.5:5:5:0.0,format=yuv420p"
        cmd = [
            ffmpeg_bin, "-y",
            "-i", str(input_video),
            "-vf", filter_complex,
            "-c:v", "libx264",
            "-preset", "ultrafast",
            "-profile:v", "main",
            "-level", "3.1",
            "-threads", "1",
            "-pix_fmt", "yuv420p",
            "-color_range", "tv",
            "-colorspace", "bt709",
            "-color_primaries", "bt709",
            "-color_trc", "bt709",
            "-crf", "22",
            "-c:a", "copy",
            "-movflags", "+faststart",
            str(out_path)
        ]
        subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
        return str(out_path)

    @staticmethod
    def generate_srt_captions(word_timestamps: List[Dict[str, Any]], srt_path: Path) -> None:
        """Generates an SRT subtitle file from word boundary timestamps."""
        lines = []
        for i, item in enumerate(word_timestamps, 1):
            start_s = item["offset_ms"] / 1000.0
            end_s = start_s + (item["duration_ms"] / 1000.0)
            
            def fmt_time(t):
                hrs = int(t // 3600)
                mins = int((t % 3600) // 60)
                secs = int(t % 60)
                ms = int((t - int(t)) * 1000)
                return f"{hrs:02d}:{mins:02d}:{secs:02d},{ms:03d}"
            
            lines.append(f"{i}\n{fmt_time(start_s)} --> {fmt_time(end_s)}\n{item['text']}\n")
        
        with open(srt_path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))

video_editor = FFmpegVideoEditor()

