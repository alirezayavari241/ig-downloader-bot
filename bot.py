import os, re, sys, time, html, shutil, tempfile, threading, subprocess, requests

TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
API = f"https://api.telegram.org/bot{TOKEN}"
IG = re.compile(r"https?://(?:www\.)?instagram\.com/(?:[\w.]+/)?(?:p|reel|reels|tv)/[\w\-]+[^\s]*", re.I)
VIDEO = {".mp4", ".mov", ".webm", ".mkv"}
IMAGE = {".jpg", ".jpeg", ".png", ".webp"}
MAX = 49 * 1024 * 1024
UA = {"User-Agent": "Mozilla/5.0"}
SLOTS = threading.Semaphore(4)
LANG = {}  # user_id -> "fa" | "en" (kept in memory; default fa)
TX = {
    "fa": {
        "pick": "🌐 زبانت رو انتخاب کن / Choose your language",
        "help": ("📥 *دانلودر اینستاگرام*\n\n"
                 "لینک پست، ریل یا IGTV *عمومی* اینستاگرام رو برام بفرست تا ویدیو یا عکسش رو همراه کپشن برات بفرستم.\n\n"
                 "• *پیوی:* فقط لینک رو بفرست.\n"
                 "• *گروه:* منو اد کن و ادمین کن؛ هر لینکی بیاد خودم دانلودش می‌کنم.\n"
                 "• *هرجای دیگه، بدون اد کردن من:* بنویس `@HedexDl_bot لینک` و روی گزینه‌ی «دانلود و ارسال» بزن.\n\n"
                 "⚠️ پست‌های پرایوت رو نمی‌تونم دانلود کنم و حجم فایل هم نباید بیشتر از ۵۰ مگابایت باشه.\n"
                 "برای عوض کردن زبان /language رو بزن."),
        "send_link": "لینک یه پست، ریل یا IGTV عمومی اینستاگرام رو بفرست.",
        "dl": "⏳ دارم دانلود می‌کنم... {p}٪",
        "sending": "📤 دارم می‌فرستم...",
        "fail": "❌ دانلود نشد؛ شاید پست پرایوته یا لینک اشتباهه.",
        "up_fail": "❌ نتونستم فایل رو تو تلگرام بفرستم (چند بار امتحان کردم).",
        "err": "❌ یه مشکلی پیش اومد: {e}",
        "big": "حجم فایل بیشتر از ۵۰ مگابایته و تلگرام اجازه‌ی ارسالش رو نمیده.",
        "need_start": "❌ اول تو پیوی من /start رو بزن، بعد دوباره امتحان کن.",
        "inl_title": "⬇️ دانلود و ارسال",
        "set": "✅ زبان: فارسی",
    },
    "en": {
        "pick": "🌐 زبان را انتخاب کن / Choose your language",
        "help": ("📥 *Instagram Downloader*\n\n"
                 "Send a link to a *public* Instagram post, reel or IGTV and I'll send you the video/photo with its caption.\n\n"
                 "• *Private chat:* just send the link.\n"
                 "• *Groups:* add me and make me admin; I'll download every link automatically.\n"
                 "• *Anywhere, without adding me:* type `@HedexDl_bot link` and tap the Download result.\n\n"
                 "⚠️ Private posts aren't supported and files are limited to 50 MB.\n"
                 "Change language with /language."),
        "send_link": "Send a link to a public Instagram post, reel or IGTV.",
        "dl": "⏳ Downloading... {p}%",
        "sending": "📤 Sending...",
        "fail": "❌ Download failed (the post may be private or the link is wrong).",
        "up_fail": "❌ Sending to Telegram failed (retried several times).",
        "err": "❌ Error: {e}",
        "big": "The file is over 50 MB and Telegram doesn't allow sending it.",
        "need_start": "❌ Send /start to me in a private chat first, then try again.",
        "inl_title": "⬇️ Download & send",
        "set": "✅ Language: English",
    },
}


def t(uid, key, **kw):
    s = TX[LANG.get(uid, "fa")][key]
    return s.format(**kw) if kw else s


def lang_keyboard():
    return {"inline_keyboard": [[{"text": "🇮🇷 فارسی", "callback_data": "lang:fa"},
                                 {"text": "🇬🇧 English", "callback_data": "lang:en"}]]}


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


def download(url, out, progress=None):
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


# ---------- telegram helpers ----------
def is_video(path):
    return os.path.splitext(path)[1].lower() in VIDEO


def send_file(chat, path, caption="", reply_to=None, uid=None):
    if os.path.getsize(path) > MAX:
        call("sendMessage", json={"chat_id": chat, "text": t(uid or chat, "big")})
        return None
    method, field = ("sendVideo", "video") if is_video(path) else ("sendPhoto", "photo")
    data = {"chat_id": chat, "caption": caption}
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


# ---------- chat messages (private + groups) ----------
def handle_message(msg):
    chat = msg["chat"]["id"]
    private = msg["chat"]["type"] == "private"
    uid = (msg.get("from") or {}).get("id", chat)
    text = msg.get("text") or msg.get("caption") or ""
    cmd = text.split()[0].split("@")[0].lower() if text.startswith("/") else ""
    if cmd in ("/start", "/language", "/lang"):
        if cmd == "/start" and uid in LANG:
            call("sendMessage", json={"chat_id": chat, "text": t(uid, "help"), "parse_mode": "Markdown"})
        else:
            call("sendMessage", json={"chat_id": chat, "text": t(uid, "pick"), "reply_markup": lang_keyboard()})
        return
    if cmd == "/help":
        call("sendMessage", json={"chat_id": chat, "text": t(uid, "help"), "parse_mode": "Markdown"})
        return
    m = IG.search(text)
    reply = {"message_id": msg["message_id"], "allow_sending_without_reply": True}
    if not m:
        if private:
            call("sendMessage", json={"chat_id": chat, "text": t(uid, "send_link"), "reply_parameters": reply})
        return
    r = call("sendMessage", json={"chat_id": chat, "text": t(uid, "dl", p=0), "reply_parameters": reply}).json()
    if not r.get("ok"):
        return
    mid = r["result"]["message_id"]
    out = tempfile.mkdtemp()
    try:
        files, caption = download(m.group(0), out, make_progress(lambda x: edit_text(chat, mid, x), uid))
        if not files:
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
        call("deleteMessage", data={"chat_id": chat, "message_id": mid})
    except Exception as e:
        edit_text(chat, mid, t(uid, "err", e=e))
    finally:
        shutil.rmtree(out, ignore_errors=True)


# ---------- inline mode: @bot <link> ----------
def handle_inline_query(q):
    m = IG.search(q.get("query", ""))
    if not m:
        results = []
    else:
        results = [{
            "type": "article",
            "id": str(abs(hash(m.group(0))))[:32],
            "title": t(q["from"]["id"], "inl_title"),
            "description": m.group(0)[:80],
            "input_message_content": {"message_text": t(q["from"]["id"], "dl", p=0)},
            "reply_markup": {"inline_keyboard": [[{"text": "اینستاگرام", "url": m.group(0)}]]},
        }]
    call("answerInlineQuery", json={"inline_query_id": q["id"], "results": results, "cache_time": 0, "is_personal": True})


def handle_chosen(c):
    imid, user = c.get("inline_message_id"), c["from"]["id"]
    m = IG.search(c.get("query", ""))
    if not imid or not m:
        return

    def edit(text):
        try:
            call("editMessageText", data={"inline_message_id": imid, "text": text})
        except Exception:
            pass

    out = tempfile.mkdtemp()
    try:
        files, caption = download(m.group(0), out, make_progress(edit, user))
        if not files:
            edit(t(user, "fail"))
            return
        edit(t(user, "sending"))
        # inline messages can't take uploads: upload privately to get a file_id, then swap it in
        res = send_file(user, files[0], caption, None, user)
        if not res:
            edit(t(user, "need_start"))
            return
        if res.get("video"):
            typ, fid = "video", res["video"]["file_id"]
        elif res.get("photo"):
            typ, fid = "photo", res["photo"][-1]["file_id"]
        else:
            typ, fid = "document", res["document"]["file_id"]
        import json
        r = call("editMessageMedia", data={"inline_message_id": imid, "media": json.dumps({"type": typ, "media": fid, "caption": caption})})
        if r.ok:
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
    call("answerCallbackQuery", data={"callback_query_id": cb["id"], "text": t(uid, "set")})
    m = cb.get("message")
    if m:
        call("editMessageText", json={"chat_id": m["chat"]["id"], "message_id": m["message_id"],
                                      "text": t(uid, "help"), "parse_mode": "Markdown"})


def run(fn, arg):
    with SLOTS:
        try:
            fn(arg)
        except Exception as e:
            print("handler err", e, flush=True)


def main():
    me = call("getMe").json()
    print("bot:", me.get("result", {}).get("username"), flush=True)
    end = time.time() + int(os.environ["MAX_RUNTIME"]) if os.environ.get("MAX_RUNTIME") else None
    offset = None
    while not end or time.time() < end:
        try:
            r = requests.get(f"{API}/getUpdates", timeout=60, params={
                "timeout": 30, "offset": offset,
                "allowed_updates": '["message","inline_query","chosen_inline_result","callback_query"]'}).json()
            for u in r.get("result", []):
                offset = u["update_id"] + 1
                for key, fn in (("message", handle_message), ("inline_query", handle_inline_query), ("chosen_inline_result", handle_chosen), ("callback_query", handle_callback)):
                    if key in u:
                        threading.Thread(target=run, args=(fn, u[key])).start()
        except Exception as e:
            print("err", e, flush=True)
            time.sleep(3)
    time.sleep(1)


if __name__ == "__main__":
    main()
