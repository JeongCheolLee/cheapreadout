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

