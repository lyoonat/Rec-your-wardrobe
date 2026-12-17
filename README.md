<div align="center">

<img src="docs/readme/banner.svg" alt="It's 15° today. So what do I wear? — 옷장을 부탁해 (otboo)" width="100%">

<br>

### 옷 장 을 &nbsp; 부 탁 해

<sub><code>OTBOO</code> &nbsp;·&nbsp; <code>REC YOUR WARDROBE</code> &nbsp;·&nbsp; <code>2026.08.25 — 10.02</code></sub>

<br>

*오늘 날씨에 맞는 옷을,*
***내 옷장 안에서** 골라주는 서비스*

<br>

[![CI](https://github.com/otboo-team2/sb12-otboo-team2/actions/workflows/ci.yml/badge.svg?branch=dev)](https://github.com/otboo-team2/sb12-otboo-team2/actions/workflows/ci.yml)
[![CI (frontend)](https://github.com/otboo-team2/sb12-otboo-team2/actions/workflows/ci-frontend.yml/badge.svg?branch=dev)](https://github.com/otboo-team2/sb12-otboo-team2/actions/workflows/ci-frontend.yml)

<a href="https://otboo.xyz"><img src="https://img.shields.io/badge/otboo.xyz-%E2%86%92%20%EB%B0%B0%ED%8F%AC%20%EC%A3%BC%EC%86%8C-2d4634?style=for-the-badge&labelColor=17241b" alt="배포 주소 — otboo.xyz"></a>

<sub>코드잇 스프린트 백엔드 12기 파이널 프로젝트 &nbsp;·&nbsp; 5인</sub>

<br>

<sub>[`무엇을 만들었나`](#what) &nbsp;&nbsp;&nbsp; [`AI 기능`](#ai) &nbsp;&nbsp;&nbsp; [`아키텍처`](#architecture) &nbsp;&nbsp;&nbsp; [`기술 스택`](#stack) &nbsp;&nbsp;&nbsp; [`로컬 실행`](#run) &nbsp;&nbsp;&nbsp; [`팀`](#team)</sub>

</div>

<br>

<a id="what"></a>

## ◐ &nbsp;무엇을 만들었나

날씨 앱은 "오늘 15도"라고 알려주지만, 사람이 궁금한 건 **"그래서 뭘 입지"** 다.
otboo는 사용자가 등록한 **자기 옷장**과 **실시간 날씨**를 엮어, 오늘 입을 조합을 추천한다.

| `영역` | `기능` |
|---|---|
| **옷장** | 의상 등록·수정·삭제, 동적 속성(EAV), 즐겨찾기, **상품 링크 → 속성 자동 입력** |
| **날씨** | 지역별 단기예보 수집 배치, 기온·강수·체감 보정 |
| **추천** | 날씨 기반 규칙 추천, **자연어 프롬프트 기반 AI 추천**, 코디 레퍼런스 |
| **피드** | OOTD 등록, 좋아요·댓글, 팔로우, **형태소 분석 기반 검색** |
| **실시간** | DM(WebSocket·STOMP), 알림(SSE) |
| **계정** | 이메일 가입, **소셜 로그인(Google·Kakao)**, 비밀번호 초기화, 어드민 권한·잠금 |
| **가상 피팅** | 모델 이미지 + 내 옷 → AI 합성 (비동기 잡 + 폴링) |

REST 컨트롤러 19개, Flyway 마이그레이션 V1~V7.

<br>

<a id="ai"></a>

## ◐ &nbsp;AI 기능

외부 AI를 네 군데에 쓴다. **전부 공통 클라이언트를 거친다** — 타임아웃·재시도·**일일 호출 상한**·마스킹 로깅이 한 곳에 있다. 크레딧이 날아가면 발표 전에 복구가 안 되기 때문이다.

### `01` &nbsp;상품 링크 → 의상 속성 자동 입력 (Gemini)

무신사·29CM 같은 상품 페이지 URL을 붙여넣으면 의상 정보가 자동으로 채워진다.

```
URL → HTML·Next.js Flight 데이터 파싱 → 상품 이미지 후보 추출
    → OpenCV(DB18) 텍스트 영역 검출로 "상세컷"만 선별
    → Gemini 멀티모달 호출 → 이름·종류·속성 추출
```

이미지를 전부 보내면 비용이 터지므로, **후보 200개 중 전체 위치를 고르게 보존해 6장만** 고른다. 페이지 텍스트도 15,000자에서 자른다.

### `02` &nbsp;자연어 AI 추천 (OpenAI + Elasticsearch RAG)

> "내일 면접인데 단정하게"

```
프롬프트 → 조건 추출(Tool Calling) → 쿼리 임베딩
        → 내 옷 후보 안에서 kNN 벡터 검색(Elasticsearch)
        → 소유권 재검증 → 생성 → 추천 + 추천 이유
```

생성 결과를 **그대로 믿지 않는다.** ⓐ 내가 준 후보 안에 있는지 ⓑ 제외 요청한 옷이 섞이지 않았는지 ⓒ `DRESS + TOP/BOTTOM` 같은 불가능한 조합이 아닌지 — 셋 다 통과해야 응답에 나간다. 하나라도 틀리면 규칙 기반 추천으로 떨어진다.

### `03` &nbsp;가상 피팅 (FASHN)

생성에 10초~2분이 걸려 HTTP 요청 하나로 기다릴 수 없다. **잡 테이블 + 폴링**으로 비동기 처리하고, 상·하의·액세서리를 **단계별로 합성**한다. 같은 조합은 캐시에서 재사용해 호출을 건너뛴다.

### `04` &nbsp;코디 레퍼런스 (Pinterest)

추천 시점에 Pinterest를 부르지 않는다. **배치가 큐레이션 보드의 핀을 미리 수집**해 DB에 넣고, 추천은 그 테이블에서 찾는다. 핀 설명의 `@otboo temp:5-8 sky:cloudy style:minimal` 태그를 파싱해 기온·날씨·스타일로 색인한다.

<br>

<a id="architecture"></a>

## ◐ &nbsp;아키텍처

### 모듈

```mermaid
%%{init: {"theme":"base","themeVariables":{"background":"#17241b","primaryColor":"#2d4634","primaryTextColor":"#eef1e8","primaryBorderColor":"#fff3dc","lineColor":"#a9b8a4","secondaryColor":"#17241b","tertiaryColor":"#1f3226","clusterBkg":"#1f3226","clusterBorder":"#4a6a48","fontFamily":"Public Sans, sans-serif"}}}%%
flowchart LR
    CC["common-core<br/>엔티티 · 에러코드 · 커서 페이지네이션<br/>JWT/@LoginUser · 외부 API 클라이언트"]
    API["app-api<br/>REST (8080)"]
    RT["app-realtime<br/>WebSocket · SSE (8081)"]
    BATCH["app-batch<br/>날씨 수집 · 핀 동기화"]

    CC --> API
    CC --> RT
    CC --> BATCH
```

앱 셋이 **별도 JVM**이라 도메인 이벤트·엔티티는 반드시 `common-core`에 둔다. 공통을 복사하면 양쪽이 서로 다른 클래스를 보게 된다.

### 배포

```mermaid
%%{init: {"theme":"base","themeVariables":{"background":"#17241b","primaryColor":"#2d4634","primaryTextColor":"#eef1e8","primaryBorderColor":"#fff3dc","lineColor":"#a9b8a4","secondaryColor":"#17241b","tertiaryColor":"#1f3226","clusterBkg":"#1f3226","clusterBorder":"#4a6a48","fontFamily":"Public Sans, sans-serif"}}}%%
flowchart TB
    U["사용자"] --> ALB["ALB · HTTPS"]

    subgraph ECS["ECS (Fargate)"]
        FE["otboo-frontend<br/>nginx + 정적 파일"]
        A["otboo-api"]
        R["otboo-realtime"]
    end

    subgraph DATA["EC2 · 데이터/관측"]
        MY[("MySQL 8.0")]
        RD[("Redis")]
        ES[("Elasticsearch<br/>nori")]
        KF[("Kafka")]
        PR["Prometheus"]
        GF["Grafana"]
    end

    B["app-batch<br/>EventBridge 스케줄"]

    ALB --> FE
    ALB --> A
    ALB --> R
    A --> MY & RD & ES & KF
    R --> RD & KF
    B --> MY
    PR --> A
    GF --> PR
```

- **프론트가 같은 오리진에서 API를 리버스 프록시한다.** 오리진이 갈리면 리프레시 토큰 쿠키(`SameSite=Lax`)가 따라가지 않고 OAuth 콜백도 돌아올 곳을 잃는다.
- 이미지는 **GHCR → ECR**로 복사해 ECS가 당겨간다. 태그는 브랜치명과 커밋 해시 둘 다 붙여, 롤백할 때 무엇으로 돌아가는지 분명하게 한다.

<br>

<a id="stack"></a>

## ◐ &nbsp;기술 스택

**Backend**

![Java 21](https://img.shields.io/badge/Java%2021-2d4634?style=for-the-badge&logo=openjdk&logoColor=fff3dc) ![Spring Boot 3.5.16](https://img.shields.io/badge/Spring%20Boot%203.5.16-2d4634?style=for-the-badge&logo=springboot&logoColor=fff3dc) ![Spring Security](https://img.shields.io/badge/Spring%20Security-2d4634?style=for-the-badge&logo=springsecurity&logoColor=fff3dc) ![Spring Data JPA](https://img.shields.io/badge/Spring%20Data%20JPA-2d4634?style=for-the-badge&logo=spring&logoColor=fff3dc) ![Spring Batch](https://img.shields.io/badge/Spring%20Batch-2d4634?style=for-the-badge&logo=spring&logoColor=fff3dc) ![Lombok](https://img.shields.io/badge/Lombok-2d4634?style=for-the-badge&logoColor=fff3dc)

**Data · Search · Messaging**

![MySQL 8.0](https://img.shields.io/badge/MySQL%208.0-2d4634?style=for-the-badge&logo=mysql&logoColor=fff3dc) ![Flyway](https://img.shields.io/badge/Flyway-2d4634?style=for-the-badge&logoColor=fff3dc) ![Redis 7](https://img.shields.io/badge/Redis%207-2d4634?style=for-the-badge&logo=redis&logoColor=fff3dc) ![Apache Kafka](https://img.shields.io/badge/Apache%20Kafka-2d4634?style=for-the-badge&logo=apachekafka&logoColor=fff3dc) ![Elasticsearch 8.18](https://img.shields.io/badge/Elasticsearch%208.18-2d4634?style=for-the-badge&logo=elasticsearch&logoColor=fff3dc) ![nori](https://img.shields.io/badge/nori-2d4634?style=for-the-badge&logoColor=fff3dc)

**Realtime · Authentication**

![WebSocket](https://img.shields.io/badge/WebSocket-2d4634?style=for-the-badge&logoColor=fff3dc) ![STOMP](https://img.shields.io/badge/STOMP-2d4634?style=for-the-badge&logoColor=fff3dc) ![SSE](https://img.shields.io/badge/SSE-2d4634?style=for-the-badge&logoColor=fff3dc) ![JWT](https://img.shields.io/badge/JWT-2d4634?style=for-the-badge&logo=jsonwebtokens&logoColor=fff3dc) ![OAuth 2.0](https://img.shields.io/badge/OAuth%202.0-2d4634?style=for-the-badge&logo=auth0&logoColor=fff3dc)

**AI · External API**

![OpenAI](https://img.shields.io/badge/OpenAI-2d4634?style=for-the-badge&logoColor=fff3dc) ![Google Gemini](https://img.shields.io/badge/Google%20Gemini-2d4634?style=for-the-badge&logo=googlegemini&logoColor=fff3dc) ![FASHN](https://img.shields.io/badge/FASHN-2d4634?style=for-the-badge&logoColor=fff3dc) ![Pinterest](https://img.shields.io/badge/Pinterest-2d4634?style=for-the-badge&logo=pinterest&logoColor=fff3dc) ![OpenCV](https://img.shields.io/badge/OpenCV-2d4634?style=for-the-badge&logo=opencv&logoColor=fff3dc) ![jsoup](https://img.shields.io/badge/jsoup-2d4634?style=for-the-badge&logoColor=fff3dc) ![AWS S3](https://img.shields.io/badge/AWS%20S3-2d4634?style=for-the-badge&logoColor=fff3dc)

**DevOps · Monitoring**

![Docker](https://img.shields.io/badge/Docker-2d4634?style=for-the-badge&logo=docker&logoColor=fff3dc) ![GitHub Actions](https://img.shields.io/badge/GitHub%20Actions-2d4634?style=for-the-badge&logo=githubactions&logoColor=fff3dc) ![AWS ECS / ECR](https://img.shields.io/badge/AWS%20ECS%20%2F%20ECR-2d4634?style=for-the-badge&logoColor=fff3dc) ![ALB](https://img.shields.io/badge/ALB-2d4634?style=for-the-badge&logoColor=fff3dc) ![NGINX](https://img.shields.io/badge/NGINX-2d4634?style=for-the-badge&logo=nginx&logoColor=fff3dc) ![Prometheus](https://img.shields.io/badge/Prometheus-2d4634?style=for-the-badge&logo=prometheus&logoColor=fff3dc) ![Grafana](https://img.shields.io/badge/Grafana-2d4634?style=for-the-badge&logo=grafana&logoColor=fff3dc) ![Micrometer](https://img.shields.io/badge/Micrometer-2d4634?style=for-the-badge&logoColor=fff3dc) ![k6](https://img.shields.io/badge/k6-2d4634?style=for-the-badge&logo=k6&logoColor=fff3dc)

**Test · Build**

![JUnit 5](https://img.shields.io/badge/JUnit%205-2d4634?style=for-the-badge&logo=junit5&logoColor=fff3dc) ![Testcontainers](https://img.shields.io/badge/Testcontainers-2d4634?style=for-the-badge&logo=docker&logoColor=fff3dc) ![JaCoCo](https://img.shields.io/badge/JaCoCo-2d4634?style=for-the-badge&logoColor=fff3dc) ![Gradle](https://img.shields.io/badge/Gradle-2d4634?style=for-the-badge&logo=gradle&logoColor=fff3dc)

<br>

<a id="run"></a>

## ◐ &nbsp;로컬 실행

```bash
cp .env.example .env          # 최초 1회
docker compose up -d          # mysql · redis · kafka · elasticsearch · prometheus · grafana
./gradlew :app-api:bootRun
```

```bash
./gradlew build               # 테스트 포함 (Docker 필요)
./gradlew coverageReport      # 전체 모듈 합산 커버리지
```

| `주소` | |
|---|---|
| http://localhost:5173 | 프론트 |
| http://localhost:8080 | API |
| http://localhost:3000 | Grafana |
| http://localhost:9090/targets | Prometheus (`otboo-api` UP 확인) |

> [!IMPORTANT]
> **스키마는 Flyway만 건드린다.** `ddl-auto: validate`라 엔티티와 스키마가 어긋나면 앱이 아예 뜨지 않는다.
> 마이그레이션을 추가했다면 `docker compose down -v && docker compose up -d`로 로컬 DB를 새로 만든다.

외부 AI 키(`OPENAI_API_KEY`·`GEMINI_API_KEY`·`FASHN_API_KEY`·`PINTEREST_ACCESS_TOKEN`)는 **없어도 앱은 뜬다.** 해당 기능을 호출하는 순간에만 실패한다.

<br>

<a id="team"></a>

## ◐ &nbsp;팀

| `이름` | `GitHub` | `담당` |
|---|---|---|
| **여운정** (팀장) | [@novafterg1ow](https://github.com/novafterg1ow) | 공통 모듈 · 인증/보안 · CI/CD · 사용자/프로필 |
| 박교현 | [@hyeon2628](https://github.com/hyeon2628) | 날씨 수집 배치 · AI 추천(RAG) |
| 류승지 | [@lyoonat](https://github.com/lyoonat) | 피드·좋아요·댓글 · 팔로우 · 검색(ES) · Pinterest |
| 안소현 | [@SHAhn1111](https://github.com/SHAhn1111) | 의상/옷장 · 링크 추출 · 추출 모니터링 |
| 양정우 | [@ozingeodari](https://github.com/ozingeodari) | 알림 · DM · WebSocket/SSE · 가상 피팅 |

### 협업 방식

- **브랜치** `feature/*` → `int` → `dev` → `main`
- **PR** 승인 2명 필수, 두 번째 승인자가 머지. 리뷰 코멘트에 **심각도(P1/P2/P3)** 와 `파일:줄번호` 표기
- **데일리** 10:00 스크럼 · 17:30 PR 의무 등록 · 18:00 공유
- API 스펙은 [`docs/otboo-openapi.json`](docs/otboo-openapi.json)

<br>

---

<div align="center">

<sub><code>OTBOO · 옷장을 부탁해</code> &nbsp;&nbsp;&nbsp; <a href="#"><code>BACK TO TOP ↑</code></a></sub>

</div>
