"""
설정 파일
"""
import os
from dotenv import load_dotenv

load_dotenv()

# 크롤링 설정
CRAWLER_DELAY = float(os.getenv("CRAWLER_DELAY", "1.5"))  # 요청 간 딜레이 (초)
MAX_PAGES = int(os.getenv("MAX_PAGES", "10"))  # 최대 페이지 수

# 영상 설정
VIDEO_WIDTH = 1080
VIDEO_HEIGHT = 1920
VIDEO_FPS = 30
DURATION_PER_PRODUCT = float(os.getenv("DURATION_PER_PRODUCT", "1.5"))  # 상품당 표시 시간 (초)

# 출력 디렉토리
OUTPUT_DIR = "output"
TEMP_DIR = "temp"

# YouTube 설정
YOUTUBE_CATEGORY_ID = "22"  # People & Blogs
YOUTUBE_PRIVACY_STATUS = os.getenv("YOUTUBE_PRIVACY_STATUS", "public")  # public, private, unlisted

