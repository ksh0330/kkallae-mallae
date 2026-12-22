"""한국어 용도를 영어 단어로 바꾼다. PyPI 설명과 키워드가 대부분 영어라 한국어로는 찾을 수 없다."""

# 설명에 실제로 쓰이는 형태의 앞부분을 적는다(cryptograph는 cryptography와 cryptographic에 맞는다).
PURPOSES = {
    '암호': ('cryptograph', 'encrypt', 'cipher'),
    '서명': ('signature', 'signing'),
    '해시': ('hashing', 'hash function', 'bcrypt'),
    '비밀번호': ('password',),
    '인증': ('authentication', 'oauth', 'jwt'),
    '로그인': ('authentication', 'oauth', 'openid'),
    '토큰': ('token', 'jwt'),
    '보안': ('security', 'secure'),
    '웹': ('web', 'wsgi', 'asgi'),
    '프레임워크': ('framework',),
    '서버': ('server',),
    '요청': ('http client', 'http library', 'http for humans'),
    '통신': ('http', 'socket', 'grpc'),
    '크롤링': ('scraping', 'crawl', 'html parser', 'screen-scraping'),
    '데이터베이스': ('database', 'sql'),
    '디비': ('database', 'sql'),
    '데이터': ('data',),
    '데이터분석': ('data analysis', 'dataframe'),
    '검증': ('validat',),
    '테스트': ('testing', 'pytest', 'unittest'),
    '이미지': ('image', 'imaging'),
    '사진': ('image', 'imaging'),
    '영상': ('video', 'opencv'),
    '엑셀': ('excel', 'xlsx'),
    '문서': ('document',),
    '날짜': ('datetime', 'timezone'),
    '시간': ('datetime', 'timezone'),
    '비동기': ('async',),
    '로그': ('logging',),
    '로깅': ('logging',),
    '그래프': ('plot', 'visualiz', 'chart'),
    '시각화': ('plot', 'visualiz', 'chart'),
    '머신러닝': ('machine learning', 'machine-learning'),
    '딥러닝': ('deep learning', 'neural network', 'tensor'),
    '인공지능': ('machine learning', 'llm', 'openai', 'artificial intelligence'),
    '수학': ('math', 'numerical'),
    '압축': ('compress',),
    '캐시': ('cache', 'caching'),
    '번역': ('translation', 'internationalization'),
    '템플릿': ('templat',),
    '설정': ('configuration', 'settings'),
    '명령줄': ('command line', 'command-line'),
    '터미널': ('terminal',),
    '클라우드': ('cloud', 'aws', 'azure'),
    '이메일': ('email',),
    '메일': ('email',),
    '지도': ('geograph', 'geocod', 'geospatial', 'maps'),
    '위치': ('geograph', 'geocod', 'geospatial'),
    '자연어': ('natural language', 'nlp'),
    '금융': ('financ',),
    '주식': ('financ',),
    '결제': ('payment',),
    '음성': ('audio', 'speech'),
    '통계': ('statistic',),
    '일정': ('calendar',),
    '달력': ('calendar',),
}
# 거의 모든 패키지에 해당해 찾는 데 도움이 되지 않는 말
GENERIC = frozenset({'파이썬', '라이브러리', '패키지', '모듈', '도구', '프로그램'})


def drop_generic(words):
    return [word for word in words if word not in GENERIC]


def english_terms(word):
    """사전에 있는 말로 시작하면 그 영어 단어들. '이미지처리'처럼 붙여 쓴 말은 가장 긴 것을 고른다."""
    found = [purpose for purpose in PURPOSES if word.startswith(purpose)]
    return PURPOSES[max(found, key=len)] if found else ()
