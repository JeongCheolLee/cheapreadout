"""
어미새 게시판 크롤링 모듈
오늘 날짜 기준 글 중 추천수 Top 10 수집
"""
import requests
from bs4 import BeautifulSoup
from datetime import datetime
from typing import List, Dict
import time
import re


class EomisaeCrawler:
    BASE_URL = "https://eomisae.co.kr/fs"
    
    def __init__(self, delay: float = 1.0):
        """
        Args:
            delay: 요청 간 딜레이 (초) - 서버 부하 방지
        """
        self.delay = delay
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
    
    def get_today_posts(self, max_pages: int = 10) -> List[Dict]:
        """
        오늘 날짜 기준 게시글 수집
        
        Args:
            max_pages: 최대 페이지 수
            
        Returns:
            게시글 리스트 (제목, 가격, 추천수, 댓글수, 링크 포함)
        """
        all_posts = []
        today = datetime.now().strftime("%Y-%m-%d")
        
        for page in range(1, max_pages + 1):
            try:
                url = f"{self.BASE_URL}?page={page}"
                response = self.session.get(url, timeout=10)
                response.raise_for_status()
                
                soup = BeautifulSoup(response.text, 'lxml')
                posts = self._parse_page(soup, today)
                
                if not posts:
                    # 오늘 날짜 글이 없으면 중단
                    break
                
                all_posts.extend(posts)
                time.sleep(self.delay)
                
            except Exception as e:
                print(f"페이지 {page} 크롤링 오류: {e}")
                break
        
        return all_posts
    
    def _parse_page(self, soup: BeautifulSoup, target_date: str) -> List[Dict]:
        """페이지 파싱"""
        posts = []
        
        # 게시글 리스트 선택자 (실제 사이트 구조에 맞게 수정 필요)
        # 예시 구조로 작성, 실제 사이트 확인 후 조정 필요
        post_elements = soup.select('div.post-item, tr.list-item, article.post')
        
        for element in post_elements:
            try:
                post = self._extract_post_info(element, target_date)
                if post:
                    posts.append(post)
            except Exception as e:
                print(f"게시글 파싱 오류: {e}")
                continue
        
        return posts
    
    def _extract_post_info(self, element, target_date: str) -> Dict:
        """개별 게시글 정보 추출"""
        # 날짜 확인
        date_elem = element.select_one('.date, .created-at, time')
        if date_elem:
            post_date = self._parse_date(date_elem.get_text())
            if post_date != target_date:
                return None
        
        # 제목/상품명
        title_elem = element.select_one('a.title, .post-title, h2 a, h3 a')
        title = title_elem.get_text(strip=True) if title_elem else "제목 없음"
        link = title_elem.get('href', '') if title_elem else ''
        if link and not link.startswith('http'):
            link = f"{self.BASE_URL.rstrip('/fs')}{link}"
        
        # 추천수
        recommend_elem = element.select_one('.recommend, .like, .upvote, [class*="recommend"]')
        recommend_count = self._extract_number(recommend_elem.get_text() if recommend_elem else "0")
        
        # 댓글 수
        comment_elem = element.select_one('.comment, .reply, [class*="comment"]')
        comment_count = self._extract_number(comment_elem.get_text() if comment_elem else "0")
        
        # 가격 추출 (제목이나 본문에서)
        price = self._extract_price(title + " " + (element.get_text()[:200]))
        
        return {
            'title': title,
            'price': price,
            'recommend_count': recommend_count,
            'comment_count': comment_count,
            'link': link,
            'date': target_date
        }
    
    def _parse_date(self, date_text: str) -> str:
        """날짜 텍스트 파싱 (YYYY-MM-DD 형식으로 변환)"""
        # 다양한 날짜 형식 처리
        date_text = date_text.strip()
        
        # "2024-01-15" 형식
        if re.match(r'\d{4}-\d{2}-\d{2}', date_text):
            return date_text[:10]
        
        # "2024.01.15" 형식
        if re.match(r'\d{4}\.\d{2}\.\d{2}', date_text):
            return date_text.replace('.', '-')[:10]
        
        # "오늘", "어제" 등 처리
        today = datetime.now()
        if '오늘' in date_text or 'today' in date_text.lower():
            return today.strftime("%Y-%m-%d")
        
        return today.strftime("%Y-%m-%d")  # 기본값: 오늘
    
    def _extract_number(self, text: str) -> int:
        """텍스트에서 숫자 추출"""
        numbers = re.findall(r'\d+', text.replace(',', ''))
        return int(numbers[0]) if numbers else 0
    
    def _extract_price(self, text: str) -> str:
        """텍스트에서 가격 정보 추출"""
        # "원", "만원", "USD" 등 다양한 형식 처리
        price_patterns = [
            r'(\d{1,3}(?:,\d{3})*(?:\.\d+)?)\s*원',
            r'(\d{1,3}(?:,\d{3})*(?:\.\d+)?)\s*만원',
            r'\$(\d{1,3}(?:,\d{3})*(?:\.\d+)?)',
            r'(\d{1,3}(?:,\d{3})*(?:\.\d+)?)\s*USD',
        ]
        
        for pattern in price_patterns:
            match = re.search(pattern, text)
            if match:
                return match.group(0)
        
        return ""
    
    def get_top_10(self, posts: List[Dict]) -> List[Dict]:
        """
        추천수 기준 Top 10 선별
        
        Args:
            posts: 게시글 리스트
            
        Returns:
            추천수 내림차순 정렬된 Top 10
        """
        sorted_posts = sorted(
            posts,
            key=lambda x: x['recommend_count'],
            reverse=True
        )
        return sorted_posts[:10]


if __name__ == "__main__":
    # 테스트
    crawler = EomisaeCrawler()
    posts = crawler.get_today_posts(max_pages=5)
    top_10 = crawler.get_top_10(posts)
    
    print(f"총 {len(posts)}개 게시글 수집")
    print(f"\nTop 10 상품:")
    for i, post in enumerate(top_10, 1):
        print(f"{i}. {post['title']} (추천: {post['recommend_count']})")

