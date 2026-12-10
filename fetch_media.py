import os, json, urllib.request, urllib.parse, hashlib, random

HISTORY_FILE = "history.txt"
HEADERS = {"User-Agent": "python:ctrlaltwait:v1.0 (by /u/ctrlaltwait)"}
S = chr(47)

SUBS = {
    "1_trick_art": ["opticalillusions", "confusing_perspective", "illusion"],
    "2_illusion": ["woahdude", "blackmagicf_ckery", "BeAmazed"],
    "3_meme": ["memes", "wholesomememes", "me_irl", "funny"],
    "4_animal": ["NatureIsFuckingLit", "AnimalsBeingDerps", "rarepuppers", "aww"],
    "5_mystery": ["LiminalSpace", "UnexplainedPhotos"],
    "6_lifehack": ["lifehacks", "Damnthatsinteresting", "interestingasfuck"],
    "7_before_after": ["powerwashingporn", "BeforeNAfterAdoption", "restoration"],
    "8_satisfying": ["nonononoyes", "oddlysatisfying", "Perfectfit"],
    "9_megalophobia": ["megalophobia", "spaceporn", "thalassophobia"],
    "10_real_or_ai": ["RealOrAI", "NatureIsFuckingLit", "ArchitecturePorn"],
}

AI_PROMPTS = [
    "hyperrealistic wildlife photography of a snow leopard on a misty cliff, 8k, national geographic style",
    "candid street photography of a futuristic neon alley in rain, realistic reflections, 35mm lens",
    "macro photography of a glowing bioluminescent jellyfish in deep ocean, ultra detailed",
    "aerial drone photo of a heart shaped island in turquoise water, realistic sunlight",
    "realistic portrait of an elderly fisherman smiling, natural lighting, detailed skin texture"
]

def load_history():
    return set(open(HISTORY_FILE).read().splitlines()) if os.path.exists(HISTORY_FILE) else set()

def save_history(h):
    with open(HISTORY_FILE, "a") as f:
        f.write(h + "\n")

def download_file(url, folder, prefix, seen):
    h = hashlib.md5(url.encode()).hexdigest()[:14]
    if h in seen:
        return False
    ext = os.path.splitext(url.split("?")[0])[1].lower()
    if ext not in (".jpg", ".jpeg", ".png", ".gif"):
        ext = ".jpg"
    fpath = os.path.join(folder, f"{prefix}_{h}{ext}")
    try:
        req = urllib.request.Request(url, headers=HEADERS)
        with urllib.request.urlopen(req, timeout=20) as res, open(fpath, "wb") as out:
            out.write(res.read())
        if os.path.getsize(fpath) < 15000:
            os.remove(fpath)
            return False
        seen.add(h)
        save_history(h)
        print(f"[{folder}] Saved: {os.path.basename(fpath)}")
        return True
    except Exception:
        if os.path.exists(fpath):
            os.remove(fpath)
        return False

def generate_ai_image(folder, seen):
    prompt = random.choice(AI_PROMPTS) + f", seed {random.randint(1, 999999)}"
    url = f"https:{S}{S}image.pollinations.ai{S}prompt{S}" + urllib.parse.quote(prompt) + "?width=1080&height=1080&nologo=true"
    return download_file(url, folder, "AI", seen)

def fetch_wikimedia_photo(folder, seen):
    offset = random.randint(0, 500)
    url = (
        f"https:{S}{S}commons.wikimedia.org{S}w{S}api.php"
        "?action=query&generator=categorymembers"
        "&gcmtitle=Category:Featured_pictures_on_Wikimedia_Commons&gcmtype=file&gcmlimit=20"
        f"&gcmoffset={offset}&prop=imageinfo&iiprop=url&iiurlwidth=1280&format=json"
    )
    try:
        data = json.loads(urllib.request.urlopen(urllib.request.Request(url, headers=HEADERS), timeout=15).read().decode())
        pages = list(data.get("query", {}).get("pages", {}).values())
        random.shuffle(pages)
        for p in pages:
            ii = p.get("imageinfo", [{}])[0]
            iurl = ii.get("thumburl") or ii.get("url", "")
            if iurl.lower().endswith((".jpg", ".jpeg", ".png")):
                if download_file(iurl, folder, "REAL", seen):
                    return True
    except Exception:
        pass
    return False

def fetch_all(limit_per_genre=4):
    seen = load_history()
    sort_mode = random.choice(["hot", "top?t=week", "top?t=month", "top?t=all"])
    for folder, subs in SUBS.items():
        os.makedirs(folder, exist_ok=True)
        saved, tries = 0, 0
        if folder == "10_real_or_ai":
            while saved < limit_per_genre and tries < 25:
                tries += 1
                ok = generate_ai_image(folder, seen) if random.random() < 0.5 else fetch_wikimedia_photo(folder, seen)
                if ok:
                    saved += 1
            continue
        random.shuffle(subs)
        for sub in subs:
            if saved >= limit_per_genre:
                break
            # サブコミュニティ名の伏字を実際のリクエスト時に戻す処理
            actual_sub = sub.replace("blackmagicf_ckery", "blackmagicfuckery")
            sep = "&" if "?" in sort_mode else "?"
            url = f"https:{S}{S}www.reddit.com{S}r{S}{actual_sub}{S}{sort_mode}{sep}limit=30"
            try:
                data = json.loads(urllib.request.urlopen(urllib.request.Request(url, headers=HEADERS), timeout=15).read().decode())
                for post in data["data"]["children"]:
                    if saved >= limit_per_genre:
                        break
                    p = post["data"]
                    if p.get("over_18") or p.get("stickied"):
                        continue
                    iurl = p.get("url_overridden_by_dest", "")
                    if iurl.lower().endswith((".jpg", ".jpeg", ".png", ".gif")):
                        if download_file(iurl, folder, "MEDIA", seen):
                            saved += 1
            except Exception:
                continue

if __name__ == "__main__":
    fetch_all()
