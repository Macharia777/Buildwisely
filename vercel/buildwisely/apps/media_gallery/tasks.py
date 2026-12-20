
"""Celery tasks for media processing."""
from celery import shared_task
from .models import MediaFile
from .watermark import ImageWatermarker


@shared_task
def apply_watermark_async(media_file_id):
    """Apply watermark to uploaded image asynchronously."""
    media_file = MediaFile.objects.get(id=media_file_id)
    watermarker = ImageWatermarker(
        media_file.file,
        media_file.project,
        media_file.phase_folder.phase,
        media_file.uploaded_by,
    )
    watermarker.apply_watermark()
    media_file.is_watermarked = True
    media_file.metadata_stripped = True
    media_file.save(update_fields=['is_watermarked', 'metadata_stripped'])
