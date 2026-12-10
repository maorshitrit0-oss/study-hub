"""Media steps: download a Zoom recording, snapshot the slides/board, transcribe Hebrew audio."""
import os
import re
import subprocess
from pathlib import Path

import imageio_ffmpeg
import numpy as np

FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
LOCAL_MODEL = "ivrit-ai/whisper-large-v3-turbo-ct2"  # Whisper fine-tuned for Hebrew
NO_WINDOW = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0


def fmt_time(sec):
    sec = int(sec)
    return f"{sec // 3600:02d}:{sec % 3600 // 60:02d}:{sec % 60:02d}"


def run_ffmpeg(args):
    subprocess.run([FFMPEG, "-hide_banner", "-loglevel", "error", "-y", *args],
                   check=True, creationflags=NO_WINDOW)


def slow_down(path, speed, work_dir):
    """A recording made at x`speed` back to normal speed (video frames spread out, audio stretched with its pitch kept)."""
    out = Path(work_dir) / f"{Path(path).stem}_x1.mp4"
    tempo, f = [], 1 / speed
    while f < 0.5:  # atempo takes 0.5..2 per stage
        tempo.append("atempo=0.5")
        f /= 0.5
    tempo.append(f"atempo={f:.4f}")
    subprocess.run([FFMPEG, "-y", "-loglevel", "error", "-i", str(path), "-filter:v", f"setpts={speed}*PTS",
                    "-filter:a", ",".join(tempo), "-c:v", "libx264", "-preset", "ultrafast", "-crf", "28",
                    "-c:a", "aac", "-b:a", "96k", str(out)], check=True)
    return out


def duration(path):
    """Length of a media file in seconds (0 if unknown)."""
    p = subprocess.run([FFMPEG, "-hide_banner", "-i", str(path)],
                       capture_output=True, text=True, errors="ignore", creationflags=NO_WINDOW)
    m = re.search(r"Duration: (\d+):(\d+):(\d+(?:\.\d+)?)", p.stderr)
    return int(m[1]) * 3600 + int(m[2]) * 60 + float(m[3]) if m else 0


def has_video(path):
    """False for a sound-only file (a WhatsApp voice recording): no board snapshots to take."""
    p = subprocess.run([FFMPEG, "-hide_banner", "-i", str(path)],
                       capture_output=True, text=True, errors="ignore", creationflags=NO_WINDOW)
    return "Video:" in p.stderr


def has_audio(path):
    p = subprocess.run([FFMPEG, "-hide_banner", "-i", str(path)],
                       capture_output=True, text=True, errors="ignore", creationflags=NO_WINDOW)
    return "Audio:" in p.stderr


# ---------- 1. download ----------

def youtube_cookies():
    """YouTube refuses GitHub's servers without a signed-in session: cookies.txt from the YT_COOKIES secret."""
    text = os.environ.get("YT_COOKIES", "").strip()
    if not text:
        return {}
    path = Path(os.environ.get("RUNNER_TEMP", "/tmp")) / "yt_cookies.txt"
    path.write_text(text + "\n", encoding="utf-8")
    return {"cookiefile": str(path)}


def download(url, work_dir, log=print):
    import yt_dlp

    def fetch(fmt, name):
        opts = {
            **youtube_cookies(),
            "format": fmt,
            "outtmpl": str(work_dir / f"{name}.%(ext)s"),
            "ffmpeg_location": FFMPEG,
            "quiet": True,
            "noprogress": True,
            "retries": 10,
        }
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(url, download=True)
            return Path(ydl.prepare_filename(info)), info

    # Prefer the screen-share stream: slides/board in full resolution, no camera overlay.
    log("מוריד את ההקלטה (זה יכול לקחת כמה דקות)...")
    # YouTube's single-file formats stop at 360p (unreadable board): take video + audio and merge them.
    youtube = re.search(r"youtube\.com/|youtu\.be/", url)
    video, info = fetch("bv*[height<=1080]+ba/b" if youtube else "share/view_with_share/view/b", "video")
    audio = video
    if not has_audio(video):
        log("לזרם שיתוף המסך אין אודיו - מוריד גם את זרם המצלמה בשביל הקול...")
        audio, _ = fetch("view_with_share/view/b", "audio_src")
    return video, audio, info.get("title") or "lecture"


# ---------- 1b. YouTube: Gemini reads the video itself ----------

def is_youtube(url):
    return bool(re.search(r"youtube\.com/|youtu\.be/", url or ""))


YT_SEGMENT = 15 * 60   # ~83k tokens per quarter hour at low media resolution (measured: ~92 tokens/s) - under the free per-minute limit
YT_MAX = 5 * 60 * 60   # a lecture never runs past 5 hours
YT_PROMPT = """זה קטע מהקלטת הרצאה באוניברסיטה (הנדסת חשמל), מ-{start} עד {end} בסרטון.
תמלל מילה במילה, בעברית, את כל מה שנאמר בקטע - בלי לסכם ובלי לדלג. כתוב פסקאות, כל אחת מתחילה בזמן [hh:mm:ss] מתחילת הסרטון.
בכל פעם שמשהו חדש מופיע על המסך (שקף, קוד, לוח, אתר, סימולציה) - שורה נפרדת:
===== על המסך ([hh:mm:ss]) =====
ואחריה תוכן המסך במלואו: כותרות, נקודות, נוסחאות ב-LaTeX, קוד מילה במילה בתוך ```, ותיאור קצר של שרטוט/גרף.
אם הקטע הזה אחרי סוף הסרטון או שאין בו כלום - ענה רק: END"""


def _hms(sec):
    return fmt_time(sec)


def transcribe_youtube(url, log=print):
    """Transcript of a YouTube lecture through Gemini's own YouTube input (the runner never downloads the video):
    half an hour per call, with what is on screen written out, since there are no board snapshots."""
    import time
    import author
    from google.genai import types

    vid = re.search(r"(?:v=|youtu\.be/|shorts/|live/)([\w-]{11})", url)
    if vid:  # the form Gemini documents
        url = f"https://www.youtube.com/watch?v={vid[1]}"
    parts = []
    for start in range(0, YT_MAX, YT_SEGMENT):
        end = start + YT_SEGMENT
        log(f"Gemini צופה בהרצאה ביוטיוב ומתמלל: {_hms(start)}-{_hms(end)}...")

        def call(client, model):
            return client.models.generate_content(model=model, contents=types.Content(parts=[
                types.Part(file_data=types.FileData(file_uri=url),
                           video_metadata=types.VideoMetadata(start_offset=f"{start}s", end_offset=f"{end}s")),
                types.Part(text=YT_PROMPT.format(start=_hms(start), end=_hms(end)))]),
                config=types.GenerateContentConfig(media_resolution="MEDIA_RESOLUTION_LOW", max_output_tokens=65536,
                                                   http_options=types.HttpOptions(timeout=15 * 60 * 1000)))
        try:
            text = (author._with_gemini(call).text or "").strip()
        except Exception as e:  # noqa: BLE001 - asking past the end of the video
            if parts and author._is(e, "INVALID_ARGUMENT", "offset", "400"):
                break
            raise
        if not parts and (not text or text.strip().upper() == "END" or len(text) < 40):
            # The start of a lecture is never empty: a model that cannot watch video (a lighter fallback) said so.
            raise RuntimeError("RESOURCE_EXHAUSTED: no model with video left today (quota) - " + text[:80])
        if not text or text.strip().upper() == "END" or len(text) < 40:
            break
        parts.append(text)
        time.sleep(20)  # tokens-per-minute limit of the free tier
    if not parts:
        raise RuntimeError("Gemini לא הצליח לקרוא את הסרטון ביוטיוב (אולי הוא פרטי - צריך שיהיה ציבורי או 'לא רשום')")
    return "\n\n".join(parts)


# ---------- 2. transcription ----------

def transcribe_local(audio, log=print):
    from faster_whisper import WhisperModel

    log(f"טוען מודל תמלול עברית ({LOCAL_MODEL}). בפעם הראשונה הוא יורד (~1.6GB)...")
    model = WhisperModel(LOCAL_MODEL, device="cpu", compute_type="int8",
                         cpu_threads=os.cpu_count() or 4)
    # Decode with our own ffmpeg: faster-whisper's PyAV loader breaks on newer PyAV releases.
    # A damaged part of the file (an upload from 20/11/2026 broke at minute 37): decode what can be read and go on,
    # instead of losing the whole lecture.
    r = subprocess.run([FFMPEG, "-hide_banner", "-loglevel", "error", "-err_detect", "ignore_err", "-fflags", "+discardcorrupt",
                        "-i", str(audio), "-vn", "-ac", "1", "-ar", "16000", "-f", "s16le", "-"],
                       capture_output=True, creationflags=NO_WINDOW)
    pcm = r.stdout
    if r.returncode != 0:
        if len(pcm) < 16000 * 2 * 60:  # less than a minute of sound: really broken
            raise RuntimeError("קובץ ההקלטה פגום – אי אפשר לקרוא ממנו את הקול. כדאי להעלות אותו שוב")
        log(f"⚠️ חלק מהקובץ פגום – מתמלל את {fmt_time(len(pcm) / 32000)} הראשונות שאפשר לקרוא")
    samples = np.frombuffer(pcm, np.int16).astype(np.float32) / 32768.0
    segments, info = model.transcribe(samples, language="he", beam_size=1,
                                      vad_filter=True, condition_on_previous_text=False)
    out, last_pct = [], -10
    for s in segments:
        out.append((s.start, s.end, s.text.strip()))
        pct = int(100 * s.end / max(info.duration, 1))
        if pct >= last_pct + 5:
            log(f"מתמלל... {pct}%  ({fmt_time(s.end)} מתוך {fmt_time(info.duration)})")
            last_pct = pct
    return out


# ---------- 3. slide detection ----------

def detect_slides(video, sensitivity=0.5, interval=2.0, min_gap=8.0, log=print):
    """Return [(start, end)] of visually stable scenes (slides / board states)."""
    w, h = 320, 180
    frame_size = w * h
    # Fraction of pixels that must change to count as a new slide (higher sensitivity -> lower bar).
    thr = 0.05 - 0.04 * sensitivity
    proc = subprocess.Popen(
        [FFMPEG, "-hide_banner", "-loglevel", "error", "-i", str(video),
         "-vf", f"fps=1/{interval},scale={w}:{h}", "-f", "rawvideo", "-pix_fmt", "gray", "-"],
        stdout=subprocess.PIPE, creationflags=NO_WINDOW)

    scenes, ends, ref, ref_t, t, prev = [], [], None, 0.0, 0.0, None
    i = 0
    while True:
        buf = proc.stdout.read(frame_size)
        if len(buf) < frame_size:
            break
        t = i * interval
        i += 1
        frame = np.frombuffer(buf, np.uint8).astype(np.int16)
        if ref is None:
            ref, ref_t, prev = frame, t, frame
            continue
        changed = (np.abs(frame - ref) > 30).mean()
        if changed > thr and t - ref_t >= min_gap:
            scenes.append((ref_t, t - interval))
            ends.append(prev.astype(np.uint8))
            ref, ref_t = frame, t
        prev = frame
        if i % 300 == 0:
            log(f"מזהה שקפים... {fmt_time(t)}")
    proc.wait()
    scenes.append((ref_t, t))
    if prev is not None:
        ends.append(prev.astype(np.uint8))

    # 10/12/2026 (his rule): NO cap on the number of snapshots. Only a board that was merely written on further is
    # folded into its later state (the later frame holds everything the earlier one did): almost every changed pixel
    # moved the same way (ink added) and nothing was erased. A new slide, an erased board or a pan stays its own frame.
    k = 0
    while k < len(scenes) - 1:
        a, b = ends[k].astype(np.int16), ends[k + 1].astype(np.int16)
        d = b - a
        darker, lighter = (d < -30).mean(), (d > 30).mean()
        moved = darker + lighter
        if moved < 0.15 and min(darker, lighter) <= 0.003 + 0.03 * moved:
            scenes[k + 1] = (scenes[k][0], scenes[k + 1][1])
            del scenes[k], ends[k]
        else:
            k += 1
    return scenes


def save_slides(video, scenes, out_dir):
    slide_dir = out_dir / "slides"
    slide_dir.mkdir(exist_ok=True)
    paths = []
    for n, (start, end) in enumerate(scenes, 1):
        # Snapshot at the end of the scene: the board / slide is in its most complete state.
        p = slide_dir / f"slide_{n:03d}.webp"
        try:
            run_ffmpeg(["-ss", f"{end:.2f}", "-i", str(video), "-frames:v", "1",
                        "-vf", "scale='min(1280,iw)':-2", "-c:v", "libwebp", "-quality", "70", str(p)])
        except subprocess.CalledProcessError:  # a damaged part of the video (20/11/2026): skip this snapshot only
            print(f"snapshot at {end:.0f}s skipped (damaged video there)", flush=True)
            continue
        if p.exists() and p.stat().st_size > 0:
            # Marked in the transcript at the moment it was taken (the scene's end): it shows what was said BEFORE.
            paths.append((n, end, p))
    return paths


# ---------- Google Drive files (recordings and PDFs from the department Drive) ----------

# Recordings: video, and audio (".opus" / ".ogg" = a WhatsApp voice recording of the lecturer).
VIDEO_EXT = {".mp4", ".mkv", ".mov", ".webm", ".m4a", ".mp3", ".wav", ".m4v", ".opus", ".ogg", ".oga", ".aac", ".amr", ".weba"}
MIME = {".pdf": "application/pdf", ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
        ".webp": "image/webp", ".txt": "text/plain", ".md": "text/plain"}


def is_drive(url):
    return "drive.google.com" in url or "docs.google.com" in url


def is_video(path):
    return Path(path).suffix.lower() in VIDEO_EXT


def mime_of(path):
    return MIME.get(Path(path).suffix.lower(), "application/pdf")


def download_drive(url, work_dir, log=print):
    """Download a shared Drive file ('anyone with the link'). Google Docs are exported as PDF."""
    import gdown

    log("מוריד מהדרייב...")
    m = re.search(r"/d/([-\w]{20,})", url) or re.search(r"[?&]id=([-\w]{20,})", url)
    if not m:
        raise RuntimeError("זה לא קישור לקובץ בדרייב (צריך קישור לקובץ, לא לתיקייה)")
    file_id = m.group(1)
    if "docs.google.com/document" in url or "docs.google.com/presentation" in url:
        kind = "document" if "/document/" in url else "presentation"
        url = f"https://docs.google.com/{kind}/d/{file_id}/export?format=pdf"
        out = gdown.download(url, str(Path(work_dir) / "drive.pdf"), quiet=True)
    else:
        out = gdown.download(id=file_id, output=str(Path(work_dir)) + "/", quiet=True)
    if not out:
        raise RuntimeError("ההורדה מהדרייב נכשלה - ודא שהקובץ משותף עם 'כל מי שיש לו את הקישור'")
    return Path(out)
