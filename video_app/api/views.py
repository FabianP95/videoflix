import os

from django.conf import settings
from django.http import FileResponse
from django.shortcuts import get_object_or_404
from django.utils.decorators import method_decorator
from django.views.decorators.cache import cache_page
from rest_framework import status
from rest_framework.generics import ListAPIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from video_app.models import Video
from video_app.utils import QUALITIES, VIDEO_LIST_CACHE_PREFIX

from .serializers import VideoListSerializer


@method_decorator(cache_page(60 * 15, key_prefix=VIDEO_LIST_CACHE_PREFIX), name="get")
class VideoListView(ListAPIView):
    """Return all videos. The response is cached for 15 minutes."""

    permission_classes = [IsAuthenticated]
    queryset = Video.objects.all()
    serializer_class = VideoListSerializer  
  


class VideoDetailView(APIView):
    """Serve the HLS playlist or a single HLS segment of a video."""

    permission_classes = [IsAuthenticated]

    def get(self, request, movie_id, resolution, segment="index.m3u8"):
        """Return the requested HLS file with the matching content type.

        Args:
            request: The incoming request.
            movie_id: The id of the video.
            resolution: The resolution, e.g. "480p", "720p" or "1080p".
            segment: The file name of the segment, defaults to the playlist
                "index.m3u8".

        Returns:
            FileResponse: The playlist or segment, or 404 if the video,
            resolution or file does not exist.
        """
        get_object_or_404(Video, id=movie_id)
        res_list = [f"{res}p" for res in QUALITIES]
        if resolution not in res_list:
            return Response(status=status.HTTP_404_NOT_FOUND)
        file_path = os.path.join(settings.MEDIA_ROOT,"videos",str(movie_id),resolution,segment)
        if not os.path.isfile(file_path):
            return Response(status=status.HTTP_404_NOT_FOUND)
        if segment.endswith(".m3u8"):
            return FileResponse(open(file_path, "rb"),content_type="application/vnd.apple.mpegurl")
        return FileResponse(open(file_path, "rb"),content_type="video/mp2t")
        


