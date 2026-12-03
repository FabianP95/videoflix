from rest_framework import serializers

from video_app.models import Video


class VideoListSerializer(serializers.ModelSerializer):
    """Serialize videos for the video list with an absolute thumbnail url."""

    thumbnail_url = serializers.SerializerMethodField()

    class Meta:
        model = Video
        fields = [
            "id",
            "created_at",
            "title",
            "description",
            "thumbnail_url",
            "category",
        ]

    def get_thumbnail_url(self, obj):
        """Return the absolute url of the thumbnail or None if there is none.

        Args:
            obj: The video instance.

        Returns:
            str | None: The absolute thumbnail url.
        """
        request = self.context.get("request")
        if not obj.thumbnail:
            return None
        thumbnail_url = obj.thumbnail.url
        return request.build_absolute_uri(thumbnail_url)
