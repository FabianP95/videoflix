import os
import subprocess


def convert(source, resolution, output_dir):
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
