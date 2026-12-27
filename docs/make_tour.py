#!/usr/bin/env python3
"""Makes docs/tour.mp4, with captions, chapters and a preview picture, from docs/tour.yml. Run from anywhere:

    python3 docs/make_tour.py [options for make_video.py, such as --voice bf_emma]

The app-video skill records the picture and the narration. This adds the sound of the app itself,
which drops while the narrator speaks.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
MAKE = Path.home() / ".claude/skills/app-video/scripts/make_video.py"
# The voice guesses Indian words from English spelling. It reads these; the captions keep the real ones.
SPOKEN = {"bhajans": "budgens", "bhajan": "budgen", "tabla": "tublah", "dholak": "dhohluck", "manjira": "munjeera",
          "tanpura": "tahnpoora", "swarmandal": "swurmundul", "pakad": "puckud", "Bhupali": "Bhoopaali",
          "Nandalala": "Nundalaala"}


def spoken(text):
    return re.sub(r"\b(" + "|".join(SPOKEN) + r")\b", lambda m: SPOKEN[m[0]], text)


def main():
    story = yaml.safe_load((HERE / "tour.yml").read_text())
    said = [(spoken(s["say"]), s["say"]) for s in story["scenes"] if s.get("say")]
    for s in story["scenes"]:
        if s.get("say"):
            s["say"] = spoken(s["say"])
    with tempfile.TemporaryDirectory(prefix="tour-") as tmp:
        tmp = Path(tmp)
        (tmp / "tour.yml").write_text(yaml.safe_dump(story, sort_keys=False, allow_unicode=True))
        subprocess.run([sys.executable, str(MAKE), str(tmp / "tour.yml"), "--out", str(tmp / "tour.mp4"), *sys.argv[1:]],
                       check=True, cwd=HERE.parent, env={**os.environ, "TOUR_SOUND": str(tmp)})
        chapters = json.loads((tmp / "tour_chapters.json").read_text())
        marks = json.loads((tmp / "marks.json").read_text())
        late = chapters[0]["start"] + marks["sound"] - marks["scene"]   # when the app's sound starts, in the video
        place = f"adelay={round(late * 1000)}:all=1" if late >= 0 else f"atrim=start={-late:.3f},asetpts=PTS-STARTPTS"
        mix = (f"[1:a]aresample=48000,aformat=channel_layouts=stereo,{place},apad[app];"
               "[0:a]aresample=48000,aformat=channel_layouts=stereo,apad,asplit[voice][key];"
               "[app][key]sidechaincompress=threshold=0.01:ratio=5:attack=60:release=700[low];"
               "[voice][low]amix=inputs=2:normalize=0:duration=longest,loudnorm=I=-16:TP=-1.5:LRA=14,aresample=48000[out]")
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(tmp / "tour.mp4"), "-i", str(tmp / "sound.webm"),
                        "-filter_complex", mix, "-map", "0:v", "-map", "[out]", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k",
                        "-shortest", "-movflags", "+faststart", str(HERE / "tour.mp4")], check=True)
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", "3", "-i", str(HERE / "tour.mp4"), "-frames:v", "1", "-q:v", "4",
                        str(HERE / "tour.jpg")], check=True)
        words = (tmp / "tour.vtt").read_text()
        for voice, real in said:
            words = words.replace(voice, real)
        (HERE / "tour.vtt").write_text(words)
        shutil.copy(tmp / "tour_chapters.json", HERE)
        if os.environ.get("TOUR_KEEP"):
            shutil.copytree(tmp, os.environ["TOUR_KEEP"], dirs_exist_ok=True)
    print(f"{HERE / 'tour.mp4'}, with the sound of the app starting at {late:.2f} s")


if __name__ == "__main__":
    main()
