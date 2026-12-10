import os, glob, json, time, uuid, random, urllib.request, urllib.parse, xml.etree.ElementTree as ET
from datetime import datetime, timezone
import tweepy

S, D = chr(47), chr(46)
FB_GRAPH = f"https:{S}{S}graph{D}facebook{D}com{S}v19{D}0{S}"
FB_RUPLOAD = f"https:{S}{S}rupload{D}facebook{D}com{S}video-upload{S}v19{D}0{S}"
TH_GRAPH = f"https:{S}{S}graph{D}threads{D}net{S}v1{D}0{S}"
PIN_API = f"https:{S}{S}api{D}pinterest{D}com{S}v5{S}"
TT_API = f"https:{S}{S}open{D}tiktokapis{D}com{S}v2{S}"

def get_monetize_comment():
    aff = os.environ.get("AMAZON_AFFILIATE_URL", "")
    ext = os.environ.get("EXTRA_MONETIZE_URL", "")
    parts = []
    if aff: parts.append(f"🔥 Mind-Bending Gadgets & Gear:\n{aff}")
    if ext: parts.append(f"🎁 More Viral Finds & Links:\n{ext}")
    return "\n\n".join(parts)

def post_x_video(vid, text, q_item=None):
    ck, cs, at, ats = os.environ["X_API_KEY"], os.environ["X_API_SECRET"], os.environ["X_ACCESS_TOKEN"], os.environ["X_ACCESS_SECRET"]
    api = tweepy.API(tweepy.OAuth1UserHandler(ck, cs, at, ats))
    cli = tweepy.Client(consumer_key=ck, consumer_secret=cs, access_token=at, access_token_secret=ats)
    m = api.media_upload(filename=vid, media_category="tweet_video")
    res = cli.create_tweet(text=text[:275], media_ids=[m.media_id])
    tid = str(res.data["id"])
    if q_item is not None: q_item["posted"]["x_id"] = tid
    mc = get_monetize_comment()
    if mc: cli.create_tweet(text=mc[:275], in_reply_to_tweet_id=tid)

def post_threads_text(text, reply_to=None):
    uid, tok = os.environ.get("THREADS_USER_ID"), os.environ.get("THREADS_ACCESS_TOKEN")
    if not uid or not tok: return None
    params = {"media_type": "TEXT", "text": text[:490], "access_token": tok}
    if reply_to: params["reply_to_id"] = reply_to
    r1 = json.loads(urllib.request.urlopen(urllib.request.Request(f"{TH_GRAPH}{uid}{S}threads", data=urllib.parse.urlencode(params).encode(), method="POST")).read())
    time.sleep(3)
    r2 = json.loads(urllib.request.urlopen(urllib.request.Request(f"{TH_GRAPH}{uid}{S}threads_publish", data=urllib.parse.urlencode({"creation_id": r1["id"], "access_token": tok}).encode(), method="POST")).read())
    return r2.get("id")
def post_threads_video(vid_url, text, q_item=None):
    uid, tok = os.environ.get("THREADS_USER_ID"), os.environ.get("THREADS_ACCESS_TOKEN")
    if not uid or not tok or not vid_url: return
    r1 = json.loads(urllib.request.urlopen(urllib.request.Request(f"{TH_GRAPH}{uid}{S}threads", data=urllib.parse.urlencode({"media_type": "VIDEO", "video_url": vid_url, "text": text[:490], "access_token": tok}).encode(), method="POST")).read())
    time.sleep(25)
    r2 = json.loads(urllib.request.urlopen(urllib.request.Request(f"{TH_GRAPH}{uid}{S}threads_publish", data=urllib.parse.urlencode({"creation_id": r1["id"], "access_token": tok}).encode(), method="POST")).read())
    tid = r2.get("id")
    if q_item is not None and tid: q_item["posted"]["threads_id"] = tid
    mc = get_monetize_comment()
    if mc and tid: post_threads_text(mc, reply_to=tid)

def post_trend_news():
    feeds = [
        f"https:{S}{S}trends{D}google{D}com{S}trending{S}rss?geo=US",
        f"https:{S}{S}www{D}reddit{D}com{S}r{S}lifehacks{S}top{S}{D}rss?t=day",
        f"https:{S}{S}www{D}reddit{D}com{S}r{S}todayilearned{S}top{S}{D}rss?t=day",
        f"https:{S}{S}www{D}sciencedaily{D}com{S}rss{S}mind_brain{S}perception{D}xml"
    ]
    random.shuffle(feeds)
    topics = []
    for u in feeds:
        try:
            xml = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=10).read()
            for it in ET.fromstring(xml).findall(".//item/title")[:8]:
                t = it.text.strip().removeprefix("TIL ").removeprefix("til ").strip()
                if 10 < len(t) < 160: topics.append(t)
            if topics: break
        except Exception: continue
    if not topics: return
    msg = f"{random.choice(['Trending right now 🔥', 'Did you know this? 🤯', 'Viral life-hack & fact 💡'])}\n\n{random.choice(topics)}\n\nThoughts? 👇 #trending #facts"
    if os.environ.get("X_API_KEY"):
        cli = tweepy.Client(consumer_key=os.environ["X_API_KEY"], consumer_secret=os.environ["X_API_SECRET"], access_token=os.environ["X_ACCESS_TOKEN"], access_token_secret=os.environ["X_ACCESS_SECRET"])
        cli.create_tweet(text=msg[:275])
    post_threads_text(msg)

def post_fb_reel(vid, desc, q_item=None):
    pid, tok = os.environ.get("FB_PAGE_ID"), os.environ.get("FB_ACCESS_TOKEN")
    if not pid or not tok: return None
    r1 = json.loads(urllib.request.urlopen(urllib.request.Request(f"{FB_GRAPH}{pid}{S}video_reels", data=json.dumps({"upload_phase": "start", "access_token": tok}).encode(), headers={"Content-Type": "application/json"})).read())
    vid_id = r1["video_id"]
    urllib.request.urlopen(urllib.request.Request(f"{FB_RUPLOAD}{vid_id}", data=open(vid, "rb").read(), headers={"Authorization": f"OAuth {tok}", "offset": "0", "file_size": str(os.path.getsize(vid))}))
    time.sleep(15)
    urllib.request.urlopen(urllib.request.Request(f"{FB_GRAPH}{pid}{S}video_reels?access_token={tok}&video_id={vid_id}&upload_phase=finish&video_state=PUBLISHED&description={urllib.parse.quote(desc)}", method="POST"))
    if q_item is not None: q_item["posted"]["fb_id"] = vid_id
    mc = get_monetize_comment()
    if mc:
        time.sleep(10)
        try:
            urllib.request.urlopen(urllib.request.Request(f"{FB_GRAPH}{vid_id}{S}comments?message={urllib.parse.quote(mc)}&access_token={tok}", method="POST"))
        except Exception as e:
            print("FB comment skipped:", e)
    try:
        info = json.loads(urllib.request.urlopen(f"{FB_GRAPH}{vid_id}?fields=source&access_token={tok}").read())
        return info.get("source")
    except Exception: return None
def post_pinterest(vid, title, link):
    tok, bid = os.environ.get("PINTEREST_TOKEN"), os.environ.get("PINTEREST_BOARD_ID")
    if not tok or not bid: return
    reg = json.loads(urllib.request.urlopen(urllib.request.Request(f"{PIN_API}media", data=json.dumps({"media_type": "video"}).encode(), headers={"Authorization": f"Bearer {tok}", "Content-Type": "application/json"})).read())
    bnd = uuid.uuid4().hex
    body = bytearray()
    for k, v in reg.get("upload_parameters", {}).items():
        body.extend(f"--{bnd}\r\nContent-Disposition: form-data; name=\"{k}\"\r\n\r\n{v}\r\n".encode())
    body.extend(f"--{bnd}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"video.mp4\"\r\nContent-Type: video/mp4\r\n\r\n".encode())
    body.extend(open(vid, "rb").read() + f"\r\n--{bnd}--\r\n".encode())
    urllib.request.urlopen(urllib.request.Request(reg["upload_url"], data=bytes(body), headers={"Content-Type": f"multipart/form-data; boundary={bnd}"}))
    time.sleep(15)
    payload = {"board_id": bid, "title": title[:95], "description": title, "media_source": {"source_type": "video_id", "media_id": reg["media_id"]}}
    if link: payload["link"] = link
    urllib.request.urlopen(urllib.request.Request(f"{PIN_API}pins", data=json.dumps(payload).encode(), headers={"Authorization": f"Bearer {tok}", "Content-Type": "application/json"}))

def post_tiktok(vid, title):
    tok = os.environ.get("TIKTOK_ACCESS_TOKEN")
    if not tok: return
    sz = os.path.getsize(vid)
    init = json.loads(urllib.request.urlopen(urllib.request.Request(f"{TT_API}post{S}publish{S}inbox{S}video{S}init{S}", data=json.dumps({"source_info": {"source": "FILE_UPLOAD", "video_size": sz, "chunk_size": sz, "total_chunk_count": 1}}).encode(), headers={"Authorization": f"Bearer {tok}", "Content-Type": "application/json; charset=UTF-8"})).read())
    urllib.request.urlopen(urllib.request.Request(init["data"]["upload_url"], data=open(vid, "rb").read(), method="PUT", headers={"Content-Range": f"bytes 0-{sz-1}/{sz}", "Content-Type": "video/mp4"}))

def check_quiz_reveals():
    if not os.path.exists("quiz_queue.json"): return
    q = json.load(open("quiz_queue.json"))
    now = datetime.now(timezone.utc)
    for item in q:
        if item.get("done") or now < datetime.fromisoformat(item["reveal_at"]): continue
        ans = item["answer_text"]
        try:
            if "x_id" in item["posted"] and os.environ.get("X_API_KEY"):
                cli = tweepy.Client(consumer_key=os.environ["X_API_KEY"], consumer_secret=os.environ["X_API_SECRET"], access_token=os.environ["X_ACCESS_TOKEN"], access_token_secret=os.environ["X_ACCESS_SECRET"])
                cli.create_tweet(text=ans[:275], in_reply_to_tweet_id=item["posted"]["x_id"])
            if "fb_id" in item["posted"] and os.environ.get("FB_ACCESS_TOKEN"):
                urllib.request.urlopen(urllib.request.Request(f"{FB_GRAPH}{item['posted']['fb_id']}{S}comments?message={urllib.parse.quote(ans)}&access_token={os.environ['FB_ACCESS_TOKEN']}", method="POST"))
            if "threads_id" in item["posted"]:
                post_threads_text(ans, reply_to=item["posted"]["threads_id"])
            item["done"] = True
        except Exception as e:
            print("Quiz reveal error:", e)
    json.dump(q, open("quiz_queue.json", "w"), indent=2)

if __name__ == "__main__":
    mode = os.environ.get("RUN_MODE", "all")
    check_quiz_reveals()
    if mode == "trend": post_trend_news()
    else:
        q = json.load(open("quiz_queue.json")) if os.path.exists("quiz_queue.json") else []
        shorts = glob.glob("outputs/SHORT_*.mp4")
        if shorts:
            v = random.choice(shorts)
            lines = open(v.replace(".mp4", ".txt"), encoding="utf-8").read().splitlines()
            txt = "\n".join([l for l in lines if not l.startswith("LINK:")])
            link = next((l.replace("LINK:", "") for l in lines if l.startswith("LINK:")), "")
            qi = next((x for x in q if x["video_base"] == os.path.basename(v).replace(".mp4", "")), None)
            if os.environ.get("X_API_KEY"): post_x_video(v, txt, qi)
            fb_vid_url = post_fb_reel(v, txt, qi)
            post_threads_video(fb_vid_url, txt, qi)
            post_pinterest(v, lines[0], link)
        tks = glob.glob("outputs/TIKTOK1MIN_*.mp4")
        if tks:
            tv = random.choice(tks)
            post_tiktok(tv, open(tv.replace(".mp4", ".txt"), encoding="utf-8").read().splitlines()[0])
        if q: json.dump(q, open("quiz_queue.json", "w"), indent=2)
