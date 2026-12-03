import os
import subprocess


def convert(source, resolution, output_dir):
    """Convert a video into a HLS stream with ffmpeg (runs in the RQ worker).

    Args:
        source: Path of the original video file.
        resolution: Target height in pixels, e.g. 480.
        output_dir: Directory for the playlist and the segments.

    Raises:
        CalledProcessError: If ffmpeg fails.
    """
    os.makedirs(output_dir, exist_ok=True)
    subprocess.run(
        [
            "ffmpeg",
            "-i",
            source,
            "-vf",
            f"scale=-2:{resolution}",
            "-c:v",
            "libx264",
            "-crf",
            "23",
            "-c:a",
            "aac",
            "-hls_time",
            "10",
            "-hls_playlist_type",
            "vod",
            "-hls_segment_filename",
            os.path.join(output_dir, "segment_%03d.ts"),
            os.path.join(output_dir, "index.m3u8"),
        ],
        check=True,
    )


def create_thumbnail(source, target):
    """Create a thumbnail from the frame at second 3 (runs in the RQ worker).

    Args:
        source: Path of the original video file.
        target: Directory where "thumbnail.jpg" is saved.

    Raises:
        CalledProcessError: If ffmpeg fails.
    """
    os.makedirs(target, exist_ok=True)
    subprocess.run(
        [
            "ffmpeg",
            "-i",
            source,
            "-vf",
            "scale=320:320:force_original_aspect_ratio=decrease",
            "-ss",
            "00:00:03.00",
            "-vframes",
            "1",
            os.path.join(target, "thumbnail.jpg"),
        ],
        check=True,
    )
