import os
import json
import urllib.request
import urllib.error
from pathlib import Path

TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
CHAT_ID = os.environ["TELEGRAM_CHAT_ID"]

BASE = "https://cgv.co.kr/api/v1/booking"
SITE = "0013"
START_DATE = "20261219"  # 20271219 -> 20261219로 수정
STATE_FILE = Path("state.json")

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "ko-KR,ko;q=0.9,en-US;q=0.8,en;q=0.7",
    "Origin": "https://cgv.co.kr",
    "Referer": "https://cgv.co.kr/cnm/movieBook/cinema",
    "Sec-Fetch-Dest": "empty",
    "Sec-Fetch-Mode": "cors",
    "Sec-Fetch-Site": "same-origin",
}

def get_json(url):
    req = urllib.request.Request(url, headers=HEADERS)
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            return json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")[:300]
        print(f"요청 실패: {e.code} {e.reason} | URL: {url}")
        print(f"응답 내용: {body}")
        raise

def send_message(message):
    url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    data = json.dumps({
        "chat_id": CHAT_ID,
        "text": message
    }).encode()
    req = urllib.request.Request(
        url, data=data,
        headers={"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(req, timeout=15) as r:
        r.read()

def session_key(s):
    return "|".join(str(s.get(k, "")) for k in [
        "siteNo", "scnYmd", "scnsNo", "scnsrtTm", "movNo"
    ])

def main():
    if STATE_FILE.exists():
        state = json.loads(STATE_FILE.read_text(encoding="utf-8"))
    else:
        state = {"initialized": False, "known": [], "notified": []}

    dates_url = (
        f"{BASE}/searchSiteScnscYmdListBySite"
        f"?coCd=A420&siteNo={SITE}"
    )
    dates_data = get_json(dates_url)

    if dates_data.get("statusCode") != 0:
        raise RuntimeError(f"CGV 날짜 조회 실패: {dates_data}")

    sessions_found = {}

    for row in dates_data.get("data") or []:
        date = row["scnYmd"]

        if date < START_DATE:
            continue

        url = (
            f"{BASE}/searchMovScnInfo"
            f"?coCd=A420&siteNo={SITE}"
            f"&scnYmd={date}&rtctlScopCd=08"
        )
        result = get_json(url)

        if result.get("statusCode") != 0:
            raise RuntimeError(f"CGV 회차 조회 실패: {date}")

        for s in result.get("data") or []:
            movie = " ".join([
                str(s.get("movNm", "")),
                str(s.get("engProdNm", "")),
                str(s.get("expoProdNm", ""))
            ])
            screen = str(s.get("scnsNm", ""))

            if "듄" not in movie and "Dune" not in movie:
                continue
            if "IMAX" not in screen.upper():
                continue

            key = session_key(s)
            sessions_found[key] = s

    known = set(state["known"])
    notified = set(state["notified"])

    if not state["initialized"]:
        known.update(sessions_found)
        notified.update(
            key for key, s in sessions_found.items()
            if int(s.get("frSeatCnt") or 0) > 0
        )
        state["initialized"] = True
        print("기존 회차 기준선 저장 완료")
    else:
        for key, s in sessions_found.items():
            seats = int(s.get("frSeatCnt") or 0)

            if key not in notified and seats > 0:
                date = str(s.get("scnYmd", ""))
                time = str(s.get("scnsrtTm", ""))
                date_text = (
                    f"{date[:4]}.{date[4:6]}.{date[6:8]}"
                    if len(date) == 8 else date
                )
                time_text = (
                    f"{time[:2]}:{time[2:4]}"
                    if len(time) == 4 else time
                )

                send_message(
                    "🎬 듄 3 IMAX 예매 회차 감지!\n"
                    "극장: CGV 용산아이파크몰\n"
                    f"상영관: {s.get('scnsNm', '')}\n"
                    f"날짜: {date_text}\n"
                    f"시간: {time_text}\n"
                    f"잔여 좌석: {seats}\n"
                    "https://cgv.co.kr/cnm/movieBook/cinema"
                )
                notified.add(key)

            known.add(key)

    state["known"] = sorted(known)
    state["notified"] = sorted(notified)
    STATE_FILE.write_text(
        json.dumps(state, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

    print(f"조회 완료: {len(sessions_found)}개 IMAX 회차")

if __name__ == "__main__":
    main()
