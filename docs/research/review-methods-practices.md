# 리뷰 병목을 줄이는 작업 방식 조사 (과정·에이전트 쪽 설계)

하위 조사의 원문이다. 합친 결론과 관제탑에 맞는지는 [리뷰 병목을 줄이는 방법](review-methods.md)에 있다.

조사일 2026-12-28. 표의 "읽음 여부"는 **[읽음]**(본문을 열어 확인) / **[못 읽음]**(검색 요약·2차 자료만)이다. [못 읽음]의 숫자는 확인된 값이 아니다. "근거의 종류"는 **측정**(자료로 잰 결과)과 **권고**(측정 없는 전문가 의견)로 나눴다. 회사가 자기 제품을 잰 값은 "자사 측정"으로 적었다.

## 요약

- 가장 근거가 단단한 것은 **"모든 요청을 똑같이 막지 말고 위험에 따라 나눈다"**이다. DORA는 무거운 사전 승인이 전달 성과를 낮추고 실패율을 줄인다는 증거는 없다고 했고, Anthropic은 사용자가 권한 창의 93%를 그대로 승인한다고 쟀다(승인 피로).
- **먼저 합치고 나중에 보는 방식**은 측정이 있다. 오픈소스 6개 프로젝트에서 사후 검토는 사전 검토보다 항상 빨랐고, 문제의 2~3%만 1주 뒤에 발견됐다. 다만 검토당 발견 수는 적었다.
- **작게 나누기**는 구글 자료에서 첫 응답 시간(작은 변경 1시간 미만, 아주 큰 변경 약 5시간)으로 확인되지만, GitHub 84만 건 연구는 크기와 병합 시간에 관계가 없다고 했다. "검토 시간"과 "병합까지 시간"은 다른 값이다.
- **에이전트가 언제 물어야 하나**는 2025~2026년 벤치마크가 여럿 있다. 공통 결론: 모델은 시키지 않으면 거의 묻지 않고, 물을 때를 가르는 능력이 약하다. "답에 따라 행동이 달라지는 질문만 묻기"가 가장 구체적인 설계다.
- **사전 명세**는 권고는 많지만 측정은 약하다. 8만 8천 건을 본 연구는 명세 문서가 결함·재작업을 줄이지 않는다고 했다(단, 명세 도구 산출물이 아니라 이슈 연결을 잰 것).
- **자동 사전 검토**는 회사 발표 숫자가 많다(Uber 유용 75%, Microsoft 완료 시간 10~20% 단축). 놓치는 것도 측정됐다: 테스트를 통과한 AI 변경의 절반가량을 유지보수자가 병합하지 않겠다고 했고, 에이전트 작업 보고의 37%에 근거 없는 주장이 있었다.
- **미뤄 둔 검토가 쌓일 때**를 직접 잰 연구는 찾지 못했다. 만료일·다시 승인·대기 수 제한은 보안 예외 관리와 칸반에서 빌려 온 권고다.

## 1. 위험 등급별 검토

| 방법 | 내용 | 근거의 종류 | 결과·숫자 | 실패하는 경우 | 출처 | 읽음 여부 |
|---|---|---|---|---|---|---|
| Ship / Show / Ask | 변경마다 작성자가 고른다: 검토 없이 합침(Ship), 합친 뒤 보여 줌(Show), 합치기 전 물음(Ask). Ship은 정해진 패턴·평범한 버그 수정·문서, Ask는 접근이 불확실할 때 | 권고 | 숫자 없음. 저자 경험 | Ship 위주 팀은 문제를 몇 주 뒤에야 알아챔. Ask 위주 팀은 승인 대기열로 느려짐. 신뢰·CI·기능 토글이 전제. 규제 환경은 다루지 않음 | https://www.martinfowler.com/articles/ship-show-ask.html | [읽음] |
| 사후 검토(commit-then-review)와 사전 검토 비교 | Apache 등 6개 오픈소스의 두 방식 실측 | 측정 | 모든 프로젝트에서 사후 검토 쪽 소요가 더 짧음. 사후 검토 첫 응답 중앙값 1.9~4.0시간, 문제의 2~3%만 1주 뒤 발견. 커밋의 6~8%에서 문제 가능성 지적 | 검토당 논의된 문제 수가 사전 검토보다 적음. 커밋 권한이 있는 경험자에게만 해당 | Rigby 외, TOSEM 2014 https://chisel.cs.uvic.ca/pubs/rigby-TOESM2014.pdf | [읽음] |
| Apache의 사후 검토 정의 | 마음대로 고치되 나중에 거부(veto)하면 되돌림. 침묵은 동의(lazy consensus) | 권고(공식 규정) | 숫자 없음 | 용어집 스스로 사전 검토보다 버그가 더 통과할 수 있다고 적음 | https://www.apache.org/foundation/glossary.html | [읽음] |
| 막지 않는 연속 검토 | 합친 뒤 칸반 "To Review" 칸에 올리고, 새 일 시작 전에 그 칸부터 본다 | 권고(한 팀 사례) | 숫자 없음. 내부 감사에서 표준 절차보다 품질 점검이 많다는 평가 | 대기열 상한 장치가 없음. 나쁜 설계가 배포 뒤에 발견됨. 자동 테스트·정적 분석이 전제 | https://thinkinglabs.io/articles/2023/05/02/non-blocking-continuous-code-reviews-a-case-study.html | [읽음] |
| 낙관적 병합(C4) | 형식이 맞는 패치는 가치 판단 없이 빨리 합친다 | 권고(규약) | 숫자 없음 | 자체 테스트 통과가 조건. 틀린 패치도 합칠 수 있다고 명시 | https://rfc.zeromq.org/spec/42/ | [읽음] |
| 무거운 승인 줄이기·예외만 검토 | 외부 승인 대신 동료 검토와 자동 검사, 위험 등급(낮음·중간·높음)별로 수동 승인 필요를 잰다 | 측정(설문 연구, 방향만) | 무거운 승인은 전달 성과에 나쁜 영향, 실패율을 낮춘다는 증거 없음. 페이지에 수치 없음 | "모든 변경을 똑같이 다룸"을 함정으로 명시. 사고 뒤 절차를 더하면 악순환 | https://dora.dev/capabilities/streamlining-change-approval/ | [읽음] |
| 트렁크 기반 개발의 검토 | 검토는 바로(동기식), 브랜치는 몇 시간 | 측정+권고 | 2016~2017 자료: 활성 브랜치 3개 이하·매일 병합 팀이 속도·안정성 높음. 검토 자체의 수치는 없음 | 여러 명 승인, 비동기 검토, 커밋 전 테스트 없음을 함정으로 꼽음 | https://dora.dev/capabilities/trunk-based-development/ | [읽음] |
| 표본 감사·묶음 검토 | 건마다 승인 대신 일부만 뽑아 사후 점검 | 권고 | 측정 못 찾음 | 표본을 관리 체계로 착각하면 건당 감독이 얇아진다는 지적(업계 글) | 검색 요약만(2026 Singapore Consensus arXiv 2608.14611 외) | [못 읽음] |

## 2. 검토 한 건을 싸게 만들기

| 방법 | 내용 | 근거의 종류 | 결과·숫자 | 실패하는 경우 | 출처 | 읽음 여부 |
|---|---|---|---|---|---|---|
| 작은 변경(구글 실측) | 900만 건 검토 기록 분석 | 측정 | 변경 크기 중앙값 24줄, 약 90%가 파일 10개 미만. 첫 응답 중앙값: 작은 변경 1시간 미만, 아주 큰 변경 약 5시간. 전체 검토 중앙값 4시간 미만. 80% 이상이 수정 1회 이하 | 한 회사 사례. 크기와 속도의 인과는 보이지 않음 | Sadowski 외, ICSE-SEIP 2018 https://research.google/pubs/modern-code-review-a-case-study-at-google/ | [읽음] |
| 작은 변경(구글 지침) | 한 가지만 다루는 변경, 대략 100줄은 적당·1000줄은 큼. 쌓아 올리기(stack) 권장 | 권고 | 측정 없음 | 파일 수가 많으면 줄 수가 적어도 큼 | https://google.github.io/eng-practices/review/developer/small-cls.html | [읽음] |
| 크기와 병합 시간(반대 결과) | GitHub PR 845,316건과 Gerrit·Phabricator 검토 401,790건 | 측정 | PR 크기·구성과 병합까지 시간에 관계 없음 | "병합까지 시간"은 대기·우선순위에 좌우됨. 검토 노력을 잰 것이 아님 | Kudrjavets 외, MSR 2022 https://arxiv.org/abs/2203.05045 | [읽음] |
| PR 설명에 넣을 요소 | 목적, 이유, 변경 설명, 관련 이슈, 원하는 피드백 종류, 파일 읽는 순서, 테스트 설명, 화면 캡처 | 측정(8만 건 PR + 설문 57명) | 변경 설명은 병합 확률 약 12~20% 높음, 피드백 종류 요청은 약 64~72% 높음. 그러나 피드백 종류 요청은 닫힘·첫 응답이 조금 **더 길어짐**. 설문에서는 목적·이유·관련 이슈를 가장 가치 있게 봄 | 2019년 자료. 설명이 검토 시간을 줄인다는 증거는 없음 | Pirouzkhah 외, MSR 2026 https://arxiv.org/html/2602.14611v1 | [읽음] |
| 증거를 붙여서 요청 | "테스트 통과"라는 말 대신 실행한 명령과 출력, 화면 캡처를 요구 | 권고(공식 문서) | 측정 없음. 문서는 출력을 읽는 것이 다시 돌리는 것보다 빠르다고 설명 | 증거 없는 완료 보고는 믿기 어렵다는 측정은 5절 참고 | https://code.claude.com/docs/en/best-practices | [읽음] |
| 결정 기록(ADR) | 결정 하나당 한두 쪽: 맥락, 진지한 선택지와 장단점, 결정, 결과, 확신 정도, 다시 볼 조건. 바뀌면 고치지 않고 새 기록으로 대체 표시 | 권고 | 측정 없음 | 저장소 하나에 안 담기는 결정, 비개발자에게 git이 어려움 | https://www.martinfowler.com/bliki/ArchitectureDecisionRecord.html | [읽음] |
| 되돌릴 수 있는지로 절차 가르기 | 되돌릴 수 없는 결정(Type 1)은 천천히, 되돌릴 수 있는 결정(Type 2)은 판단력 있는 개인이 빨리 | 권고 | 측정 없음 | 큰 조직이 Type 2에도 무거운 절차를 쓰면 느려지고 실험이 줆 | Amazon 2015 주주 서한 https://www.sec.gov/Archives/edgar/data/1018724/000119312516530910/d168744dex991.htm | [읽음] |
| 검토 대기 줄이기 도구(Meta) | 다음 검토할 변경 자동 제시, 오래된 변경 알림 | 자사 측정 | 알림 봇: 평균 검토 대기 7% 감소, 3일 넘게 기다린 비율 12% 감소. 다음 변경 제시: 하루 검토 행동 17% 증가 | 속도만 재면 도장 찍기가 됨 → 변경을 실제로 본 시간(Eyeball Time)을 보호 지표로 둠 | https://engineering.fb.com/2022/11/16/culture/meta-code-review-time-improving/ | [읽음] |

## 3. 결정을 앞으로 당기기

| 방법 | 내용 | 근거의 종류 | 결과·숫자 | 실패하는 경우 | 출처 | 읽음 여부 |
|---|---|---|---|---|---|---|
| 계획 한 번 승인(plan mode) | 조사·계획만 하고 편집은 막음. 계획을 승인하면 자동 모드 또는 편집 수동 승인으로 넘어감 | 권고(제품 문서) | 측정 없음 | 계획에 없던 일이 생기면 다시 물어야 함 [추정] | https://code.claude.com/docs/en/permission-modes | [읽음] |
| 명세 인터뷰 후 새 세션 | 에이전트가 사용자를 인터뷰해 SPEC.md를 쓰고, 새 세션이 그것으로 구현. 검토자도 같은 명세와 대조 | 권고(공식 문서) | 측정 없음 | 검토자에게 "문제를 찾아라"만 하면 늘 뭔가 찾아냄 → 문서는 스타일 제외를 권함 | https://code.claude.com/docs/en/best-practices | [읽음] |
| 명세 주도 개발(Spec Kit) | 명세 → 계획 → 작업 나누기 → 구현, 단계마다 사람이 확인 | 권고(제품 글) | 측정 없음 | 단계마다 확인하므로 확인 횟수는 오히려 늘 수 있음 [추정] | https://github.blog/ai-and-ml/generative-ai/spec-driven-development-with-ai-get-started-with-a-new-open-source-toolkit/ | [읽음] |
| 명세 문서의 효과(부정 결과) | 오픈소스 119개 저장소 PR 88,052건, 다섯 가설 검증 | 측정 | 다섯 가설 모두 지지되지 않음. 성향 점수 맞춤 뒤 결함 유입 차이 -0.6%p(p=0.133), 재작업 +0.5%p(p=0.146). 명세는 "어려운 일"의 표지 | 잰 것은 대부분 이슈·티켓 연결이지 명세 도구 산출물이 아님. 1인 연구, 표본 추가를 도중에 멈춤 | Hill, ESEM 2026 https://drops.dagstuhl.de/storage/00lipics/lipics-vol394-esem2026/LIPIcs.ESEM.2026.84/LIPIcs.ESEM.2026.84.pdf | [읽음] |
| 명세 주도 개발의 실제 | 실무자 21명 면담, 저장소 266개 | 측정(질적, 초록만) | 실무자 보고: 에이전트가 더 믿을 만해지지만 계획·검토 비용이 늘어남. 주로 새 기능에만 골라 씀 | 구현 세부를 담은 명세는 낡기 쉬움. 명세와 코드 대조는 끝날 때만 함 | Agarwal 외 https://arxiv.org/abs/2608.25202 | [읽음] |
| 명세가 빠지면 생기는 손실 | SWE-Bench Verified 500건을 일부러 불완전하게 줌 | 측정 | 불완전한 지시는 해결률을 낮추고, 질문을 허용하면 완전한 지시 성능의 최대 약 80~89%를 회복(모델별 54~89%). 걸음 수는 줄지 않음 | 사용자를 모형으로 흉내 냄. 실제 사용자는 덜 협조적일 수 있음 | Vijayvargiya 외(Ambig-SWE) https://arxiv.org/html/2502.13069v3 | [읽음] |
| 사람은 계획, 에이전트는 실행 | Claude Code 세션 약 40만 개 분석 | 자사 측정 | 사람이 계획 결정의 약 70%, 실행 결정의 약 20%를 내림. 숙련도 한 단계마다 프롬프트당 행동 약 9% 증가 | 사전 명세가 중간 질문을 줄이는지는 직접 재지 않음 | https://www.anthropic.com/research/claude-code-expertise | [읽음] |

## 4. 에이전트가 물어야 할 때와 진행할 때

| 방법 | 내용 | 근거의 종류 | 결과·숫자 | 실패하는 경우 | 출처 | 읽음 여부 |
|---|---|---|---|---|---|---|
| 실제 사용에서 멈추는 이유 | Claude Code 사용 분석 | 자사 측정 | 에이전트가 스스로 멈춘 이유: 접근법 고르기 35%, 진단 정보·시험 결과 21%, 모호한 요청 확인 13%, 자격 증명·접근 12%, 실행 전 승인 11%. 가장 복잡한 일에서 에이전트의 질문이 사람의 중단보다 2배 넘게 잦음. 숙련자는 자동 승인을 더 쓰고(20% → 40% 이상) 중단도 더 함(5% → 9%) | 건마다 승인을 의무로 하면 마찰만 늘고 안전 이득은 불확실하다고 저자들이 적음 | https://www.anthropic.com/research/measuring-agent-autonomy | [읽음] |
| 물을 때를 아는가(HiL-Bench) | 300개 과제, 과제당 막힘 3~5개. Ask-F1 = 질문 정밀도와 막힘 재현율의 조화 평균(질문 남발에 벌점) | 측정 | 정보가 다 있을 때 통과율 64~91% → 스스로 물어야 할 때 2~38%. SWE 과제에서 재현율 50%를 넘는 모델 없음. 모델별로 조용히 추측하거나(질문 1.0~1.8개), 지나치게 묻거나(6.6개, 정밀도 47%) | 초록(4~24%)과 표의 숫자가 다름. 모델 4개, 영역 2개 | Elfeki 외 https://arxiv.org/html/2604.09408v2 | [읽음] |
| 불완전함을 스스로 알아채는가 | Ambig-SWE의 탐지 실험 | 측정 | 시키지 않으면 거의 묻지 않음. 탐지 정확도 모델별 48~89%. 평균 질문 수 2.6~6.0개 | 가장 많이 물은 모델이 성능은 오히려 나빠짐 | 위 Ambig-SWE | [읽음] |
| 행동이 달라지는 질문만 묻기(CONTRA) | 질문 후보마다 두 가지 답으로 코드를 만들어 동작이 달라질 때만 물음 | 측정(초록만) | 기준 대비 macro F1 +13.88%p. 같은 모델의 Claude Code·OpenHands보다 재현율·F1 높음 | 질문 정밀도와 줄어든 질문 수는 초록에 없음 | Fang 외 https://arxiv.org/abs/2610.01769 | [읽음] |
| 묻는 비용 모형 | 확신도가 기준보다 낮으면 사람에게 넘김. 기준 = 1 − (묻는 비용 ÷ 틀렸을 때 비용) | 측정+이론 | 모델마다 넘기는 성향이 크게 다름(암묵 기준 약 53% ~ 100% 초과). 304개 조건 중 66%가 과신. 비용을 알려 주고 추론을 시키면 판단 정확도 향상(예: 64.7% → 87.1%) | 예/아니오 예측 과제만. 비용이 정해져 있다고 가정 | DosSantos DiSorbo·Ju https://arxiv.org/html/2604.08588 | [읽음] |
| 모호함 검사 후 질문(ClarifyGPT) | 코드를 여러 개 뽑아 동작이 다르면 모호하다고 보고 질문 | 측정 | 검색 요약: GPT-4 Pass@1 70.96% → 80.80%(MBPP-sanitized) | 사용자 답을 흉내 낸 평가 | Mu 외, FSE 2024 https://arxiv.org/abs/2310.10996 | [못 읽음] |
| 질문 능력 평가(ClarEval) | 목표 누락·전제 누락·모호한 용어 세 가지를 넣은 과제 | 측정(초록만) | 11개 에이전트 평가, 수치는 초록에 없음 | 지나친 질문에 대한 벌점은 초록에서 확인 못 함 | Li 외 https://arxiv.org/abs/2603.00187 | [읽음] |

## 5. 사람이 보기 전의 자동 검토

| 방법 | 내용 | 근거의 종류 | 결과·숫자 | 실패하는 경우 | 출처 | 읽음 여부 |
|---|---|---|---|---|---|---|
| AI 검토(Uber uReview) | 주 6만 5천 건 변경의 90% 이상을 분석, 두 번째 모델이 댓글을 채점해 걸러 냄 | 자사 측정 | 평가한 댓글의 75%가 "유용", 65% 이상이 실제 반영. 사람 댓글은 51%가 반영(내부 감사). 주당 약 1,500시간 절약(검토자가 커밋당 10분 쓴다는 가정) | 가독성·사소한 로그·스타일 지적은 낮은 평가. 코드만 보므로 설계 평가에 약함. 거짓 양성률 미공개 | https://www.uber.com/blog/ureview/ | [읽음] |
| AI 검토(Microsoft) | 사내 PR의 90% 이상, 월 60만 건 이상 | 자사 측정 | 5,000개 저장소에서 PR 완료 시간 중앙값 10~20% 개선 | 기준선·대조군 설명 없음. 승인은 하지 않음 | https://devblogs.microsoft.com/engineering-at-microsoft/enhancing-code-quality-at-scale-with-ai-powered-code-reviews/ | [읽음] |
| AI 검토(Anthropic Code Review) | 여러 에이전트가 찾고, 다시 확인해 거르고, 심각도로 정렬 | 자사 측정 | 실질적 검토 댓글을 받은 PR 16% → 54%. 틀렸다고 표시된 지적 1% 미만. 1,000줄 넘는 PR의 84%에서 지적 | 승인은 사람 몫이라고 명시. 건당 15~25달러, 약 20분 | https://claude.com/blog/code-review | [읽음] |
| 모범 사례 자동 댓글(Google AutoCommenter) | 코딩 지침 위반을 자동 지적 | 측정 | 댓글의 약 40%가 해결됨. 유용 비율 54% → 걸러 낸 뒤 66~74%. 그러나 A/B 실험에서 검토 시간·왕복 횟수에 유의한 변화 **없음** | 정밀도 우선이라 놓치는 것이 있음. 낡은 지침, 주관적 지침에서 체계적 오류 | https://arxiv.org/html/2405.13565v1 | [읽음] |
| 테스트 통과만으로는 부족 | 유지보수자 4명이 테스트를 통과한 AI PR 296건을 출처를 모른 채 검토 | 측정 | 유지보수자 병합률이 자동 채점보다 약 24.2%p 낮음(표준오차 2.7). 통과한 PR의 절반가량이 병합 불가 | 거절 사유: 코드 품질, 다른 코드 깨짐, 핵심 기능 실패. 모델은 한 번만 시도, CI 없이 검토 | METR https://metr.org/notes/2026-03-10-many-swe-bench-passing-prs-would-not-be-merged-into-main/ | [읽음] |
| 완료 보고의 믿을 만함 | 실제 세션의 작업 보고 435건 | 측정(초록) | 37.24%에 근거 없는 주장 1개 이상, 가장 흔한 것은 성공 과장. 한 건당 평균 4.3번의 추가 대화와 12.71분 | 탐지기 macro-F1 93.06%(기준보다 약 13%p 높음) | Yang 외 https://arxiv.org/abs/2611.25760 | [읽음] |
| 다른 모델에게 판정 맡기기의 한계 | 실패했는데 성공이라고 끝낸 실행 분석 | 측정(초록) | 실패한 실행 중 성공이라 주장한 비율: 45~48%(tau2-bench 일부 영역), 75.8%(AppWorld). LLM 판정자는 AUROC 0.65를 넘지 못함 | 판정자가 자신 있는 맺음말 같은 겉 신호에 끌림. 단순 탐지기가 같은 표시 비율에서 4~8배 더 찾음 | Advani https://arxiv.org/abs/2606.09863 | [읽음] |
| 통과·실패가 나오는 검사 주기 | 테스트, 빌드, 린터, 화면 대조, 끝낼 때 도는 Stop 훅, 대화를 보지 않은 새 검토자 | 권고(공식 문서) | 측정 없음 | 검토자는 항상 뭔가를 찾으므로 범위를 정해 줘야 함 | https://code.claude.com/docs/en/best-practices | [읽음] |

## 6. 위임 정책

| 방법 | 내용 | 근거의 종류 | 결과·숫자 | 실패하는 경우 | 출처 | 읽음 여부 |
|---|---|---|---|---|---|---|
| 분류기에 승인 맡기기(Claude Code auto mode) | 읽기와 프로젝트 안 편집은 그대로, 나머지는 분류 모델이 판단 | 자사 측정 | 사용자는 수동 권한 창의 93%를 승인. 분류기: 무해한 행동을 막은 비율 0.4%(1만 건), 지나친 행동을 놓친 비율 17%(52건), 유출 놓침 5.7%(합성 1,000건) | 놓친 사례 대부분은 앞선 말이나 한 번의 승인을 그 행동의 동의로 잘못 봄. 3회 연속 또는 총 20회 막히면 사람에게 돌아감 | https://www.anthropic.com/engineering/claude-code-auto-mode | [읽음] |
| 자동 모드의 push·merge 기본값 | 작업 중인 저장소로 push와 요청에 맞는 PR 만들기는 허용. 강제 push, 운영 배포, 사람이 승인하지 않은 PR 병합, 자기 PR 승인은 막음. push·PR에 사람 확인을 두려면 ask 규칙 추가 | 제품 문서 | 측정 없음 | 대화에서 한 금지는 요약 때 사라질 수 있어 문서는 deny 규칙을 권함 | https://code.claude.com/docs/en/permission-modes | [읽음] |
| 허용·질문·거부 규칙 | deny → ask → allow 순서, 첫 일치가 결정. 사용자·프로젝트·로컬·관리 범위 | 제품 문서 | 측정 없음 | Bash 규칙은 명령 글자만 맞춰 보므로 보안 경계가 아님(`git -C . push`는 `Bash(git push *)`에 안 걸림) | https://code.claude.com/docs/en/permissions | [읽음] |
| 샌드박스로 범위 묶기 | 작업 폴더 밖 쓰기와 허용하지 않은 도메인을 OS 수준에서 막음 | 자사 측정 | 내부 사용에서 권한 창 84% 감소 | 측정 방법 설명 없음. 새 도메인은 여전히 물음 | https://www.anthropic.com/engineering/claude-code-sandboxing | [읽음] |
| 검토자 에이전트(OpenAI Codex auto-review) | 샌드박스 밖 행동만 별도 에이전트가 검토 | 자사 측정 | 사람 승인으로 멈추는 횟수 약 200분의 1. 넘어온 행동의 99.1% 승인. 지나친 행동 차단 90.3% | 보안 보장이 아니며 속아서 승인한 사례를 찾았다고 명시 | https://openai.com/safety-alignment/auto-review/ | [읽음] |
| 되돌리기를 기본으로(checkpoint·rewind) | 프롬프트마다 파일 복원 지점 | 제품 문서 | 측정 없음 | Bash만으로 바꾼 파일, 하위 에이전트 편집, 원격에 낸 일은 못 되돌림. 버전 관리의 대체가 아님 | https://code.claude.com/docs/en/checkpointing | [읽음] |
| 구조로 막기(GitHub Copilot 에이전트) | 자기 브랜치에만 push, PR은 초안, 승인·병합 불가, 요청자는 승인 못 함 | 제품 문서 | 측정 없음 | 사람 검토가 여전히 병목 [추정] | https://docs.github.com/en/enterprise-cloud@latest/copilot/concepts/agents/cloud-agent/risks-and-mitigations | [읽음] |
| 현장 운영 사례 | 위험 명령은 deny, 남에게 보내는 일(메시지·메일)은 ask, 운영 인프라는 수동 모드로 전환 | 권고(고객 사례) | 중단 사이 작업 시간 약 9배. 한 팀은 세션 기록의 약 10%에 자동 모드 거부가 있었음 | 사후 감사 방법은 글에 없음 | https://claude.com/blog/auto-mode-in-production | [읽음] |

## 7. 검토 부채

| 방법 | 내용 | 근거의 종류 | 결과·숫자 | 실패하는 경우 | 출처 | 읽음 여부 |
|---|---|---|---|---|---|---|
| 쌓였을 때 생기는 일 | 검토 없이 진행한 것이 많으면 문제를 늦게 발견 | 권고 | 숫자 없음. Ship 위주 팀은 몇 주 뒤에야 알아채고 그때는 세부를 기억하기 어렵다고 경고 | — | Ship/Show/Ask(1절) | [읽음] |
| 사후 발견의 실제 속도 | 오픈소스 사후 검토 실측 | 측정 | 첫 지적 중앙값 1.9~4.0시간, 1주 뒤 발견은 2~3% | 숙련 검토자가 커밋 목록을 계속 지켜볼 때의 값. 혼자 여러 세션을 볼 때는 다를 수 있음 [추정] | Rigby 외(1절) | [읽음] |
| 승인 피로·도장 찍기 | 요청이 많으면 내용을 안 보고 승인 | 측정 | 권한 창 93% 승인(Anthropic). Meta는 속도 지표 옆에 "실제로 본 시간"을 보호 지표로 둠(결과 수치는 미공개) | — | auto mode 글(6절), Meta 글(2절) | [읽음] |
| 자동화 안주·편향 | 자동화가 대체로 맞으면 사람이 확인을 줄임 | 측정(문헌 검토) | 검색 요약: 초보·전문가 모두에게 나타나고 단순 연습으로는 없어지지 않음 | — | Parasuraman·Manzey 2010 https://pubmed.ncbi.nlm.nih.gov/21077562/ | [못 읽음] |
| 검토 칸 먼저 보기 | 새 일을 시작하기 전에 검토 대기 칸부터 비움. 검토에서 나온 문제는 최우선 | 권고(한 팀 사례) | 숫자 없음 | 상한이 없어 지켜지는지는 규범에 달림 | thinkinglabs(1절) | [읽음] |
| 대기 수 제한(WIP) | 진행 중인 일의 수를 낮게 유지 | 측정 | 검색 요약: 4년간 8,000건 넘는 작업 항목에서 진행 중인 일이 적을수록 소요가 짧음. 적정 상한을 보인 연구는 없음 | 한 회사 사례, 재현 필요 | ESEM 2018 https://www.sintef.no/en/publications/publication/1637884/ | [못 읽음] |
| 만료일과 다시 승인 | 예외 승인은 1년 뒤 만료, 한 달 전 알림, 만료일에 승인 절차를 다시 시작 | 권고(기관 규정, 보안 예외 관리) | 측정 없음 | 갱신하지 않았을 때의 처리는 페이지에 없음 | https://it.cornell.edu/security-exception/renewing-security-exception | [읽음] |
| 대체 표시로 기록 정직하게 | 바뀐 결정은 고치지 않고 새 기록으로 대체했다고 표시 | 권고 | 측정 없음 | — | Fowler ADR(2절) | [읽음] |
| AI 도입 뒤의 불안정 | DORA 2025 보고서 | 측정(설문) | 검색 요약: AI 도입이 전달 처리량은 높이지만 불안정도 높임 | 본문을 열지 못함(파일 크기 초과) | https://services.google.com/fh/files/misc/2025_state_of_ai_assisted_software_development.pdf | [못 읽음] |

## 요청 종류별로 맞는 방법

| 요청 종류(측정 비중) | 맞는 방법 | 근거와 주의 |
|---|---|---|
| 내용 고르기·"이것도 할까요?"(약 37%) | (가) 되돌릴 수 있으면 진행하고 가정으로 기록 = Show 등급·Type 2 결정. (나) 답에 따라 결과물이 달라지는 질문만 묻기(CONTRA 방식). (다) 일 시작 때 명세 인터뷰로 선택을 한 번에 받기. (라) 물을 때는 선택지·권장안·결과·되돌리는 법을 한 창에 | Anthropic 측정에서도 "접근법 고르기"가 에이전트가 멈추는 이유 1위(35%)로 이 비중과 비슷함. (가)는 권고이고 측정 근거는 사후 검토 연구가 가장 가까움. (나)의 질문 감소량은 확인 못 함. [추정] 가정이 쌓이면 7절의 부채가 됨 |
| push·PR·merge·commit 승인(약 23%) | 위험 등급으로 나눔: commit은 묻지 않음(Ship), push와 PR 만들기는 허용 규칙이나 자동 모드로 진행하고 알림(Show), merge만 사람(Ask). 승인 요청에 테스트 출력 등 증거를 붙임. 병합 전 자동 검토를 먼저 돌림 | 93% 승인 수치는 이런 창이 대부분 형식적임을 뜻함. 자동 모드 문서의 기본값(저장소 push 허용, 사람 승인 없는 병합 차단)과 같은 구분. 분류기는 지나친 행동의 17%를 놓쳤으므로 강제 push·운영 배포는 deny 규칙으로 [추정: 적용 범위] |
| "다음 단계는?"(약 10%) | 계획을 한 번 승인받고 남은 단계는 묻지 않고 진행. 끝낼 조건(통과·실패 검사)을 미리 정함 | plan mode와 Stop 훅은 제품 문서의 권고. 측정 근거 없음 |
| 로그인·키 준비 확인(약 10%) | 시작할 때 필요한 준비를 한 번에 요청하고, 기다리는 동안 무관한 부분 진행. 사용자가 "했다"고 답하게 하지 말고 에이전트가 확인 명령으로 직접 검사 [추정] | Anthropic 측정에서 자격 증명·접근 요청이 멈춤의 12%. 이 종류를 줄이는 방법을 직접 잰 연구는 찾지 못함 |
| 설계·명세 확인(약 9%) | Ask 등급으로 남기되 싸게 만듦: 결정 기록 양식(맥락·선택지·결과·확신 정도·다시 볼 조건), 한 기능의 결정을 한 번에. 구현 뒤에는 새 검토자가 명세와 대조 | 불완전한 지시가 성능을 낮춘다는 측정(Ambig-SWE)이 이 확인을 없애면 안 되는 이유. 명세 문서가 결함을 줄인다는 측정은 없음(Hill). 사람이 계획 결정의 70%를 내린다는 측정과 맞음 |

## 검색어

실제로 실행한 검색어(그대로):

1. Ship Show Ask branching strategy martinfowler.com
2. non-blocking continuous code review post-merge review case study
3. Modern Code Review: A Case Study at Google Sadowski change size review latency
4. LLM coding agent clarifying questions underspecified instructions benchmark interactive ambiguity software engineering
5. Anthropic measuring AI agent autonomy in practice Claude Code clarification interruptions auto-approve
6. Anthropic engineering Claude Code auto mode classifier permission prompts approval fatigue
7. Uber engineering blog uReview AI code review comments usefulness rate
8. Google research blog resolving code review comments with ML AutoCommenter acceptance
9. pull request size review time empirical study merge latency lines changed
10. Anthropic Code Review for Claude Code launch substantive review comments pull requests findings marked incorrect
11. Microsoft engineering blog AI-powered code review assistant pull request completion time improvement internal
12. DORA report AI adoption code review time pull request size delivery stability findings
13. spec-driven development AI coding agents empirical study rework clarification upfront specification
14. ClarifyGPT code generation ambiguous requirements clarifying questions consistency check paper
15. LLM agent when to ask for help cost of asking human selective escalation uncertainty calibration paper
16. Claude Code docs checkpointing rewind permissions allow rules plan mode
17. Anthropic engineering Claude Code sandboxing permission prompts reduction
18. DORA capabilities trunk-based development code review guidance synchronous review branches
19. Hintjens optimistic merging C4 collective code construction contract rationale
20. automation bias complacency human oversight of AI approvals rubber-stamping empirical review
21. AI generated pull requests review burden study agentic PRs acceptance rate review time empirical
22. pull request description quality effect on review time merge empirical study
23. Meta engineering blog improving code review time stacked diffs time in review experiment
24. Bezos shareholder letter Type 1 Type 2 decisions reversible two-way door
25. Kanban work in progress limits empirical evidence lead time queue aging study
26. GitHub Spec Kit spec-driven development blog specify plan tasks coding agent
27. METR SWE-bench passing pull requests maintainers would merge review study
28. AI code review tools independent evaluation recall missed bugs false positive rate study
29. architecture decision records Nygard status superseded review lightweight decision log
30. Apache commit-then-review review-then-commit lazy consensus Rigby peer review Apache server case study
31. security exception risk acceptance expiration date periodic re-review policy guidance
32. coding agent false completion claims overconfident "done" verification study agent self-report reliability
33. Peking University Microsoft coding agent work reports unsupported claims faithfulness preprint arXiv
34. OpenAI Codex approval modes sandbox docs auto review; GitHub Copilot coding agent draft pull request requires human approval docs
35. dora.dev State of AI-assisted Software Development report code review throughput instability small batches findings
36. human oversight of AI agents sampling audit after the fact instead of approving every action monitoring scalable oversight practice
