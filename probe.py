import os, json, base64, requests, subprocess, asyncio, tempfile, traceback
import yt_dlp
res = {}
d = tempfile.mkdtemp()
try:
    with yt_dlp.YoutubeDL({"quiet": True, "outtmpl": d + "/a.%(ext)s", "format": "bestaudio"}) as y:
        y.download(["https://www.youtube.com/watch?v=dQw4w9WgXcQ"])
    f = [os.path.join(d, x) for x in os.listdir(d)][0]
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", "30", "-t", "20", "-i", f, "-vn", "-ac", "1", "-ar", "22050", "-b:a", "64k", d + "/c.mp3"])
    from shazamio import Shazam
    async def go():
        s = Shazam()
        try:
            return await s.recognize(d + "/c.mp3")
        finally:
            await s.close()
    o = asyncio.run(go())
    t = o.get("track") or {}
    res["shazam"] = "%s - %s" % (t.get("title"), t.get("subtitle")) if t else "no track: " + json.dumps(o)[:200]
except Exception as e:
    res["shazam"] = "ERR " + repr(e)[:300]
for name, ra in (("deno", None),):
    try:
        res["deno"] = subprocess.run(["deno", "--version"], capture_output=True, text=True).stdout[:40]
    except Exception as e:
        res["deno"] = "none"
H = {"Authorization": "Bearer " + os.environ["STATS_TOKEN"]}
Uu = "https://api.github.com/repos/alirezayavari241/ig-bot-stats/contents/probe.json"
g = requests.get(Uu, headers=H).json()
dd = {"message": "probe", "content": base64.b64encode(json.dumps(res, ensure_ascii=False, indent=1).encode()).decode()}
if "sha" in g: dd["sha"] = g["sha"]
print(requests.put(Uu, headers=H, json=dd).status_code, res)
