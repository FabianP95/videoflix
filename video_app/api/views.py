import os

from django.conf import settings
from django.http import FileResponse
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.generics import ListAPIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from video_app.models import Video
from video_app.signals import QUALITIES

from .serializers import VideoListSerializer


class VideoListView(ListAPIView):
    permission_classes = [IsAuthenticated]
    queryset = Video.objects.all()
    serializer_class = VideoListSerializer

    # caching 


class VideoDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, movie_id, resolution, segment="index.m3u8"):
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
        


