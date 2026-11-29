import subprocess
import os


def convert(source, resolution, output_dir):
    os.makedirs(output_dir, exist_ok=True)
    subprocess.run(
        [
            "ffmpeg",
            "-i",
            source,
            "-vf",
            f"scale=-2:{resolution}",  # keeps aspect ratio, width divisible by 2
            "-c:v",
            "libx264",
            "-crf",
            "23",
            "-c:a",
            "aac",
            "-hls_time",
            "10",  # segment length in seconds
            "-hls_playlist_type",
            "vod",  # complete playlist (no live stream)
            "-hls_segment_filename",
            os.path.join(output_dir, "segment_%03d.ts"),
            os.path.join(output_dir, "index.m3u8"),
        ],
        check=True,
    )
