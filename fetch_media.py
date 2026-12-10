import os, json, urllib.request, hashlib

SUBS = {
    "1_trick_art": ["opticalillusions", "confusing_perspective"],
    "2_illusion": ["woahdude", "blackmagicfuckery"],
    "3_meme": ["memes", "wholesomememes"],
    "4_animal": ["NatureIsFuckingLit", "AnimalsBeingDerps"],
    "5_creepy": ["oddlyterrifying", "LiminalSpace"],
    "6_lifehack": ["lifehacks", "Damnthatsinteresting"],
}

def fetch_all(limit_per_genre=6):
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
    for folder, subs in SUBS.items():
        os.makedirs(folder, exist_ok=True)
        saved = 0
        for sub in subs:
            if saved >= limit_per_genre:
                break
            url = f"https://reddit.com{sub}/hot.json?limit=25"
            try:
                req = urllib.request.Request(url, headers=headers)
                data = json.loads(urllib.request.urlopen(req, timeout=15).read().decode())
                for post in data["data"]["children"]:
                    if saved >= limit_per_genre:
                        break
                    p = post["data"]
                    if p.get("over_18") or p.get("stickied"):
                        continue
                    img_url = p.get("url_overridden_by_dest", "")
                    ext = os.path.splitext(img_url.split("?")[0])[1].lower()
                    if ext not in (".jpg", ".jpeg", ".png", ".gif"):
                        continue
                    fname = hashlib.md5(img_url.encode()).hexdigest()[:12] + ext
                    fpath = os.path.join(folder, fname)
                    if os.path.exists(fpath):
                        continue
                    urllib.request.urlretrieve(img_url, fpath)
                    saved += 1
                    print(f"[{folder}] Downloaded: {fname}")
            except Exception as e:
                print(f"Skip {sub}: {e}")

if __name__ == "__main__":
    fetch_all()
