# 내 피드 (1차 MVP)

토론 합의안 기반. 수집·선정은 AI 없이, 요약은 2차에서 무료 모델로 얹는다.

## 구조 (안 A)
- Private 저장소 `feed-collector`: config.json + collector.py + Actions (이 폴더)
- Public 저장소 `feed-app`: index.html + data/latest.json -> GitHub Pages, WebView APK가 로드
- 발행 전 민감 제외어 검사는 collector.py의 sensitive_exclude가 담당. Public으로 넘기기 전 한 번 더 확인할 것.

## 로컬 실행
python3 collector.py   # data/latest.json 생성
python3 -m http.server 8000   # 브라우저에서 localhost:8000

## 설정
config.json의 topics(고정 관심사) / exclude(제외어) / added(대화 추출 키워드, 2차) / feeds / random_feeds 수정.
민감한 키워드(병명·약·지명·개인 세무)는 topics에 넣지 말 것. 일반 키워드로 추상화.

## 2차 예정
- OpenRouter 무료 모델 요약 (실패 시 노AI 폴백, 출처 URL 원본 고정)
- 디스코드 #피드키워드 채널 파싱 (작성자 화이트리스트, 허용 문자·길이 검증)
