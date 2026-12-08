"""自院の GBP 口コミを読み取る(2026-12-08・読み取りのみ。返信・削除はしない)。
このリポジトリは公開のため、口コミ本文はログに出さない。結果は reviews.json に書き、
ワークフロー側で暗号化してから受け渡す。投稿者名は保存しない。
"""
import json
import os
import sys
import urllib.parse
import urllib.request

TOKEN_URL = "https://oauth2.googleapis.com/token"
API_BASE = "https://mybusiness.googleapis.com/v4"
SITES = {"senrichuo": "LOC_SENRICHUO", "esaka": "LOC_ESAKA", "minoh": "LOC_MINOH", "lab": "LOC_LAB"}
STAR = {"ONE": 1, "TWO": 2, "THREE": 3, "FOUR": 4, "FIVE": 5}


def get_access_token():
    data = urllib.parse.urlencode({
        "client_id": os.environ["GBP_CLIENT_ID"],
        "client_secret": os.environ["GBP_CLIENT_SECRET"],
        "refresh_token": os.environ["GBP_REFRESH_TOKEN"],
        "grant_type": "refresh_token",
    }).encode()
    with urllib.request.urlopen(urllib.request.Request(TOKEN_URL, data=data), timeout=60) as r:
        return json.load(r)["access_token"]


def fetch(token, loc):
    out, page = [], ""
    while True:
        url = f"{API_BASE}/{loc}/reviews?pageSize=50" + (f"&pageToken={page}" if page else "")
        req = urllib.request.Request(url, headers={"Authorization": f"Bearer {token}"})
        with urllib.request.urlopen(req, timeout=60) as r:
            d = json.load(r)
        for v in d.get("reviews", []):
            out.append({"star": STAR.get(v.get("starRating"), 0), "text": v.get("comment", ""),
                        "created": v.get("createTime", ""), "updated": v.get("updateTime", ""),
                        "replied": bool(v.get("reviewReply"))})
        page = d.get("nextPageToken", "")
        if not page:
            return out


def main():
    token = get_access_token()
    result = {}
    for site, env in SITES.items():
        loc = os.environ.get(env, "")
        if not loc:
            print(f"{site}: 設定なし")
            continue
        try:
            revs = fetch(token, loc)
        except Exception as e:  # 本文や ID を出さない
            print(f"{site}: 取得失敗 {type(e).__name__} {getattr(e, 'code', '')}")
            continue
        result[site] = revs
        dist = {s: sum(1 for r in revs if r["star"] == s) for s in range(1, 6)}
        print(f"{site}: {len(revs)} 件 {dist}")
    with open("reviews.json", "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False)
    if not result:
        sys.exit(1)


if __name__ == "__main__":
    main()
