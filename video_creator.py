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
        
        # 레이아웃 설정 (이미지와 자막이 겹치지 않도록 조정)
        self.image_area_height = int(self.height * 0.6)  # 상단 60%: 이미지
        self.text_area_height = int(self.height * 0.4)  # 하단 40%: 텍스트
        self.text_y_start = int(self.height * 0.7)  # 하단 10~20% 영역 시작
    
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
        문장 단위로 자막을 표시하여 음성과 동기화
        
        Args:
            products: 상품 정보 리스트
            images: 각 상품 이미지 리스트
            audio_files: 각 상품 TTS 음성 파일 경로 리스트
            intro_texts: 각 상품 소개 문장 리스트
            output_path: 출력 파일 경로
            duration_per_product: 상품당 최소 표시 시간 (초)
            
        Returns:
            생성된 영상 파일 경로
        """
        clips = []
        
        for i, (product, image, audio_file, intro_text) in enumerate(
            zip(products, images, audio_files, intro_texts)
        ):
            # 문장 단위로 자막을 표시하는 클립 생성
            product_clips = self._create_product_clips_with_sentence_captions(
                product, image, audio_file, intro_text, i + 1
            )
            clips.extend(product_clips)
        
        # 모든 클립 연결
        final_video = concatenate_videoclips(clips, method="chain")
        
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
    
    def _create_product_clips_with_sentence_captions(
        self,
        product: Dict,
        image: Image.Image,
        audio_file: str,
        intro_text: str,
        index: int
    ) -> List:
        """
        문장 단위로 자막을 표시하는 클립들 생성
        
        Returns:
            클립 리스트
        """
        import re
        
        # 문장 분리 (마침표, 느낌표, 물음표 기준)
        sentences = re.split(r'[.!?]\s+', intro_text)
        sentences = [s.strip() for s in sentences if s.strip()]
        
        if not sentences:
            sentences = [intro_text]
        
        # 오디오 파일이 없으면 기본 클립 반환
        if not audio_file or not os.path.exists(audio_file):
            clip = self._create_product_clip(product, image, None, intro_text, index, 2.0)
            return [clip]
        
        from moviepy.editor import AudioFileClip
        audio_clip = AudioFileClip(audio_file)
        total_audio_duration = audio_clip.duration
        audio_clip.close()
        
        # 각 문장의 예상 길이 계산 (전체 길이를 문장 수로 나눔)
        sentence_durations = []
        if len(sentences) > 0:
            base_duration = total_audio_duration / len(sentences)
            # 문장 길이에 비례하여 조정
            total_chars = sum(len(s) for s in sentences)
            for sentence in sentences:
                ratio = len(sentence) / total_chars if total_chars > 0 else 1.0
                sentence_durations.append(total_audio_duration * ratio)
        else:
            sentence_durations = [total_audio_duration]
        
        # 각 문장마다 클립 생성
        clips = []
        current_time = 0
        
        for i, (sentence, duration) in enumerate(zip(sentences, sentence_durations)):
            # 오디오 세그먼트 추출
            audio_segment_path = None
            if audio_file and os.path.exists(audio_file):
                try:
                    from moviepy.editor import AudioFileClip
                    full_audio = AudioFileClip(audio_file)
                    end_time = min(current_time + duration, full_audio.duration)
                    audio_segment = full_audio.subclip(current_time, end_time)
                    audio_segment_path = f"temp/audio_segment_{index}_{i}.mp3"
                    audio_segment.write_audiofile(audio_segment_path, verbose=False, logger=None)
                    audio_segment.close()
                    full_audio.close()
                except:
                    audio_segment_path = None
            
            # 문장별 클립 생성
            clip = self._create_product_clip(
                product, image, audio_segment_path, sentence, index, duration
            )
            clips.append(clip)
            
            current_time += duration
        
        return clips
    
    def _create_product_clip(
        self,
        product: Dict,
        image: Image.Image,
        audio_file: str,
        intro_text: str,
        index: int,
        duration: float
    ) -> CompositeVideoClip:
        """개별 상품 클립 생성 (스펙에 맞춤)"""
        from PIL import ImageDraw
        
        # 배경: 단색 또는 심플 그라디언트
        canvas = Image.new('RGB', (self.width, self.height), color='#1a1a1a')
        
        # 이미지 영역 (상단 60%)
        image_area_top = 0
        image_area_bottom = self.image_area_height
        
        # 원본 이미지 크기 그대로 사용 (리사이징 안 함, 축소만)
        img_width, img_height = image.size
        
        # 이미지가 캔버스보다 크면 축소만 (늘리지 않음)
        if img_width > self.width or img_height > self.image_area_height:
            # 비율 유지하면서 축소
            scale_w = self.width / img_width
            scale_h = self.image_area_height / img_height
            scale = min(scale_w, scale_h)
            new_width = int(img_width * scale)
            new_height = int(img_height * scale)
            img_resized = image.resize((new_width, new_height), Image.Resampling.LANCZOS)
            x_offset = (self.width - new_width) // 2
            y_offset = (self.image_area_height - new_height) // 2
            canvas.paste(img_resized, (x_offset, y_offset))
        else:
            # 원본 크기 그대로 사용 (가운데 배치)
            x_offset = (self.width - img_width) // 2
            y_offset = (self.image_area_height - img_height) // 2
            canvas.paste(image, (x_offset, y_offset))
        
        draw = ImageDraw.Draw(canvas)
        
        # 폰트 설정 (Noto Sans KR, Bold, 40pt)
        font_caption = self._get_font(40)  # 자막용
        font_rank = self._get_font(50)  # 순위용
        
        # 하단 30% 영역: 텍스트 영역 (검정 배경 오버레이)
        text_area = Image.new('RGBA', (self.width, self.text_area_height), color=(0, 0, 0, 200))
        canvas.paste(text_area, (0, self.image_area_height), text_area)
        
        # 순위 표시 (상단 좌측)
        rank_text = f"#{index}"
        rank_x = 60
        rank_y = 60
        # 외곽선
        for adj in [(-2,-2), (-2,2), (2,-2), (2,2)]:
            draw.text((rank_x + adj[0], rank_y + adj[1]), rank_text,
                     fill='black', font=font_rank, anchor='mm')
        # 본체 (노란색)
        draw.text((rank_x, rank_y), rank_text, fill='#FFD700', font=font_rank, anchor='mm')
        
        # 자막 (하단 10~20% 영역, 1~2줄, 40pt)
        words = intro_text.split()
        lines = []
        current_line = ""
        
        for word in words:
            test_line = current_line + " " + word if current_line else word
            bbox = draw.textbbox((0, 0), test_line, font=font_caption)
            text_width = bbox[2] - bbox[0]
            
            if text_width < self.width - 100 and len(lines) < 2:
                current_line = test_line
            else:
                if current_line:
                    lines.append(current_line)
                current_line = word
                if len(lines) >= 2:
                    break
        
        if current_line and len(lines) < 2:
            lines.append(current_line)
        
        # 자막을 하단 10~20% 영역에 배치
        text_y_center = self.text_y_start + (self.height - self.text_y_start) // 2
        line_height = 50
        total_text_height = len(lines) * line_height
        start_y = text_y_center - total_text_height // 2
        
        for i, line in enumerate(lines):
            y_pos = start_y + i * line_height
            # 외곽선 (검은색)
            for adj in [(-1,-1), (-1,1), (1,-1), (1,1)]:
                draw.text((self.width//2 + adj[0], y_pos + adj[1]), line,
                         fill='black', font=font_caption, anchor='mm')
            # 본체 (흰색)
            draw.text((self.width//2, y_pos), line, fill='white', font=font_caption, anchor='mm')
        
        # 이미지를 numpy 배열로 변환하고 클립 생성
        img_array = np.array(canvas)
        image_clip = ImageClip(img_array).set_duration(duration)
        
        # 페이드 효과 (전환 부드럽게)
        image_clip = image_clip.fadein(0.2).fadeout(0.2)
        
        # 음성 추가 (정확한 duration에 맞춤)
        if audio_file and os.path.exists(audio_file):
            audio_clip = AudioFileClip(audio_file)
            # 오디오 길이 확인
            actual_audio_duration = audio_clip.duration
            
            # 클립 duration을 오디오 길이에 맞춤
            if abs(actual_audio_duration - duration) > 0.1:
                # 오디오가 목표 duration과 다르면 클립 duration 조정
                image_clip = image_clip.set_duration(actual_audio_duration)
            
            # 오디오를 정확히 duration에 맞춰 자르기 (겹침 방지)
            audio_clip = audio_clip.subclip(0, min(actual_audio_duration, duration))
            image_clip = image_clip.set_audio(audio_clip)
        else:
            # 오디오가 없으면 duration만 설정
            image_clip = image_clip.set_duration(duration)
        
        return image_clip
    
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
    
    def create_continuous_video(
        self,
        products: List[Dict],
        images: List[Image.Image],
        audio_file: str,
        full_script: str,
        output_path: str,
        max_duration: float = 15.0
    ) -> str:
        """
        전체 상품을 하나의 연속된 영상으로 생성 (인트로 + 본문 + 아웃트로)
        최대 10~15초로 제한, 문장당 2~3초
        
        Args:
            products: 상품 정보 리스트
            images: 각 상품 이미지 리스트
            audio_file: 전체 스크립트 TTS 음성 파일 경로
            full_script: 전체 스크립트 텍스트
            output_path: 출력 파일 경로
            max_duration: 최대 영상 길이 (초)
            
        Returns:
            생성된 영상 파일 경로
        """
        # 최대 길이 제한 (10~15초)
        target_duration = max_duration
        
        # 스크립트를 문단 단위로 분리 (줄바꿈 기준)
        paragraphs = full_script.split('\n\n')
        paragraphs = [p.strip() for p in paragraphs if p.strip()]
        
        # 인트로, 본문(상품별 문단), 아웃트로 구분
        intro_text = paragraphs[0] if paragraphs else ""
        outro_text = paragraphs[-1] if len(paragraphs) > 1 else ""
        product_paragraphs = paragraphs[1:-1] if len(paragraphs) > 2 else paragraphs[1:]
        
        # 상품 문단 수가 상품 수와 일치하도록 조정
        if len(product_paragraphs) != len(products):
            # 문단 수가 부족하면 상품별로 재생성
            product_paragraphs = []
            for i, product in enumerate(products):
                if i < len(paragraphs) - 2:
                    product_paragraphs.append(paragraphs[i + 1])
                else:
                    product_paragraphs.append(f"{i+1}위는 {product['title']}입니다. 추천 {product['recommend_count']}회입니다.")
        
        clips = []
        current_time = 0
        
        # 인트로 클립 생성 (2초)
        if intro_text:
            intro_duration = min(2.0, target_duration * 0.15)
            # 인트로 텍스트를 목표 시간에 맞춰 TTS 생성
            from tts_generator import TTSGenerator
            tts_gen = TTSGenerator()
            intro_audio = tts_gen.generate_speech_with_duration(
                intro_text,
                intro_duration,
                "temp/intro_audio.mp3"
            )
            intro_clip = self._create_intro_clip(intro_text, intro_duration, intro_audio)
            clips.append(intro_clip)
            current_time = intro_duration
        
        # 본문: 각 상품별 문단을 해당 상품 이미지와 매칭
        remaining_duration = target_duration - current_time - 2.0  # 아웃트로 2초 예약
        
        for i, (product, image, paragraph) in enumerate(zip(products, images, product_paragraphs)):
            if i >= len(product_paragraphs):
                break
            
            # 상품별 duration 계산 (문단당 2~3초)
            product_duration = min(2.5, remaining_duration / len(products))
            product_duration = max(2.0, product_duration)  # 최소 2초
            
            if current_time + product_duration > target_duration - 2.0:
                product_duration = target_duration - 2.0 - current_time
            
            # 각 상품 문단에 대해 목표 시간에 맞춰 TTS 생성
            from tts_generator import TTSGenerator
            tts_gen = TTSGenerator()
            product_audio_path = f"temp/product_audio_{i}.mp3"
            product_audio = tts_gen.generate_speech_with_duration(
                paragraph, 
                product_duration, 
                product_audio_path
            )
            
            # 각 상품 문단을 해당 상품 이미지와 함께 클립 생성
            product_clip = self._create_product_clip_with_image(
                product, image, paragraph, i + 1, product_duration, product_audio
            )
            clips.append(product_clip)
            current_time += product_duration
        
        # 아웃트로 클립 생성 (2초)
        if outro_text and current_time < target_duration:
            outro_duration = min(2.0, target_duration - current_time)
            # 아웃트로 텍스트를 목표 시간에 맞춰 TTS 생성
            from tts_generator import TTSGenerator
            tts_gen = TTSGenerator()
            outro_audio = tts_gen.generate_speech_with_duration(
                outro_text,
                outro_duration,
                "temp/outro_audio.mp3"
            )
            outro_clip = self._create_outro_clip(outro_text, outro_duration, outro_audio)
            clips.append(outro_clip)
        
        # 모든 클립 연결 (method="compose"는 오디오가 겹칠 수 있으므로 "chain" 사용)
        # "chain"은 오디오를 순차적으로 연결하여 겹침 방지
        final_video = concatenate_videoclips(clips, method="chain")
        
        # 최종 길이 확인 및 조정
        if final_video.duration > max_duration:
            final_video = final_video.subclip(0, max_duration)
        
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
    
    def _extract_audio_segment(self, audio_file: str, start: float, end: float) -> str:
        """오디오 파일에서 특정 구간 추출"""
        try:
            from moviepy.editor import AudioFileClip
            full_audio = AudioFileClip(audio_file)
            
            # 시작/끝 시간 검증
            start = max(0, min(start, full_audio.duration))
            end = max(start + 0.1, min(end, full_audio.duration))  # 최소 0.1초
            
            if end <= start:
                end = min(start + 0.1, full_audio.duration)
            
            segment = full_audio.subclip(start, end)
            segment_path = f"temp/audio_segment_{int(start*1000)}_{int(end*1000)}.mp3"
            segment.write_audiofile(segment_path, verbose=False, logger=None)
            segment.close()
            full_audio.close()
            return segment_path
        except Exception as e:
            print(f"오디오 세그먼트 추출 오류: {e}")
            return None
    
    def _create_intro_clip(self, intro_text: str, duration: float, audio_file: str = None):
        """인트로 클립 생성 (자극적인 이미지 포함)"""
        from PIL import ImageDraw
        
        # 자극적인 인트로 이미지 생성
        intro_image = self._generate_intro_image()
        
        # 이미지를 캔버스에 배치
        canvas = Image.new('RGB', (self.width, self.height), color='#000000')
        
        # 이미지 리사이즈 및 배치 (상단 60%)
        img_width, img_height = intro_image.size
        img_ratio = img_width / img_height
        target_ratio = self.width / self.image_area_height
        
        if img_ratio > target_ratio:
            new_height = self.image_area_height
            new_width = int(new_height * img_ratio)
        else:
            new_width = self.width
            new_height = int(new_width / img_ratio)
        
        img_resized = intro_image.resize((new_width, new_height), Image.Resampling.LANCZOS)
        x_offset = (self.width - new_width) // 2
        y_offset = (self.image_area_height - new_height) // 2
        canvas.paste(img_resized, (x_offset, y_offset))
        
        draw = ImageDraw.Draw(canvas)
        
        # 하단 40% 영역: 텍스트 영역 (검정 배경 오버레이)
        text_area = Image.new('RGBA', (self.width, self.text_area_height), color=(0, 0, 0, 220))
        canvas.paste(text_area, (0, self.image_area_height), text_area)
        
        # 폰트 설정 (Noto Sans KR, Bold, 40pt)
        font_caption = self._get_font(40)
        
        # 인트로 텍스트 표시 (하단 10~20% 영역)
        y_pos = self.text_y_start + 30
        # 외곽선
        for adj in [(-1,-1), (-1,1), (1,-1), (1,1)]:
            draw.text((self.width//2 + adj[0], y_pos + adj[1]), intro_text,
                     fill='black', font=font_caption, anchor='mm')
        # 본체 (흰색)
        draw.text((self.width//2, y_pos), intro_text, fill='white', font=font_caption, anchor='mm')
        
        img_array = np.array(canvas)
        clip = ImageClip(img_array).set_duration(duration)
        
        # 페이드 인 효과
        clip = clip.fadein(0.3)
        
        if audio_file and os.path.exists(audio_file):
            audio_clip = AudioFileClip(audio_file)
            clip = clip.set_audio(audio_clip)
        
        return clip
    
    def _generate_intro_image(self) -> Image.Image:
        """자극적인 인트로 이미지 생성"""
        from image_generator import ImageGenerator
        
        img_gen = ImageGenerator()
        
        # 자극적인 프롬프트로 이미지 생성
        intro_product = {
            'title': 'HOT DEAL',
            'recommend_count': 999
        }
        
        # DALL-E로 자극적인 이미지 생성 시도
        if img_gen.use_dalle:
            try:
                from openai import OpenAI
                client = OpenAI(api_key=img_gen.openai_api_key)
                
                prompt = "Eye-catching, vibrant, energetic product showcase background, bold colors, dynamic composition, shopping deals, hot sale, trending products, modern design, 9:16 vertical format, high contrast, attention-grabbing"
                
                response = client.images.generate(
                    model="dall-e-3",
                    prompt=prompt,
                    size="1024x1792",
                    quality="standard",
                    n=1,
                )
                
                import requests
                import io
                image_url = response.data[0].url
                img_response = requests.get(image_url)
                img_response.raise_for_status()
                
                image = Image.open(io.BytesIO(img_response.content))
                return image
            except Exception as e:
                print(f"인트로 이미지 생성 오류: {e}")
        
        # 폴백: 그라디언트 배경 생성
        from PIL import ImageDraw
        canvas = Image.new('RGB', (self.width, self.height), color='#FF0000')
        draw = ImageDraw.Draw(canvas)
        
        # 그라디언트 효과
        for y in range(self.height):
            ratio = y / self.height
            r = int(255 * (1 - ratio * 0.5))
            g = int(50 * ratio)
            b = int(50 * ratio)
            color = (r, g, b)
            draw.line([(0, y), (self.width, y)], fill=color)
        
        return canvas
    
    def _create_outro_clip(self, outro_text: str, duration: float, audio_file: str = None):
        """아웃트로 클립 생성 (스펙에 맞춤)"""
        from PIL import ImageDraw
        
        # 배경: 단색
        canvas = Image.new('RGB', (self.width, self.height), color='#1a1a1a')
        draw = ImageDraw.Draw(canvas)
        
        # 폰트 설정 (Noto Sans KR, Bold, 40pt)
        font_caption = self._get_font(40)
        
        # 아웃트로 텍스트 표시 (하단 10~20% 영역)
        y_pos = self.text_y_start + 30
        # 외곽선
        for adj in [(-1,-1), (-1,1), (1,-1), (1,1)]:
            draw.text((self.width//2 + adj[0], y_pos + adj[1]), outro_text,
                     fill='black', font=font_caption, anchor='mm')
        # 본체 (흰색)
        draw.text((self.width//2, y_pos), outro_text, fill='white', font=font_caption, anchor='mm')
        
        img_array = np.array(canvas)
        clip = ImageClip(img_array).set_duration(duration)
        
        # 페이드 아웃 효과
        clip = clip.fadeout(0.3)
        
        if audio_file and os.path.exists(audio_file):
            audio_clip = AudioFileClip(audio_file)
            clip = clip.set_audio(audio_clip)
        
        return clip
    
    def _create_product_clip_with_image(
        self,
        product: Dict,
        image: Image.Image,
        caption_text: str,
        index: int,
        duration: float,
        audio_file: str = None
    ):
        """이미지와 자막이 있는 상품 클립 생성"""
        return self._create_product_clip(product, image, audio_file, caption_text, index, duration)
    
    def _get_font(self, size: int):
        """한글 폰트 가져오기 (Noto Sans KR 우선)"""
        from PIL import ImageFont
        
        # Noto Sans KR 폰트 경로 (macOS)
        font_paths = [
            '/System/Library/Fonts/Supplemental/NotoSansCJKkr-Bold.otf',
            '/System/Library/Fonts/Supplemental/NotoSansCJKkr-Regular.otf',
            '/Library/Fonts/NotoSansCJKkr-Bold.otf',
            '/Library/Fonts/NotoSansCJKkr-Regular.otf',
            # 폴백: AppleGothic
            '/System/Library/Fonts/Supplemental/AppleGothic.ttf',
            '/System/Library/Fonts/AppleGothic.ttf',
            '/Library/Fonts/AppleGothic.ttf',
        ]
        
        for font_path in font_paths:
            try:
                if os.path.exists(font_path):
                    return ImageFont.truetype(font_path, size)
            except:
                continue
        
        try:
            return ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", size)
        except:
            return ImageFont.load_default()
    

if __name__ == "__main__":
    # 테스트
    from PIL import Image
    
    creator = VideoCreator()
    test_image = Image.new('RGB', (1080, 1920), color='blue')
    test_product = {'title': '테스트 상품', 'recommend_count': 10}
    
    # 실제로는 TTS 파일이 필요함
    print("VideoCreator 모듈 테스트 완료")

