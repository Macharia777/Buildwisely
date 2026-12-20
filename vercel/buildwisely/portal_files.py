"""Uploaded files in a private Vercel Blob store.

Browsers open images and documents without our sign-in header, so the API hands
out signed links that expire. A link is only ever included in a response that
already passed the project permission checks.
"""
import mimetypes
import os
from pathlib import PurePosixPath

from django.core.files.base import ContentFile
from django.core.files.storage import Storage
from django.core.signing import BadSignature, TimestampSigner
from django.http import Http404, HttpResponse
from django.utils.deconstruct import deconstructible
from rest_framework.exceptions import ValidationError

MAX_UPLOAD = 4 * 1024 * 1024  # Vercel refuses requests above 4.5 MB.
LINK_SECONDS = 60 * 60
# Anything else is downloaded, so an uploaded page can never run on this site.
SHOWN_IN_BROWSER = {"application/pdf", "image/jpeg", "image/png", "image/webp", "image/gif", "video/mp4"}
signer = TimestampSigner(salt="portal-files")


@deconstructible
class BlobStorage(Storage):
    def _open(self, name, mode="rb"):
        from vercel.blob import sync as blob
        return ContentFile(blob.get_blob(name, access="private").body, name=name)

    def _save(self, name, content):
        if content.size > MAX_UPLOAD:
            raise ValidationError({"detail": "This file is too large. The limit is 4 MB."})
        if not os.environ.get("BLOB_READ_WRITE_TOKEN"):
            raise ValidationError({"detail": "File uploads are not set up yet."})
        from vercel.blob import sync as blob
        result = blob.put_blob(
            name.replace("\\", "/"), content.read(), access="private", add_random_suffix=True,
            content_type=mimetypes.guess_type(name)[0] or "application/octet-stream")
        return result.pathname

    def delete(self, name):
        from vercel.blob import sync as blob
        blob.delete_blob(name)

    def exists(self, name):
        return False  # Every upload gets a random suffix.

    def get_available_name(self, name, max_length=None):
        # Leave room for the suffix inside the 100 character column.
        path = PurePosixPath(name.replace("\\", "/"))
        room = (max_length or 100) - 40 - len(str(path.parent)) - len(path.suffix)
        return str(path.with_name(path.stem[:max(room, 1)] + path.suffix))

    def url(self, name):
        return f"/api/files/{signer.sign_object(name)}/"


def serve_file(request, token):
    from vercel.blob import BlobNotFoundError, sync as blob
    if request.method != "GET":
        return HttpResponse(status=405)
    try:
        name = signer.unsign_object(token, max_age=LINK_SECONDS)
        body = blob.get_blob(name, access="private").body
    except (BadSignature, BlobNotFoundError):
        raise Http404
    content_type = mimetypes.guess_type(name)[0] or "application/octet-stream"
    shown = content_type in SHOWN_IN_BROWSER
    response = HttpResponse(body, content_type=content_type if shown else "application/octet-stream")
    filename = PurePosixPath(name).name.replace('"', "")
    response["Content-Disposition"] = f'{"inline" if shown else "attachment"}; filename="{filename}"'
    response["X-Content-Type-Options"] = "nosniff"
    response["Content-Security-Policy"] = "sandbox; default-src 'none'; img-src 'self'; style-src 'unsafe-inline'"
    return response
