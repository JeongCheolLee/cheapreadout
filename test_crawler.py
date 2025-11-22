"""
크롤러 테스트 및 개선 스크립트
실제 사이트를 확인하고 크롤러를 단계별로 개선
"""
import requests
from bs4 import BeautifulSoup
from crawler import EomisaeCrawler
from datetime import datetime
import json


def test_connection():
    """1단계: 사이트 연결 테스트"""
    print("=" * 60)
    print("1단계: 사이트 연결 테스트")
    print("=" * 60)
    
    url = "https://eomisae.co.kr/fs"
    
    try:
        response = requests.get(url, timeout=10)
        print(f"✓ 연결 성공: {response.status_code}")
        print(f"✓ 응답 크기: {len(response.text)} bytes")
        print(f"✓ Content-Type: {response.headers.get('Content-Type', 'N/A')}")
        return True, response.text
    except Exception as e:
        print(f"✗ 연결 실패: {e}")
        return False, None


def analyze_structure(html_content):
    """2단계: HTML 구조 분석"""
    print("\n" + "=" * 60)
    print("2단계: HTML 구조 분석")
    print("=" * 60)
    
    soup = BeautifulSoup(html_content, 'lxml')
    
    # 게시글 리스트 찾기
    print("\n[게시글 리스트 후보]")
    candidates = []
    
    # 일반적인 선택자들
    selectors = [
        ('table tr', '테이블 행'),
        ('div[class*="list"]', '리스트 div'),
        ('div[class*="post"]', '게시글 div'),
        ('article', 'article 태그'),
        ('li', '리스트 아이템'),
        ('div[class*="item"]', '아이템 div'),
    ]
    
    for selector, desc in selectors:
        elements = soup.select(selector)
        if elements and len(elements) > 2:  # 최소 3개 이상
            candidates.append((selector, desc, len(elements)))
            print(f"  ✓ {desc}: {selector} → {len(elements)}개 발견")
    
    # 가장 유력한 후보 선택
    if candidates:
        best_candidate = max(candidates, key=lambda x: x[2])
        print(f"\n→ 가장 유력한 선택자: {best_candidate[0]} ({best_candidate[1]})")
        return best_candidate[0]
    
    return None


def extract_sample_posts(soup, selector):
    """3단계: 샘플 게시글 추출"""
    print("\n" + "=" * 60)
    print("3단계: 샘플 게시글 추출")
    print("=" * 60)
    
    elements = soup.select(selector)
    print(f"\n총 {len(elements)}개 요소 발견")
    
    samples = []
    for i, elem in enumerate(elements[:5], 1):  # 처음 5개만
        print(f"\n[샘플 {i}]")
        print("-" * 40)
        
        # 제목 찾기
        title_selectors = ['a', 'h1', 'h2', 'h3', '[class*="title"]', '[class*="subject"]']
        title = None
        link = None
        
        for ts in title_selectors:
            title_elem = elem.select_one(ts)
            if title_elem:
                title = title_elem.get_text(strip=True)
                link = title_elem.get('href', '')
                if title and len(title) > 5:
                    print(f"  제목: {title[:50]}")
                    print(f"  링크: {link}")
                    break
        
        # 날짜 찾기
        date_selectors = ['time', '[class*="date"]', '[class*="time"]', '[class*="created"]']
        date_text = None
        for ds in date_selectors:
            date_elem = elem.select_one(ds)
            if date_elem:
                date_text = date_elem.get_text(strip=True)
                if date_text:
                    print(f"  날짜: {date_text}")
                    break
        
        # 추천수 찾기
        recommend_selectors = ['[class*="recommend"]', '[class*="like"]', '[class*="upvote"]', '[class*="vote"]']
        recommend = None
        for rs in recommend_selectors:
            rec_elem = elem.select_one(rs)
            if rec_elem:
                recommend = rec_elem.get_text(strip=True)
                if recommend:
                    print(f"  추천: {recommend}")
                    break
        
        # 댓글수 찾기
        comment_selectors = ['[class*="comment"]', '[class*="reply"]']
        comment = None
        for cs in comment_selectors:
            com_elem = elem.select_one(cs)
            if com_elem:
                comment = com_elem.get_text(strip=True)
                if comment:
                    print(f"  댓글: {comment}")
                    break
        
        samples.append({
            'element': str(elem)[:200],
            'title': title,
            'link': link,
            'date': date_text,
            'recommend': recommend,
            'comment': comment
        })
    
    return samples


def test_crawler_improved():
    """4단계: 개선된 크롤러 테스트"""
    print("\n" + "=" * 60)
    print("4단계: 크롤러 테스트")
    print("=" * 60)
    
    crawler = EomisaeCrawler()
    
    # 첫 페이지만 테스트
    print("\n첫 페이지 크롤링 테스트...")
    posts = crawler.get_today_posts(max_pages=1)
    
    print(f"\n수집된 게시글: {len(posts)}개")
    
    if posts:
        print("\n[수집 결과 샘플]")
        for i, post in enumerate(posts[:3], 1):
            print(f"\n{i}. {post['title']}")
            print(f"   추천: {post['recommend_count']}")
            print(f"   댓글: {post['comment_count']}")
            print(f"   가격: {post['price']}")
            print(f"   링크: {post['link']}")
    else:
        print("\n⚠ 게시글을 찾지 못했습니다.")
        print("   크롤러의 선택자를 수정해야 할 수 있습니다.")
    
    return posts


def save_analysis_results(selector, samples, posts):
    """분석 결과 저장"""
    results = {
        'timestamp': datetime.now().isoformat(),
        'recommended_selector': selector,
        'samples': samples,
        'crawled_posts_count': len(posts),
        'crawled_posts': posts[:5] if posts else []
    }
    
    with open('temp/crawler_analysis.json', 'w', encoding='utf-8') as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    
    print(f"\n✓ 분석 결과 저장: temp/crawler_analysis.json")


def main():
    """메인 실행 함수"""
    import os
    os.makedirs("temp", exist_ok=True)
    
    print("\n" + "=" * 60)
    print("크롤러 테스트 및 개선 도구")
    print("=" * 60)
    
    # 1단계: 연결 테스트
    success, html = test_connection()
    if not success:
        return
    
    # 2단계: 구조 분석
    soup = BeautifulSoup(html, 'lxml')
    selector = analyze_structure(html)
    
    # 3단계: 샘플 추출
    if selector:
        samples = extract_sample_posts(soup, selector)
    else:
        print("\n⚠ 적절한 선택자를 찾지 못했습니다.")
        samples = []
    
    # 4단계: 크롤러 테스트
    posts = test_crawler_improved()
    
    # 결과 저장
    save_analysis_results(selector, samples, posts)
    
    print("\n" + "=" * 60)
    print("다음 단계:")
    print("1. temp/crawler_analysis.json 파일 확인")
    print("2. crawler.py의 선택자를 분석 결과에 맞게 수정")
    print("3. 다시 테스트 실행")
    print("=" * 60)


if __name__ == "__main__":
    main()

