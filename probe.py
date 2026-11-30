import os, json, time, tempfile, base64, requests, traceback
import bot
res = {}
def step(name, fn):
    t0 = time.time()
    try:
        res[name] = fn()
    except Exception:
        res[name] = "ERR " + traceback.format_exc()[-500:]
    res[name + "_s"] = int(time.time() - t0)

U = "https://www.youtube.com/watch?v=jNQXAC9IVRw"
S = {}
step("info", lambda: (S.update(info=bot.yt_info(U)), (S["info"]["title"], S["info"]["duration"]))[1])
step("opts", lambda: (S.update(opts=bot.yt_options(S["info"])), S["opts"])[1])
def dl(key):
    out = tempfile.mkdtemp(); pr = []
    est = [o for o in S["opts"] if o[0] == key][0][3]
    cap = bot.yt_download(U, out, key, est, lambda p: pr.append(p))
    fs = bot.list_media(out); S[key] = fs
    return {"files": [(os.path.basename(f), os.path.getsize(f)) for f in fs], "cap": cap, "prog": pr[-3:]}
step("v360", lambda: dl("v360"))
step("v720", lambda: dl("v720"))
step("audio", lambda: dl("a"))
def clip():
    c = bot.make_clip(S["a"][0]); S["clip"] = c; return len(c) if c else None
step("clip", clip)
step("fetch_clip", lambda: len(bot.fetch_clip(U) or b""))
# a famous song for shazam
def famous():
    out = tempfile.mkdtemp()
    bot.audio_download("https://www.youtube.com/watch?v=dQw4w9WgXcQ", out, None, None, "128")
    c = bot.make_clip(bot.list_media(out)[0]); S["famous"] = c
    return bot.shazam_recognize(c)
step("shazam_famous", famous)
step("shazam_zoo", lambda: bot.shazam_recognize(S["clip"]))
step("inline_default", lambda: (lambda o: [bot.os.path.basename(x) for x in bot.yt_default(U, o)[0]])(tempfile.mkdtemp()))
# telegram: keyboard + audio with song button, sent to owner then deleted
def tg():
    chat = int(os.environ["ADMIN_ID"]); out = {}
    rows = [[{"text": "🎬 360p • ~1 MB", "callback_data": "yt:abc:v360"}], [{"text": "🎧 test", "callback_data": "yt:abc:a"}],
            [{"text": "🎵 test", "callback_data": "song:abc"}]]
    r = bot.call("sendMessage", json={"chat_id": chat, "text": "🧪 test (will be deleted)", "reply_markup": {"inline_keyboard": rows}}).json()
    out["msg"] = r.get("ok") or r
    if r.get("ok"):
        bot.call("deleteMessage", data={"chat_id": chat, "message_id": r["result"]["message_id"]})
    for key in ("v360", "a"):
        if S.get(key):
            sent = bot.send_file(chat, S[key][0], "test", None, chat, [[{"text": "🎵 test", "callback_data": "song:abc"}]])
            out[key] = bool(sent)
            if sent:
                bot.call("deleteMessage", data={"chat_id": chat, "message_id": sent["message_id"]})
    return out
step("telegram", tg)
H = {"Authorization": "Bearer " + os.environ["STATS_TOKEN"]}
Uu = "https://api.github.com/repos/alirezayavari241/ig-bot-stats/contents/probe.json"
g = requests.get(Uu, headers=H).json()
d = {"message": "probe", "content": base64.b64encode(json.dumps(res, ensure_ascii=False, indent=1, default=str).encode()).decode()}
if "sha" in g: d["sha"] = g["sha"]
print(requests.put(Uu, headers=H, json=d).status_code)
