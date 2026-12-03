import os
import shutil
import tempfile
from unittest.mock import patch

from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import transaction
from django.test import override_settings
from rest_framework import status
from rest_framework.test import APITestCase

from user_auth_app.models import User
from video_app.models import Video

TEMP_MEDIA_ROOT = tempfile.mkdtemp()


@override_settings(
    MEDIA_ROOT=TEMP_MEDIA_ROOT,
    CACHES={"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}},
)
class VideoEndpointTests(APITestCase):
    """Tests for the video endpoints (no Redis, no ffmpeg needed)."""

    @classmethod
    def tearDownClass(cls):
        """Remove the temporary media directory after all tests."""
        shutil.rmtree(TEMP_MEDIA_ROOT, ignore_errors=True)
        super().tearDownClass()

    def setUp(self):
        """Mock the RQ queues, create a user, a video and a fake HLS output."""
        mocks = {}
        for target in (
            "user_auth_app.signals.django_rq.enqueue",
            "video_app.signals.django_rq.enqueue",
            "video_app.signals.clear_video_list_cache",
        ):
            patcher = patch(target)
            mocks[target] = patcher.start()
            self.addCleanup(patcher.stop)
        self.mock_enqueue = mocks["video_app.signals.django_rq.enqueue"]
        self.mock_clear_cache = mocks["video_app.signals.clear_video_list_cache"]

        self.user = User.objects.create_user(
            username="test@example.com",
            email="test@example.com",
            password="Secret123!",
            is_active=True,
        )
        self.video = self.create_video()

        self.hls_dir = os.path.join(TEMP_MEDIA_ROOT, "videos", str(self.video.pk), "480p")
        os.makedirs(self.hls_dir, exist_ok=True)
        with open(os.path.join(self.hls_dir, "index.m3u8"), "w") as f:
            f.write("#EXTM3U\n")
        with open(os.path.join(self.hls_dir, "segment_000.ts"), "wb") as f:
            f.write(b"segment")

        self.client.force_authenticate(user=self.user)

        self.mock_enqueue.reset_mock()
        self.mock_clear_cache.reset_mock()

    def create_video(self):
        """Create a video with a fake uploaded file."""
        return Video.objects.create(
            title="Test Video",
            description="Description",
            category="action",
            video_file=SimpleUploadedFile("test.mp4", b"fake", content_type="video/mp4"),
        )

    def test_video_list_requires_auth(self):
        """Test that the video list returns 401 without authentication."""
        self.client.force_authenticate(user=None)
        response = self.client.get("/api/video/")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_video_list_success(self):
        """Test that the video list returns 200 with the expected fields."""
        response = self.client.get("/api/video/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        for field in ("id", "created_at", "title", "description", "thumbnail_url", "category"):
            self.assertIn(field, response.data[0])

    def test_manifest_success(self):
        """Test that an existing HLS playlist is returned."""
        response = self.client.get(f"/api/video/{self.video.pk}/480p/index.m3u8")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response["Content-Type"], "application/vnd.apple.mpegurl")

    def test_manifest_not_found(self):
        """Test that a missing video or resolution returns 404."""
        response = self.client.get("/api/video/9999/480p/index.m3u8")
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_segment_success(self):
        """Test that an existing HLS segment is returned."""
        response = self.client.get(f"/api/video/{self.video.pk}/480p/segment_000.ts/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response["Content-Type"], "video/mp2t")

    def test_segment_not_found(self):
        """Test that a missing segment returns 404."""
        response = self.client.get(f"/api/video/{self.video.pk}/480p/segment_999.ts/")
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_create_runs_side_effects_only_after_commit(self):
        """Test that jobs and cache clearing wait for the commit."""
        with self.captureOnCommitCallbacks(execute=True):
            self.create_video()
            self.mock_enqueue.assert_not_called()
            self.mock_clear_cache.assert_not_called()
        self.assertEqual(self.mock_enqueue.call_count, 4)
        self.mock_clear_cache.assert_called()

    def test_create_rollback_runs_no_side_effects(self):
        """Test that a rolled back create enqueues no jobs and keeps the cache."""
        with self.assertRaises(RuntimeError), transaction.atomic():
            self.create_video()
            raise RuntimeError("force rollback")
        self.mock_enqueue.assert_not_called()
        self.mock_clear_cache.assert_not_called()

    def test_delete_removes_files_after_commit(self):
        """Test that files and folders are removed once the delete is committed."""
        video_file_path = self.video.video_file.path
        with self.captureOnCommitCallbacks(execute=True):
            self.video.delete()
            self.assertTrue(os.path.isfile(video_file_path))
            self.assertTrue(os.path.isdir(self.hls_dir))
        self.assertFalse(os.path.isfile(video_file_path))
        self.assertFalse(os.path.isdir(self.hls_dir))
        self.mock_clear_cache.assert_called()

    def test_delete_rollback_keeps_files(self):
        """Test that a rolled back delete keeps the database row and all files."""
        video_pk = self.video.pk
        video_file_path = self.video.video_file.path
        with self.assertRaises(RuntimeError), transaction.atomic():
            self.video.delete()
            raise RuntimeError("force rollback")
        self.assertTrue(Video.objects.filter(pk=video_pk).exists())
        self.assertTrue(os.path.isfile(video_file_path))
        self.assertTrue(os.path.isdir(self.hls_dir))
        self.mock_clear_cache.assert_not_called()
