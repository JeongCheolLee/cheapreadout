"""
크롤링한 이미지 다운로드 모듈
"""
import requests
from PIL import Image
import io
from typing import Optional


def download_image_from_url(image_url: str) -> Optional[Image.Image]:
    """
    URL에서 이미지 다운로드
    
    Args:
        image_url: 이미지 URL
        
    Returns:
        PIL Image 객체 또는 None (실패 시)
    """
    if not image_url:
        return None
    
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36'
        }
        response = requests.get(image_url, headers=headers, timeout=10)
        response.raise_for_status()
        
        image = Image.open(io.BytesIO(response.content))
        # 9:16 비율로 리사이즈
        image = resize_to_shorts_ratio(image)
        return image
        
    except Exception as e:
        print(f"이미지 다운로드 실패 ({image_url}): {e}")
        return None


def resize_to_shorts_ratio(image: Image.Image, target_width: int = 1080, target_height: int = 1920) -> Image.Image:
    """
    이미지를 YouTube Shorts 비율(9:16)로 리사이즈
    
    Args:
        image: 원본 이미지
        target_width: 목표 너비
        target_height: 목표 높이
        
    Returns:
        리사이즈된 이미지
    """
    # 원본 비율 유지하면서 리사이즈
    img_width, img_height = image.size
    target_ratio = target_width / target_height
    
    # 이미지가 목표 비율보다 넓으면 높이 기준으로 자르기
    if img_width / img_height > target_ratio:
        new_height = img_height
        new_width = int(new_height * target_ratio)
        left = (img_width - new_width) // 2
        image = image.crop((left, 0, left + new_width, new_height))
    else:
        # 이미지가 목표 비율보다 길면 너비 기준으로 자르기
        new_width = img_width
        new_height = int(new_width / target_ratio)
        top = (img_height - new_height) // 2
        image = image.crop((0, top, new_width, top + new_height))
    
    # 최종 리사이즈
    image = image.resize((target_width, target_height), Image.Resampling.LANCZOS)
    return image

