"""
메인 실행 스크립트
전체 파이프라인 실행: 크롤링 → 텍스트 생성 → 이미지 생성 → TTS → 영상 제작 → YouTube 업로드
"""
import os
import sys
from datetime import datetime
from crawler import EomisaeCrawler
from text_generator import TextGenerator
from image_generator import ImageGenerator
from tts_generator import TTSGenerator
from video_creator import VideoCreator
from youtube_uploader import YouTubeUploader
from utils import ensure_directories, cleanup_temp_files, log_message

# 출력 디렉토리 생성
ensure_directories()


def main():
    """메인 실행 함수"""
    print("=" * 50)
    print("어미새 게시판 YouTube Shorts 자동 생성기")
    print("=" * 50)
    
    log_message("프로그램 시작")
    
    try:
        # 1. 크롤링
        print("\n[1/6] 어미새 게시판 크롤링 중...")
        crawler = EomisaeCrawler(delay=1.5, sort_by_date=True)
        posts = crawler.get_today_posts(max_pages=10)
        
        if not posts:
            print("오늘 날짜의 게시글이 없습니다.")
            print("프로그램을 종료합니다.")
            return
        
        top_10 = crawler.get_top_10(posts)
        count_text = f"Top {len(top_10)}" if len(top_10) >= 10 else f"{len(top_10)}개"
        print(f"✓ {count_text} 상품 수집 완료 ({len(top_10)}개)")
        
        for i, product in enumerate(top_10, 1):
            print(f"  {i}. {product['title']} (추천: {product['recommend_count']})")
        
        # 2. 텍스트 생성 (전체 스크립트)
        print("\n[2/6] 전체 스크립트 생성 중...")
        text_gen = TextGenerator()
        
        # 전체 상품을 소개하는 하나의 연속된 스크립트 생성
        full_script = text_gen.generate_full_script(top_10)
        description = text_gen.generate_description(top_10)
        
        print(f"생성된 전체 스크립트:")
        print(f"  {full_script[:200]}...")
        
        # 3. 이미지 생성 (크롤링 이미지 우선 사용)
        print("\n[3/6] 이미지 준비 중...")
        img_gen = ImageGenerator()
        images = []
        
        for i, product in enumerate(top_10, 1):
            if product.get('image_url'):
                print(f"  {i}. {product['title'][:50]}... 크롤링 이미지 사용")
            else:
                print(f"  {i}. {product['title'][:50]}... AI 이미지 생성")
            
            image = img_gen.generate_product_image(product, i)
            img_path = f"temp/product_{i}.png"
            image.save(img_path)
            images.append(image)
        
        print("✓ 이미지 준비 완료")
        
        # 4. TTS 음성 생성은 영상 제작 시 각 문단별로 생성됨 (목표 시간에 맞춰)
        print("\n[4/6] TTS 음성 생성 (영상 제작 시 자동 생성)")
        
        # 5. 영상 제작 (하나의 연속된 영상)
        print("\n[5/6] YouTube Shorts 영상 제작 중...")
        video_creator = VideoCreator()
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_video_path = f"output/shorts_{timestamp}.mp4"
        
        # 전체 상품을 하나의 연속된 영상으로 생성 (최대 15초)
        # 각 문단별로 목표 시간에 맞춰 TTS 생성됨
        video_creator.create_continuous_video(
            products=top_10,
            images=images,
            audio_file=None,  # 더 이상 전체 오디오 파일 불필요
            full_script=full_script,
            output_path=output_video_path,
            max_duration=15.0
        )
        
        print(f"✓ 영상 제작 완료: {output_video_path}")
        
        # 6. YouTube 업로드 (주석 처리 - 영상 확인 후 활성화)
        # print("\n[6/6] YouTube 업로드 중...")
        # uploader = YouTubeUploader()
        # 
        # title = f"오늘의 HOT 10 상품 – 어미새 정리 ({datetime.now().strftime('%Y년 %m월 %d일')})"
        # tags = ["어미새", "핫딜", "쇼핑", "리뷰", "할인", "추천상품"]
        # 
        # video_info = uploader.upload_video(
        #     video_path=output_video_path,
        #     title=title,
        #     description=description,
        #     tags=tags,
        #     privacy_status="public"
        # )
        # 
        # uploader.log_upload(video_info)
        # print(f"✓ YouTube 업로드 완료!")
        # print(f"  영상 URL: https://www.youtube.com/watch?v={video_info['id']}")
        print("\n[6/6] YouTube 업로드 건너뜀 (주석 처리됨)")
        
        print("\n" + "=" * 50)
        print("모든 작업이 완료되었습니다!")
        print("=" * 50)
        
        log_message("프로그램 정상 종료")
        
        # 임시 파일 정리 (선택사항)
        # cleanup_temp_files()
        
    except KeyboardInterrupt:
        print("\n작업이 사용자에 의해 중단되었습니다.")
        log_message("프로그램 사용자 중단")
        sys.exit(1)
    except Exception as e:
        print(f"\n오류 발생: {e}")
        log_message(f"오류 발생: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()

