import os
import shutil
import django_rq
from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver
from django.conf import settings
from .models import Video
from .tasks import convert

QUALITIES = [480, 720, 1080]


@receiver(post_save, sender=Video)
def video_post_saved(sender, instance, created, **kwargs):
    if created:
        for q in QUALITIES:
            path = os.path.join(
                settings.MEDIA_ROOT, "videos", str(instance.pk), f"{q}p"
            )
            django_rq.enqueue(convert, instance.video_file.path, q, path)


@receiver(post_delete, sender=Video)
def auto_delete_file_on_delete(sender, instance, **kwargs):
    path = os.path.join(settings.MEDIA_ROOT, "videos", str(instance.pk))
    if os.path.isdir(path):
        shutil.rmtree(path)
    if instance.video_file and os.path.isfile(instance.video_file.path):
        os.remove(instance.video_file.path)
