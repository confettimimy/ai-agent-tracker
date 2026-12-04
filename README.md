# 🤖 AI 에이전트 생태계 & 수혜주 분석

뮤즈(Muse)·피클 같은 **개인 AI 에이전트가 대중화되면 어디서 돈이 벌리는가**를
밸류체인 4단계로 정리하고, 단계별 상장사 **15종목**의 실시간 시세·1개월 흐름·수혜 포인트를 한 화면에 보여주는 사이트입니다.

## 🔗 바로가기

**https://confettimimy.github.io/ai-agent-tracker/**

GitHub Pages(`main` 브랜치 / 루트)로 배포 중이며, `main`에 푸시하면 1~2분 안에 반영됩니다.

![사이트 미리보기](assets/preview.png)

## 🧩 밸류체인 4단계와 15종목

| 단계 | 종목 | 수혜 포인트 |
| --- | --- | --- |
| 🧠 에이전트 플랫폼·OS | META 메타 · AAPL 애플 · GOOGL 알파벳 · MSFT 마이크로소프트 | 개인 에이전트가 살아 움직이는 OS·메신저·검색 접점 |
| ⚙️ 에이전트 SaaS·업무자동화 | CRM 세일즈포스 · NOW 서비스나우 · PLTR 팔란티어 · SNOW 스노우플레이크 | 기업 업무를 스스로 처리하는 자율 에이전트 |
| 🔐 에이전트 보안·결제 인프라 | CRWD 크라우드스트라이크 · PYPL 페이팔 · V 비자 · MA 마스터카드 | 에이전트의 권한·데이터 접근·자동 결제 |
| 🔌 추론·연산 칩 인프라 | NVDA 엔비디아 · AVGO 브로드컴 · TSM TSMC | 에이전트가 생각할 때마다 돌아가는 추론 연산 |

## ✨ 기능

- **밸류체인 4단계 요약 카드** — 단계별 종목 수·오늘 평균 등락률·1개월 평균 수익률, 누르면 바로 필터
- **종목 카드** — 현재가 · 전일 종가 · 등락률 · 1개월 스파크라인 · 1개월 수익률 · **AI 에이전트 수혜 포인트**
- **검색**(종목명·티커·키워드) · **단계 탭** · **정렬**(기본순 / 등락률순 / 1개월 수익률순)
- **최신 AI 에이전트 뉴스 12건** — Google News 한국어·영어 검색
- 모바일 우선 반응형, 다크 모드 자동, 외부 라이브러리 0개

## 📊 데이터

- 시세: Yahoo Finance 차트 API (`range=1mo&interval=1d`) — 최대 20분 지연
- 뉴스: Google News RSS (`AI 에이전트 OR 자율 AI 비서`, `"AI agent" stocks OR Agentforce OR "Meta Muse"`)
- 생성 파일: `data/agent_stocks.json` (KST `updated_at` 포함)

## 🔄 자동 갱신

저장소에는 워크플로 원본이 **`scripts/update.workflow.yml`** 로 들어 있습니다.
GitHub App 권한(`workflows`) 때문에 자동으로 `.github/workflows/`에 올릴 수 없어, 한 번만 아래처럼 옮겨 주면 됩니다.
옮기기 전까지는 자동 갱신이 돌지 않으므로 `data/agent_stocks.json`은 마지막 수집 시점에 머무릅니다.

1. GitHub 웹에서 **Add file → Create new file**
2. 파일 이름: `.github/workflows/update.yml`
3. `scripts/update.workflow.yml` 내용을 그대로 붙여넣고 **Commit changes**

로컬에서 바로 한 번 갱신하려면 아래를 실행하면 됩니다(Python 3 표준 라이브러리만 사용).

```bash
python3 scripts/fetch_agent_stocks.py
```

워크플로가 켜지면

- `cron: "15 */2 * * 1-5"` — 평일 2시간마다
- `workflow_dispatch` — 수동 실행
- `scripts/**` 를 고쳐 push 하면 즉시 한 번 실행

이 실행되어 `python3 scripts/fetch_agent_stocks.py`가 시세·뉴스를 새로 받아 `data/agent_stocks.json`을 갱신하고,
변경이 있으면 봇이 커밋·푸시합니다. Pages 사이트에는 몇 분 안에 반영됩니다.

## 🗂 구조

```
index.html                      화면
style.css                       스타일
app.js                          필터·검색·정렬·스파크라인 렌더링
scripts/fetch_agent_stocks.py   시세·뉴스 수집 (Python 3 표준 라이브러리만 사용)
scripts/update.workflow.yml     자동 갱신 워크플로 원본 (.github/workflows/update.yml 로 옮겨서 사용)
data/agent_stocks.json          생성된 데이터 (자동 갱신)
assets/preview.png              README 미리보기 이미지
.nojekyll                       GitHub Pages에서 Jekyll 처리 생략
```

## ⚠️ 참고

- 시세는 Yahoo Finance 기준이며 최대 20분 지연될 수 있습니다.
- 종목 선정과 수혜 포인트는 정보 정리이며 **투자 권유가 아닙니다**. 투자 판단과 손익의 책임은 이용자에게 있습니다.
