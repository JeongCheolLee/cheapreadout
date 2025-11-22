"""
크롤러 디버깅 스크립트
실제 사이트 구조를 확인하고 크롤러 설정을 조정하는 데 사용
"""
import requests
from bs4 import BeautifulSoup
from crawler import EomisaeCrawler


def inspect_page_structure():
    """페이지 구조 확인"""
    url = "https://eomisae.co.kr/fs"
    
    print(f"페이지 구조 분석: {url}\n")
    print("=" * 60)
    
    try:
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.text, 'lxml')
        
        # HTML 구조 출력
        print("\n[HTML 구조 샘플]")
        print("-" * 60)
        print(soup.prettify()[:2000])  # 처음 2000자만 출력
        
        # 가능한 게시글 컨테이너 찾기
        print("\n[가능한 게시글 컨테이너]")
        print("-" * 60)
        
        # 일반적인 게시글 선택자들
        possible_selectors = [
            'div.post',
            'div.post-item',
            'article',
            'tr.list-item',
            'div.list-item',
            'li.post',
            '[class*="post"]',
            '[class*="item"]',
            '[class*="article"]',
        ]
        
        for selector in possible_selectors:
            elements = soup.select(selector)
            if elements:
                print(f"\n✓ '{selector}': {len(elements)}개 발견")
                if len(elements) > 0:
                    print(f"  첫 번째 요소 샘플:")
                    print(f"  {str(elements[0])[:200]}...")
        
        # 링크 찾기
        print("\n[링크 구조]")
        print("-" * 60)
        links = soup.find_all('a', href=True)
        print(f"총 {len(links)}개의 링크 발견")
        for i, link in enumerate(links[:10], 1):
            print(f"{i}. {link.get_text(strip=True)[:50]} -> {link.get('href')}")
        
        # 텍스트에서 날짜 패턴 찾기
        print("\n[날짜 패턴]")
        print("-" * 60)
        import re
        date_patterns = [
            r'\d{4}-\d{2}-\d{2}',
            r'\d{4}\.\d{2}\.\d{2}',
            r'\d{2}/\d{2}',
            r'오늘',
            r'어제',
        ]
        
        text = soup.get_text()
        for pattern in date_patterns:
            matches = re.findall(pattern, text)
            if matches:
                print(f"'{pattern}': {len(set(matches))}개 고유 매치")
                print(f"  예시: {list(set(matches))[:5]}")
        
        # HTML 파일로 저장 (수동 확인용)
        with open("temp/page_structure.html", "w", encoding="utf-8") as f:
            f.write(soup.prettify())
        print("\n✓ 전체 HTML이 temp/page_structure.html에 저장되었습니다.")
        
    except Exception as e:
        print(f"오류 발생: {e}")
        import traceback
        traceback.print_exc()


def test_crawler():
    """크롤러 테스트"""
    print("\n" + "=" * 60)
    print("크롤러 테스트")
    print("=" * 60)
    
    crawler = EomisaeCrawler()
    posts = crawler.get_today_posts(max_pages=2)
    
    print(f"\n수집된 게시글 수: {len(posts)}")
    
    if posts:
        print("\n[수집된 게시글 샘플]")
        for i, post in enumerate(posts[:5], 1):
            print(f"\n{i}. {post['title']}")
            print(f"   추천: {post['recommend_count']}, 댓글: {post['comment_count']}")
            print(f"   가격: {post['price']}")
            print(f"   링크: {post['link']}")
    else:
        print("\n게시글을 찾을 수 없습니다.")
        print("crawler.py의 _parse_page 메서드를 실제 사이트 구조에 맞게 수정해야 합니다.")


if __name__ == "__main__":
    import os
    os.makedirs("temp", exist_ok=True)
    
    inspect_page_structure()
    test_crawler()

