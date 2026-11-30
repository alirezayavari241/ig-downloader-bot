import os, json, base64, requests, concurrent.futures as cf
VID = "jNQXAC9IVRw"
res = {}
def get(u, **k):
    return requests.get(u, timeout=15, headers={"User-Agent": "Mozilla/5.0"}, **k)
inv, pip = [], []
try:
    for name, d in get("https://api.invidious.io/instances.json").json():
        if d.get("api") and d.get("type") == "https": inv.append(d["uri"].rstrip("/"))
except Exception as e: res["inv_list"] = repr(e)[:100]
try:
    for d in get("https://piped-instances.kavin.rocks/").json(): pip.append(d["api_url"].rstrip("/"))
except Exception as e: res["pip_list"] = repr(e)[:100]
inv += ["https://yewtu.be", "https://inv.nadeko.net", "https://invidious.nerdvpn.de"]
pip += ["https://pipedapi.kavin.rocks", "https://pipedapi.adminforge.de", "https://api.piped.private.coffee"]
inv, pip = list(dict.fromkeys(inv))[:25], list(dict.fromkeys(pip))[:25]
def tinv(b):
    try:
        j = get(f"{b}/api/v1/videos/{VID}").json()
        fs = [f for f in j.get("formatStreams", [])]
        if not fs: return b, "no formats " + str(j)[:60]
        u = fs[0]["url"]
        if u.startswith("/"): u = b + u
        r = get(u, stream=True); n = len(next(r.iter_content(20000), b""))
        return b, "OK bytes=%d q=%s" % (n, fs[0].get("qualityLabel"))
    except Exception as e: return b, "ERR " + repr(e)[:70]
def tpip(b):
    try:
        j = get(f"{b}/streams/{VID}").json()
        vs = j.get("videoStreams") or []
        if not vs: return b, "no streams " + str(j)[:60]
        r = get(vs[0]["url"], stream=True); n = len(next(r.iter_content(20000), b""))
        return b, "OK bytes=%d" % n
    except Exception as e: return b, "ERR " + repr(e)[:70]
with cf.ThreadPoolExecutor(12) as ex:
    res["invidious"] = dict(ex.map(tinv, inv))
    res["piped"] = dict(ex.map(tpip, pip))
cob = {}
for b in ["https://api.cobalt.tools", "https://cobalt-api.kwiatekmiki.com", "https://api.dl.woof.monster", "https://cobalt.canine.tools", "https://nuko-c.meowing.de"]:
    try:
        r = requests.post(b + "/", json={"url": "https://www.youtube.com/watch?v=" + VID, "videoQuality": "480"},
                          headers={"Accept": "application/json", "Content-Type": "application/json", "User-Agent": "Mozilla/5.0"}, timeout=20)
        cob[b] = "%d %s" % (r.status_code, r.text[:120].replace("\n", " "))
    except Exception as e: cob[b] = "ERR " + repr(e)[:70]
res["cobalt"] = cob
H = {"Authorization": "Bearer " + os.environ["STATS_TOKEN"]}
Uu = "https://api.github.com/repos/alirezayavari241/ig-bot-stats/contents/probe.json"
g = requests.get(Uu, headers=H).json()
dd = {"message": "probe", "content": base64.b64encode(json.dumps(res, ensure_ascii=False, indent=1).encode()).decode()}
if "sha" in g: dd["sha"] = g["sha"]
print(requests.put(Uu, headers=H, json=dd).status_code)
