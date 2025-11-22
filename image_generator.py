"""
AI 이미지 생성 모듈
Stable Diffusion 또는 DALL-E를 활용하여 상품 관련 이미지 생성
"""
import os
import requests
from typing import Dict
from PIL import Image
import io
from dotenv import load_dotenv

load_dotenv()


class ImageGenerator:
    def __init__(self):
        self.openai_api_key = os.getenv("OPENAI_API_KEY")
        self.stable_diffusion_api_key = os.getenv("STABLE_DIFFUSION_API_KEY")
        self.stable_diffusion_url = os.getenv("STABLE_DIFFUSION_API_URL", "https://api.stability.ai")
        
        # DALL-E 우선 사용, 없으면 Stable Diffusion
        self.use_dalle = bool(self.openai_api_key)
        self.use_stable_diffusion = bool(self.stable_diffusion_api_key)
    
    def generate_product_image(self, product: Dict, index: int) -> Image.Image:
        """
        상품 관련 이미지 생성
        
        Args:
            product: 상품 정보
            index: 순위
            
        Returns:
            PIL Image 객체
        """
        # 1순위: 크롤링한 이미지 URL 사용
        if product.get('image_url'):
            from image_downloader import download_image_from_url
            downloaded_image = download_image_from_url(product['image_url'])
            if downloaded_image:
                return downloaded_image
        
        # 2순위: AI 이미지 생성
        prompt = self._create_image_prompt(product, index)
        
        if self.use_dalle:
            return self._generate_with_dalle(prompt)
        elif self.use_stable_diffusion:
            return self._generate_with_stable_diffusion(prompt)
        else:
            # API 키가 없으면 기본 이미지 생성
            return self._generate_placeholder(product, index)
    
    def _create_image_prompt(self, product: Dict, index: int) -> str:
        """이미지 생성용 프롬프트 작성"""
        # 상품명에서 키워드 추출
        title = product['title']
        
        # 일반적인 상품 이미지 프롬프트
        prompt = f"Modern product photography, {title}, clean white background, professional lighting, minimalist style, high quality, 9:16 aspect ratio"
        
        return prompt
    
    def _generate_with_dalle(self, prompt: str) -> Image.Image:
        """DALL-E를 사용한 이미지 생성"""
        try:
            from openai import OpenAI
            client = OpenAI(api_key=self.openai_api_key)
            
            response = client.images.generate(
                model="dall-e-3",
                prompt=prompt,
                size="1024x1792",  # 9:16 비율
                quality="standard",
                n=1,
            )
            
            image_url = response.data[0].url
            img_response = requests.get(image_url)
            img_response.raise_for_status()
            
            image = Image.open(io.BytesIO(img_response.content))
            return image
            
        except Exception as e:
            print(f"DALL-E 이미지 생성 오류: {e}")
            return self._generate_placeholder_from_text(prompt)
    
    def _generate_with_stable_diffusion(self, prompt: str) -> Image.Image:
        """Stable Diffusion API를 사용한 이미지 생성"""
        try:
            url = f"{self.stable_diffusion_url}/v1/generation/stable-diffusion-xl-1024-v1-0/text-to-image"
            
            headers = {
                "Accept": "application/json",
                "Authorization": f"Bearer {self.stable_diffusion_api_key}"
            }
            
            body = {
                "text_prompts": [{"text": prompt}],
                "cfg_scale": 7,
                "height": 1792,
                "width": 1024,
                "samples": 1,
                "steps": 30,
            }
            
            response = requests.post(url, headers=headers, json=body)
            response.raise_for_status()
            
            data = response.json()
            image_base64 = data["artifacts"][0]["base64"]
            
            import base64
            image_data = base64.b64decode(image_base64)
            image = Image.open(io.BytesIO(image_data))
            return image
            
        except Exception as e:
            print(f"Stable Diffusion 이미지 생성 오류: {e}")
            return self._generate_placeholder_from_text(prompt)
    
    def _generate_placeholder(self, product: Dict, index: int) -> Image.Image:
        """API 없이 기본 플레이스홀더 이미지 생성"""
        from PIL import Image, ImageDraw, ImageFont
        
        # 9:16 비율 이미지 생성
        width, height = 1080, 1920
        image = Image.new('RGB', (width, height), color='#f0f0f0')
        draw = ImageDraw.Draw(image)
        
        # 텍스트 추가
        try:
            font_large = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 80)
            font_medium = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 50)
        except:
            font_large = ImageFont.load_default()
            font_medium = ImageFont.load_default()
        
        # 순위 표시
        draw.text((width//2, 200), f"#{index}", fill='black', font=font_large, anchor='mm')
        
        # 상품명 (줄바꿈 처리)
        title = product['title']
        words = title.split()
        lines = []
        current_line = ""
        for word in words:
            test_line = current_line + " " + word if current_line else word
            bbox = draw.textbbox((0, 0), test_line, font=font_medium)
            if bbox[2] - bbox[0] < width - 200:
                current_line = test_line
            else:
                if current_line:
                    lines.append(current_line)
                current_line = word
        if current_line:
            lines.append(current_line)
        
        y_offset = height // 2 - 100
        for line in lines:
            draw.text((width//2, y_offset), line, fill='black', font=font_medium, anchor='mm')
            y_offset += 70
        
        # 추천수 표시
        recommend_text = f"👍 {product['recommend_count']}회 추천"
        draw.text((width//2, y_offset + 50), recommend_text, fill='gray', font=font_medium, anchor='mm')
        
        return image
    
    def _generate_placeholder_from_text(self, prompt: str) -> Image.Image:
        """프롬프트 기반 플레이스홀더 (간단 버전)"""
        from PIL import Image, ImageDraw
        
        width, height = 1080, 1920
        image = Image.new('RGB', (width, height), color='#e8e8e8')
        draw = ImageDraw.Draw(image)
        
        try:
            font = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 40)
        except:
            font = ImageFont.load_default()
        
        # 프롬프트 텍스트 표시 (간단히)
        text = "AI Generated Image"
        draw.text((width//2, height//2), text, fill='gray', font=font, anchor='mm')
        
        return image


if __name__ == "__main__":
    # 테스트
    generator = ImageGenerator()
    test_product = {
        'title': '파타고니아 클래식 레트로-X',
        'price': '89,000원',
        'recommend_count': 17
    }
    
    image = generator.generate_product_image(test_product, 1)
    image.save("test_image.png")
    print("테스트 이미지 저장 완료: test_image.png")

