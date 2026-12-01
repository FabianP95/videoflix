import os
import shutil

import django_rq
from django.conf import settings
from django.core.cache import cache
from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver

from .models import Video
from .tasks import convert, create_thumbnail

QUALITIES = [480, 720, 1080]
VIDEO_LIST_CACHE_PREFIX = "video_list"


def clear_video_list_cache():
    cache.delete_pattern(f"*{VIDEO_LIST_CACHE_PREFIX}*")


@receiver(post_save, sender=Video)
def video_post_saved(sender, instance, created, **kwargs):
    clear_video_list_cache()
    if created:
        for q in QUALITIES:
            path = os.path.join(
                settings.MEDIA_ROOT, "videos", str(instance.pk), f"{q}p"
            )
            django_rq.enqueue(convert, instance.video_file.path, q, path)
        if not instance.thumbnail:
            path_thumbnail = os.path.join(
                settings.MEDIA_ROOT, "thumbnails", str(instance.pk)
            )
            django_rq.enqueue(
                create_thumbnail, instance.video_file.path, path_thumbnail
            )
            instance.thumbnail.name = f"thumbnails/{instance.pk}/thumbnail.jpg"
            instance.save(update_fields=["thumbnail"])


@receiver(post_delete, sender=Video)
def auto_delete_file_on_delete(sender, instance, **kwargs):
    clear_video_list_cache()
    path_video = os.path.join(settings.MEDIA_ROOT, "videos", str(instance.pk))
    path_thumbnail = os.path.join(settings.MEDIA_ROOT, "thumbnails", str(instance.pk))
    if os.path.isdir(path_video):
        shutil.rmtree(path_video)
    if instance.video_file and os.path.isfile(instance.video_file.path):
        os.remove(instance.video_file.path)
    if os.path.isdir(path_thumbnail):
        shutil.rmtree(path_thumbnail)
    if instance.thumbnail and os.path.isfile(instance.thumbnail.path):
        os.remove(instance.thumbnail.path)
