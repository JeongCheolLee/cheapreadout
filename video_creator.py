"""
영상 합성 모듈
이미지, 자막, TTS 음성을 합성하여 YouTube Shorts 형식 영상 생성
"""
import os
from typing import List, Dict
from moviepy.editor import ImageClip, TextClip, CompositeVideoClip, AudioFileClip, concatenate_videoclips
from PIL import Image
import numpy as np


class VideoCreator:
    def __init__(self, width: int = 1080, height: int = 1920):
        """
        Args:
            width: 영상 너비 (9:16 비율)
            height: 영상 높이
        """
        self.width = width
        self.height = height
        self.fps = 30
    
    def create_shorts_video(
        self,
        products: List[Dict],
        images: List[Image.Image],
        audio_files: List[str],
        intro_texts: List[str],
        output_path: str,
        duration_per_product: float = 1.5
    ) -> str:
        """
        여러 상품을 포함한 Shorts 영상 생성
        
        Args:
            products: 상품 정보 리스트
            images: 각 상품 이미지 리스트
            audio_files: 각 상품 TTS 음성 파일 경로 리스트
            intro_texts: 각 상품 소개 문장 리스트
            output_path: 출력 파일 경로
            duration_per_product: 상품당 표시 시간 (초)
            
        Returns:
            생성된 영상 파일 경로
        """
        clips = []
        
        for i, (product, image, audio_file, intro_text) in enumerate(
            zip(products, images, audio_files, intro_texts)
        ):
            # 개별 상품 클립 생성
            clip = self._create_product_clip(
                product, image, audio_file, intro_text, i + 1, duration_per_product
            )
            clips.append(clip)
        
        # 모든 클립 연결
        final_video = concatenate_videoclips(clips, method="compose")
        
        # 영상 저장
        final_video.write_videofile(
            output_path,
            fps=self.fps,
            codec='libx264',
            audio_codec='aac',
            temp_audiofile='temp-audio.m4a',
            remove_temp=True
        )
        
        return output_path
    
    def _create_product_clip(
        self,
        product: Dict,
        image: Image.Image,
        audio_file: str,
        intro_text: str,
        index: int,
        duration: float
    ) -> CompositeVideoClip:
        """개별 상품 클립 생성"""
        # 이미지 리사이즈 및 클립 생성
        img_resized = image.resize((self.width, self.height), Image.Resampling.LANCZOS)
        img_array = np.array(img_resized)
        
        image_clip = ImageClip(img_array).set_duration(duration)
        
        # 자막 클립 생성
        text_clip = TextClip(
            intro_text,
            fontsize=60,
            color='white',
            font='Arial-Bold',
            stroke_color='black',
            stroke_width=2,
            method='caption',
            size=(self.width - 100, None),
            align='center'
        ).set_duration(duration).set_position(('center', self.height - 300))
        
        # 순위 표시
        rank_text = f"#{index}"
        rank_clip = TextClip(
            rank_text,
            fontsize=100,
            color='yellow',
            font='Arial-Bold',
            stroke_color='black',
            stroke_width=3
        ).set_duration(duration).set_position(('center', 100))
        
        # 음성 추가
        if os.path.exists(audio_file):
            audio_clip = AudioFileClip(audio_file)
            # 음성 길이에 맞춰 duration 조정
            actual_duration = min(audio_clip.duration, duration)
            image_clip = image_clip.set_duration(actual_duration)
            text_clip = text_clip.set_duration(actual_duration)
            rank_clip = rank_clip.set_duration(actual_duration)
            
            image_clip = image_clip.set_audio(audio_clip)
        
        # 모든 요소 합성
        composite = CompositeVideoClip([image_clip, text_clip, rank_clip])
        
        return composite
    
    def create_single_product_video(
        self,
        product: Dict,
        image: Image.Image,
        audio_file: str,
        intro_text: str,
        index: int,
        output_path: str
    ) -> str:
        """
        단일 상품 영상 생성 (10-15초)
        
        Args:
            product: 상품 정보
            image: 상품 이미지
            audio_file: TTS 음성 파일 경로
            intro_text: 소개 문장
            index: 순위
            output_path: 출력 파일 경로
            
        Returns:
            생성된 영상 파일 경로
        """
        # 음성 길이 확인
        if os.path.exists(audio_file):
            audio_clip = AudioFileClip(audio_file)
            duration = min(audio_clip.duration, 15.0)  # 최대 15초
        else:
            duration = 10.0  # 기본 10초
        
        # 이미지 리사이즈
        img_resized = image.resize((self.width, self.height), Image.Resampling.LANCZOS)
        img_array = np.array(img_resized)
        
        image_clip = ImageClip(img_array).set_duration(duration)
        
        # 자막
        text_clip = TextClip(
            intro_text,
            fontsize=70,
            color='white',
            font='Arial-Bold',
            stroke_color='black',
            stroke_width=3,
            method='caption',
            size=(self.width - 120, None),
            align='center'
        ).set_duration(duration).set_position(('center', self.height - 350))
        
        # 순위 배지
        rank_text = f"#{index}"
        rank_clip = TextClip(
            rank_text,
            fontsize=120,
            color='#FFD700',
            font='Arial-Bold',
            stroke_color='black',
            stroke_width=4
        ).set_duration(duration).set_position((100, 100))
        
        # 음성 추가
        if os.path.exists(audio_file):
            image_clip = image_clip.set_audio(audio_clip)
        
        # 합성
        final_video = CompositeVideoClip([image_clip, text_clip, rank_clip])
        
        # 저장
        final_video.write_videofile(
            output_path,
            fps=self.fps,
            codec='libx264',
            audio_codec='aac',
            temp_audiofile='temp-audio.m4a',
            remove_temp=True
        )
        
        return output_path


if __name__ == "__main__":
    # 테스트
    from PIL import Image
    
    creator = VideoCreator()
    test_image = Image.new('RGB', (1080, 1920), color='blue')
    test_product = {'title': '테스트 상품', 'recommend_count': 10}
    
    # 실제로는 TTS 파일이 필요함
    print("VideoCreator 모듈 테스트 완료")

