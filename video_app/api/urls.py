from django.urls import path

from .views import (
    VideoListView,
    VideoDetailView, 
)

urlpatterns = [
    path("video/", VideoListView.as_view(), name="video_list"),
    path("video/<int:movie_id>/<str:resolution>/index.m3u8", VideoDetailView.as_view(), name="video_playlist"),
    path("video/<int:movie_id>/<str:resolution>/<str:segment>/", VideoDetailView.as_view(), name="video_segment"),
]