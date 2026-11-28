import os, json, time, tempfile, base64, requests
os.environ.setdefault("TELEGRAM_BOT_TOKEN", "x")
import bot
res = {}
for u in ["https://soundcloud.com/forss/flickermood", "https://open.spotify.com/track/4cOdK2wGLETKBW3PvgPWqT",
          "https://x.com/NASA/status/2042442315071979549"]:
    out = tempfile.mkdtemp(); t = time.time()
    try:
        f, c = bot.download(u, out)
        res[u] = {"files": [(os.path.basename(x), os.path.getsize(x)) for x in f], "cap": c[:80], "s": int(time.time() - t)}
    except Exception as e:
        res[u] = {"err": str(e)[:200]}
H = {"Authorization": "Bearer " + os.environ["STATS_TOKEN"]}
U = "https://api.github.com/repos/alirezayavari241/ig-bot-stats/contents/probe.json"
g = requests.get(U, headers=H).json()
d = {"message": "probe", "content": base64.b64encode(json.dumps(res, ensure_ascii=False, indent=1).encode()).decode()}
if "sha" in g: d["sha"] = g["sha"]
print(requests.put(U, headers=H, json=d).status_code)
