"""
유틸리티 함수
"""
import os
import shutil
from datetime import datetime


def ensure_directories():
    """필요한 디렉토리 생성"""
    dirs = ["output", "temp", "logs"]
    for dir_name in dirs:
        os.makedirs(dir_name, exist_ok=True)


def cleanup_temp_files():
    """임시 파일 정리"""
    temp_dir = "temp"
    if os.path.exists(temp_dir):
        for filename in os.listdir(temp_dir):
            file_path = os.path.join(temp_dir, filename)
            try:
                if os.path.isfile(file_path):
                    os.unlink(file_path)
            except Exception as e:
                print(f"임시 파일 삭제 오류: {file_path} - {e}")


def log_message(message: str, log_file: str = "logs/app.log"):
    """로그 메시지 기록"""
    ensure_directories()
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    log_entry = f"[{timestamp}] {message}\n"
    
    with open(log_file, "a", encoding="utf-8") as f:
        f.write(log_entry)


def format_duration(seconds: float) -> str:
    """초를 분:초 형식으로 변환"""
    minutes = int(seconds // 60)
    secs = int(seconds % 60)
    return f"{minutes}:{secs:02d}"

