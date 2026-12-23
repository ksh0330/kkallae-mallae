# 개발 진행 및 기술 선택 기록 (김승현)

> 작성일: 2026-12-21  
> 담당 영역: 서비스 기반 및 사용자 기능 (`accounts`, `projects`, `community`, 공통 설정·레이아웃, 통합)

---

## 1. 진행 내역 요약

| 단계 | 브랜치 | 주요 내용 | 검증 결과 |
|---|---|---|---|
| 1차 | `chore/project-scaffold` (`develop` 병합 완료) | 로컬 Python 3.12 환경 복구, Django 5.2 + DRF 프로젝트 및 7개 앱 뼈대, Vue 3 + Vite + Pinia + Axios + 공통 레이아웃 및 도메인별 라우터 분리, `.gitignore`(`googleDrive/`), 실행 문서 갱신 | `manage.py test` 3/3 통과, `npm run build` 성공 |
| 2차 | `chore/common-config` | DRF `TokenAuthentication` + 기본 `IsAuthenticated`, 표준 예외 처리기(`config/exceptions.py`), `User.email` 필수·unique, 공통 권한(`IsOwner`/`IsProjectOwner`), `/api/ai/` 및 프로젝트 하위 URL 연결, `requests`·`packaging` 추가, 브랜치 규칙(`chore/<이름>`) 문서화 | `manage.py test` 10/10 통과, `npm run build` 성공 |

---

## 2. 주요 기술 선택 이유 및 장단점

| 항목 | 채택안 | 선택 이유 | 장점 | 단점 / 보완점 |
|---|---|---|---|---|
| 인증 방식 | DRF `TokenAuthentication` | 단기 개발 일정(3일)과 Vue(5173)↔Django(8000) 분리 포트 환경 고려 | 구현 단순, CORS·CSRF 설정 부담 적음, 로그아웃 시 서버 토큰 즉시 폐기 가능 | 토큰 만료·갱신(Refresh) 기본 미지원 → 시연/MVP 범위에서 적절하며, 추후 확장 시 만료 정책 추가 가능 |
| 기본 권한 | `IsAuthenticated` 기본 + 공개 API만 `AllowAny` | 권한 누락으로 인한 비인증 접근 사고 예방 | 신규 API 추가 시 기본적으로 안전(Secure by Default) | 공개 엔드포인트(`/api/health/`, 로그인/회원가입, 공개 패키지 조회 등)에 명시적 `AllowAny` 지정 필요 |
| 공통 오류 포맷 | `config/exceptions.py` (`{"error": {code, message, details}}`) | 프론트엔드 오류 처리 일관성 및 외부 API 실패 구분(03 계약 합의) | 모든 API 오류를 단일 구조로 파싱 가능, `AppAPIException`으로 외부 API 오류 코드 확장 용이 | DRF 기본 응답 구조와 달라 테스트·프론트에서 `error.*` 경로 기준으로 맞춰야 함 |
| 커스텀 User | `accounts.User(AbstractUser)` + `email` 필수·unique | 초기 마이그레이션 전 선반영 및 이메일 기반 식별/중복 방지 | 추후 프로필 필드 확장 시 마이그레이션 깨짐 방지, 이메일 중복 차단 | 기존 사용자 데이터/fixture 작성 시 고유 `email` 필수 입력 필요 |
| 라우트·URL 분리 | `projects/urls.py` 하위 `include`, `coreRoutes.js` / `analysisRoutes.js` 분리 | 2인 병렬 개발 시 공통 파일 충돌 최소화 | 각자 담당 파일에서만 작업 가능, MR 충돌 감소 | 초기 뼈대 단계에서 URL 경계 사전 합의 필요 |
| 환경 변수·DB | 루트 `.env`(`python-dotenv`) + 초기 SQLite(D-002) | 공식 명세서(NF1202) 준수 및 빠른 로컬 셋업 | 별도 DB 설치 없이 즉시 실행·테스트 가능, 비밀값 Git 노출 차단 | 배포/동시성 확장 시 PostgreSQL 등 전환 검토 필요 |

---

## 3. 역할 분리: 사용자(팀원) 판단 vs AI(에이전트) 수행

| 구분 | 사용자(김승현 · 하연주) 판단 및 책임 | AI(코딩 에이전트) 보조 수행 |
|---|---|---|
| 기획·설계·합의 | 인증 방식(`TokenAuthentication`), 기본 권한 정책, 오류 응답 스키마, `User`/`Project`/`DependencyFile`/`AnalysisRun` 책임 경계, 브랜치 규칙 최종 결정 | 저장소·기준 문서 분석, 협의 항목 도출, 모델/API 계약 초안 정리 |
| 구현 | 작업 범위 지정, 공통 파일 수정 승인, 생성된 코드 diff 검토 | 합의된 범위 내 Django/Vue 초기 뼈대, 공통 예외 핸들러, 권한 클래스, 라우터·API 클라이언트 코드 작성 |
| 환경·검증 | 로컬 환경 점검 승인, 실제 협업 연동 확인 | Python 3.12 복구 및 `.venv` 구성, `manage.py check/migrate/test` 및 `npm run build` 실행·결과 기록 |
| 협업·Git | 하연주 님과 직접 소통·합의, 커밋/푸시 승인, GitLab MR 생성·리뷰·병합 | 협업 전달 문안·문서 정리, 규칙 준수 점검(비밀값·AI 서명 제외 확인) |
