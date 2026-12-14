import logging
import mimetypes
import os
from pathlib import PurePosixPath

from django.core.files.storage import Storage
from django.utils.deconstruct import deconstructible

logger = logging.getLogger(__name__)


@deconstructible
class BlobStorage(Storage):
    def _save(self, name, content):
        from vercel.blob.sync import put_blob

        uploadedFile = put_blob(
            name,
            content.read(),
            access="public",
            content_type=mimetypes.guess_type(name)[0] or "application/octet-stream",
        )
        return uploadedFile.pathname

    def get_available_name(self, name, max_length=None):
        filePath = PurePosixPath(name.replace("\\", "/"))
        uniqueName = self.get_alternative_name(str(filePath.with_suffix("")), filePath.suffix)
        return super().get_available_name(uniqueName, max_length)

    def delete(self, name):
        from vercel.blob.sync import BlobError, delete_blob

        try:
            delete_blob(name)
        except BlobError:
            logger.exception("Could not delete the image %s", name)

    def exists(self, name):
        return False

    def url(self, name):
        storeName = os.environ["BLOB_READ_WRITE_TOKEN"].split("_")[3].lower()
        return f"https://{storeName}.public.blob.vercel-storage.com/{name}"
