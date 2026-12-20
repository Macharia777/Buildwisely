
"""Watermark utilities for media files."""
from datetime import datetime
from PIL import Image, ImageDraw, ImageFont


class ImageWatermarker:
    """Apply watermark to images."""

    def __init__(self, image_file, project, phase, user):
        self.image = Image.open(image_file)
        self.project = project
        self.phase = phase
        self.user = user

    def apply_watermark(self, watermark_type='diagonal'):
        if self.image.mode != 'RGBA':
            self.image = self.image.convert('RGBA')
        watermark_layer = Image.new('RGBA', self.image.size, (0, 0, 0, 0))
        draw = ImageDraw.Draw(watermark_layer)
        watermark_text = f"{self.project.name}
{self.phase.name}
CONFIDENTIAL
{datetime.now().strftime('%Y-%m-%d')}"
        try:
            font = ImageFont.truetype('arial.ttf', 60)
        except OSError:
            font = ImageFont.load_default()
        text_bbox = draw.textbbox((0, 0), watermark_text, font=font)
        text_width = text_bbox[2] - text_bbox[0]
        text_height = text_bbox[3] - text_bbox[1]
        x = (self.image.width - text_width) // 2
        y = (self.image.height - text_height) // 2
        draw.text((x, y), watermark_text, fill=(255, 255, 255, 150), font=font, align='center')
        watermarked = Image.alpha_composite(self.image, watermark_layer)
        return watermarked.convert('RGB')

    def strip_exif_data(self):
        data = list(self.image.getdata())
        image_without_exif = Image.new(self.image.mode, self.image.size)
        image_without_exif.putdata(data)
        return image_without_exif
