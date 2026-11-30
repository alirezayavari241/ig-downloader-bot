import os, re, sys, time, html, shutil, tempfile, threading, subprocess, requests

TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
API = f"https://api.telegram.org/bot{TOKEN}"
IG = re.compile(r"https?://(?:www\.)?instagram\.com/(?:[\w.]+/)?(?:p|reel|reels|tv)/[\w\-]+[^\s]*", re.I)
TT = re.compile(r"https?://(?:(?:www|m|vm|vt)\.)?tiktok\.com/[^\s]+", re.I)
PIN = re.compile(r"https?://(?:(?:www|[a-z]{2})\.)?pinterest\.[a-z.]+/pin/[^\s]+|https?://pin\.it/[^\s]+", re.I)
XT = re.compile(r"https?://(?:(?:www|mobile|m)\.)?(?:x|twitter)\.com/(?:i/web/|[\w]+/)status/\d+[^\s]*", re.I)
SC = re.compile(r"https?://(?:(?:www|m|on)\.)?soundcloud\.com/[^\s]+|https?://soundcloud\.app\.goo\.gl/[^\s]+", re.I)
SP = re.compile(r"https?://open\.spotify\.com/(?:intl-[a-z]+/)?track/\w+[^\s]*|https?://spotify\.link/[^\s]+", re.I)
AUDIO = {".mp3", ".m4a", ".opus", ".ogg"}
AUDIO_META = {}  # path -> (title, performer)
VIDEO = {".mp4", ".mov", ".webm", ".mkv"}
IMAGE = {".jpg", ".jpeg", ".png", ".webp"}
MAX = 49 * 1024 * 1024
UA = {"User-Agent": "Mozilla/5.0"}
SLOTS = threading.Semaphore(4)
LANG = {}  # user_id -> "fa" | "en" (kept in memory; default fa)
TX = {
    "fa": {
        "pick": "🌐 زبانت رو انتخاب کن / Choose your language",
        "help": ("📥 *دانلودر اینستاگرام، تیک‌تاک، پینترست، ایکس، ساندکلاد و اسپاتیفای*\n\n"
                 "لینک *عمومی* اینستاگرام (پست، ریل، IGTV)، تیک‌تاک، پینترست، ایکس (توییتر)، ساندکلاد یا یه آهنگ اسپاتیفای رو برام بفرست تا ویدیو، عکس یا آهنگش رو برات بفرستم.\n\n"
                 "• *پیوی:* فقط لینک رو بفرست.\n"
                 "• *گروه:* منو اد کن و ادمین کن؛ هر لینکی بیاد خودم دانلودش می‌کنم.\n"
                 "• *هرجای دیگه، بدون اد کردن من:* بنویس `@HedexDl_bot لینک` و روی گزینه‌ی «دانلود و ارسال» بزن.\n\n"
                 "🎵 اسپاتیفای: فقط لینک تک‌آهنگ؛ آهنگ رو از روی اسم و خواننده تو ساندکلاد/یوتیوب پیدا می‌کنم، پس ممکنه نسخه‌ش با اصلی کمی فرق داشته باشه.\n"
                 "⚠️ پست‌های پرایوت رو نمی‌تونم دانلود کنم و حجم فایل هم نباید بیشتر از ۵۰ مگابایت باشه.\n"
                 "برای عوض کردن زبان /language رو بزن."),
        "send_link": "لینک یه پست عمومی اینستاگرام، تیک‌تاک، پینترست، ایکس یا ساندکلاد، یا لینک یه آهنگ اسپاتیفای رو بفرست.",
        "dl": "⏳ دارم دانلود می‌کنم... {p}٪",
        "sending": "📤 دارم می‌فرستم...",
        "fail": "❌ دانلود نشد؛ شاید پست پرایوته یا لینک اشتباهه.",
        "up_fail": "❌ نتونستم فایل رو تو تلگرام بفرستم (چند بار امتحان کردم).",
        "err": "❌ یه مشکلی پیش اومد: {e}",
        "big": "حجم فایل بیشتر از ۵۰ مگابایته و تلگرام اجازه‌ی ارسالش رو نمیده.",
        "need_start": "❌ اول تو پیوی من /start رو بزن، بعد دوباره امتحان کن.",
        "inl_title": "⬇️ دانلود و ارسال",
        "set": "✅ زبان: فارسی",
        "btn": "🤖 دانلودر اینستاگرام، تیک‌تاک و ...",
    },
    "en": {
        "pick": "🌐 زبان را انتخاب کن / Choose your language",
        "help": ("📥 *Instagram, TikTok, Pinterest, X, SoundCloud & Spotify Downloader*\n\n"
                 "Send a link to a *public* Instagram post/reel/IGTV, TikTok, Pinterest pin, X (Twitter) post, SoundCloud track or a Spotify track and I'll send you the video, photo or song.\n\n"
                 "• *Private chat:* just send the link.\n"
                 "• *Groups:* add me and make me admin; I'll download every link automatically.\n"
                 "• *Anywhere, without adding me:* type `@HedexDl_bot link` and tap the Download result.\n\n"
                 "🎵 Spotify: single track links only; I find the song by title and artist on SoundCloud/YouTube, so it may differ slightly from the original.\n"
                 "⚠️ Private posts aren't supported and files are limited to 50 MB.\n"
                 "Change language with /language."),
        "send_link": "Send a link to a public Instagram, TikTok, Pinterest, X or SoundCloud post, or a Spotify track.",
        "dl": "⏳ Downloading... {p}%",
        "sending": "📤 Sending...",
        "fail": "❌ Download failed (the post may be private or the link is wrong).",
        "up_fail": "❌ Sending to Telegram failed (retried several times).",
        "err": "❌ Error: {e}",
        "big": "The file is over 50 MB and Telegram doesn't allow sending it.",
        "need_start": "❌ Send /start to me in a private chat first, then try again.",
        "inl_title": "⬇️ Download & send",
        "set": "✅ Language: English",
        "btn": "🤖 Instagram, TikTok & more downloader",
    },
}


def t(uid, key, **kw):
    s = TX[LANG.get(uid, "fa")][key]
    return s.format(**kw) if kw else s


def lang_keyboard():
    return {"inline_keyboard": [[{"text": "🇮🇷 فارسی", "callback_data": "lang:fa"},
                                 {"text": "🇬🇧 English", "callback_data": "lang:en"}]]}


BOT_USER = os.environ.get("BOT_USERNAME", "HedexDl_bot")


def promo_markup(uid):
    return {"inline_keyboard": [[{"text": t(uid, "btn"), "url": f"https://t.me/{BOT_USER}"}]]}


def find_link(text):
    for rx in (IG, TT, PIN, XT, SC, SP):
        m = rx.search(text or "")
        if m:
            return m.group(0)
    return None


def call(method, **kw):
    return requests.post(f"{API}/{method}", timeout=120, **kw)


# ---------- download ----------
def parse_caption(body):
    m = re.search(r'class="CaptionUsername"[^>]*>([^<]*)</a>(.*?)<div class="CaptionComments"', body, re.S)
    if not m:
        return ""
    user, rest = m.group(1).strip(), m.group(2)
    rest = re.sub(r"<br\s*/?>", "\n", rest)
    rest = html.unescape(re.sub(r"<[^>]+>", "", rest)).replace("\xa0", " ").strip()
    rest = re.sub(r"\n{3,}", "\n\n", rest)
    text = f"📸 {user}" + (f"\n\n{rest}" if rest else "")
    return text[:1020] + ("…" if len(text) > 1020 else "")


def embed_download(url, out, progress=None):
    m = re.search(r"instagram\.com/(?:[\w.]+/)?(?:p|reel|reels|tv)/([\w\-]+)", url)
    if not m:
        return [], ""
    body = requests.get(f"https://www.instagram.com/p/{m.group(1)}/embed/captioned/", headers=UA, timeout=60).text
    caption = parse_caption(body)
    link, ext = None, ".jpg"
    v = re.search(r'video_url\\?":\\?"(.*?)\\?"', body)
    if v:
        link = re.sub(r"\\+/", "/", v.group(1))
        link = re.sub(r"\\+u0026", "&", link).replace("&amp;", "&")
        ext = ".mp4"
    else:
        i = re.search(r'class="EmbeddedMediaImage"[^>]*?src="([^"]+)"', body)
        if i:
            link = html.unescape(i.group(1))
    if not link:
        return [], caption
    path = os.path.join(out, m.group(1) + ext)
    with requests.get(link, stream=True, timeout=(10, 30), headers=UA) as d:
        d.raise_for_status()
        total = int(d.headers.get("content-length") or 0)
        got = 0
        with open(path, "wb") as f:
            for chunk in d.iter_content(65536):
                f.write(chunk)
                got += len(chunk)
                if progress and total:
                    progress(got * 100 // total)
    return [path], caption


def ig_download(url, out, progress=None):
    caption = ""
    for attempt in range(3):
        try:
            for f in os.listdir(out):
                os.remove(os.path.join(out, f))
            files, caption = embed_download(url, out, progress)
            if files:
                return files, caption
            break
        except Exception as e:
            print("embed fail", attempt, e, flush=True)
            time.sleep(2)
    for c in (
        [sys.executable, "-m", "yt_dlp", "-o", os.path.join(out, "%(id)s.%(ext)s"), "--no-playlist", url],
        [sys.executable, "-m", "gallery_dl", "-D", out, url],
    ):
        try:
            subprocess.run(c, capture_output=True, text=True, timeout=300)
        except Exception:
            continue
        files = [os.path.join(out, f) for f in sorted(os.listdir(out))]
        files = [f for f in files if os.path.splitext(f)[1].lower() in VIDEO | IMAGE]
        if files:
            return files, caption
    return [], caption


def short(text, n=1020):
    text = (text or "").strip()
    return text[:n] + ("…" if len(text) > n else "")


def ytdlp_download(url, out, progress=None):
    import yt_dlp

    def hook(d):
        if d.get("status") == "downloading" and progress:
            tot = d.get("total_bytes") or d.get("total_bytes_estimate")
            if tot:
                progress(int(d["downloaded_bytes"] * 100 / tot))

    opts = {"outtmpl": os.path.join(out, "%(id)s.%(ext)s"), "noplaylist": True, "quiet": True, "noprogress": True,
            "no_warnings": True, "progress_hooks": [hook], "format": "b[ext=mp4]/b/bv*+ba",
            "socket_timeout": 30, "retries": 5}
    with yt_dlp.YoutubeDL(opts) as y:
        info = y.extract_info(url, download=True)
    who = info.get("uploader") or info.get("channel") or ""
    desc = info.get("description") or info.get("title") or ""
    icon = "𝕏" if XT.search(url) else "🎵"
    cap = (f"{icon} {who}\n\n" if who else "") + desc
    return short(cap)


def gallery_download(url, out):
    import json, glob
    subprocess.run([sys.executable, "-m", "gallery_dl", "-D", out, "--write-metadata", url],
                   capture_output=True, text=True, timeout=300)
    cap = ""
    for j in sorted(glob.glob(os.path.join(out, "*.json"))):
        try:
            d = json.load(open(j, encoding="utf-8"))
            cap = cap or (d.get("description") or d.get("title") or "").strip()
        except Exception:
            pass
        os.remove(j)
    return short(cap)


def list_media(out):
    fs = [os.path.join(out, f) for f in sorted(os.listdir(out))]
    return [f for f in fs if os.path.splitext(f)[1].lower() in VIDEO | IMAGE | AUDIO]


def audio_download(url, out, progress=None, meta=None):
    import yt_dlp

    def hook(d):
        if d.get("status") == "downloading" and progress:
            tot = d.get("total_bytes") or d.get("total_bytes_estimate")
            if tot:
                progress(int(d["downloaded_bytes"] * 100 / tot))

    opts = {"outtmpl": os.path.join(out, "%(id)s.%(ext)s"), "noplaylist": True, "playlist_items": "1", "quiet": True,
            "noprogress": True, "no_warnings": True, "progress_hooks": [hook], "format": "bestaudio/best",
            "socket_timeout": 30, "retries": 5,
            "postprocessors": [{"key": "FFmpegExtractAudio", "preferredcodec": "mp3", "preferredquality": "192"}]}
    with yt_dlp.YoutubeDL(opts) as y:
        info = y.extract_info(url, download=True)
    if info.get("entries"):
        info = info["entries"][0]
    title = (meta or {}).get("title") or info.get("track") or info.get("title") or ""
    who = (meta or {}).get("artist") or info.get("artist") or info.get("uploader") or ""
    for f in os.listdir(out):
        if f.lower().endswith(".mp3"):
            AUDIO_META[os.path.join(out, f)] = (title[:64], who[:64])
    return short(f"🎵 {who} — {title}" if who else f"🎵 {title}")


def spotify_meta(url):
    if "spotify.link" in url:
        url = requests.get(url, headers=UA, timeout=30, allow_redirects=True).url
    m = re.search(r"track/(\w+)", url)
    if not m:
        return None
    body = requests.get(f"https://open.spotify.com/embed/track/{m.group(1)}", headers=UA, timeout=30).text
    n = re.search(r'"name":"((?:[^"\\]|\\.)*)"', body)
    a = re.search(r'"artists":\[\{"name":"((?:[^"\\]|\\.)*)"', body)
    d = re.search(r'"duration":(\d+)', body)
    if not n:
        return None
    dec = lambda x: json.loads('"%s"' % x) if x else ""
    return {"title": dec(n.group(1)), "artist": dec(a.group(1)) if a else "", "duration": int(d.group(1)) / 1000 if d else 0}


def spotify_download(url, out, progress=None):
    import yt_dlp
    meta = spotify_meta(url)
    if not meta:
        return [], ""
    q = f'{meta["artist"]} {meta["title"]}'.strip()
    low = meta["title"].lower()
    for prefix in ("scsearch5", "ytsearch5"):
        try:
            with yt_dlp.YoutubeDL({"quiet": True, "no_warnings": True, "extract_flat": True, "socket_timeout": 30}) as y:
                res = y.extract_info(f"{prefix}:{q}", download=False)
            cands = [e for e in (res.get("entries") or []) if e and e.get("url")]
            good = [e for e in cands if low.split(" (")[0].split(" - ")[0] in (e.get("title") or "").lower()]
            if meta["duration"]:
                near = [e for e in good if e.get("duration") and abs(e["duration"] - meta["duration"]) <= 12]
                good = near or []
            for e in good[:2]:
                try:
                    cap = audio_download(e["url"], out, progress, meta)
                    if list_media(out):
                        return list_media(out), cap + "\n🔗 " + url.split("?")[0]
                except Exception as ex:
                    print("spotify src fail", prefix, str(ex)[:150], flush=True)
        except Exception as ex:
            print("spotify search fail", prefix, str(ex)[:150], flush=True)
    return [], ""


def generic_download(url, out, progress=None):
    # TikTok / Pinterest: yt-dlp first (videos), gallery-dl second (photos)
    caption = ""
    try:
        caption = ytdlp_download(url, out, progress)
    except Exception as e:
        print("yt-dlp fail", str(e)[:200], flush=True)
    if not list_media(out):
        try:
            caption = gallery_download(url, out) or caption
        except Exception as e:
            print("gallery-dl fail", str(e)[:200], flush=True)
    return list_media(out), caption


def download(url, out, progress=None):
    if IG.match(url):
        return ig_download(url, out, progress)
    if SP.match(url):
        return spotify_download(url, out, progress)
    if SC.match(url):
        if "/sets/" in url:
            return [], ""
        try:
            cap = audio_download(url, out, progress)
        except Exception as e:
            print("soundcloud fail", str(e)[:200], flush=True)
            return [], ""
        return list_media(out), cap
    return generic_download(url, out, progress)


# ---------- telegram helpers ----------
def is_video(path):
    return os.path.splitext(path)[1].lower() in VIDEO


def send_file(chat, path, caption="", reply_to=None, uid=None):
    if os.path.getsize(path) > MAX:
        call("sendMessage", json={"chat_id": chat, "text": t(uid or chat, "big")})
        return None
    audio = os.path.splitext(path)[1].lower() in AUDIO
    method, field = ("sendAudio", "audio") if audio else ("sendVideo", "video") if is_video(path) else ("sendPhoto", "photo")
    data = {"chat_id": chat, "caption": caption, "reply_markup": json.dumps(promo_markup(uid or chat))}
    if audio and path in AUDIO_META:
        data["title"], data["performer"] = AUDIO_META[path]
    if is_video(path):
        data["supports_streaming"] = "true"
    if reply_to:
        data["reply_parameters"] = '{"message_id": %d, "allow_sending_without_reply": true}' % reply_to
    r = None
    for attempt in range(4):
        try:
            with open(path, "rb") as f:
                r = call(method, data=data, files={field: f})
            if not r.ok and method != "sendDocument":
                with open(path, "rb") as f:
                    r = call("sendDocument", data=data, files={"document": f})
            if r.ok:
                break
        except Exception as e:
            print("upload fail", attempt, e, flush=True)
            time.sleep(3)
    return r.json().get("result") if r is not None and r.ok else None


def edit_text(chat, mid, text):
    try:
        call("editMessageText", data={"chat_id": chat, "message_id": mid, "text": text})
    except Exception:
        pass


def make_progress(edit, uid):
    state = {"t": 0, "p": -1}

    def progress(p):
        now = time.time()
        if p != state["p"] and (now - state["t"] > 2 or p == 100):
            state["t"], state["p"] = now, p
            edit(t(uid, "dl", p=p))

    return progress


# ---------- stats (stored in a private GitHub repo) ----------
import json, base64, datetime
ADMIN_ID = int(os.environ.get("ADMIN_ID", "0"))
STATS_REPO = os.environ.get("STATS_REPO", "")
STATS_TOKEN = os.environ.get("STATS_TOKEN", "")
STATS = {"total": 0, "fail": 0, "inline": 0, "since": datetime.date.today().isoformat(),
         "sites": {}, "days": {}, "users": {}, "chats": {}}
STATS_LOCK = threading.Lock()
STATS_SHA = [None]
STATS_DIRTY = [False]
GH_H = {"Authorization": "Bearer " + STATS_TOKEN, "Accept": "application/vnd.github+json"}


def stats_load():
    if not (STATS_REPO and STATS_TOKEN):
        return
    try:
        r = requests.get(f"https://api.github.com/repos/{STATS_REPO}/contents/stats.json", headers=GH_H, timeout=30)
        if r.ok:
            j = r.json()
            STATS_SHA[0] = j["sha"]
            STATS.update(json.loads(base64.b64decode(j["content"]).decode()))
            for k, v in STATS.get("lang", {}).items():
                LANG[int(k)] = v
    except Exception as e:
        print("stats load err", e, flush=True)


def stats_save():
    if not (STATS_REPO and STATS_TOKEN) or not STATS_DIRTY[0]:
        return
    with STATS_LOCK:
        body = json.dumps(STATS, ensure_ascii=False, indent=1).encode()
        STATS_DIRTY[0] = False
    try:
        d = {"message": "stats", "content": base64.b64encode(body).decode()}
        if STATS_SHA[0]:
            d["sha"] = STATS_SHA[0]
        r = requests.put(f"https://api.github.com/repos/{STATS_REPO}/contents/stats.json", headers=GH_H, json=d, timeout=30)
        if r.ok:
            STATS_SHA[0] = r.json()["content"]["sha"]
        else:
            STATS_DIRTY[0] = True
            print("stats save err", r.status_code, flush=True)
    except Exception as e:
        STATS_DIRTY[0] = True
        print("stats save err", e, flush=True)


def site_of(url):
    for name, rx in (("instagram", IG), ("tiktok", TT), ("pinterest", PIN), ("x", XT), ("soundcloud", SC), ("spotify", SP)):
        if rx.search(url):
            return name
    return "other"


def uname(u):
    return (("@" + u["username"]) if u.get("username") else (u.get("first_name") or "") + " " + str(u.get("id", ""))).strip()


def stat_seen(user, chat=None):
    if not user:
        return
    with STATS_LOCK:
        e = STATS["users"].setdefault(str(user["id"]), {"n": 0, "name": ""})
        e["name"] = uname(user)
        if chat and chat.get("type") != "private":
            c = STATS["chats"].setdefault(str(chat["id"]), {"n": 0, "title": ""})
            c["title"] = chat.get("title", "")
        STATS_DIRTY[0] = True


def stat_dl(link, user, chat=None, ok=True, inline=False):
    with STATS_LOCK:
        if not ok:
            STATS["fail"] += 1
        else:
            STATS["total"] += 1
            day = datetime.date.today().isoformat()
            STATS["days"][day] = STATS["days"].get(day, 0) + 1
            site = site_of(link)
            STATS["sites"][site] = STATS["sites"].get(site, 0) + 1
            if inline:
                STATS["inline"] += 1
            if user:
                e = STATS["users"].setdefault(str(user["id"]), {"n": 0, "name": ""})
                e["n"] += 1
                e["name"] = uname(user)
            if chat and chat.get("type") != "private":
                c = STATS["chats"].setdefault(str(chat["id"]), {"n": 0, "title": ""})
                c["n"] += 1
                c["title"] = chat.get("title", "")
        STATS_DIRTY[0] = True


def stats_text():
    with STATS_LOCK:
        S = json.loads(json.dumps(STATS))
    today = datetime.date.today()
    day = lambda i: S["days"].get((today - datetime.timedelta(days=i)).isoformat(), 0)
    week = sum(day(i) for i in range(7))
    month = sum(day(i) for i in range(30))
    top_u = sorted(S["users"].items(), key=lambda x: -x[1]["n"])[:5]
    top_c = sorted(S["chats"].items(), key=lambda x: -x[1]["n"])[:5]
    L = ["📊 آمار ربات (از %s)" % S["since"], "",
         "✅ کل دانلودها: %d" % S["total"],
         "📅 امروز: %d | دیروز: %d" % (day(0), day(1)),
         "🗓 ۷ روز اخیر: %d | ۳۰ روز اخیر: %d" % (week, month),
         "❌ خطاها: %d" % S["fail"],
         "🔎 اینلاین: %d" % S["inline"], "",
         "🌐 سرویس‌ها: " + "، ".join("%s %d" % (k, v) for k, v in S["sites"].items()),
         "👥 کاربران: %d | گروه‌ها: %d" % (len(S["users"]), len(S["chats"]))]
    if top_u:
        L += ["", "🏆 فعال‌ترین کاربران:"] + ["%s: %d" % (v["name"], v["n"]) for k, v in top_u if v["n"]]
    if top_c:
        L += ["", "💬 فعال‌ترین گروه‌ها:"] + ["%s: %d" % (v["title"] or k, v["n"]) for k, v in top_c if v["n"]]
    return chr(10).join(L)


def stats_loop():
    while True:
        time.sleep(60)
        stats_save()


# ---------- chat messages (private + groups) ----------
def handle_message(msg):
    chat = msg["chat"]["id"]
    private = msg["chat"]["type"] == "private"
    uid = (msg.get("from") or {}).get("id", chat)
    text = msg.get("text") or msg.get("caption") or ""
    cmd = text.split()[0].split("@")[0].lower() if text.startswith("/") else ""
    stat_seen(msg.get("from"), msg["chat"])
    if cmd == "/stats":
        if uid == ADMIN_ID:
            stats_save()
            call("sendMessage", json={"chat_id": chat, "text": stats_text()})
        return
    if cmd in ("/start", "/language", "/lang"):
        if cmd == "/start" and uid in LANG:
            call("sendMessage", json={"chat_id": chat, "text": t(uid, "help"), "parse_mode": "Markdown"})
        else:
            call("sendMessage", json={"chat_id": chat, "text": t(uid, "pick"), "reply_markup": lang_keyboard()})
        return
    if cmd == "/help":
        call("sendMessage", json={"chat_id": chat, "text": t(uid, "help"), "parse_mode": "Markdown"})
        return
    link = find_link(text)
    reply = {"message_id": msg["message_id"], "allow_sending_without_reply": True}
    if not link:
        if private:
            call("sendMessage", json={"chat_id": chat, "text": t(uid, "send_link"), "reply_parameters": reply})
        return
    r = call("sendMessage", json={"chat_id": chat, "text": t(uid, "dl", p=0), "reply_parameters": reply}).json()
    if not r.get("ok"):
        return
    mid = r["result"]["message_id"]
    out = tempfile.mkdtemp()
    try:
        files, caption = download(link, out, make_progress(lambda x: edit_text(chat, mid, x), uid))
        if not files:
            stat_dl(link, msg.get("from"), msg["chat"], ok=False)
            edit_text(chat, mid, t(uid, "fail"))
            return
        edit_text(chat, mid, t(uid, "sending"))
        sent = 0
        for i, f in enumerate(files[:10]):
            if send_file(chat, f, caption if i == 0 else "", msg["message_id"] if i == 0 else None, uid):
                sent += 1
        if not sent:
            edit_text(chat, mid, t(uid, "up_fail"))
            return
        stat_dl(link, msg.get("from"), msg["chat"])
        call("deleteMessage", data={"chat_id": chat, "message_id": mid})
    except Exception as e:
        stat_dl(link, msg.get("from"), msg["chat"], ok=False)
        edit_text(chat, mid, t(uid, "err", e=e))
    finally:
        shutil.rmtree(out, ignore_errors=True)


# ---------- inline mode: @bot <link> ----------
def handle_inline_query(q):
    link = find_link(q.get("query", ""))
    if not link:
        results = []
    else:
        results = [{
            "type": "article",
            "id": str(abs(hash(link)))[:32],
            "title": t(q["from"]["id"], "inl_title"),
            "description": link[:80],
            "input_message_content": {"message_text": t(q["from"]["id"], "dl", p=0)},
            "reply_markup": {"inline_keyboard": [[{"text": "🔗 Link", "url": link}]]},
        }]
    call("answerInlineQuery", json={"inline_query_id": q["id"], "results": results, "cache_time": 0, "is_personal": True})


def handle_chosen(c):
    imid, user = c.get("inline_message_id"), c["from"]["id"]
    link = find_link(c.get("query", ""))
    if not imid or not link:
        return

    def edit(text):
        try:
            call("editMessageText", data={"inline_message_id": imid, "text": text})
        except Exception:
            pass

    out = tempfile.mkdtemp()
    try:
        files, caption = download(link, out, make_progress(edit, user))
        if not files:
            stat_dl(link, c["from"], ok=False)
            edit(t(user, "fail"))
            return
        edit(t(user, "sending"))
        # inline messages can't take uploads: upload privately to get a file_id, then swap it in
        res = send_file(user, files[0], caption, None, user)
        if not res:
            edit(t(user, "need_start"))
            return
        if res.get("audio"):
            typ, fid = "audio", res["audio"]["file_id"]
        elif res.get("video"):
            typ, fid = "video", res["video"]["file_id"]
        elif res.get("photo"):
            typ, fid = "photo", res["photo"][-1]["file_id"]
        else:
            typ, fid = "document", res["document"]["file_id"]
        import json
        r = call("editMessageMedia", data={"inline_message_id": imid, "media": json.dumps({"type": typ, "media": fid, "caption": caption}),
                                                                 "reply_markup": json.dumps(promo_markup(user))})
        if r.ok:
            stat_dl(link, c["from"], inline=True)
            call("deleteMessage", data={"chat_id": user, "message_id": res["message_id"]})
        else:
            edit("❌ ارسال در اینلاین نشد: " + r.text[:100])
    except Exception as e:
        edit(t(user, "err", e=e))
    finally:
        shutil.rmtree(out, ignore_errors=True)


def handle_callback(cb):
    data = cb.get("data", "")
    uid = cb["from"]["id"]
    if not data.startswith("lang:"):
        return
    LANG[uid] = "en" if data.endswith("en") else "fa"
    with STATS_LOCK:
        STATS.setdefault("lang", {})[str(uid)] = LANG[uid]
        STATS_DIRTY[0] = True
    call("answerCallbackQuery", data={"callback_query_id": cb["id"], "text": t(uid, "set")})
    m = cb.get("message")
    if m:
        call("editMessageText", json={"chat_id": m["chat"]["id"], "message_id": m["message_id"],
                                      "text": t(uid, "help"), "parse_mode": "Markdown"})


ACTIVE = [0]


def run(fn, arg):
    with STATS_LOCK:
        ACTIVE[0] += 1
    try:
        with SLOTS:
            try:
                fn(arg)
            except Exception as e:
                print("handler err", e, flush=True)
    finally:
        with STATS_LOCK:
            ACTIVE[0] -= 1


# ---------- leader lock: seamless hand-over between GitHub runs ----------
ME = "%s-%d" % (os.environ.get("GITHUB_RUN_ID", "local"), int(time.time()))
STALE = 150
HANDOFF_AFTER = int(os.environ.get("HANDOFF_AFTER", "19000"))
LOCK_URL = f"https://api.github.com/repos/{STATS_REPO}/contents/lock.json"
STOP = threading.Event()           # lost leadership -> exit now
HANDOFF_READY = threading.Event()  # a fresh successor is waiting
HANDOFF_ON = [False]


def lock_get():
    r = requests.get(LOCK_URL, headers=GH_H, timeout=30)
    if r.status_code == 404:
        return {}, None
    r.raise_for_status()
    j = r.json()
    return json.loads(base64.b64decode(j["content"]).decode()), j["sha"]


def lock_put(d, sha):
    body = {"message": "lock", "content": base64.b64encode(json.dumps(d).encode()).decode()}
    if sha:
        body["sha"] = sha
    r = requests.put(LOCK_URL, headers=GH_H, json=body, timeout=30)
    return r.ok


def lock_update(fn):
    """read-modify-write with retries; fn(d) returns new d or None to abort"""
    for i in range(5):
        try:
            d, sha = lock_get()
            d = fn(d)
            if d is None:
                return None
            if lock_put(d, sha):
                return d
        except Exception as e:
            print("lock err", e, flush=True)
        time.sleep(1 + i)
    return None


def dispatch_next():
    repo = os.environ.get("GITHUB_REPOSITORY")
    if not repo:
        return
    try:
        r = requests.post(f"https://api.github.com/repos/{repo}/actions/workflows/bot.yml/dispatches",
                          headers=GH_H, json={"ref": os.environ.get("GITHUB_REF_NAME", "main")}, timeout=30)
        print("dispatch", r.status_code, flush=True)
    except Exception as e:
        print("dispatch err", e, flush=True)


def acquire(deadline):
    """block until this instance is leader (True) or should exit (False)"""
    while time.time() < deadline:
        try:
            d, sha = lock_get()
        except Exception as e:
            print("lock read err", e, flush=True)
            time.sleep(5)
            continue
        now = time.time()
        if d.get("owner") == ME:
            return True
        if not d.get("owner") or now - d.get("ts", 0) > STALE:
            if lock_put({"owner": ME, "ts": now}, sha):
                return True
            continue
        if not d.get("handoff"):
            print("a leader is active; exiting", flush=True)
            return False
        nxt = d.get("next")
        if nxt and nxt != ME and now - d.get("next_ts", 0) < STALE:
            print("another successor exists; exiting", flush=True)
            return False
        d["next"], d["next_ts"] = ME, now
        lock_put(d, sha)
        time.sleep(3)
    return False


def heartbeat():
    while not STOP.is_set():
        time.sleep(30)

        def f(d):
            if d.get("owner") != ME:
                return None
            d["ts"] = time.time()
            return d

        try:
            d, _ = lock_get()
            if d.get("owner") != ME:
                print("lost leadership", flush=True)
                STOP.set()
                return
            if d.get("handoff") and d.get("next") and time.time() - d.get("next_ts", 0) < 60:
                HANDOFF_READY.set()
        except Exception as e:
            print("hb read err", e, flush=True)
            continue
        lock_update(f)


def start_handoff():
    def f(d):
        if d.get("owner") != ME:
            return None
        d["handoff"] = True
        d["ts"] = time.time()
        return d

    if lock_update(f):
        HANDOFF_ON[0] = True
        dispatch_next()


def finish_handoff():
    """wait for in-flight work, save stats, give the lock to the successor"""
    t0 = time.time()
    while ACTIVE[0] > 0 and time.time() - t0 < 240:
        time.sleep(2)
    stats_save()

    def f(d):
        if d.get("owner") != ME or not d.get("next"):
            return None
        return {"owner": d["next"], "ts": time.time()}

    lock_update(f)
    print("handed over", flush=True)


def poll_loop(end, use_lock):
    offset = None
    started = time.time()
    while not end or time.time() < end:
        if use_lock:
            if STOP.is_set():
                return
            if not HANDOFF_ON[0] and time.time() - started > HANDOFF_AFTER:
                start_handoff()
            if HANDOFF_READY.is_set():
                break
        try:
            r = requests.get(f"{API}/getUpdates", timeout=60, params={
                "timeout": 20, "offset": offset,
                "allowed_updates": '["message","inline_query","chosen_inline_result","callback_query"]'}).json()
            for u in r.get("result", []):
                offset = u["update_id"] + 1
                for key, fn in (("message", handle_message), ("inline_query", handle_inline_query), ("chosen_inline_result", handle_chosen), ("callback_query", handle_callback)):
                    if key in u:
                        threading.Thread(target=run, args=(fn, u[key])).start()
        except Exception as e:
            print("err", e, flush=True)
            time.sleep(3)
    if use_lock and HANDOFF_READY.is_set():
        try:  # confirm everything handled so the successor does not repeat it
            requests.get(f"{API}/getUpdates", timeout=30, params={"timeout": 0, "offset": offset, "limit": 1})
        except Exception:
            pass
        finish_handoff()


def main():
    end = time.time() + int(os.environ["MAX_RUNTIME"]) if os.environ.get("MAX_RUNTIME") else None
    use_lock = bool(STATS_REPO and STATS_TOKEN and os.environ.get("GITHUB_RUN_ID"))
    if use_lock:
        if not acquire(time.time() + 2400):
            return
        threading.Thread(target=heartbeat, daemon=True).start()
    stats_load()
    threading.Thread(target=stats_loop, daemon=True).start()
    me = call("getMe").json()
    print("bot:", me.get("result", {}).get("username"), "leader", ME, flush=True)
    poll_loop(end, use_lock)
    stats_save()
    time.sleep(1)


if __name__ == "__main__":
    main()
