
"""Document validators."""
from django.core.exceptions import ValidationError

ALLOWED_TYPES = {'.pdf', '.doc', '.docx', '.jpg', '.jpeg', '.png', '.xls', '.xlsx'}
MAX_FILE_SIZE = 50 * 1024 * 1024


def validate_file_type(value):
    if value.name:
        ext = value.name.lower().rsplit('.', 1)[-1]
        if f'.{ext}' not in ALLOWED_TYPES:
            raise ValidationError('Unsupported file type.')


def validate_file_size(value):
    if value.size > MAX_FILE_SIZE:
        raise ValidationError('File too large.')
