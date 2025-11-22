"""
TTS 음성 생성 모듈
gTTS 또는 ElevenLabs를 활용하여 자연스러운 음성 생성
"""
import os
from typing import Optional
from gtts import gTTS
import tempfile
from dotenv import load_dotenv

load_dotenv()


class TTSGenerator:
    def __init__(self):
        self.elevenlabs_api_key = os.getenv("ELEVENLABS_API_KEY")
        self.use_elevenlabs = bool(self.elevenlabs_api_key)
        self.lang = 'ko'  # 한국어
    
    def generate_speech(self, text: str, output_path: Optional[str] = None) -> str:
        """
        텍스트를 음성으로 변환
        
        Args:
            text: 변환할 텍스트
            output_path: 출력 파일 경로 (None이면 임시 파일 생성)
            
        Returns:
            생성된 음성 파일 경로
        """
        if self.use_elevenlabs:
            return self._generate_with_elevenlabs(text, output_path)
        else:
            return self._generate_with_gtts(text, output_path)
    
    def generate_speech_with_duration(
        self, 
        text: str, 
        target_duration: float, 
        output_path: Optional[str] = None
    ) -> str:
        """
        텍스트를 음성으로 변환하고 목표 시간에 맞춰 속도 조절
        
        Args:
            text: 변환할 텍스트
            target_duration: 목표 재생 시간 (초)
            output_path: 출력 파일 경로 (None이면 임시 파일 생성)
            
        Returns:
            생성된 음성 파일 경로 (목표 시간에 맞춰 속도 조절됨)
        """
        # 먼저 일반 속도로 음성 생성
        if output_path is None:
            temp_file = tempfile.NamedTemporaryFile(delete=False, suffix='.mp3')
            temp_path = temp_file.name
            temp_file.close()
        else:
            temp_path = output_path.replace('.mp3', '_temp.mp3')
        
        # 기본 음성 생성
        audio_path = self.generate_speech(text, temp_path)
        
        # 목표 시간에 맞춰 속도 조절
        try:
            from moviepy.editor import AudioFileClip
            
            audio_clip = AudioFileClip(audio_path)
            original_duration = audio_clip.duration
            
            if original_duration <= 0:
                return audio_path
            
            # 속도 비율 계산 (목표 시간 / 원본 시간)
            speed_factor = original_duration / target_duration
            
            # 속도 조절 (0.5배 ~ 2.0배 사이로 제한)
            speed_factor = max(0.5, min(2.0, speed_factor))
            
            if abs(speed_factor - 1.0) < 0.05:  # 거의 같으면 조절 안 함
                audio_clip.close()
                if output_path and output_path != audio_path:
                    import shutil
                    shutil.move(audio_path, output_path)
                    return output_path
                return audio_path
            
            # 속도 조절된 오디오 생성
            from moviepy.video.fx import speedx
            speeded_audio = speedx(audio_clip, speed_factor)
            
            # 최종 출력 경로
            if output_path is None:
                final_path = temp_path.replace('_temp.mp3', '.mp3')
            else:
                final_path = output_path
            
            speeded_audio.write_audiofile(
                final_path,
                verbose=False,
                logger=None
            )
            
            speeded_audio.close()
            audio_clip.close()
            
            # 임시 파일 삭제
            if os.path.exists(audio_path) and audio_path != final_path:
                os.remove(audio_path)
            
            return final_path
            
        except Exception as e:
            print(f"속도 조절 오류: {e}, 원본 오디오 반환")
            if output_path and output_path != audio_path:
                import shutil
                shutil.move(audio_path, output_path)
                return output_path
            return audio_path
    
    def _generate_with_gtts(self, text: str, output_path: Optional[str] = None) -> str:
        """gTTS를 사용한 음성 생성"""
        try:
            if output_path is None:
                output_file = tempfile.NamedTemporaryFile(delete=False, suffix='.mp3')
                output_path = output_file.name
                output_file.close()
            
            tts = gTTS(text=text, lang=self.lang, slow=False)
            tts.save(output_path)
            return output_path
            
        except Exception as e:
            print(f"gTTS 음성 생성 오류: {e}")
            raise
    
    def _generate_with_elevenlabs(self, text: str, output_path: Optional[str] = None) -> str:
        """ElevenLabs를 사용한 고품질 음성 생성"""
        try:
            import requests
            
            if output_path is None:
                output_file = tempfile.NamedTemporaryFile(delete=False, suffix='.mp3')
                output_path = output_file.name
                output_file.close()
            
            url = "https://api.elevenlabs.io/v1/text-to-speech/21m00Tcm4TlvDq8ikWAM"  # 기본 한국어 음성 ID
            
            headers = {
                "Accept": "audio/mpeg",
                "Content-Type": "application/json",
                "xi-api-key": self.elevenlabs_api_key
            }
            
            data = {
                "text": text,
                "model_id": "eleven_multilingual_v2",
                "voice_settings": {
                    "stability": 0.5,
                    "similarity_boost": 0.75
                }
            }
            
            response = requests.post(url, json=data, headers=headers)
            response.raise_for_status()
            
            with open(output_path, 'wb') as f:
                f.write(response.content)
            
            return output_path
            
        except Exception as e:
            print(f"ElevenLabs 음성 생성 오류: {e}, gTTS로 폴백")
            return self._generate_with_gtts(text, output_path)


if __name__ == "__main__":
    # 테스트
    generator = TTSGenerator()
    test_text = "어미새 1위 인기 상품, 파타고니아 클래식 레트로-X. 추천 17회!"
    
    audio_path = generator.generate_speech(test_text, "test_audio.mp3")
    print(f"음성 파일 생성 완료: {audio_path}")

