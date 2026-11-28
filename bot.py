import os, re, sys, time, shutil, tempfile, subprocess, requests

TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
API = f"https://api.telegram.org/bot{TOKEN}"
IG = re.compile(r"https?://(?:www\.)?instagram\.com/(?:p|reel|reels|tv)/[\w\-]+[^\s]*", re.I)
VIDEO = {".mp4", ".mov", ".webm", ".mkv"}
IMAGE = {".jpg", ".jpeg", ".png", ".webp"}
MAX = 49 * 1024 * 1024


def call(method, **kw):
    return requests.post(f"{API}/{method}", timeout=120, **kw)


def say(chat, text):
    call("sendMessage", data={"chat_id": chat, "text": text})


def embed_download(url, out, progress=None):
    import html, json
    m = re.search(r"instagram\.com/(?:p|reel|reels|tv)/([\w\-]+)", url)
    if not m:
        return []
    r = requests.get(f"https://www.instagram.com/p/{m.group(1)}/embed/captioned/",
                     headers={"User-Agent": "Mozilla/5.0"}, timeout=60)
    body = r.text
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
        return []
    path = os.path.join(out, m.group(1) + ext)
    with requests.get(link, stream=True, timeout=(10, 30), headers={"User-Agent": "Mozilla/5.0"}) as d:
        d.raise_for_status()
        with open(path, "wb") as f:
            total = int(d.headers.get("content-length") or 0)
            got = 0
            for chunk in d.iter_content(65536):
                f.write(chunk)
                got += len(chunk)
                if progress and total:
                    progress(got * 100 // total)
    return [path]


def download(url, out, progress=None):
    try:
        files = embed_download(url, out, progress)
        if files:
            return files, ""
    except Exception as e:
        print("embed fail", e, flush=True)
    cmds = [
        [sys.executable, "-m", "yt_dlp", "-o", os.path.join(out, "%(id)s.%(ext)s"), "--no-playlist", url],
        [sys.executable, "-m", "gallery_dl", "-D", out, url],
    ]
    err = ""
    for c in cmds:
        r = subprocess.run(c, capture_output=True, text=True, timeout=300)
        files = [os.path.join(out, f) for f in sorted(os.listdir(out))]
        files = [f for f in files if os.path.splitext(f)[1].lower() in VIDEO | IMAGE]
        if files:
            return files, ""
        err = (r.stderr or r.stdout)[-300:]
    return [], err


def send_file(chat, path):
    ext = os.path.splitext(path)[1].lower()
    if os.path.getsize(path) > MAX:
        say(chat, "فایل بزرگ‌تر از ۵۰ مگابایت است و تلگرام اجازه ارسال نمی‌دهد.")
        return
    method, field = ("sendVideo", "video") if ext in VIDEO else ("sendPhoto", "photo")
    with open(path, "rb") as f:
        r = call(method, data={"chat_id": chat}, files={field: f})
    if not r.ok:
        with open(path, "rb") as f:
            call("sendDocument", data={"chat_id": chat}, files={"document": f})


def edit(chat, mid, text):
    try:
        call("editMessageText", data={"chat_id": chat, "message_id": mid, "text": text})
    except Exception:
        pass


def handle(msg):
    chat = msg["chat"]["id"]
    text = msg.get("text", "")
    reply = {"message_id": msg["message_id"], "allow_sending_without_reply": True}
    m = IG.search(text)
    if not m:
        call("sendMessage", json={"chat_id": chat, "text": "لینک یک پست، ریل یا IGTV عمومی اینستاگرام را بفرست.", "reply_parameters": reply})
        return
    r = call("sendMessage", json={"chat_id": chat, "text": "⏳ در حال دانلود... ۰٪", "reply_parameters": reply}).json()
    mid = r["result"]["message_id"]
    state = {"t": 0, "p": -1}

    def progress(p):
        now = time.time()
        if p != state["p"] and (now - state["t"] > 2 or p == 100):
            state["t"], state["p"] = now, p
            edit(chat, mid, f"⏳ در حال دانلود... {p}٪")

    out = tempfile.mkdtemp()
    try:
        files, err = download(m.group(0), out, progress)
        if not files:
            edit(chat, mid, "❌ دانلود نشد (شاید پست خصوصی است یا لینک اشتباه).")
            return
        edit(chat, mid, "📤 در حال ارسال...")
        for f in files[:10]:
            send_file(chat, f)
        call("deleteMessage", data={"chat_id": chat, "message_id": mid})
    except Exception as e:
        edit(chat, mid, f"❌ خطا: {e}")
    finally:
        shutil.rmtree(out, ignore_errors=True)


def serve():
    import threading, http.server

    class H(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200); self.end_headers(); self.wfile.write(b"ok")
        def log_message(self, *a):
            pass
    threading.Thread(target=http.server.HTTPServer(("0.0.0.0", 7860), H).serve_forever, daemon=True).start()


def main():
    end = time.time() + int(os.environ.get("MAX_RUNTIME", "0") or 0) if os.environ.get("MAX_RUNTIME") else None
    me = call("getMe").json()
    print("bot:", me.get("result", {}).get("username"), flush=True)
    offset = None
    while not end or time.time() < end:
        try:
            r = requests.get(f"{API}/getUpdates", params={"timeout": 30, "offset": offset}, timeout=60).json()
            for u in r.get("result", []):
                offset = u["update_id"] + 1
                if "message" in u:
                    handle(u["message"])
        except Exception as e:
            print("err", e, flush=True)
            time.sleep(3)


if __name__ == "__main__":
    main()
