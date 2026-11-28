import os, json, time, tempfile, base64, requests, shutil, traceback
os.environ.setdefault("TELEGRAM_BOT_TOKEN", "x")
import bot
res = {"ffmpeg": shutil.which("ffmpeg")}
for name, fn in [("sc", lambda o: bot.audio_download("https://soundcloud.com/forss/flickermood", o)),
                 ("spmeta", lambda o: bot.spotify_meta("https://open.spotify.com/track/4cOdK2wGLETKBW3PvgPWqT")),
                 ("yt", lambda o: bot.audio_download("ytsearch1:rick astley never gonna give you up", o)),
                 ("sp", lambda o: bot.spotify_download("https://open.spotify.com/track/4cOdK2wGLETKBW3PvgPWqT", o))]:
    out = tempfile.mkdtemp()
    try:
        r = fn(out)
        res[name] = {"ok": str(r)[:200], "files": os.listdir(out)}
    except Exception as e:
        res[name] = {"err": traceback.format_exc()[-600:]}
H = {"Authorization": "Bearer " + os.environ["STATS_TOKEN"]}
U = "https://api.github.com/repos/alirezayavari241/ig-bot-stats/contents/probe.json"
g = requests.get(U, headers=H).json()
d = {"message": "probe", "content": base64.b64encode(json.dumps(res, ensure_ascii=False, indent=1).encode()).decode()}
if "sha" in g: d["sha"] = g["sha"]
print(requests.put(U, headers=H, json=d).status_code)
