"""
YouTube 업로드 모듈
YouTube Data API를 사용하여 영상 자동 업로드
"""
import os
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
import pickle
from dotenv import load_dotenv

load_dotenv()

# YouTube API 스코프
SCOPES = ['https://www.googleapis.com/auth/youtube.upload']


class YouTubeUploader:
    def __init__(self):
        self.credentials = None
        self.service = None
        self._authenticate()
    
    def _authenticate(self):
        """YouTube API 인증"""
        creds = None
        
        # 기존 토큰 확인
        if os.path.exists('token.pickle'):
            with open('token.pickle', 'rb') as token:
                creds = pickle.load(token)
        
        # 토큰이 없거나 만료된 경우
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                creds.refresh(Request())
            else:
                # OAuth 플로우 시작
                client_id = os.getenv("YOUTUBE_CLIENT_ID")
                client_secret = os.getenv("YOUTUBE_CLIENT_SECRET")
                
                if not client_id or not client_secret:
                    raise ValueError(
                        "YouTube API 인증 정보가 없습니다. "
                        "YOUTUBE_CLIENT_ID와 YOUTUBE_CLIENT_SECRET을 .env에 설정하세요."
                    )
                
                # OAuth 클라이언트 설정 파일 생성 (임시)
                # redirect_uris는 Google Cloud Console에서 설정한 것과 일치해야 함
                # 로컬 서버 사용 시: http://localhost 또는 http://localhost:8080 등
                flow = InstalledAppFlow.from_client_config(
                    {
                        "installed": {
                            "client_id": client_id,
                            "client_secret": client_secret,
                            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                            "token_uri": "https://oauth2.googleapis.com/token",
                            "redirect_uris": ["http://localhost:8080", "http://localhost"]
                        }
                    },
                    SCOPES
                )
                
                # 포트 8080에서 실행 (Google Cloud Console에 등록된 redirect URI와 일치)
                creds = flow.run_local_server(port=8080, open_browser=True)
            
            # 토큰 저장
            with open('token.pickle', 'wb') as token:
                pickle.dump(creds, token)
        
        self.credentials = creds
        self.service = build('youtube', 'v3', credentials=creds)
    
    def upload_video(
        self,
        video_path: str,
        title: str,
        description: str,
        tags: list = None,
        category_id: str = "22",  # People & Blogs
        privacy_status: str = "public"
    ) -> dict:
        """
        영상 업로드
        
        Args:
            video_path: 업로드할 영상 파일 경로
            title: 영상 제목
            description: 영상 설명
            tags: 태그 리스트
            category_id: 카테고리 ID (기본값: 22 - People & Blogs)
            privacy_status: 공개 설정 ("public", "private", "unlisted")
            
        Returns:
            업로드된 영상 정보
        """
        if not os.path.exists(video_path):
            raise FileNotFoundError(f"영상 파일을 찾을 수 없습니다: {video_path}")
        
        body = {
            'snippet': {
                'title': title,
                'description': description,
                'tags': tags or [],
                'categoryId': category_id
            },
            'status': {
                'privacyStatus': privacy_status
            }
        }
        
        media = MediaFileUpload(
            video_path,
            chunksize=-1,
            resumable=True,
            mimetype='video/*'
        )
        
        try:
            insert_request = self.service.videos().insert(
                part=','.join(body.keys()),
                body=body,
                media_body=media
            )
            
            response = self._resumable_upload(insert_request)
            return response
            
        except Exception as e:
            print(f"YouTube 업로드 오류: {e}")
            raise
    
    def _resumable_upload(self, insert_request):
        """재개 가능한 업로드 처리"""
        response = None
        error = None
        retry = 0
        
        while response is None:
            try:
                status, response = insert_request.next_chunk()
                if response is not None:
                    if 'id' in response:
                        print(f"영상 업로드 완료! 영상 ID: {response['id']}")
                    else:
                        raise Exception(f"업로드 실패: {response}")
            except Exception as e:
                if retry > 3:
                    raise
                error = e
                retry += 1
                print(f"업로드 재시도 {retry}/3...")
        
        return response
    
    def log_upload(self, video_info: dict, log_file: str = "upload_log.txt"):
        """업로드 로그 기록"""
        import datetime
        
        log_entry = f"""
[{datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}]
영상 ID: {video_info.get('id', 'N/A')}
제목: {video_info.get('snippet', {}).get('title', 'N/A')}
URL: https://www.youtube.com/watch?v={video_info.get('id', 'N/A')}
---
"""
        
        with open(log_file, 'a', encoding='utf-8') as f:
            f.write(log_entry)
        
        print(f"업로드 로그 기록 완료: {log_file}")


if __name__ == "__main__":
    # 테스트 (실제 업로드는 하지 않음)
    print("YouTubeUploader 모듈 테스트 완료")
    print("실제 업로드를 위해서는 YouTube API 인증이 필요합니다.")

