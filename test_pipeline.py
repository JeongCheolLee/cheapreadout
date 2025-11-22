"""
전체 파이프라인 테스트 스크립트
각 단계별로 독립적으로 테스트 가능
"""
import os
import sys
from datetime import datetime
from crawler import EomisaeCrawler
from utils import ensure_directories

# 출력 디렉토리 생성
ensure_directories()


def test_step_1_crawling():
    """1단계: 크롤링 테스트"""
    print("=" * 60)
    print("1단계: 크롤링 테스트")
    print("=" * 60)
    
    try:
        crawler = EomisaeCrawler(sort_by_date=True, delay=1.5)
        posts = crawler.get_today_posts(max_pages=3)
        
        if not posts:
            print("❌ 오늘 날짜의 게시글이 없습니다.")
            return None
        
        top_posts = crawler.get_top_10(posts)
        count_text = f"Top {len(top_posts)}" if len(top_posts) >= 10 else f"{len(top_posts)}개"
        print(f"✅ {count_text} 상품 수집 완료 ({len(top_posts)}개)\n")
        
        for i, post in enumerate(top_posts, 1):
            print(f"  {i}. {post['title'][:60]}")
            print(f"     추천: {post['recommend_count']}, 댓글: {post['comment_count']}")
            if 'view_count' in post:
                print(f"     조회: {post['view_count']}")
        
        return top_posts
        
    except Exception as e:
        print(f"❌ 크롤링 오류: {e}")
        import traceback
        traceback.print_exc()
        return None


def test_step_2_text_generation(posts):
    """2단계: 텍스트 생성 테스트"""
    print("\n" + "=" * 60)
    print("2단계: 텍스트 생성 테스트")
    print("=" * 60)
    
    if not posts:
        print("❌ 크롤링 데이터가 없습니다.")
        return None, None
    
    try:
        from text_generator import TextGenerator
        
        # API 키 확인
        if not os.getenv("OPENAI_API_KEY"):
            print("⚠️  OPENAI_API_KEY가 설정되지 않았습니다.")
            print("   .env 파일에 OPENAI_API_KEY를 추가하세요.")
            print("   또는 이 단계를 건너뛰고 다음 단계로 진행합니다.")
            return None, None
        
        text_gen = TextGenerator()
        intro_texts = []
        description = text_gen.generate_description(posts)
        
        print(f"\n생성된 영상 설명 (처음 200자):")
        print(f"{description[:200]}...\n")
        
        print("상품 소개 문장 생성 중...")
        for i, product in enumerate(posts, 1):
            intro = text_gen.generate_intro(product, i)
            intro_texts.append(intro)
            print(f"  {i}. {intro}")
        
        return intro_texts, description
        
    except Exception as e:
        print(f"❌ 텍스트 생성 오류: {e}")
        import traceback
        traceback.print_exc()
        return None, None


def test_step_3_image_generation(posts):
    """3단계: 이미지 생성 테스트"""
    print("\n" + "=" * 60)
    print("3단계: 이미지 생성 테스트")
    print("=" * 60)
    
    if not posts:
        print("❌ 크롤링 데이터가 없습니다.")
        return None
    
    try:
        from image_generator import ImageGenerator
        
        # API 키 확인
        has_openai = bool(os.getenv("OPENAI_API_KEY"))
        has_stable_diffusion = bool(os.getenv("STABLE_DIFFUSION_API_KEY"))
        
        if not has_openai and not has_stable_diffusion:
            print("⚠️  이미지 생성 API 키가 없습니다.")
            print("   .env 파일에 다음 중 하나를 추가하세요:")
            print("   - OPENAI_API_KEY (DALL-E 사용)")
            print("   - STABLE_DIFFUSION_API_KEY (Stable Diffusion 사용)")
            print("   플레이스홀더 이미지로 대체합니다.")
        
        img_gen = ImageGenerator()
        images = []
        
        print(f"\n이미지 생성 중... (총 {len(posts)}개)")
        for i, product in enumerate(posts, 1):
            print(f"  {i}. {product['title'][:50]}...")
            try:
                image = img_gen.generate_product_image(product, i)
                img_path = f"temp/product_{i}.png"
                image.save(img_path)
                images.append(image)
                print(f"     ✅ 저장: {img_path}")
            except Exception as e:
                print(f"     ❌ 오류: {e}")
                # 플레이스홀더 이미지 사용
                from PIL import Image
                placeholder = Image.new('RGB', (1080, 1920), color='#e8e8e8')
                images.append(placeholder)
        
        return images
        
    except Exception as e:
        print(f"❌ 이미지 생성 오류: {e}")
        import traceback
        traceback.print_exc()
        return None


def test_step_4_tts(intro_texts):
    """4단계: TTS 음성 생성 테스트"""
    print("\n" + "=" * 60)
    print("4단계: TTS 음성 생성 테스트")
    print("=" * 60)
    
    if not intro_texts:
        print("❌ 소개 문장이 없습니다.")
        return None
    
    try:
        from tts_generator import TTSGenerator
        
        # ElevenLabs API 키 확인 (선택사항)
        has_elevenlabs = bool(os.getenv("ELEVENLABS_API_KEY"))
        if has_elevenlabs:
            print("✅ ElevenLabs API 키 발견 (고품질 TTS 사용)")
        else:
            print("ℹ️  gTTS 사용 (무료, 인터넷 연결 필요)")
        
        tts_gen = TTSGenerator()
        audio_files = []
        
        print(f"\n음성 생성 중... (총 {len(intro_texts)}개)")
        for i, intro_text in enumerate(intro_texts, 1):
            print(f"  {i}. {intro_text[:40]}...")
            try:
                audio_path = tts_gen.generate_speech(intro_text, f"temp/audio_{i}.mp3")
                audio_files.append(audio_path)
                print(f"     ✅ 저장: {audio_path}")
            except Exception as e:
                print(f"     ❌ 오류: {e}")
                audio_files.append(None)
        
        return audio_files
        
    except Exception as e:
        print(f"❌ TTS 오류: {e}")
        import traceback
        traceback.print_exc()
        return None


def test_step_5_video_creation(posts, images, audio_files, intro_texts):
    """5단계: 영상 제작 테스트"""
    print("\n" + "=" * 60)
    print("5단계: 영상 제작 테스트")
    print("=" * 60)
    
    if not all([posts, images, intro_texts]):
        print("❌ 필요한 데이터가 부족합니다.")
        return None
    
    try:
        from video_creator import VideoCreator
        
        # MoviePy와 ImageMagick 확인
        print("영상 제작 도구 확인 중...")
        try:
            from moviepy.editor import ImageClip
            print("✅ MoviePy 설치 확인")
        except ImportError:
            print("❌ MoviePy가 설치되지 않았습니다.")
            print("   pip install moviepy 실행하세요.")
            return None
        
        # ImageMagick 확인 (TextClip에 필요)
        import subprocess
        try:
            subprocess.run(['which', 'convert'], capture_output=True, check=True)
            print("✅ ImageMagick 설치 확인")
        except:
            print("⚠️  ImageMagick이 설치되지 않았습니다.")
            print("   macOS: brew install imagemagick")
            print("   TextClip 기능이 제한될 수 있습니다.")
        
        video_creator = VideoCreator()
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_path = f"output/test_shorts_{timestamp}.mp4"
        
        print(f"\n영상 제작 중...")
        print(f"  상품 수: {len(posts)}개")
        print(f"  출력 파일: {output_path}")
        
        # 오디오 파일이 없으면 기본 길이 사용
        if not audio_files or all(a is None for a in audio_files):
            print("  ⚠️  오디오 파일이 없어 기본 길이(1.5초/상품)로 제작합니다.")
            audio_files = [None] * len(posts)
        
        video_creator.create_shorts_video(
            products=posts,
            images=images,
            audio_files=audio_files,
            intro_texts=intro_texts,
            output_path=output_path,
            duration_per_product=1.5
        )
        
        print(f"✅ 영상 제작 완료: {output_path}")
        return output_path
        
    except Exception as e:
        print(f"❌ 영상 제작 오류: {e}")
        import traceback
        traceback.print_exc()
        return None


def test_step_6_youtube_upload(video_path):
    """6단계: YouTube 업로드 테스트"""
    print("\n" + "=" * 60)
    print("6단계: YouTube 업로드 테스트")
    print("=" * 60)
    
    if not video_path or not os.path.exists(video_path):
        print("❌ 영상 파일이 없습니다.")
        return None
    
    try:
        from youtube_uploader import YouTubeUploader
        
        # YouTube API 인증 정보 확인
        has_client_id = bool(os.getenv("YOUTUBE_CLIENT_ID"))
        has_client_secret = bool(os.getenv("YOUTUBE_CLIENT_SECRET"))
        
        if not has_client_id or not has_client_secret:
            print("⚠️  YouTube API 인증 정보가 없습니다.")
            print("   .env 파일에 다음을 추가하세요:")
            print("   - YOUTUBE_CLIENT_ID")
            print("   - YOUTUBE_CLIENT_SECRET")
            print("   이 단계를 건너뜁니다.")
            return None
        
        print("YouTube API 인증 중...")
        uploader = YouTubeUploader()
        
        title = f"테스트 영상 - {datetime.now().strftime('%Y년 %m월 %d일')}"
        description = "전체 파이프라인 테스트 영상입니다."
        
        print(f"\n영상 업로드 중...")
        print(f"  제목: {title}")
        print(f"  파일: {video_path}")
        
        # 테스트이므로 private로 업로드 (실제 사용 시 public으로 변경)
        video_info = uploader.upload_video(
            video_path=video_path,
            title=title,
            description=description,
            tags=["테스트", "어미새"],
            privacy_status="private"  # 테스트용
        )
        
        uploader.log_upload(video_info)
        print(f"✅ YouTube 업로드 완료!")
        print(f"   영상 URL: https://www.youtube.com/watch?v={video_info['id']}")
        
        return video_info
        
    except Exception as e:
        print(f"❌ YouTube 업로드 오류: {e}")
        import traceback
        traceback.print_exc()
        return None


def main():
    """전체 파이프라인 테스트"""
    print("\n" + "=" * 60)
    print("전체 파이프라인 테스트")
    print("=" * 60)
    print("\n각 단계별로 진행하며, API 키가 없으면 해당 단계를 건너뜁니다.\n")
    
    # .env 파일 확인
    if os.path.exists('.env'):
        from dotenv import load_dotenv
        load_dotenv()
        print("✅ .env 파일 로드 완료\n")
    else:
        print("⚠️  .env 파일이 없습니다.")
        print("   .env.example을 참고하여 .env 파일을 생성하세요.\n")
    
    results = {}
    
    # 1단계: 크롤링
    posts = test_step_1_crawling()
    results['posts'] = posts
    
    if not posts:
        print("\n❌ 크롤링 실패로 인해 파이프라인을 중단합니다.")
        return
    
    # 2단계: 텍스트 생성
    intro_texts, description = test_step_2_text_generation(posts)
    results['intro_texts'] = intro_texts
    results['description'] = description
    
    # 3단계: 이미지 생성
    images = test_step_3_image_generation(posts)
    results['images'] = images
    
    # 4단계: TTS
    audio_files = test_step_4_tts(intro_texts) if intro_texts else None
    results['audio_files'] = audio_files
    
    # 5단계: 영상 제작
    video_path = test_step_5_video_creation(
        posts, images, audio_files, intro_texts
    ) if all([posts, images, intro_texts]) else None
    results['video_path'] = video_path
    
    # 6단계: YouTube 업로드
    video_info = test_step_6_youtube_upload(video_path) if video_path else None
    results['video_info'] = video_info
    
    # 결과 요약
    print("\n" + "=" * 60)
    print("테스트 결과 요약")
    print("=" * 60)
    print(f"✅ 크롤링: {'성공' if posts else '실패'} ({len(posts) if posts else 0}개)")
    print(f"{'✅' if intro_texts else '⏭️ '} 텍스트 생성: {'성공' if intro_texts else '건너뜀'}")
    print(f"{'✅' if images else '⏭️ '} 이미지 생성: {'성공' if images else '건너뜀'}")
    print(f"{'✅' if audio_files else '⏭️ '} TTS: {'성공' if audio_files else '건너뜀'}")
    print(f"{'✅' if video_path else '⏭️ '} 영상 제작: {'성공' if video_path else '건너뜀'}")
    print(f"{'✅' if video_info else '⏭️ '} YouTube 업로드: {'성공' if video_info else '건너뜀'}")
    print("=" * 60)


if __name__ == "__main__":
    main()

