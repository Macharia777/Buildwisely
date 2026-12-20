
"""Secure URL utilities."""
from django.core.signing import TimestampSigner, BadSignature, SignatureExpired
from django.core.exceptions import PermissionDenied


class SecureURLGenerator:
    """Generate time-limited signed URLs for secure media access."""

    def __init__(self, expiry_minutes=60):
        self.signer = TimestampSigner()
        self.expiry_seconds = expiry_minutes * 60

    def generate_url(self, media_file, user):
        token_data = f"{media_file.id}:{user.id}"
        signed_token = self.signer.sign(token_data)
        return f"/media/secure/{signed_token}/{media_file.file.name}"

    def verify_url(self, signed_token, max_age=None):
        if max_age is None:
            max_age = self.expiry_seconds
        try:
            original = self.signer.unsign(signed_token, max_age=max_age)
            media_id, user_id = original.split(':')
            return media_id, user_id
        except SignatureExpired as exc:
            raise PermissionDenied('Download link has expired') from exc
        except BadSignature as exc:
            raise PermissionDenied('Invalid download link') from exc
