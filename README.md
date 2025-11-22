# CheapReadOut - 어미새 게시판 YouTube Shorts 자동 생성기

매일 어미새 게시판의 인기 상품 Top 10을 자동으로 수집하여 YouTube Shorts 영상을 생성하고 업로드하는 프로젝트입니다.

## 기능

- 📊 어미새 게시판 크롤링 (오늘 날짜 기준, 추천수 Top 10)
- ✍️ AI 기반 상품 소개 문장 생성
- 🎨 AI 이미지 생성
- 🔊 TTS 음성 생성
- 🎬 YouTube Shorts 형식 영상 자동 생성 (9:16, 10-15초)
- 📤 YouTube 자동 업로드

## 설치

```bash
pip install -r requirements.txt
```

## 설정

1. `.env.example`을 `.env`로 복사
2. 필요한 API 키 입력:
   - OpenAI API Key (텍스트/이미지 생성)
   - YouTube API Credentials
   - (선택) ElevenLabs API Key (고품질 TTS)
   - (선택) Stable Diffusion API Key

## 사용법

```bash
python main.py
```

## 주의사항

- 원문 글/스크린샷은 사용하지 않으며, 요약된 정보만 활용합니다
- 크롤링 시 서버 부하를 고려하여 적절한 딜레이를 두었습니다
- YouTube API 할당량을 확인하세요

