# 설정 가이드

## 1. 환경 설정

### Python 버전

Python 3.8 이상 필요

### 의존성 설치

```bash
pip install -r requirements.txt
```

## 2. API 키 설정

`.env` 파일을 생성하고 다음 정보를 입력하세요:

```bash
# OpenAI API (필수 - 텍스트 생성 및 이미지 생성용)
OPENAI_API_KEY=your_openai_api_key_here

# YouTube API (필수 - 영상 업로드용)
YOUTUBE_CLIENT_ID=your_youtube_client_id
YOUTUBE_CLIENT_SECRET=your_youtube_client_secret

# ElevenLabs API (선택사항 - 고품질 TTS)
ELEVENLABS_API_KEY=your_elevenlabs_api_key_here

# Stable Diffusion API (선택사항 - 이미지 생성)
STABLE_DIFFUSION_API_URL=https://api.stability.ai
STABLE_DIFFUSION_API_KEY=your_stable_diffusion_api_key
```

### API 키 발급 방법

#### OpenAI API

1. https://platform.openai.com 접속
2. 계정 생성 후 API 키 발급
3. DALL-E 3 사용 가능

#### YouTube API

1. https://console.cloud.google.com 접속
2. 새 프로젝트 생성
3. YouTube Data API v3 활성화
4. OAuth 2.0 클라이언트 ID 생성
5. Client ID와 Client Secret 복사

#### ElevenLabs (선택사항)

1. https://elevenlabs.io 접속
2. 계정 생성 후 API 키 발급

## 3. 크롤러 설정 조정

실제 어미새 사이트 구조에 맞게 크롤러를 조정해야 할 수 있습니다.

### 사이트 구조 확인

```bash
python debug_crawler.py
```

이 스크립트는:

- 페이지 HTML 구조를 분석
- 가능한 게시글 선택자를 찾음
- `temp/page_structure.html`에 전체 HTML 저장

### 크롤러 수정

`crawler.py`의 `_parse_page`와 `_extract_post_info` 메서드를 실제 사이트 구조에 맞게 수정하세요.

주요 수정 포인트:

- 게시글 컨테이너 선택자
- 제목/링크 선택자
- 추천수/댓글수 선택자
- 날짜 형식

## 4. 실행

### 기본 실행

```bash
python main.py
```

### 크롤러만 테스트

```bash
python crawler.py
```

### 디버깅

```bash
python debug_crawler.py
```

## 5. 문제 해결

### 크롤링이 안 될 때

- `debug_crawler.py`로 사이트 구조 확인
- `crawler.py`의 선택자 수정
- 네트워크 연결 확인

### 이미지 생성 오류

- OpenAI API 키 확인
- API 할당량 확인
- Stable Diffusion API 사용 시 API 키 확인

### TTS 오류

- gTTS는 인터넷 연결 필요
- ElevenLabs 사용 시 API 키 확인

### YouTube 업로드 오류

- OAuth 인증 완료 확인
- `token.pickle` 파일 확인
- YouTube API 할당량 확인

## 6. 주의사항

- 크롤링 시 서버 부하를 고려하여 딜레이 설정 (`CRAWLER_DELAY`)
- YouTube API 일일 할당량 확인 (기본 10,000 units)
- 원문 글/스크린샷은 사용하지 않고 요약 정보만 활용
- 저작권 문제 방지를 위해 AI 생성 콘텐츠만 사용
