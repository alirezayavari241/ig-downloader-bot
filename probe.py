import os, json, time, base64, requests, traceback
import yt_dlp
vids = ["jNQXAC9IVRw", "dQw4w9WgXcQ", "9bZkp7q19f0", "kJQP7kiw5Fk"]
confs = {"default": None, "tv": ["tv"], "ios": ["ios"], "android_vr": ["android_vr"], "mweb": ["mweb"],
         "web_embedded": ["web_embedded"], "tv_embedded": ["tv_embedded"], "web_safari": ["web_safari"],
         "tv+ios+android_vr": ["tv", "ios", "android_vr"], "tv_simply": ["tv_simply"]}
res = {"version": yt_dlp.version.__version__}
for name, pc in confs.items():
    row = {}
    for v in vids:
        o = {"quiet": True, "no_warnings": True, "noplaylist": True, "skip_download": True, "socket_timeout": 20}
        if pc:
            o["extractor_args"] = {"youtube": {"player_client": pc}}
        try:
            with yt_dlp.YoutubeDL(o) as y:
                i = y.extract_info("https://www.youtube.com/watch?v=" + v, download=False)
            hs = sorted({f.get("height") for f in i["formats"] if f.get("height") in (360, 480, 720)})
            row[v] = "OK %s %s" % (hs, len(i["formats"]))
        except Exception as e:
            row[v] = "ERR " + str(e)[:90].replace("\n", " ")
    res[name] = row
H = {"Authorization": "Bearer " + os.environ["STATS_TOKEN"]}
Uu = "https://api.github.com/repos/alirezayavari241/ig-bot-stats/contents/probe.json"
g = requests.get(Uu, headers=H).json()
d = {"message": "probe", "content": base64.b64encode(json.dumps(res, ensure_ascii=False, indent=1).encode()).decode()}
if "sha" in g: d["sha"] = g["sha"]
print(requests.put(Uu, headers=H, json=d).status_code)
