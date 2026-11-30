import os, json, time, tempfile, base64, requests, shutil, traceback, subprocess, asyncio, sys
res = {"ffmpeg": shutil.which("ffmpeg")}
out = tempfile.mkdtemp()
try:
    subprocess.run([sys.executable, "-m", "yt_dlp", "-q", "-x", "--audio-format", "mp3", "-o", out + "/a.%(ext)s",
                    "https://www.youtube.com/watch?v=dQw4w9WgXcQ"], check=True, capture_output=True, timeout=300)
    res["yt_dl"] = os.listdir(out)
except Exception as e:
    res["yt_dl"] = "ERR " + str(e)[:200] + (e.stderr.decode()[-300:] if hasattr(e, "stderr") and e.stderr else "")
try:
    import yt_dlp
    with yt_dlp.YoutubeDL({"quiet": True, "no_warnings": True, "noplaylist": True}) as y:
        info = y.extract_info("https://www.youtube.com/watch?v=dQw4w9WgXcQ", download=False)
    res["yt_formats"] = [(f.get("format_id"), f.get("height"), f.get("vcodec", "")[:5], f.get("ext"), f.get("filesize") or f.get("filesize_approx")) for f in info["formats"] if f.get("height") in (360, 480, 720)][:12]
except Exception as e:
    res["yt_formats"] = "ERR " + str(e)[:300]
for ss, name in ((0, "from0"), (60, "from60")):
    try:
        clip = out + f"/clip{ss}.mp3"
        subprocess.run(["ffmpeg", "-y", "-ss", str(ss), "-t", "20", "-i", out + "/a.mp3", "-ac", "1", "-ar", "22050", "-b:a", "64k", clip], check=True, capture_output=True)
        from shazamio import Shazam
        async def go():
            return await Shazam().recognize(clip)
        o = asyncio.run(go())
        t = o.get("track") or {}
        res["shazam_" + name] = [t.get("title"), t.get("subtitle"), t.get("url")]
    except Exception as e:
        res["shazam_" + name] = "ERR " + traceback.format_exc()[-400:]
H = {"Authorization": "Bearer " + os.environ["STATS_TOKEN"]}
U = "https://api.github.com/repos/alirezayavari241/ig-bot-stats/contents/probe.json"
g = requests.get(U, headers=H).json()
d = {"message": "probe", "content": base64.b64encode(json.dumps(res, ensure_ascii=False, indent=1).encode()).decode()}
if "sha" in g: d["sha"] = g["sha"]
print(requests.put(U, headers=H, json=d).status_code)
