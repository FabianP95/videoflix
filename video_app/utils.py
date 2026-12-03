from django.core.cache import cache

QUALITIES = [480, 720, 1080]
VIDEO_LIST_CACHE_PREFIX = "video_list"


def clear_video_list_cache():
    """Delete all cached video list responses from Redis."""
    cache.delete_pattern(f"*{VIDEO_LIST_CACHE_PREFIX}*")
    
    
def create_path_and_save_thumbnail(instance):
    """Set the thumbnail path of the video and save only this field.

    Args:
        instance: The video the thumbnail belongs to.
    """
    instance.thumbnail.name = f"thumbnails/{instance.pk}/thumbnail.jpg"
    instance.save(update_fields=["thumbnail"])