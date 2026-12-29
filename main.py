import os
import smtplib
from email.message import EmailMessage
from datetime import datetime
import yfinance as yf
from PIL import Image, ImageDraw, ImageFont

# 1. 감시할 나스닥 핵심 종목 리스트 (원하는 티커로 수정 가능)
TICKERS = ["NVDA", "AAPL", "MSFT", "TSLA", "AMZN"]

# 2. 이메일 설정 (GitHub Secrets에서 자동으로 불러옴)
EMAIL_USER = os.environ.get("EMAIL_USER")
EMAIL_PASS = os.environ.get("EMAIL_PASS")
EMAIL_TO = os.environ.get("EMAIL_TO", EMAIL_USER)

def fetch_stock_data():
    results = []
    for symbol in TICKERS:
        ticker = yf.Ticker(symbol)
        hist = ticker.history(period="2d")
        if len(hist) < 2:
            continue
        prev_close = hist["Close"].iloc[-2]
        curr_close = hist["Close"].iloc[-1]
        change_pct = ((curr_close - prev_close) / prev_close) * 100

        # 최신 뉴스 1건 가져오기
        news = ticker.news
        title = news[0]["title"] if news else "주요 뉴스 없음"

        results.append({
            "symbol": symbol,
            "price": round(curr_close, 2),
            "change": round(change_pct, 2),
            "news": title
        })
    return results

def create_card_image(data, filename="nasdaq_briefing.png"):
    # 인스타 정방형(1080x1080) 다크모드 배경 생성
    img = Image.new("RGB", (1080, 1080), color=(15, 23, 42))
    draw = ImageDraw.Draw(img)

    # 기본 폰트 사용 (리눅스 환경 기본)
    try:
        title_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 52)
        text_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 36)
        small_font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 24)
    except Exception:
        title_font = text_font = small_font = ImageFont.load_default()

    today = datetime.now().strftime("%Y.%m.%d")
    draw.text((80, 70), f"NASDAQ BRIEFING", fill=(255, 255, 255), font=title_font)
    draw.text((80, 140), today, fill=(148, 163, 184), font=text_font)
    draw.line([(80, 200), (1000, 200)], fill=(51, 65, 85), width=3)

    y = 250
    for item in data:
        color = (34, 197, 94) if item["change"] >= 0 else (239, 68, 68)
        sign = "+" if item["change"] >= 0 else ""
        line = f"{item['symbol']}  ${item['price']}  ({sign}{item['change']}%)"
        draw.text((80, y), line, fill=color, font=text_font)
        # 뉴스 제목 짧게 표시
        short_news = item["news"][:48] + "..." if len(item["news"]) > 48 else item["news"]
        draw.text((80, y + 48), short_news, fill=(203, 213, 225), font=small_font)
        y += 140

    img.save(filename)
    return filename

def build_caption(data):
    today = datetime.now().strftime("%Y.%m.%d")
    lines = [
        f"🚨 [오늘의 나스닥 브리핑 | {today}]",
        "",
        "간밤 나스닥 핵심 종목 요약입니다.",
        ""
    ]
    for item in data:
        sign = "+" if item["change"] >= 0 else ""
        lines.append(f"• {item['symbol']}: ${item['price']} ({sign}{item['change']}%)")
        lines.append(f"  - {item['news']}")
    lines.extend([
        "",
        "💡 투자 전 잊지 말고 [저장] 해두세요!",
        "#미국주식 #나스닥 #서학개미 #주식정보 #재테크"
    ])
    return "\n".join(lines)

def send_email(subject, body, image_path):
    if not EMAIL_USER or not EMAIL_PASS:
        print("이메일 설정(Secrets)이 비어 있어 발송을 건너뜁니다.")
        return

    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = EMAIL_USER
    msg["To"] = EMAIL_TO
    msg.set_content(body)

    with open(image_path, "rb") as f:
        msg.add_attachment(f.read(), maintype="image", subtype="png", filename=image_path)

    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as smtp:
        smtp.login(EMAIL_USER, EMAIL_PASS)
        smtp.send_message(msg)
    print("이메일 발송 완료!")

if __name__ == "__main__":
    stock_data = fetch_stock_data()
    img_file = create_card_image(stock_data)
    caption = build_caption(stock_data)
    send_email(f"[나스닥 브리핑] {datetime.now().strftime('%Y-%m-%d')}", caption, img_file)
