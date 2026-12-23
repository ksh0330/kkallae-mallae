// AI를 부르지 않고 바로 고를 수 있는 토이 프로젝트. 패키지는 수집해 둔 것만 쓴다.
const idea = (theme, name, description, features, packages) => ({
  theme, name, description, features, packages: packages.map(([pkg, reason]) => ({ name: pkg, reason })),
})

export const STARTER_IDEAS = [
  idea('웹', '할 일 게시판', '팀원이 할 일을 올리고 상태를 바꾸는 작은 웹 서비스입니다.', ['할 일 등록', '상태 바꾸기', '담당자 보기'],
    [['django', '웹 화면과 로그인'], ['python-dotenv', '설정 값을 파일로 관리']]),
  idea('데이터', '가계부 분석', '지출 내역 파일을 읽어 월별로 정리해 보여 줍니다.', ['엑셀 읽기', '월별 합계', '그래프 저장'],
    [['pandas', '표 데이터 정리'], ['matplotlib', '그래프 그리기'], ['openpyxl', '엑셀 파일 읽기']]),
  idea('자동화', '공지 알리미', '웹 페이지의 새 공지를 정해진 시간에 모아 줍니다.', ['공지 가져오기', '새 글 고르기', '정해진 시간에 실행'],
    [['requests', '웹 페이지 가져오기'], ['beautifulsoup4', '본문에서 제목 뽑기'], ['apscheduler', '정해진 시간에 실행']]),
  idea('API', 'QR 초대장', '행사 정보를 넣으면 QR 코드가 든 초대 이미지를 만듭니다.', ['행사 등록', 'QR 만들기', '이미지 내려받기'],
    [['fastapi', 'API 만들기'], ['uvicorn', 'API 서버 실행'], ['qrcode', 'QR 코드 만들기'], ['pillow', '이미지 만들기']]),
]
