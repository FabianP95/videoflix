import subprocess


def convert(source, resolution):
    target = source + resolution + ".mp4"
    subprocess.run(
        [
            "ffmpeg",
            "-i",
            source,
            "-s",
            "hd" + resolution,
            "-c:v",
            "libx264",
            "-crf",
            "23",
            "-c:a",
            "aac",
            "-strict",
            "-2",
            target,
        ],
        check=False,
    )
