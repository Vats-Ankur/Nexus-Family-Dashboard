"""Fetch the stock footage behind the festival and weather shows, and size it for the dashboard.

The clips are free Pixabay videos and pictures (pixabay.com/service/license-summary); the nine Navadurga pictures are from
Wikimedia Commons (Jonoikobangali, CC BY-SA 3.0; Brahmacharini: CC BY 2.0). None of these licences lets the raw files be
passed on from here, so they are not in this repository: this script downloads them into media/ (git-ignored) on each machine.

Needs: ffmpeg on the PATH.
Usage: python editions/pi/get_media.py [name ...]     ->  media/<name>.mp4 or media/<name>.scene.mp4

A plain clip is shot on black and is laid over the day panel so only its light shows (fireworks, snow, rain).
A .scene clip is a full picture that plays behind a see-through day panel (Santa over the clouds, Maa Durga on her lion).
"""
import json
import subprocess
import sys
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT, RAW = ROOT / "media", ROOT / "cache" / "media-src"
V, P = "https://cdn.pixabay.com/video/", "https://cdn.pixabay.com/photo/"
ENC = ["-c:v", "libx264", "-profile:v", "high", "-pix_fmt", "yuv420p", "-crf", "23", "-preset", "slow", "-an", "-movflags", "+faststart"]
FIT = "scale=960:540:force_original_aspect_ratio=increase,crop=960:540,fps=30"
FONT = "fontfile='C\\:/Windows/Fonts/segoeuib.ttf'" if sys.platform == "win32" else "font='DejaVu Sans:bold'"

# show: (Pixabay video, scene?)  -- the number before the dash is the video's id on pixabay.com/videos/
CLIPS = {
    "newyear": ("2017/07/23/10863-226635322", False),
    "july4": ("2020/06/13/41865-431406695", False),
    "tricolor": ("2021/08/26/86461-593059274", True),
    "christmas": ("2025/12/16/322296", True),
    "holi": ("2020/12/07/58503-488804318", False),
    "halloween": ("2023/10/04/183481-871250692", True),
    "thanksgiving": ("2023/12/10/192790-893446945", True),
    "valentine": ("2020/08/04/46417-447448124", False),
    "kites": ("2020/03/06/33314-397122025", True),
    "easter": ("2020/03/31/34663-402634334", True),
    "stpatrick": ("2021/01/31/63634-506816223", True),
    "eid": ("2026/02/20/335618", True),
    "petals": ("2023/07/22/172719-847869785", True),
    "birthday": ("2020/06/18/42464-431738770", False),
    "rain": ("2021/04/05/70010-533273301", False),
    "snow": ("2020/12/09/58728-489663183", False),
    "storm": ("2021/05/23/75016-554074776", True),
    "dussehra": ("2026/02/18/335300", True),
    "durgapuja": ("2024/02/14/200604-913162622", True),
    "baisakhi": ("2022/09/23/132278-753175487", True),
    "gurpurab": ("2022/07/27/125692-735655836", True),
    "ganesh": ("2023/05/21/164011-828879621", True),
    "janmashtami": ("2024/02/14/200605-913162625", True),
    "shivaratri": ("2020/07/14/44694-439940405", True),
    "lohri": ("2025/02/10/257593", True),
}
# no footage exists for these: a picture, held still
STILLS = {
    "rakhi": "2017/08/11/12/52/rakhi-2630652_1280.jpg",
    "saraswati": "2024/05/03/04/04/ai-generated-8736092_1280.jpg",
    "onam": "2024/09/12/06/05/ai-generated-9041436_1280.png",
    "pongal": "2026/01/13/19/01/pongal-10066902_1280.png",
}
# the nine forms of Durga, one for each day of Navratri: (name on screen, file on Wikimedia Commons)
NAVADURGA = [(n, f"{f} Sanghasri 2010 Arnab Dutta.JPG" if f != "Brahmacharini" else "Brahmacharini.jpg") for n, f in [
    ("Shailaputri", "Shailaputri"), ("Brahmacharini", "Brahmacharini"), ("Chandraghanta", "Chandraghanta"), ("Kushmanda", "Kushmanda"),
    ("Skandamata", "Skandamata"), ("Katyayani", "Katyayani"), ("Kalaratri", "Kalratri"), ("Mahagauri", "Mahagauri"), ("Siddhidatri", "Siddhidatri")]]


def get(url: str, name: str = "") -> Path:
    f = RAW / (name or url.split("/")[-1])
    if not f.exists():
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 nexus-dashboard"})
        f.write_bytes(urllib.request.urlopen(req, timeout=180).read())
    return f


def vid(ref: str) -> Path:
    old = RAW / (ref.split("/")[-1] + ".mp4")
    if old.exists():
        return old
    for size in ("medium", "large"):
        try:
            return get(f"{V}{ref}_{size}.mp4")
        except Exception as e:
            err = e
    raise RuntimeError(f"{ref}: {err}")


def ff(*a):
    subprocess.run(["ffmpeg", "-v", "error", "-y", *map(str, a)], check=True)


def clip(name):
    ref, scene = CLIPS[name]
    out = OUT / (f"{name}.scene.mp4" if scene else f"{name}.mp4")
    ff("-i", vid(ref), "-t", "26", "-vf", FIT, *ENC, out)
    return out


def still(name):
    """A picture that is not 16:9 sits on a blurred copy of itself. No movement at all."""
    out = OUT / f"{name}.scene.mp4"
    ff("-loop", "1", "-framerate", "30", "-i", get(P + STILLS[name]), "-filter_complex",
       "[0]scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,boxblur=40:8,eq=brightness=-0.22[bg];"
       "[0]scale=1920:1080:force_original_aspect_ratio=decrease[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2,scale=960:540[v]",
       "-map", "[v]", "-t", "8", *ENC, out)
    return out


def diwali():
    """Ganesha, Lakshmi in the middle, Saraswati: three gold-framed panels (Saraswati is a painting, no footage of her exists)."""
    out = OUT / "diwali.scene.mp4"
    fc = ("[1]split[l1][l2];[l1]scale=1920:1080,boxblur=30:6,eq=brightness=-0.28[bg];"
          "[0]scale=-2:760,crop=500:760,pad=516:776:8:8:0xd9a441[a];"
          "[l2]scale=-2:900,crop=620:900,pad=640:920:10:10:0xf0c050[b];"
          "[2]scale=-2:760,crop=500:760,pad=516:776:8:8:0xd9a441[c];"
          "[bg][a]overlay=100:190[x];[x][c]overlay=1304:190[y];[y][b]overlay=640:80:shortest=1,scale=960:540,fps=30[v]")
    ff("-stream_loop", "-1", "-i", vid("2025/01/06/251060"), "-i", vid("2023/11/11/188672-883619720"),
       "-loop", "1", "-i", get(P + STILLS["saraswati"]), "-filter_complex", fc, "-map", "[v]", "-t", "16", *ENC, out)
    return out


def commons(title: str, name: str) -> Path:
    f = RAW / name
    if not f.exists():
        api = ("https://commons.wikimedia.org/w/api.php?action=query&prop=imageinfo&iiprop=url&iiurlwidth=700&format=json&titles="
               + urllib.parse.quote("File:" + title))
        d = json.load(urllib.request.urlopen(urllib.request.Request(api, headers={"User-Agent": "nexus-dashboard/1.0"}), timeout=30))
        get(next(iter(d["query"]["pages"].values()))["imageinfo"][0]["thumburl"], name)
    return f


def navratri():
    """All nine goddesses, named, in day order: five above, four below, over Maa Durga's footage (dimmed and blurred)."""
    out = OUT / "navratri.scene.mp4"
    (RAW / "navadurga").mkdir(exist_ok=True)
    ins = ["-stream_loop", "-1", "-i", vid(CLIPS["durgapuja"][0])]
    fc = "[0]scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,boxblur=24:5,eq=brightness=-0.25[b0];"
    for i, (name, title) in enumerate(NAVADURGA):
        ins += ["-loop", "1", "-i", commons(title, f"navadurga/{title.split()[0].split('.')[0]}.jpg")]
        x, y = (100 + i * 352, 34) if i < 5 else (276 + (i - 5) * 352, 544)
        fc += (f"[{i + 1}]scale=300:420:force_original_aspect_ratio=increase,crop=300:420,pad=312:432:6:6:0xe2b04a[p{i}];"
               f"[b{i}][p{i}]overlay={x}:{y}:shortest=1,drawbox=x={x}:y={y + 432}:w=312:h=50:color=black@0.62:t=fill,"
               f"drawtext={FONT}:text='{i + 1} · {name}':x={x}+(312-tw)/2:y={y + 444}:fontsize=27:fontcolor=0xffd98a[b{i + 1}];")
    ff(*ins, "-filter_complex", fc + "[b9]scale=960:540,fps=30[v]", "-map", "[v]", "-t", "20", *ENC, out)
    return out


JOBS = {**{n: (lambda n=n: clip(n)) for n in CLIPS}, **{n: (lambda n=n: still(n)) for n in STILLS}, "diwali": diwali, "navratri": navratri}


def main():
    OUT.mkdir(exist_ok=True)
    RAW.mkdir(parents=True, exist_ok=True)
    for name in sys.argv[1:] or JOBS:
        out = JOBS[name]()
        print(f"{out.name:26} {out.stat().st_size / 1e6:4.1f} MB", flush=True)


if __name__ == "__main__":
    main()
