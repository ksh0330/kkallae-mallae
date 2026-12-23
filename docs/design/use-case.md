# Use Case Diagram

> 2026-12-23, `develop` 7a66401의 권한 코드와 화면을 보고 정리했습니다. 개발 전에 그린 그림이 아니라 **지금 구현된 기능**을 나타냅니다.
> 아직 없는 기능(취약점 대응 상태 변경 등)은 넣지 않았습니다. 이전 분석과의 비교는 분석 결과 조회에 포함됩니다.

사각형은 사용자나 외부 서비스, 둥근 모양은 기능입니다. 실선은 사용자가 하는 일, 점선은 관계나 외부 호출입니다.

## 사용자

| 사용자 | 기준 | 할 수 있는 일 |
|---|---|---|
| 비회원 | 로그인하지 않음 | 패키지와 커뮤니티 조회, `.gitignore` 만들기, 회원가입, 로그인 |
| 회원 | 로그인함 | 비회원의 조회 기능과 `.gitignore` 만들기, 프로젝트 만들기, AI 제안과 맞춤 추천 받기, AI 사용 한도 확인, 커뮤니티 참여, 대체 패키지 조회 |
| 팀원 | 그 프로젝트에 속한 회원 | 의존성 파일 등록, 분석, 추천 안 적용, 고정 버전 추천, 보고서 내려받기, 추가 요청, 요청 승인·거절, 내보내기, 프로젝트에 맞는 `.gitignore` 항목 받기 |
| 소유자 | 프로젝트를 만든 회원 | 팀원의 모든 기능, 팀원 검색과 추가, 프로젝트 수정·삭제 |
| 관리자 | Django 관리자 계정 | 관리자 페이지에서 회원, 프로젝트, 의존성 파일 관리 |

승인자라는 역할은 따로 없습니다. **요청하지 않은 팀원**이 승인하며, 자세한 조건은 아래 [승인 규칙](#승인-규칙)에 있습니다.

## 계정, 패키지, 커뮤니티, .gitignore

```mermaid
flowchart LR
    guest["비회원"]
    user["회원"]
    admin["관리자"]

    subgraph service["깔래말래"]
        register(["회원가입"])
        login(["로그인"])
        logout(["로그아웃"])
        browse(["패키지 검색·상세 조회"])
        alternatives(["대체 패키지 조회"])
        ignore([".gitignore와 .env.example 만들기"])
        read(["글·댓글 조회"])
        write(["글 작성"])
        editPost(["내 글 수정·삭제"])
        comment(["댓글 작성, 내 댓글 삭제"])
        like(["좋아요·취소"])
        quota(["AI 사용 한도 확인"])
        manage(["회원·프로젝트·파일 관리"])
    end

    pypi["PyPI"]

    guest --- register
    guest --- login
    guest --- browse
    guest --- ignore
    guest --- read
    user --- browse
    user --- ignore
    user --- read
    user --- logout
    user --- alternatives
    user --- write
    user --- editPost
    user --- comment
    user --- like
    user --- quota
    admin --- manage
    alternatives -.->|"프로젝트를 고르면 설치 조건 확인"| pypi
```

패키지 검색과 상세는 미리 수집한 카탈로그를 보여줍니다.
`.gitignore`는 저장소에 넣어 둔 템플릿으로 만들며 외부 사이트를 부르지 않습니다. 내 프로젝트에 맞는 항목은 팀원만 받을 수 있습니다.

## 프로젝트와 추가 요청

```mermaid
flowchart LR
    user["회원"]
    member["팀원"]
    owner["소유자"]
    approver["요청하지 않은 팀원"]

    subgraph project["프로젝트"]
        create(["프로젝트 만들기"])
        purpose(["용도로 패키지 선택"])
        idea(["AI 제안·맞춤 추천 받기"])
        view(["프로젝트·팀원 조회"])
        upload(["의존성 파일 등록"])
        analyze(["취약점 분석"])
        history(["분석 결과·이력 조회"])
        apply(["두 가지 안 적용"])
        pin(["고정 버전 추천 받기"])
        report(["분석 보고서 내려받기"])
        ignoreFit([".gitignore 항목 추천 받기"])
        request(["패키지 추가 요청"])
        judge(["요청 자동 판정"])
        reject(["요청 거절"])
        approve(["요청 승인"])
        newFile(["새 의존성 파일 저장"])
        baseline(["팀 기준 내보내기"])
        explain(["AI 설명 보기"])
        invite(["팀원 검색·추가"])
        settings(["프로젝트 수정·삭제"])
    end

    pypi["PyPI"]
    osv["OSV"]
    gms["SSAFY GMS"]

    user --- create
    user --- purpose
    user --- idea
    member --- view
    member --- upload
    member --- analyze
    member --- history
    member --- apply
    member --- pin
    member --- report
    member --- ignoreFit
    member --- request
    member --- reject
    member --- baseline
    member --- explain
    approver --- approve
    owner --- invite
    owner --- settings
    owner -.->|"팀원의 기능 포함"| member
    approver -.->|"팀원의 기능 포함"| member

    request -.->|"include"| judge
    approve -.->|"include"| newFile
    apply -.->|"include"| newFile
    apply -.->|"include"| analyze
    analyze -.-> pypi
    analyze -.-> osv
    judge -.-> pypi
    judge -.-> osv
    explain -.-> gms
    pin -.-> pypi
    pin -.-> osv
    pin -.-> gms
    idea -.-> gms
```

회원이 프로젝트를 만들면 그 프로젝트의 소유자가 됩니다. 용도별 목록이나 AI의 제안에서 고른 패키지는 바로 추가되지 않고 추가 요청으로 올라갑니다. 팀원이 아닌 회원이 프로젝트에 접근하면 404가 나옵니다.

- 의존성 파일은 `requirements.txt`와 다른 형식 8가지를 읽습니다. 목록은 [팀 작업 기준](../team-plan.md) 5절에 있습니다.
- 두 가지 안을 적용하면 바뀐 내용을 새 의존성 파일로 저장하고 다시 분석합니다. 팀원 누구나 할 수 있고, 추가 요청과 달리 승인을 거치지 않습니다. 이전 파일은 그대로 남습니다.
- 고정 버전 추천을 받는 것만으로는 파일이 바뀌지 않습니다. 적용하면 위와 같이 새 파일로 저장합니다.

## 승인 규칙

| 상황 | 결과 |
|---|---|
| 팀원이 2명 이상 | 요청한 사람은 승인할 수 없음. 소유자도 자기 요청은 승인할 수 없음 |
| 팀원이 1명 | 요청한 사람이 직접 승인 |
| 판정이 `차단` | 아무도 승인할 수 없음 |
| 거절 | 요청한 사람을 포함해 팀원 누구나 가능. 메모 필수 |
| 이미 승인하거나 거절한 요청 | 다시 바꿀 수 없음 |

## AI 기능 조건

- 서버에서 AI를 켰을 때만 AI 버튼이 나옵니다. 꺼져 있어도 용도별 목록과 고정 버전 추천은 쓸 수 있습니다. 이때 고정 버전은 규칙으로 고릅니다.
- AI 설명은 저장된 판정을 설명할 뿐이며 판정을 바꾸지 않습니다. 분석에서는 규칙으로 고른 안을 이유와 함께 추천합니다. 팀원만 볼 수 있습니다.
- AI 제안과 맞춤 추천은 회원이면 쓸 수 있습니다. 카탈로그에 없는 패키지 이름은 빼고 보여줍니다.
- 맞춤 추천은 내가 속한 최근 프로젝트 5개를 근거로 하고, 프로젝트가 없으면 고른 관심 분야를 씁니다. 둘 다 없으면 추천하지 않습니다.
- 설명, 고정 버전 추천, 제안, 맞춤 추천은 횟수를 함께 셉니다. 기본값은 계정마다 하루(한국 시간 0시 초기화) 50회, 서비스 전체 500회입니다.

## 근거

- 권한: `backend/accounts/permissions.py`, 앱별 `views.py`, `backend/projects/package_requests.py`
- 관리자 페이지: `backend/accounts/admin.py`, `backend/projects/admin.py`
- API와 승인 규칙: [팀 작업 기준](../team-plan.md) 5절
- 화면별 권한: [화면 설계](screen-design.md)
