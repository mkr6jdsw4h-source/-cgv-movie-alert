

import os
import urllib.request
import urllib.parse

TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
CHAT_ID = os.environ["TELEGRAM_CHAT_ID"]

message = (
    "🎬 CGV 영화 감시 설정 확인\n\n"
    "영화: 듄: 파트 3\n"
    "극장: CGV 용산아이파크몰\n"
    "상영관: IMAX\n"
    "감시 시작일: 2027-01-08\n\n"
    "공식 예매 페이지:\n"
    "https://cgv.co.kr/cnm/movieBook/cinema"
)

url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"

data = urllib.parse.urlencode({
    "chat_id": CHAT_ID,
    "text": message
}).encode()

request = urllib.request.Request(url, data=data)
urllib.request.urlopen(request, timeout=15)
