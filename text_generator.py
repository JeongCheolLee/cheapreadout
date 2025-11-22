"""
상품 소개 문장 생성 모듈
LLM을 활용하여 10초 분량의 자연스러운 소개 문장 생성
"""
import os
from typing import Dict
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()


class TextGenerator:
    def __init__(self):
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise ValueError("OPENAI_API_KEY가 .env 파일에 설정되어 있지 않습니다.")
        
        self.client = OpenAI(api_key=api_key)
        self.model = "gpt-4o-mini"  # 또는 "gpt-3.5-turbo"
    
    def generate_intro(self, product: Dict, index: int) -> str:
        """
        상품 소개 문장 생성 (10초 분량, 약 30-40자)
        
        Args:
            product: 상품 정보 딕셔너리
            index: 순위 (1-10)
            
        Returns:
            생성된 소개 문장
        """
        prompt = f"""다음 상품 정보를 바탕으로 YouTube Shorts용 10초 분량의 짧고 임팩트 있는 소개 문장을 작성해주세요.

상품명: {product['title']}
가격: {product['price'] if product['price'] else '정보 없음'}
추천수: {product['recommend_count']}회
순위: {index}위

요구사항:
- 30-40자 내외 (10초 분량)
- 자연스럽고 매력적인 문체
- 상품명과 추천수를 자연스럽게 포함
- 가격 정보가 있으면 포함
- "어미새에서 인기 있는", "오늘의 핫딜" 같은 표현 활용 가능
- 원문 그대로 사용하지 말고 재작성

소개 문장만 출력하세요 (따옴표 없이):"""

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "당신은 YouTube Shorts용 짧고 임팩트 있는 영상 스크립트 작가입니다."},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=100,
                temperature=0.7
            )
            
            intro_text = response.choices[0].message.content.strip()
            # 따옴표 제거
            intro_text = intro_text.strip('"').strip("'")
            return intro_text
            
        except Exception as e:
            print(f"텍스트 생성 오류: {e}")
            # 폴백: 기본 템플릿 사용
            return self._fallback_intro(product, index)
    
    def _fallback_intro(self, product: Dict, index: int) -> str:
        """API 오류 시 기본 템플릿 사용"""
        price_text = f" {product['price']}" if product['price'] else ""
        return f"어미새 {index}위 인기 상품, {product['title']}. 추천 {product['recommend_count']}회{price_text}!"
    
    def generate_full_script(self, products: list) -> str:
        """
        전체 상품을 소개하는 하나의 연속된 스크립트 생성
        각 상품별로 명확한 문단으로 구분
        
        Args:
            products: Top 10 상품 리스트
            
        Returns:
            전체 스크립트 텍스트 (인트로 + 본문 + 아웃트로)
        """
        # 인트로
        intro = "오늘 어미새에서 가장 인기 있는 상품들을 소개합니다!"
        
        # 본문: 각 상품별로 명확한 문단으로 구분 (줄바꿈으로 구분)
        body_parts = []
        for i, product in enumerate(products, 1):
            if i == 1:
                product_text = f"{i}위는 {product['title']}입니다. 추천 {product['recommend_count']}회를 기록했어요."
            elif i == len(products):
                product_text = f"마지막으로 {i}위는 {product['title']}입니다. 추천 {product['recommend_count']}회입니다."
            else:
                product_text = f"{i}위는 {product['title']}입니다. 추천 {product['recommend_count']}회를 받았어요."
            
            # 각 상품을 줄바꿈으로 구분 (문단 구분)
            body_parts.append(product_text)
        
        # 아웃트로
        outro = "더 자세한 정보와 링크는 영상 설명을 확인해주세요!"
        
        # 전체 스크립트 합치기 (줄바꿈으로 문단 구분)
        full_script = f"{intro}\n\n" + "\n\n".join(body_parts) + f"\n\n{outro}"
        
        return full_script
    
    def generate_description(self, products: list) -> str:
        """
        YouTube 영상 설명란 생성
        
        Args:
            products: Top 10 상품 리스트
            
        Returns:
            영상 설명 텍스트
        """
        description = "오늘의 HOT 10 상품 – 어미새 정리\n\n"
        description += "📌 상품 링크:\n\n"
        
        for i, product in enumerate(products, 1):
            description += f"{i}. {product['title']}\n"
            if product['link']:
                description += f"   {product['link']}\n"
            if product['price']:
                description += f"   💰 {product['price']}\n"
            description += f"   👍 추천 {product['recommend_count']}회\n\n"
        
        description += "\n#어미새 #핫딜 #쇼핑 #리뷰"
        return description


if __name__ == "__main__":
    # 테스트
    generator = TextGenerator()
    test_product = {
        'title': '파타고니아 클래식 레트로-X',
        'price': '89,000원',
        'recommend_count': 17,
        'comment_count': 5,
        'link': 'https://example.com'
    }
    
    intro = generator.generate_intro(test_product, 1)
    print(f"생성된 소개 문장: {intro}")

