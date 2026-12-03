#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""AI 에이전트 생태계 & 수혜주 분석 — 데이터 수집 스크립트.

- Yahoo Finance 차트 API에서 AI 에이전트 밸류체인 15개 종목의
  1개월 일별 종가·현재가·전일 종가를 가져온다.
- 4개 밸류체인 단계별 평균 등락률을 계산한다.
- Google News RSS에서 AI 에이전트 관련 최신 뉴스를 모은다.
- 결과를 data/agent_stocks.json 으로 저장한다. (Python 3 표준 라이브러리만 사용)

GitHub Actions(.github/workflows/update.yml)에서 주기적으로 실행된다.
"""

from __future__ import annotations

import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone

KST = timezone(timedelta(hours=9))

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_PATH = os.path.join(BASE_DIR, "data", "agent_stocks.json")

CHART_URL = (
    "https://query1.finance.yahoo.com/v8/finance/chart/{symbol}"
    "?range=1mo&interval=1d&includePrePost=false"
)

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/120.0 Safari/537.36"
    ),
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "ko-KR,ko;q=0.9,en;q=0.8",
}

# ---------------------------------------------------------------- 밸류체인 단계
STAGES = [
    {
        "key": "platform",
        "name": "에이전트 플랫폼·OS",
        "tab": "에이전트 플랫폼·OS",
        "icon": "🧠",
        "summary": "개인 AI 에이전트가 살아 움직이는 무대. OS·메신저·검색에 에이전트를 심어 사용자 접점을 가져갑니다.",
    },
    {
        "key": "saas",
        "name": "에이전트 SaaS·업무자동화",
        "tab": "에이전트 SaaS",
        "icon": "⚙️",
        "summary": "기업 업무를 스스로 처리하는 자율 에이전트. 도입이 곧 구독 매출로 이어집니다.",
    },
    {
        "key": "infra",
        "name": "에이전트 보안·결제 인프라",
        "tab": "보안·결제 인프라",
        "icon": "🔐",
        "summary": "에이전트가 돈을 쓰고 회사 데이터에 접근하려면 권한·보안·결제망이 필요합니다.",
    },
    {
        "key": "compute",
        "name": "추론·연산 칩 인프라",
        "tab": "추론·칩 인프라",
        "icon": "🔌",
        "summary": "에이전트가 생각할 때마다 돌아가는 추론 연산. 칩과 파운드리가 가장 아래에서 받칩니다.",
    },
]

# ---------------------------------------------------------------- 수록 종목 15
# (심볼, 한글명, 영문명, 단계 key, 카드 역할 태그, 수혜 포인트)
STOCKS = [
    # 🧠 에이전트 플랫폼·OS
    (
        "META", "메타", "Meta Platforms", "platform", "개인 에이전트 'Muse'",
        "개인 AI 에이전트 'Muse'와 메신저·인스타그램 생태계. 에이전트가 일상 대화의 입구를 차지할수록 광고·구독 수익이 함께 커집니다.",
    ),
    (
        "AAPL", "애플", "Apple Inc.", "platform", "온디바이스 Apple Intelligence",
        "아이폰·맥 안에서 개인 데이터로 움직이는 온디바이스 에이전트. 기기 교체 수요와 서비스 매출을 동시에 끌어올리는 구조입니다.",
    ),
    (
        "GOOGL", "알파벳(구글)", "Alphabet Inc.", "platform", "Gemini·Android 에이전트",
        "검색·지메일·지도·안드로이드까지, 에이전트를 붙일 수 있는 세계 최대 규모의 사용자 접점을 보유했습니다.",
    ),
    (
        "MSFT", "마이크로소프트", "Microsoft Corp.", "platform", "Copilot·M365 에이전트",
        "Copilot과 M365 에이전트로 문서·메일·회의 업무를 대신 처리. 사용자당 과금하는 구독형 에이전트 수익 모델의 선두입니다.",
    ),
    # ⚙️ 에이전트 SaaS·업무자동화
    (
        "CRM", "세일즈포스", "Salesforce Inc.", "saas", "Agentforce",
        "Agentforce는 영업·고객지원 업무를 스스로 처리하는 기업용 자율 AI 에이전트 플랫폼입니다. 좌석이 아닌 '일한 만큼' 과금하는 모델을 실험 중입니다.",
    ),
    (
        "NOW", "서비스나우", "ServiceNow Inc.", "saas", "워크플로 AI 에이전트",
        "IT·인사·재무 워크플로를 자동으로 처리하는 에이전트. 기업 프로세스의 '실행 레이어'를 쥐고 있어 대형 고객 이탈이 어렵습니다.",
    ),
    (
        "PLTR", "팔란티어", "Palantir Technologies", "saas", "AIP 의사결정 에이전트",
        "AIP는 기업·정부 데이터 위에서 의사결정을 대신하는 에이전트입니다. 대형 계약과 정부 수요가 실적을 뒷받침합니다.",
    ),
    (
        "SNOW", "스노우플레이크", "Snowflake Inc.", "saas", "에이전트용 데이터 클라우드",
        "에이전트가 일하려면 기업 데이터가 필요합니다. 에이전트 확산이 곧 데이터 소비 증가로 이어지는 인프라 수혜주입니다.",
    ),
    # 🔐 에이전트 보안·결제 인프라
    (
        "CRWD", "크라우드스트라이크", "CrowdStrike Holdings", "infra", "에이전트 계정·엔드포인트 보안",
        "AI 에이전트의 계정·권한·행동을 감시하고 차단합니다. 기업에 에이전트가 늘수록 보안 수요도 함께 늘어납니다.",
    ),
    (
        "PYPL", "페이팔", "PayPal Holdings", "infra", "에이전틱 커머스",
        "AI 에이전트가 대신 결제하는 에이전틱 커머스의 결제 게이트웨이. 자동결제·지갑 연동이 핵심 성장 축입니다.",
    ),
    (
        "V", "비자", "Visa Inc.", "infra", "에이전트 결제 네트워크",
        "에이전트가 카드로 결제할 때마다 네트워크 수수료가 발생합니다. 'Intelligent Commerce'로 에이전트 결제 표준을 주도합니다.",
    ),
    (
        "MA", "마스터카드", "Mastercard Inc.", "infra", "Agent Pay·토큰 결제",
        "Agent Pay와 토큰화 결제로 에이전트 기반 상거래를 받아냅니다. 결제망을 쥔 쪽이 에이전트 시대에도 사용료를 가져가는 구조입니다.",
    ),
    # 🔌 추론·연산 칩 인프라
    (
        "NVDA", "엔비디아", "NVIDIA Corp.", "compute", "에이전트 추론 GPU",
        "에이전트가 생각할 때마다 GPU 추론이 돌아갑니다. 에이전트 수가 늘수록 추론 연산 수요가 커지는 가장 직접적인 수혜주입니다.",
    ),
    (
        "AVGO", "브로드컴", "Broadcom Inc.", "compute", "맞춤형 AI 칩·네트워킹",
        "빅테크가 자체 에이전트용 칩(ASIC)을 만들 때 설계·생산을 맡고, 데이터센터 연결용 네트워킹 칩도 공급합니다.",
    ),
    (
        "TSM", "TSMC", "Taiwan Semiconductor", "compute", "AI 가속기 파운드리",
        "엔비디아·브로드컴의 AI 칩을 실제로 찍어내는 사실상 유일한 대규모 파운드리. 밸류체인 맨 아래에서 모든 수요를 받습니다.",
    ),
]

NEWS_QUERIES = [
    ("AI 에이전트 OR 자율 AI 비서", {"hl": "ko", "gl": "KR", "ceid": "KR:ko"}),
    (
        '"AI agent" stocks OR Agentforce OR "Meta Muse"',
        {"hl": "en-US", "gl": "US", "ceid": "US:en"},
    ),
]
NEWS_LIMIT = 12


def http_get(url: str, retries: int = 2, timeout: int = 20) -> bytes:
    last_err = None
    for attempt in range(retries + 1):
        try:
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return resp.read()
        except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, OSError) as exc:
            last_err = exc
            if attempt < retries:
                time.sleep(1.5 * (attempt + 1))
    raise last_err  # type: ignore[misc]


def to_float(value):
    try:
        if value is None:
            return None
        return float(value)
    except (TypeError, ValueError):
        return None


def fetch_stock(symbol, name_ko, name_en, stage_key, role, thesis) -> dict:
    """Yahoo Finance 차트 API에서 한 종목의 최근 1개월 시세를 가져온다."""
    url = CHART_URL.format(symbol=urllib.parse.quote(symbol))
    payload = json.loads(http_get(url).decode("utf-8", "replace"))

    chart = payload.get("chart") or {}
    if chart.get("error"):
        raise RuntimeError(f"Yahoo error: {chart['error']}")
    result = (chart.get("result") or [None])[0]
    if not result:
        raise RuntimeError("empty chart result")

    meta = result.get("meta") or {}
    closes_raw = (((result.get("indicators") or {}).get("quote") or [{}])[0] or {}).get("close") or []
    closes = [round(c, 4) for c in (to_float(x) for x in closes_raw) if c is not None]
    if not closes:
        raise RuntimeError("no close prices")

    price = to_float(meta.get("regularMarketPrice")) or closes[-1]

    # 전일 종가: 마지막 일봉 종가가 현재가와 같으면 그 전날 종가를 쓴다.
    prev_close = None
    if len(closes) >= 2:
        prev_close = closes[-2] if abs(closes[-1] - price) < 1e-4 else closes[-1]
    else:
        prev_close = to_float(meta.get("chartPreviousClose")) or closes[-1]

    change = change_pct = None
    if prev_close:
        change = round(price - prev_close, 4)
        change_pct = round((price - prev_close) / prev_close * 100, 2)

    month_return_pct = None
    if len(closes) >= 2 and closes[0]:
        month_return_pct = round((closes[-1] - closes[0]) / closes[0] * 100, 2)

    market_time = None
    if meta.get("regularMarketTime"):
        try:
            market_time = datetime.fromtimestamp(
                int(meta["regularMarketTime"]), tz=KST
            ).strftime("%Y-%m-%d %H:%M")
        except (ValueError, OSError, OverflowError):
            market_time = None

    return {
        "symbol": symbol,
        "name_ko": name_ko,
        "name_en": meta.get("longName") or meta.get("shortName") or name_en,
        "stage_key": stage_key,
        "role": role,
        "thesis": thesis,
        "currency": meta.get("currency") or "USD",
        "price": round(price, 4),
        "prev_close": round(prev_close, 4) if prev_close else None,
        "change": change,
        "change_pct": change_pct,
        "month_return_pct": month_return_pct,
        "spark": closes[-23:],
        "market_time": market_time,
        "yahoo_url": f"https://finance.yahoo.com/quote/{urllib.parse.quote(symbol)}",
    }


def build_stages(stocks: list) -> list:
    """단계별 종목 수·평균 등락률·평균 1개월 수익률을 계산한다."""
    out = []
    for stage in STAGES:
        rows = [s for s in stocks if s["stage_key"] == stage["key"]]
        chg = [s["change_pct"] for s in rows if s["change_pct"] is not None]
        mon = [s["month_return_pct"] for s in rows if s["month_return_pct"] is not None]
        out.append(
            {
                **stage,
                "count": len(rows),
                "avg_change_pct": round(sum(chg) / len(chg), 2) if chg else None,
                "avg_month_return_pct": round(sum(mon) / len(mon), 2) if mon else None,
                "up": sum(1 for v in chg if v > 0),
                "down": sum(1 for v in chg if v < 0),
            }
        )
    return out


def parse_rss_date(text: str) -> str:
    """RFC 822 pubDate -> ISO 8601 (KST)."""
    if not text:
        return ""
    raw = text.strip()
    for fmt in ("%a, %d %b %Y %H:%M:%S %Z", "%a, %d %b %Y %H:%M:%S %z"):
        try:
            dt = datetime.strptime(raw, fmt)
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            return dt.astimezone(KST).isoformat()
        except ValueError:
            continue
    return raw


def fetch_news() -> list:
    """Google News RSS에서 AI 에이전트 관련 뉴스를 모은다."""
    items = []
    seen = set()
    for query, params in NEWS_QUERIES:
        url = (
            "https://news.google.com/rss/search?q="
            + urllib.parse.quote(query)
            + "&"
            + urllib.parse.urlencode(params)
        )
        try:
            root = ET.fromstring(http_get(url))
        except (urllib.error.URLError, ET.ParseError, OSError) as exc:
            print(f"[warn] news fetch failed for '{query}': {exc}", file=sys.stderr)
            continue

        for item in root.iter("item"):
            title = (item.findtext("title") or "").strip()
            link = (item.findtext("link") or "").strip()
            if not title or not link:
                continue
            source_el = item.find("source")
            source = (source_el.text or "").strip() if source_el is not None else ""
            if not source and " - " in title:
                source = title.rsplit(" - ", 1)[-1].strip()
            # 구글뉴스 제목은 "제목 - 언론사" 형태라 끝의 언론사명을 떼어낸다.
            if source and title.endswith(" - " + source):
                title = title[: -(len(source) + 3)].strip()
            key = " ".join(title.lower().split())
            if not key or key in seen:
                continue
            seen.add(key)
            items.append(
                {
                    "title": title,
                    "source": source,
                    "pub_date": parse_rss_date(item.findtext("pubDate") or ""),
                    "link": link,
                    "lang": params.get("hl", ""),
                }
            )

    items.sort(key=lambda n: n.get("pub_date") or "", reverse=True)
    return items[:NEWS_LIMIT]


def main() -> int:
    stocks = []
    errors = []
    for symbol, name_ko, name_en, stage_key, role, thesis in STOCKS:
        try:
            stocks.append(fetch_stock(symbol, name_ko, name_en, stage_key, role, thesis))
            print(f"[ok] {symbol} ({name_ko})")
        except Exception as exc:  # noqa: BLE001 - 한 종목 실패가 전체를 막지 않도록
            errors.append({"symbol": symbol, "error": str(exc)})
            print(f"[fail] {symbol}: {exc}", file=sys.stderr)

    news = fetch_news()

    now = datetime.now(tz=KST)
    data = {
        "updated_at": now.strftime("%Y-%m-%d %H:%M"),
        "updated_at_iso": now.isoformat(),
        "market_note": "미국장 기준 시세 (Yahoo Finance, 최대 20분 지연)",
        "count": len(stocks),
        "stages": build_stages(stocks),
        "stocks": stocks,
        "news": news,
        "news_count": len(news),
        "errors": errors,
    }

    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    with open(OUT_PATH, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2)
        fh.write("\n")

    print(f"[done] {len(stocks)}/{len(STOCKS)} stocks, {len(news)} news -> {OUT_PATH}")
    return 0 if stocks else 1


if __name__ == "__main__":
    sys.exit(main())
