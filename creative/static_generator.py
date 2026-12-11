"""Static ad image generator using local Pillow canvas or optional OpenAI/Fal."""
import uuid
from pathlib import Path
from typing import Dict, Any, Optional
from PIL import Image, ImageDraw, ImageFont
from config.settings import settings

class StaticAdGenerator:
    @staticmethod
    def generate_ad_image(
        concept: Dict[str, Any],
        brand_colors: Optional[list] = None,
        width: int = 1080,
        height: int = 1080,
        output_filename: Optional[str] = None
    ) -> str:
        """Renders an on-brand static direct-response ad image."""
        filename = output_filename or f"ad_{uuid.uuid4().hex[:8]}.jpg"
        out_path = settings.OUTPUT_DIR / "images" / filename

        # 1. Check if user configured paid OpenAI / ChatGPT-Image
        if settings.OPENAI_API_KEY and settings.IMAGE_PROVIDER == "openai":
            try:
                return StaticAdGenerator._call_openai_image(concept, str(out_path))
            except Exception as e:
                print(f"[StaticGenerator] OpenAI API failed: {e}. Using local rendering...")

        # 2. High-performance local Pillow rendering (100% free, zero external API)
        return StaticAdGenerator._render_local_graphic(concept, brand_colors, width, height, out_path)

    @staticmethod
    def _load_font(size: int, bold: bool = False) -> ImageFont.ImageFont:
        """Loads a crisp TrueType font with cross-platform fallback."""
        candidates = (
            [r"C:\Windows\Fonts\arialbd.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"]
            if bold
            else [r"C:\Windows\Fonts\arial.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]
        )
        for path in candidates:
            if Path(path).exists():
                return ImageFont.truetype(path, size)
        try:
            return ImageFont.load_default(size=size)
        except TypeError:
            return ImageFont.load_default()

    @staticmethod
    def _wrap_text(text: str, max_chars: int, max_lines: int) -> list:
        """Wraps text into clean lines capped at max_lines."""
        words = (text or "").split()
        lines, cur = [], []
        for w in words:
            if len(" ".join(cur + [w])) <= max_chars:
                cur.append(w)
            else:
                lines.append(" ".join(cur))
                cur = [w]
        if cur:
            lines.append(" ".join(cur))
        return lines[:max_lines]

    @staticmethod
    def _render_local_graphic(concept: Dict[str, Any], brand_colors: Optional[list], width: int, height: int, out_path: Path) -> str:
        """Generates a crisp, high-contrast social media ad or UGC video frame using Pillow."""
        bg_color = (15, 23, 42)
        card_color = (30, 41, 59)
        inner_card = (17, 24, 39)
        accent_color = (37, 99, 235)
        text_color = (248, 250, 252)
        sub_color = (203, 213, 225)

        if brand_colors and len(brand_colors) > 0:
            hex_c = brand_colors[0].lstrip("#")
            if len(hex_c) == 6:
                accent_color = tuple(int(hex_c[i:i+2], 16) for i in (0, 2, 4))

        img = Image.new("RGB", (width, height), color=bg_color)
        draw = ImageDraw.Draw(img)
        is_vertical = height > width

        margin = 60
        draw.rounded_rectangle([margin, margin, width - margin, height - margin], radius=32, fill=card_color, outline=accent_color, width=5)

        tag_font = StaticAdGenerator._load_font(28, bold=True)
        head_font = StaticAdGenerator._load_font(62 if is_vertical else 54, bold=True)
        body_font = StaticAdGenerator._load_font(36 if is_vertical else 32, bold=False)
        meta_font = StaticAdGenerator._load_font(26, bold=False)
        cta_font = StaticAdGenerator._load_font(34, bold=True)

        # Category / angle badge
        tag_text = (concept.get("angle_type") or "UGC VIDEO AD").upper()
        tag_w = max(int(draw.textlength(tag_text, font=tag_font)) + 56, 220)
        draw.rounded_rectangle([margin + 50, margin + 50, margin + 50 + tag_w, margin + 114], radius=16, fill=accent_color)
        draw.text((margin + 78, margin + 66), tag_text, font=tag_font, fill=(255, 255, 255))

        # Headline
        y_pos = margin + (180 if is_vertical else 170)
        headline = concept.get("headline", "Stop Guessing. Start Growing.")
        for line in StaticAdGenerator._wrap_text(headline, max_chars=24 if is_vertical else 28, max_lines=4):
            draw.text((margin + 50, y_pos), line, font=head_font, fill=text_color)
            y_pos += 76

        # Vertical UGC layout: creator avatar chip + spoken script card
        if is_vertical:
            y_pos += 36
            creator_label = concept.get("creator_demographic", "AI Marketing Creator")[:48]
            draw.ellipse([margin + 50, y_pos, margin + 126, y_pos + 76], fill=accent_color)
            draw.text((margin + 70, y_pos + 20), "AI", font=cta_font, fill=(255, 255, 255))
            draw.text((margin + 150, y_pos + 10), "Featured Creator", font=tag_font, fill=text_color)
            draw.text((margin + 150, y_pos + 44), creator_label, font=meta_font, fill=sub_color)
            y_pos += 116

            body_text = concept.get("subheadline") or concept.get("spoken_script") or ""
            if body_text:
                box_bottom = min(y_pos + 600, height - margin - 340)
                draw.rounded_rectangle([margin + 46, y_pos, width - margin - 46, box_bottom], radius=24, fill=inner_card, outline=(51, 65, 85), width=2)
                sy = y_pos + 36
                for line in StaticAdGenerator._wrap_text(body_text, max_chars=36, max_lines=10):
                    if sy + 44 > box_bottom - 20:
                        break
                    draw.text((margin + 76, sy), line, font=body_font, fill=sub_color)
                    sy += 48
        else:
            subhead = concept.get("subheadline", "")
            y_pos += 26
            for line in StaticAdGenerator._wrap_text(subhead, max_chars=40, max_lines=4):
                draw.text((margin + 50, y_pos), line, font=body_font, fill=sub_color)
                y_pos += 46

        # CTA button
        cta_text = (concept.get("call_to_action") or "TRY FREE NOW").upper()
        btn_y = height - margin - 140
        btn_w = max(int(draw.textlength(cta_text, font=cta_font)) + 84, 320)
        draw.rounded_rectangle([margin + 50, btn_y, margin + 50 + btn_w, btn_y + 84], radius=20, fill=accent_color)
        draw.text((margin + 92, btn_y + 22), cta_text, font=cta_font, fill=(255, 255, 255))

        img.save(str(out_path), quality=95)
        return str(out_path)

    @staticmethod
    def _call_openai_image(concept: Dict[str, Any], out_path: str) -> str:
        """Invokes OpenAI DALL-E if key is set."""
        import requests
        headers = {"Authorization": f"Bearer {settings.OPENAI_API_KEY}"}
        payload = {"model": "dall-e-3", "prompt": concept.get("visual_description", ""), "size": "1024x1024"}
        resp = requests.post("https://api.openai.com/v1/images/generations", json=payload, headers=headers, timeout=60)
        img_url = resp.json()["data"][0]["url"]
        content = requests.get(img_url).content
        with open(out_path, "wb") as f:
            f.write(content)
        return out_path

static_generator = StaticAdGenerator()
