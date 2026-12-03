import os
import shutil
from functools import partial

import django_rq
from django.conf import settings
from django.db import transaction
from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver

from .models import Video
from .tasks import convert, create_thumbnail
from .utils import QUALITIES, clear_video_list_cache, create_path_and_save_thumbnail


@receiver(post_save, sender=Video)
def video_post_saved(sender, instance, created, **kwargs):
    """Clear the video list cache and start the background jobs for new videos.

    For a new video a HLS conversion job is enqueued for every quality and,
    if no thumbnail was uploaded, a thumbnail creation job.

    Args:
        sender: The model class (Video).
        instance: The saved video.
        created: True if the video was newly created.
    """
    transaction.on_commit(clear_video_list_cache)
    if created:
        for q in QUALITIES:
            path = os.path.join(
                settings.MEDIA_ROOT, "videos", str(instance.pk), f"{q}p"
            )
            transaction.on_commit(
                partial(django_rq.enqueue, convert, instance.video_file.path, q, path)
            )
        if not instance.thumbnail:
            path_thumbnail = os.path.join(
                settings.MEDIA_ROOT, "thumbnails", str(instance.pk)
            )
            transaction.on_commit(
                            partial(django_rq.enqueue, create_thumbnail, instance.video_file.path, path_thumbnail)
                        )
            create_path_and_save_thumbnail(instance)


def delete_video_files(path_dirs, path_files):
    """Delete the given directories and files if they exist.

    Args:
        path_dirs: Directories to delete recursively.
        path_files: Single files to delete.
    """
    for dir in path_dirs:
        if os.path.isdir(dir):
            shutil.rmtree(dir)
    for file in path_files:
        if os.path.isfile(file):
            os.remove(file)


@receiver(post_delete, sender=Video)
def auto_delete_file_on_delete(sender, instance, **kwargs):
    """Delete all media files of a video and clear the video list cache.

    Both run after the transaction was committed.

    Args:
        sender: The model class (Video).
        instance: The deleted video.
    """
    dirs = [
        os.path.join(settings.MEDIA_ROOT, "videos", str(instance.pk)),
        os.path.join(settings.MEDIA_ROOT, "thumbnails", str(instance.pk)),
    ]
    files = [f.path for f in (instance.video_file, instance.thumbnail) if f]
    transaction.on_commit(clear_video_list_cache)
    transaction.on_commit(partial(delete_video_files, dirs, files))
