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
    BASE_URL = "https://eomisae.co.kr/index.php"
    
    def __init__(self, delay: float = 1.0, sort_by_date: bool = True):
        """
        Args:
            delay: 요청 간 딜레이 (초) - 서버 부하 방지
            sort_by_date: 최신순 정렬 사용 여부
        """
        self.delay = delay
        self.sort_by_date = sort_by_date
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'ko-KR,ko;q=0.9,en-US;q=0.8,en;q=0.7'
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
                if self.sort_by_date:
                    # 최신순 정렬 URL
                    url = f"{self.BASE_URL}?mid=fs&page={page}&sort_index=regdate&order_type=desc"
                else:
                    # 기본 URL
                    url = f"{self.BASE_URL}?mid=fs&page={page}"
                response = self.session.get(url, timeout=30)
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
        
        # 카드 형식 게시글 우선 확인 (어미새 메인 뷰)
        card_elements = soup.select('div.card_wrap div.card_el')
        if card_elements and len(card_elements) > 2:
            print(f"  카드 형식 게시글 발견: {len(card_elements)}개")
            for element in card_elements:
                try:
                    post = self._extract_card_info(element, target_date)
                    if post and post['title'] != "제목 없음" and len(post['title']) > 3:
                        posts.append(post)
                except Exception as e:
                    print(f"카드 파싱 오류: {e}")
                    continue
            
            if posts:
                return posts
        
        # 테이블 형식 게시글 (어미새 리스트 뷰)
        # 어미새 사이트 구조: table._listA > tr
        selectors = [
            'table._listA tr',  # 어미새 게시판 테이블
            'table tbody tr',  # 일반 테이블 형식
            'div[class*="list"] > div',  # 리스트 div
            'div[class*="post"]',  # 게시글 div
            'article',  # article 태그
            'ul li',  # 리스트
        ]
        
        post_elements = []
        for selector in selectors:
            elements = soup.select(selector)
            if elements and len(elements) > 2:  # 최소 3개 이상이면 유효한 선택자로 판단
                # 게시글 링크가 있는 요소만 필터링
                valid_elements = [e for e in elements if e.find('a', href=lambda x: x and '/fs/' in x and x.split('/')[-1].isdigit())]
                if valid_elements:
                    post_elements = valid_elements
                    print(f"  선택자 사용: {selector} ({len(post_elements)}개 게시글 발견)")
                    break
        
        if not post_elements:
            # 기본 선택자들
            post_elements = soup.select('div.post-item, tr.list-item, article.post, li')
        
        for element in post_elements:
            try:
                post = self._extract_post_info(element, target_date)
                if post and post['title'] != "제목 없음" and len(post['title']) > 3:
                    posts.append(post)
            except Exception as e:
                print(f"게시글 파싱 오류: {e}")
                continue
        
        return posts
    
    def _extract_post_info(self, element, target_date: str) -> Dict:
        """개별 게시글 정보 추출"""
        # 어미새 사이트 구조에 맞춘 추출
        
        # 제목/상품명 (어미새: td.title > a.pjax)
        title_elem = element.select_one('td.title a.pjax, a.pjax[href*="/fs/"]')
        if not title_elem:
            # 일반적인 선택자들도 시도
            title_selectors = [
                'a.title', '.post-title', '.title', '.subject',
                'h1 a', 'h2 a', 'h3 a', 'h4 a',
                '[class*="title"]', '[class*="subject"]',
                'a[href*="/fs/"]', 'a[href*="/post/"]'
            ]
            for selector in title_selectors:
                title_elem = element.select_one(selector)
                if title_elem:
                    break
        
        if not title_elem:
            # 링크가 있는 첫 번째 a 태그 사용
            title_elem = element.select_one('a[href*="/fs/"]')
        
        if not title_elem:
            return None
        
        title = title_elem.get_text(strip=True)
        link = title_elem.get('href', '')
        
        # 링크 정규화
        if link:
            if link.startswith('//'):
                link = 'https:' + link
            elif link.startswith('/'):
                base = self.BASE_URL.rstrip('/fs').rstrip('/')
                link = base + link
            elif not link.startswith('http'):
                link = self.BASE_URL + '/' + link.lstrip('/')
        
        # 게시글 링크가 아니면 제외
        if '/fs/' not in link or not link.split('/')[-1].isdigit():
            return None
        
        # 날짜 확인 (어미새: td 안에 날짜 텍스트)
        date_elem = None
        # td 요소들 중 날짜 형식이 있는 것 찾기
        tds = element.find_all('td')
        for td in tds:
            text = td.get_text(strip=True)
            # 날짜 패턴 확인 (YY.MM.DD, YYYY-MM-DD 등)
            if re.match(r'\d{2,4}[-./]\d{1,2}[-./]\d{1,2}', text) or '오늘' in text or '어제' in text:
                date_elem = td
                break
        
        # 일반적인 날짜 선택자도 시도
        if not date_elem:
            date_selectors = [
                'time', 'td.date', 'td.time',
                '.date', '.created-at', '.created', '.time',
                '[class*="date"]', '[class*="time"]', '[class*="created"]',
                '[datetime]'
            ]
            for selector in date_selectors:
                date_elem = element.select_one(selector)
                if date_elem:
                    break
        
        post_date = target_date  # 기본값
        if date_elem:
            date_text = date_elem.get_text(strip=True) or date_elem.get('datetime', '')
            if date_text:
                post_date = self._parse_date(date_text)
                # 오늘 날짜가 아니면 필터링 (단, 날짜를 찾지 못한 경우는 포함)
                if post_date != target_date and date_text and '오늘' not in date_text:
                    return None
        
        # 추천수 (어미새: td 안에 i.ion-ios-heart 다음 텍스트)
        recommend_count = 0
        # ion-ios-heart 아이콘 찾기
        heart_icon = element.select_one('i.ion-ios-heart, [class*="heart"]')
        if heart_icon:
            # 부모나 다음 형제에서 숫자 찾기
            parent = heart_icon.parent
            if parent:
                text = parent.get_text(strip=True)
                recommend_count = self._extract_number(text)
        
        # 일반적인 추천 선택자도 시도
        if recommend_count == 0:
            recommend_selectors = [
                '.recommend', '.like', '.upvote', '.vote',
                '[class*="recommend"]', '[class*="like"]', '[class*="upvote"]',
                '[class*="vote"]', '[data-vote]'
            ]
            for selector in recommend_selectors:
                recommend_elem = element.select_one(selector)
                if recommend_elem:
                    recommend_count = self._extract_number(recommend_elem.get_text())
                    break
        
        # 댓글 수 (어미새: a.tt_cm)
        comment_elem = element.select_one('a.tt_cm, a[class*="comment"]')
        if comment_elem:
            comment_count = self._extract_number(comment_elem.get_text())
        else:
            # 일반적인 댓글 선택자 시도
            comment_selectors = [
                '.comment', '.reply', '.comments',
                '[class*="comment"]', '[class*="reply"]',
                '[data-comment]'
            ]
            comment_count = 0
            for selector in comment_selectors:
                comment_elem = element.select_one(selector)
                if comment_elem:
                    comment_count = self._extract_number(comment_elem.get_text())
                    break
        
        # 가격 추출 (제목이나 본문에서)
        full_text = title + " " + (element.get_text()[:300])
        price = self._extract_price(full_text)
        
        # 유효성 검사: 제목이 너무 짧으면 제외
        if len(title) < 3:
            return None
        
        return {
            'title': title,
            'price': price,
            'recommend_count': recommend_count,
            'comment_count': comment_count,
            'link': link,
            'date': post_date
        }
    
    def _parse_date(self, date_text: str) -> str:
        """날짜 텍스트 파싱 (YYYY-MM-DD 형식으로 변환)"""
        # 다양한 날짜 형식 처리
        date_text = date_text.strip()
        today = datetime.now()
        
        # "2024-01-15" 형식
        if re.match(r'\d{4}-\d{2}-\d{2}', date_text):
            return date_text[:10]
        
        # "2024.01.15" 형식
        if re.match(r'\d{4}\.\d{2}\.\d{2}', date_text):
            return date_text.replace('.', '-')[:10]
        
        # "2024/01/15" 형식
        if re.match(r'\d{4}/\d{2}/\d{2}', date_text):
            return date_text.replace('/', '-')[:10]
        
        # "YY.MM.DD" 형식 (어미새 사이트 형식: 25.11.21 = 2025-11-21)
        match = re.match(r'(\d{2})\.(\d{2})\.(\d{2})', date_text)
        if match:
            yy, mm, dd = match.groups()
            yy_int = int(yy)
            mm_int = int(mm)
            dd_int = int(dd)
            
            # 연도 처리: 현재 연도 기준으로 판단
            # 예: 25.11.21 → 2025-11-21 (현재가 2025년이면)
            current_year = today.year
            current_yy = current_year % 100  # 현재 연도의 마지막 2자리
            
            # 현재 연도와 가까운 것으로 판단
            if yy_int <= current_yy:
                # 같은 세기 (예: 2025년 기준으로 25는 2025)
                year = (current_year // 100) * 100 + yy_int
            else:
                # 이전 세기 (예: 2025년 기준으로 99는 1999)
                year = ((current_year // 100) - 1) * 100 + yy_int
            
            return f"{year}-{int(mm):02d}-{int(dd):02d}"
        
        # "YY-MM-DD" 또는 "YY/MM/DD" 형식
        match = re.match(r'(\d{2})[-/](\d{2})[-/](\d{2})', date_text)
        if match:
            yy, mm, dd = match.groups()
            yy_int = int(yy)
            current_year = today.year
            if yy_int <= (current_year % 100):
                year = (current_year // 100) * 100 + yy_int
            else:
                year = ((current_year // 100) - 1) * 100 + yy_int
            return f"{year}-{mm}-{dd}"
        
        # "01-15", "01.15" 형식 (올해로 가정)
        if re.match(r'\d{2}[-./]\d{2}', date_text):
            year = today.year
            month_day = re.sub(r'[-./]', '-', date_text)
            return f"{year}-{month_day}"
        
        # "오늘", "어제" 등 처리
        if '오늘' in date_text or 'today' in date_text.lower():
            return today.strftime("%Y-%m-%d")
        
        if '어제' in date_text or 'yesterday' in date_text.lower():
            from datetime import timedelta
            yesterday = today - timedelta(days=1)
            return yesterday.strftime("%Y-%m-%d")
        
        # 상대 시간 처리 ("1시간 전", "2일 전" 등)
        relative_patterns = [
            (r'(\d+)\s*시간\s*전', 'hours'),
            (r'(\d+)\s*일\s*전', 'days'),
            (r'(\d+)\s*분\s*전', 'minutes'),
        ]
        
        for pattern, unit in relative_patterns:
            match = re.search(pattern, date_text)
            if match:
                value = int(match.group(1))
                if unit == 'hours' and value < 24:
                    return today.strftime("%Y-%m-%d")
                elif unit == 'days' and value == 0:
                    return today.strftime("%Y-%m-%d")
                elif unit == 'days' and value == 1:
                    from datetime import timedelta
                    yesterday = today - timedelta(days=1)
                    return yesterday.strftime("%Y-%m-%d")
        
        # 날짜를 찾을 수 없으면 오늘로 가정 (필터링은 나중에)
        return today.strftime("%Y-%m-%d")
    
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
    
    def _extract_card_info(self, element, target_date: str) -> Dict:
        """카드 형식 게시글 정보 추출"""
        # 제목/상품명
        title_elem = element.select_one('h3 a.pjax')
        if not title_elem:
            return None
        
        title = title_elem.get_text(strip=True)
        link = title_elem.get('href', '')
        
        # 링크 정규화
        if link:
            if link.startswith('//'):
                link = 'https:' + link
            elif link.startswith('/'):
                base = 'https://eomisae.co.kr'
                link = base + link
            elif not link.startswith('http'):
                link = 'https://eomisae.co.kr/' + link.lstrip('/')
        
        # 게시글 번호 추출 (여러 형식 지원)
        # 형식 1: /fs/123456
        # 형식 2: document_srl=123456
        # 형식 3: /fs/123456?...
        post_id = None
        if '/fs/' in link:
            parts = link.split('/fs/')
            if len(parts) > 1:
                post_id = parts[1].split('?')[0].split('#')[0]
        elif 'document_srl=' in link:
            import urllib.parse
            parsed = urllib.parse.urlparse(link)
            params = urllib.parse.parse_qs(parsed.query)
            if 'document_srl' in params:
                post_id = params['document_srl'][0]
        
        # 게시글 번호가 없거나 숫자가 아니면 제외
        if not post_id or not post_id.isdigit():
            return None
        
        # 표준 링크 형식으로 변환
        link = f"https://eomisae.co.kr/fs/{post_id}"
        
        # 날짜 확인 (p > span:not(.cate))
        date_elem = element.select_one('p span:not(.cate)')
        post_date = target_date  # 기본값
        if date_elem:
            date_text = date_elem.get_text(strip=True)
            if date_text:
                post_date = self._parse_date(date_text)
                # 오늘 날짜가 아니면 필터링
                if post_date != target_date and date_text and '오늘' not in date_text:
                    return None
        
        # 카테고리
        cate_elem = element.select_one('span.cate')
        category = cate_elem.get_text(strip=True).rstrip(',') if cate_elem else ''
        
        # 이미지 URL
        img_elem = element.select_one('img.tmb')
        image_url = ''
        if img_elem:
            image_url = img_elem.get('src', '')
            if image_url.startswith('//'):
                image_url = 'https:' + image_url
        
        # 추천수, 댓글수, 조회수
        recommend_count = 0
        comment_count = 0
        view_count = 0
        
        infos = element.select('.infos span.fr')
        for info in infos:
            text = info.get_text(strip=True)
            icon_html = str(info)
            
            if 'ion-ios-heart' in icon_html:
                recommend_count = self._extract_number(text)
            elif 'ion-ios-chatbubble' in icon_html:
                comment_count = self._extract_number(text)
            elif 'ion-ios-eye' in icon_html:
                view_count = self._extract_number(text)
        
        # 가격 추출 (제목에서)
        full_text = title + " " + (element.get_text()[:300])
        price = self._extract_price(full_text)
        
        return {
            'title': title,
            'price': price,
            'recommend_count': recommend_count,
            'comment_count': comment_count,
            'view_count': view_count,
            'link': link,
            'date': post_date,
            'category': category,
            'image_url': image_url
        }
    
    def get_top_10(self, posts: List[Dict]) -> List[Dict]:
        """
        추천수 기준 정렬 (10개 이상인 경우만 Top 10으로 제한)
        
        Args:
            posts: 게시글 리스트
            
        Returns:
            추천수 내림차순 정렬된 게시글 리스트 (10개 이상이면 Top 10, 아니면 전체)
        """
        sorted_posts = sorted(
            posts,
            key=lambda x: x['recommend_count'],
            reverse=True
        )
        # 10개 이상인 경우만 Top 10으로 제한
        if len(sorted_posts) >= 10:
            return sorted_posts[:10]
        else:
            return sorted_posts


if __name__ == "__main__":
    # 테스트
    crawler = EomisaeCrawler()
    posts = crawler.get_today_posts(max_pages=5)
    top_10 = crawler.get_top_10(posts)
    
    print(f"총 {len(posts)}개 게시글 수집")
    print(f"\nTop 10 상품:")
    for i, post in enumerate(top_10, 1):
        print(f"{i}. {post['title']} (추천: {post['recommend_count']})")

