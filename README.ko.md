# SICP JS 한국어 개인 학습판 (비공식)

공개된 [SICP JS](https://github.com/source-academy/sicp)의 영어 웹 교재를 개인 학습용으로 번역하는 프로젝트. 공식 번역판이 아니며 출판사의 한국어 번역을 사용하지 않는다.

- 원문 저자: Harold Abelson, Gerald Jay Sussman (Julie Sussman 협력)
- JavaScript 각색: Martin Henz, Tobias Wrigstad
- 원문 및 웹 교재: CC BY-SA 4.0, 프로그램 예제: GPL-3.0, 빌드 도구: Apache-2.0 (상세는 원본 README 및 LICENSE).
- 변경: 한국어 번역, 데이터 전용 배포 워크플로, 번역 검증 도구.
- 현재 번역 상태: 1.1절 서론만 한국어. 다른 교재 내용은 영어 원문.
- 원본 기준 커밋: `50d0179a24846bb8c7d0e85935bcf5afb745725a`.

## 실행

Node.js 24, Corepack(Yarn 1), Python 3.10 이상 필요.

```sh
corepack enable
yarn install --frozen-lockfile
python3 ko/translate.py --check
yarn json
python3 ko/package.py
python3 -m http.server 8080 --directory docs_out
```

단, 이 환경에서 tsx CLI의 IPC가 제한되면 `node --import tsx ./javascript/index.ts json`으로 동일 빌드를 실행한다.

## 번역 추가

직접 또는 코딩 에이전트로 xml/의 설명 문장만 번역하고 원본 태그와 코드, 수식, 참조, 색인 등은 그대로 유지한다.
API 자동 번역은 선택사항이며, API 키와 별도 사용량 비용이 발생한다. 키는 환경변수에만 두고 저장소에 커밋하지 않는다.

```sh
# 환경변수 OPENAI_API_KEY는 로컬 셸에서 안전하게 설정
python3 ko/translate.py --file chapter1/section1/subsection1.xml
# 전체 교재 자동 번역 (비용을 확인하고 실행)
python3 ko/translate.py --all
python3 ko/translate.py --check
yarn json
python3 ko/package.py
```

번역기는 XML 마크업, 코드/수식/참조/색인 등 보호 영역을 유지하고 기존 한국어 파일은 기본 건너뛴다. 중간 오류가 발생하면 해당 파일에는 쓰지 않는다. 변경된 파일의 구조 검증만으로 번역의 정확성을 보장할 수 없으므로 사람이 검토해야 한다. 새 원본 커밋으로 동기화하면 번역 검증 도구 내 BASE 기준도 검토할 것.

## 배포

GitHub에서 source-academy/sicp를 Fork하고 이름을 sicp-kr로 설정한다. ko 브랜치에 변경을 반영하고 Push한다.
Settings > Pages > Build and deployment > Source: GitHub Actions.
Actions 탭에서 워크플로를 활성화한 뒤 Deploy Korean textbook data를 실행한다. 기존 원본 도메인 CNAME은 사용하지 않는다.
생성 데이터는 https://<owner>.github.io/sicp-kr/json/1.1.json 형태로 연결한다.
프론트엔드는 별도 source-academy/frontend Fork의 ko 브랜치에서 Vercel로 배포하며 REACT_APP_SICPJS_BACKEND_URL을 데이터 호스트의 루트 URL(마지막 / 필수)로 설정한다.
