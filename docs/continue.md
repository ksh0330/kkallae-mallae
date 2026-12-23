# 다른 PC에서 이어 하기

2026-12-23 기준입니다. 작업 규칙은 [`AGENTS.md`](../AGENTS.md)와 [`team-plan.md`](team-plan.md), Git 규칙은 [README](../README.md#git-협업-규칙-nf1201)를 따릅니다.

## 처음 한 번

설치할 프로그램, 실행 명령, `.env` 설정은 [README의 시작하기](../README.md#시작하기)를 따릅니다. 키는 저장소에 없으니 각자 넣고 커밋하지 않습니다.

## 매번 받을 때

```powershell
git switch develop; git pull
```

그다음 `pip install -r backend\requirements.txt`, `python manage.py migrate`(backend), `npm ci`(frontend)를 다시 합니다. `migrate`를 빼먹으면 AI 남은 횟수 등이 나오지 않습니다.

저장해 둔 취약점 자료를 새로 받을 때는 `backend`에서 `python manage.py refresh_security_data`를 씁니다.

## 남은 일

- [ ] 최종 확인: 처음 온 사용자처럼 전체 화면 둘러보기, 휴대폰 너비 확인, 전체 테스트 한 번
- [ ] 본인 AI 키를 실제 키로 확인
- [ ] 화면 캡처 다시 찍기 (README의 캡처는 최근 화면 변경 전입니다)
- [ ] README의 학습 기록과 캡처
- [ ] 발표 자료
- [ ] `develop`에서 `main`으로 MR, 병합
- [ ] 제출

2026-12-24에 배포했습니다. 주소는 https://kkallae-mallae.netlify.app 입니다. 구성은 [배포 안내](deploy.md)에 있습니다.
