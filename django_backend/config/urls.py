from django.contrib import admin
from django.conf import settings
from django.conf.urls.static import static
from django.core.files.storage import default_storage
from django.http import FileResponse, Http404
from django.urls import include, path
import mimetypes
from pathlib import PurePosixPath


def media_file(request, media_path):
    path_parts = PurePosixPath(media_path).parts
    if not media_path or media_path.startswith("/") or ".." in path_parts:
        raise Http404
    try:
        stored_file = default_storage.open(media_path, "rb")
    except (FileNotFoundError, OSError):
        raise Http404
    response = FileResponse(stored_file, content_type=mimetypes.guess_type(media_path)[0] or "application/octet-stream")
    response["Cache-Control"] = "public, max-age=3600"
    response["X-Content-Type-Options"] = "nosniff"
    return response

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/", include("gym.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
else:
    urlpatterns.append(path("media/<path:media_path>", media_file, name="media-file"))
