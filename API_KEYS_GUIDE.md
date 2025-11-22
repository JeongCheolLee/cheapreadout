# API 키 발급 가이드

전체 파이프라인을 실행하기 위해 필요한 API 키 발급 방법입니다.

## 필수 API 키

### 1. OpenAI API Key (텍스트 생성 + 이미지 생성)

**용도**:

- 상품 소개 문장 생성 (GPT-4o-mini)
- 이미지 생성 (DALL-E 3, 선택사항)

**발급 방법**:

1. https://platform.openai.com 접속
2. 계정 생성/로그인
3. 왼쪽 메뉴에서 "API keys" 클릭
4. "Create new secret key" 클릭
5. 키 복사 (한 번만 표시되므로 저장!)

**비용**:

- GPT-4o-mini: 저렴함 (~$0.15/1M tokens)
- DALL-E 3: 이미지당 ~$0.04

**설정**:

```bash
# .env 파일에 추가
OPENAI_API_KEY=sk-...
```

---

## 선택적 API 키

### 2. ElevenLabs API Key (고품질 TTS)

**용도**: 자연스러운 음성 생성

**대안**: gTTS (무료, 기본 사용)

**발급 방법**:

1. https://elevenlabs.io 접속
2. 계정 생성
3. Profile → API Key에서 키 복사

**비용**: 무료 플랜 있음 (월 10,000자)

**설정**:

```bash
# .env 파일에 추가 (선택사항)
ELEVENLABS_API_KEY=...
```

---

### 3. Stable Diffusion API Key (이미지 생성 대안)

**용도**: DALL-E 대신 Stable Diffusion 사용

**대안**: DALL-E 3 (OpenAI API Key로 사용 가능)

**발급 방법**:

1. https://platform.stability.ai 접속
2. 계정 생성
3. API Keys에서 키 생성

**비용**: 무료 크레딧 제공

**설정**:

```bash
# .env 파일에 추가 (선택사항)
STABLE_DIFFUSION_API_KEY=...
STABLE_DIFFUSION_API_URL=https://api.stability.ai
```

---

### 4. YouTube API Credentials (영상 업로드)

**용도**: YouTube에 영상 자동 업로드

**발급 방법**:

1. https://console.cloud.google.com 접속
2. 새 프로젝트 생성 (또는 기존 프로젝트 선택)
3. "API 및 서비스" → "라이브러리" 클릭
4. "YouTube Data API v3" 검색 후 활성화
5. "사용자 인증 정보" → "사용자 인증 정보 만들기" → "OAuth 클라이언트 ID"
6. 애플리케이션 유형: "데스크톱 앱"
7. 이름 입력 후 만들기
8. Client ID와 Client Secret 복사

**비용**: 무료 (일일 할당량: 10,000 units)

**설정**:

```bash
# .env 파일에 추가
YOUTUBE_CLIENT_ID=...
YOUTUBE_CLIENT_SECRET=...
```

**첫 실행 시**: 브라우저에서 OAuth 인증 필요 (자동으로 열림)

---

## .env 파일 예시

```bash
# 필수
OPENAI_API_KEY=sk-proj-...

# 선택사항
ELEVENLABS_API_KEY=...
STABLE_DIFFUSION_API_KEY=...
STABLE_DIFFUSION_API_URL=https://api.stability.ai

# YouTube (업로드 시 필요)
YOUTUBE_CLIENT_ID=...
YOUTUBE_CLIENT_SECRET=...
```

---

## 최소 설정으로 시작하기

**가장 빠른 시작**:

1. OpenAI API Key만 발급 (텍스트 + 이미지 생성)
2. gTTS 사용 (무료, API 키 불필요)
3. YouTube 업로드는 나중에 설정

이렇게 하면 크롤링 → 텍스트 → 이미지 → TTS → 영상 제작까지 가능합니다!

---

## 비용 예상

**한 번 실행 기준** (상품 10개):

- OpenAI GPT-4o-mini: ~$0.001 (매우 저렴)
- DALL-E 3 이미지 10개: ~$0.40
- gTTS: 무료
- YouTube API: 무료

**총 예상 비용**: ~$0.40/회 (이미지 생성 포함)

**이미지 생성 없이**: ~$0.001/회 (플레이스홀더 이미지 사용)
