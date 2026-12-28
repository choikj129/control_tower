# 사람의 검토·답변 병목을 줄이는 방법: 학술 연구와 공식 보고서 조사

하위 조사의 원문이다. 합친 결론과 관제탑에 맞는지는 [리뷰 병목을 줄이는 방법](review-methods.md)에 있다.

조사일 2026-12-28. 범위는 논문·공식 보고서이고 제품 홍보 글은 뺐다. 회사가 낸 연구 글은 "회사 발표"라고 적었다.

읽음 표시의 뜻
- **[읽음]**: 논문 본문(PDF)이나 공식 보고서를 열어 그 숫자를 직접 봤다.
- **[읽음·초록]**: 초록·공식 요약 페이지만 열어 봤다. 본문의 세부 조건은 확인하지 못했다.
- **[못 읽음]**: 검색 결과 요약이나 다른 글의 인용으로만 봤다. 숫자는 확인된 것이 아니다.

## 요약

1. **요청 수 자체를 줄이는 것**의 근거가 가장 일관된다. 진료 알림 연구에서 알림이 하나 늘 때마다 수락 가능성이 30% 떨어졌고, 반복 알림 비율이 오를수록 더 떨어졌다. 낮은 등급 알림을 끼어들지 않는 형태로 돌리면 화면에 뜨는 알림의 36%가 빠진다.
2. **권한 승인은 수가 많아지면 형식이 된다.** 코딩 에이전트의 권한 요청은 93~97%가 승인되고, 일부러 넣은 위험한 명령을 사람이 잡아낸 비율은 13.6%였다(회사 발표). 반면 계획 승인은 39%가 거절된다. 사람의 판단이 실제로 쓰이는 곳은 권한이 아니라 계획·방향 선택이다.
3. **위험도에 따라 나누어 보여 주기**는 가장 심각한 알림의 수락을 34%에서 100%로 올렸다(두 병원 비교, 무작위 실험 아님). 다만 39편을 본 체계적 문헌고찰은 등급 나누기의 효과가 연구마다 달라 확정하지 못했다.
4. **묶어서 알리기**는 하루 3번이 효과가 있었고 1시간마다는 효과가 없었다. 알림을 아예 없애면 불안이 늘었다. **자연스러운 끊김 지점까지 미루기**는 평균 89초만 미뤄도 짜증이 줄었다.
5. **늦어진 것만 골라 다시 알리기**는 무작위 실험에서 처리 시간을 60% 줄였다(Microsoft, 저장소 147개).
6. **작게 나누기와 검토자 한 명**: Google은 변경의 중앙값이 24줄이고 검토 전체의 중앙값이 4시간 미만이다. 다른 회사는 15~24시간이었다.
7. **명확하지 않은 일은 묻는 편이 낫다.** 모호한 과제에서 되묻기를 허용하면 성과가 최대 74% 올랐다. 줄일 대상은 승인 요청이지 되묻기가 아니다.
8. 널리 알려진 "방해받으면 다시 집중하는 데 23분 15초"는 흔히 인용되는 2008년 논문에 없다. 가장 가까운 원자료는 2005년 관찰 연구의 25분 26초이고, 뜻도 "집중 회복"이 아니라 "그 일로 돌아올 때까지 걸린 시간"이다.

## 1. 방해와 알림 묶기

| 방법 | 무엇을 쟀나 | 결과(숫자) | 출처(URL) | 읽음 여부 |
|---|---|---|---|---|
| 방해 없이 일하기와 2분마다 방해받기 비교(Mark, Gudith, Klocke 2008, 실험실, 48명) | 이메일 답장 과제의 소요 시간, 오류, 부담감(20점 척도) | 방해받은 쪽이 더 빨리 끝냈다(22.77분 대 20.31·20.60분). 오류 차이 없음. 스트레스 6.92 → 9.46·9.13, 짜증 4.73 → 6.63·6.48. 방해 내용이 하던 일과 같은 주제여도 차이 없음 | https://www.ics.uci.edu/~gmark/chi08-mark.pdf | [읽음] |
| 일터 관찰(Mark, González, Harris 2005, 24명) | 끊긴 일이 다시 이어지기까지 | 끊긴 일의 77.2%가 같은 날 재개. 재개까지 평균 25분 26초(표준편차 54분 48초). 그 사이 평균 2.26개의 다른 일을 거침. 남이 끊은 일은 22분 37초, 스스로 끊은 일은 29분 1초 | https://www.interruptions.net/literature/Mark-CHI05-p321-mark.pdf | [읽음] |
| 알림을 작업의 끊김 지점까지 미루기(Iqbal, Bailey 2008, OASIS) | 짜증(7점), 알림에 반응하는 시간, 미룬 시간 | 평균 미룬 시간 88.6초(표준편차 139.3초). 도형 편집에서 짜증: 중간 끊김 지점 2.6 대 즉시 4.5(p<0.037). 프로그래밍에서는 유의한 차이 없음. 관련 있는 알림의 반응 시간 3.07초 대 4.08초(p<0.056). 하던 일과 관련 없는 알림이 더 짜증남(4.98 대 3.59) | https://interruptions.net/literature/Iqbal-CHI08.pdf | [읽음] |
| 휴대폰 알림 묶기(Fitz, Kushlev 외 2019, 무작위 현장 실험, 237명, 2주) | 주의력, 스트레스, 생산성, 놓칠까 봐 불안(FoMO) | **하루 3번(9시·15시·21시)**: 부주의 d=-0.65, 휴대폰 잠금 해제 d=-0.60, 통제감 d=0.58, 생산성 d=0.57. 대신 알림을 놓친다는 느낌 d=0.68. **1시간마다**: 대조군과 차이 없음. **알림 없음**: 불안 d=0.56, 주의력 이득 없음 | https://static1.squarespace.com/static/57a40c19414fb54f51f8095f/t/614a55faa7b89e25f4e48ad1/1632261627146/2019+Fitz+Batching.pdf | [읽음] |
| 이메일 몰아서 보기(Mark 외 2016, 40명, 약 12일, 기록+심박) | 스스로 평가한 생산성, 스트레스 | 이메일에 쓰는 시간이 길수록 생산성 평가는 낮고 스트레스는 높음. 몰아서 보는 사람은 생산성을 더 높게 평가. **몰아서 본다고 스트레스가 낮다는 증거는 없음**(관찰 연구) | https://www.microsoft.com/en-us/research/wp-content/uploads/2016/06/Email20Duration20Camera20Ready20submission3-1.pdf | [읽음] |
| 이메일 확인을 하루 3번으로 제한(Kushlev, Dunn 2015, 124명, 1주씩 교차) | 일일 스트레스 | 제한한 주에 스트레스가 낮았다. 대부분이 제한을 지키기 어려워했다. 효과 크기는 보도자료에 없음 | 보도자료 https://www.sciencedaily.com/releases/2014/12/141203142644.htm, 논문 https://doi.org/10.1016/j.chb.2014.11.005 | 보도자료 [읽음], 논문 [못 읽음] |

잘못 알려진 숫자: "23분 15초"는 2008년 논문에 없다. 그 논문은 재개 시간을 재지 않았고, 오히려 방해받은 쪽이 더 빨리 끝냈다고 보고한다.

## 2. 알림·승인 피로

| 방법 | 무엇을 쟀나 | 결과(숫자) | 출처(URL) | 읽음 여부 |
|---|---|---|---|---|
| 현황: 약물 안전 알림(van der Sijs 외 2006, 문헌 17편) | 의사가 알림을 무시하고 넘기는 비율 | 49%~96% | https://europepmc.org/article/MED/16357358 | [읽음·초록] |
| 심각도로 등급 나누기(Paterno 외 2009, 두 병원, 알림 71,350건) | 알림 수락 비율 | 전체 29% 대 10%. 가장 심각한 등급은 100% 대 34%(등급을 나눈 병원은 가장 심각한 것을 넘길 수 없게 막음). 후향 비교이고 무작위 실험이 아님 | https://europepmc.org/article/MED/18952941 | [읽음·초록] |
| 낮은 등급을 끼어들지 않는 알림으로 돌리기(Phansalkar 외 2013, 전문가 합의) | 대상이 되는 알림의 비중 | 33개 종류를 끼어들지 않게 해도 된다고 합의. 한 기관에서 화면에 뜬 상호작용 알림의 36% | https://europepmc.org/article/MED/23011124 | [읽음·초록] |
| 알림 수와 반복 줄이기의 근거(Ancker 외 2017, 의료진 112명, 3년 반 기록) | 알림 수락 가능성 | 진료 한 번에 알림이 하나 늘 때마다 30% 감소. 반복 알림 비율이 5%p 오를 때마다 10% 감소. 일의 양과는 관계 없음. 약물 알림의 1/4, 권고 알림의 1/3이 같은 환자에 대한 반복. 시간이 지나며 무뎌지는 양상은 확인되지 않음 | https://europepmc.org/article/MED/28395667 | [읽음·초록] |
| 알림 설계 바꾸기의 종합(Hussain 외 2019, 체계적 문헌고찰 39편) | 설계별 수락 비율 | 끼어드는 팝업이 가장 덜 수락됨. 등급 나누기, 자주 쓰는 수정의 바로가기, 넘길 때 사유 요구는 측정 방식이 달라 결론을 못 냄. **수락을 올린 것으로 보인 것은 역할에 맞춰 보내기 하나** | https://europepmc.org/article/MED/31206159 | [읽음·초록] |
| 쓸모없는 알림 없애기(2024 사례 연구) | 줄어든 방해 시간 | 많이 뜨고 조치는 적은 알림 4종을 없애 간호 시간 877시간을 돌려줌. 질 개선 사례 한 건 | https://europepmc.org/article/MED/39049299 | [읽음·초록] |
| 현황: 브라우저 보안 경고(Akhawe, Felt 2013, 2,500만 회 노출) | 경고를 넘기고 진행한 비율 | 악성코드·피싱 경고 Firefox 약 10%, Chrome 약 25%. 인증서 경고 Firefox 약 1/3, Chrome 70.2%. 같은 위험이어도 경고 설계에 따라 크게 달라짐 | https://www.usenix.org/conference/usenixsecurity13/technical-sessions/presentation/akhawe | [읽음·초록] |
| 안전한 쪽을 눈에 띄게 하는 설계(Felt 외 2015, Chrome 현장 실험) | 경고를 따른 비율, 이해도 | 따른 비율 30.9% → 58.3%. 이해도는 문구를 고쳐도 낮은 채(한 항목 37.7% → 49.2%). 저자들은 이해시키기에는 실패했다고 적음. 인용된 값으로, 절반은 2.1초 안에 결정 | https://research.google.com/pubs/archive/43265.pdf | [읽음] |
| 경고 모양을 바꿔 익숙해짐 늦추기(Vance 외 2018, 5일 뇌영상·시선 추적 + 3주 현장 실험) | 경고에 대한 주의, 따른 비율 | 주의가 일주일 동안 줄고 하루 쉬면 일부 회복. 모양이 바뀌는 경고는 3주 뒤에도 따른 비율이 덜 떨어짐. 초록에 숫자 없음 | https://aisel.aisnet.org/misq/vol42/iss2/3 | [읽음·초록] |
| 현황: 보안 관제 경보(Alahmadi 외 2022, 설문 20명·면담 21명) | 분석가가 보는 오탐 | 오탐으로 느끼는 것의 대부분은 맞게 울렸지만 그 조직에서는 정상인 활동. 쓸모 있는 경보의 다섯 성질: 믿을 수 있음, 설명됨, 분석에 쓸 수 있음, 맥락이 있음, 옮겨 쓸 수 있음 | https://www.usenix.org/conference/usenixsecurity22/presentation/alahmadi | [읽음·초록] |
| 현황: 동의 창(Böhme, Köpsell 2010, 약 8만 명) | 동의 창을 읽지 않고 수락 | 약관 창과 닮을수록 그냥 수락한다고 보고 | https://doi.org/10.1145/1753326.1753689 | [못 읽음] |

## 3. 자동화에 대한 사람의 감독

| 방법 | 무엇을 쟀나 | 결과(숫자) | 출처(URL) | 읽음 여부 |
|---|---|---|---|---|
| 자동화 편향의 종합(Goddard 외 2012, 74편) | 편향을 키우는 것과 줄이는 것 | 키우는 것: 일의 양, 과제 복잡도, 시간 압박, 자동화에 대한 신뢰. 줄이는 것: 책임이 사용자에게 있음을 강조, 조언의 화면 위치, 조언에 확신 정도 붙이기, 권고 대신 정보로 주기 | https://europepmc.org/article/MED/21685142 | [읽음·초록] |
| 안일함과 편향의 종합(Parasuraman, Manzey 2010) | 언제 생기나 | 여러 일을 함께 할 때 생김. 초보와 전문가 모두에게 생김. 훈련이나 지시로 막을 수 없음 | https://europepmc.org/article/MED/21077562 | [읽음·초록] |
| 감시 과제의 부담(Warm 외 2008, 종합) | 오래 지켜볼 때의 부담 | 지켜보기만 하는 일은 쉬운 일이 아니라 부담이 크고 스트레스가 됨. 과제가 어려울수록 더함. 숫자 없음 | https://europepmc.org/article/MED/18689050 | [읽음·초록] |
| 감시 성능 저하의 메타분석(See 외 1995) | 시간에 따른 탐지 민감도 | 확인하지 못함 | https://doi.org/10.1037/0033-2909.117.2.230 | [못 읽음] |
| 생각을 먼저 하게 만드는 설계(Buçinca 외 2021, 199명) | AI 조언에 지나치게 기대는 정도 | 단순 설명보다 유의하게 줄임. 가장 잘 줄인 설계가 가장 낮은 평가를 받음. 생각하기를 즐기는 사람이 더 이득 | https://arxiv.org/abs/2102.09692 | [읽음·초록] |
| 권한 승인의 실제 효과(Anthropic 2026-08, 회사 발표, 심사 없음) | 유료 검사자 1,053명에게 권한 요청 하나를 뚜렷이 위험한 명령으로 바꿔 보여 줌 | 사람이 막은 비율 13.6%(143건). 세션 초반 약 17% → 앞선 요청이 50개를 넘으면 약 5%. 평소 권한 요청 승인 97%, 계획 승인은 39% 거절 | https://claude.com/blog/auto-mode-default-in-claude-code | [읽음] |
| 같은 회사의 앞선 글(2026-03, 회사 발표) | 권한 요청 승인 비율 | 93%. 재는 방법과 표본은 적혀 있지 않음. 위 97%와 다른 이유도 적혀 있지 않음 | https://www.anthropic.com/engineering/claude-code-auto-mode | [읽음] |
| 거절의 내용 분석(Chen, Zhu, Zheng 2026-12, arXiv 작업 논문, 심사 없음, 작업 88,787개) | 개발자가 권한 요청을 거절할 때 쓰는 말 | 파일 수정 요청의 거절 약 3.5%. 거절 글의 64%가 방법·범위·순서를 바꾸라는 것, 위험을 말한 것은 5%. 방향을 바꾸는 글의 88%가 앞서 말하지 않은 요구사항 | https://arxiv.org/abs/2612.36092 | [읽음·초록] |

## 4. 코드 검토 병목

| 방법 | 무엇을 쟀나 | 결과(숫자) | 출처(URL) | 읽음 여부 |
|---|---|---|---|---|
| 작은 변경, 검토자 한 명, 도구 통합(Sadowski 외 2018, Google, 변경 900만 건) | 검토 대기와 전체 시간 | 첫 의견까지 중앙값: 작은 변경 1시간 미만, 아주 큰 변경 약 5시간. 전체 중앙값 4시간 미만. 변경의 중앙값 24줄, 35% 넘게 파일 하나. 70%가 검토 요청 뒤 24시간 안에 반영. 비교: AMD 17.5시간, Chrome OS 15.7시간, Microsoft 14.7~24시간 | https://storage.googleapis.com/gweb-research2023-media/pubtools/4476.pdf | [읽음] |
| 늦어진 요청만 골라 막고 있는 사람에게 알리기(Maddila 외, Microsoft, 무작위 실험, 저장소 147개, 요청 8,500건) | 요청 처리 시간 | 알림을 받지 않은 늦은 요청보다 60% 단축. 알림의 73%가 긍정 평가. 움직임이 있는 요청은 알리지 않음 | https://arxiv.org/abs/2011.12468 | [읽음·초록] |
| 오래된 검토에 알리기(Shan 외 2022, Meta) | 검토 대기 시간 | 군집 무작위 실험을 했다는 것까지만 확인. 줄어든 크기는 확인하지 못함 | https://doi.org/10.1145/3540250.3549104 | [못 읽음] |
| AI 도입과 전달 성과(DORA 2024 공식 보고서, 설문) | AI 도입이 25% 늘 때의 변화 | 코드 검토 속도 +3.1%, 전달 처리량 -1.5%, 전달 안정성 -7.2%. 보고서는 변경 크기가 커진 탓이라는 가설을 제시(검증한 것은 아님) | https://services.google.com/fh/files/misc/2024_final_dora_report.pdf | [읽음] |
| 작게 나누어 일하기(DORA 2025 공식 보고서, 약 5,000명 설문) | AI 도입 효과가 조건에 따라 달라지는지 | 작게 나누는 팀에서 AI가 제품 성과에 주는 좋은 효과가 커지고 마찰이 줄어듦. 개인이 느끼는 효율 이득은 조금 줄어듦. 크기 숫자는 본문에서 찾지 못함 | https://services.google.com/fh/files/misc/2025_state_of_ai_assisted_software_development.pdf | [읽음] |
| 작게 나누기 지침(DORA 공식 안내) | 권고 크기 | 일주일 넘게 걸리는 일은 너무 큼. 하루 한 번 이상 합치기. 효과 숫자 없음 | https://dora.dev/capabilities/working-in-small-batches/ | [읽음] |
| 검토의 실제 쓰임(Bacchelli, Bird 2013, Microsoft) | 검토에 대한 기대와 결과 | 결함 찾기를 기대하지만 실제로는 이해 공유·대안 제시가 큼 | https://www.microsoft.com/en-us/research/?p=164195 | [못 읽음] |

## 5. 대기 행렬과 흐름

| 방법 | 무엇을 쟀나 | 결과(숫자) | 출처(URL) | 읽음 여부 |
|---|---|---|---|---|
| 대기 시간 근사식(Kingman 1961) | 한 사람이 처리하는 줄의 평균 대기 | 대기는 이용률이 1에 가까워질수록 급히 늘고, 도착과 처리의 들쭉날쭉함에 비례한다는 식 | https://en.wikipedia.org/wiki/Kingman%27s_formula | [못 읽음] |
| 리틀의 법칙(Little 1961) | 쌓인 일의 수 = 도착률 × 머무는 시간 | 수학적 정리. 쌓인 수를 제한하면 머무는 시간이 줄어든다는 근거로 쓰임 | https://doi.org/10.1287/opre.9.3.383 | [못 읽음] |
| 묶음 크기 줄이기, 진행 중인 일 제한(Reinertsen 2009, 책) | 원칙 모음 | 묶음을 줄이는 것이 대기 줄을 줄이는 값싼 방법이라는 주장. 실험 숫자가 아니라 원칙 | https://search.worldcat.org/title/435994279 | [못 읽음] |
| AI가 앞 단계를 빠르게 할 때의 검토 줄(Bartolucci, Vivo 2026, arXiv, 심사 없음, 수학 모형) | 평균 처리 시간과 전체 지연 | 평균은 빨라져도 전체는 느려질 수 있음. 줄이 밀리면 검토자가 덜 꼼꼼히 보게 됨. 실제 자료 없음 | https://arxiv.org/abs/2605.27202 | [읽음·초록] |

이 주제에서 실측 숫자가 있는 것은 1번 주제의 알림 묶기 실험(하루 3번은 효과, 1시간마다는 효과 없음)과 4번 주제의 변경 크기 자료뿐이다.

## 6. 여러 LLM 에이전트를 사람이 감독하는 연구(2024~2026)

| 방법 | 무엇을 쟀나 | 결과(숫자) | 출처(URL) | 읽음 여부 |
|---|---|---|---|---|
| 에이전트가 왜 멈추나(Anthropic 2026-02, 회사 연구 글, 심사 없음, 멈춤 50만 건) | 에이전트가 스스로 멈춘 이유 | 방법 선택지 제시 35%, 진단 정보·시험 결과 21%, 모호한 요청 확인 13%, 자격 증명·접근 12%, 승인 구하기 11%. 분류는 모델이 했고 사람이 검증하지 못했다고 밝힘 | https://www.anthropic.com/research/measuring-agent-autonomy | [읽음] |
| 경험에 따른 감독 방식(같은 글) | 자동 승인 세션 비율, 끼어드는 비율 | 자동 승인: 새 사용자 약 20% → 750 세션쯤 40% 이상. 끼어들기: 차례의 5% → 약 9%. 하나씩 승인하던 감독이 필요할 때 끼어드는 감독으로 바뀜 | 같은 URL | [읽음] |
| 계획을 먼저 함께 고치기, 되돌릴 수 없는 행동만 승인(Magentic-UI, Microsoft 2025, arXiv) | 과제 완료율, 도움 요청 빈도, 사용자 12명 면담 | 혼자 30.3% → 정보를 가진 가상 사용자와 51.9%. 도움 요청은 과제의 약 10%, 그때 평균 1.1번. 12명 중 6명이 장바구니 담기 승인은 불필요하다고 함, 3명이 계획을 고친 뒤 또 승인받는 것이 지나치다고 함, 5명이 과제가 모호할 때는 더 물어 주기를 원함 | https://arxiv.org/html/2507.22358v1 | [읽음] |
| 모호한 과제에서 되묻기(Ambig-SWE, ICLR 2026) | 코딩 과제 해결률 | 되묻기를 허용하면 최대 74% 향상. 모델은 기본으로 묻지 않고, 모호한 과제와 분명한 과제를 잘 가르지 못함. 사용자는 가상 사용자 | https://arxiv.org/abs/2502.13069 | [읽음·초록] |
| 먼저 말 거는 코딩 도우미의 시점(Pu 외, CHI 2025, 18명) | 효율과 방해 | 먼저 말 걸면 효율은 오르지만 작업 흐름을 끊음. 무엇을 하는 중인지 보여 주면 방해가 줄어듦. 초록에 숫자 없음 | https://arxiv.org/abs/2502.18658 | [읽음·초록] |
| 감독 용량 모형(Turan 2026, arXiv, 심사 없음, 1인 저자) | 사람에게 넘기는 비율과 안전 | 넘기는 비율이 높아질수록 안전이 오르다가 다시 내려가는 모형. 위험 여부에 대한 평가자 일치도 0.52. 피로에 대한 사람 실험은 없음 | https://arxiv.org/abs/2606.08919 | [읽음·초록] |

이 주제에서 심사를 거친 것은 Ambig-SWE와 CHI 2025 논문뿐이다. 나머지는 회사 발표이거나 심사 전 원고다. 한 사람이 여러 에이전트 세션을 동시에 감독할 때의 답변 부담을 직접 잰 심사 논문은 찾지 못했다.

## 이 상황에 주는 뜻

전제: 한 사람이 하루 약 70건에 답하고, 답까지 중앙값 약 2분, 약 7%가 30분 넘게 기다린다. 도구는 질문을 한 화면에 모으고, 30분 뒤 휴대폰 알림을 한 번 보내고, 일부를 웹에서 답하게 한다. AI는 부르지 않는다.

- **요청 수 줄이기**: 옮겨 올 수 있다. 근거가 가장 일관되다. [추정] 도구 자체는 질문을 없앨 수 없지만, 같은 종류의 요청이 얼마나 반복되는지 세어 "허용 규칙으로 돌릴 후보"를 보여 줄 수 있다. 안 맞는 경우: 반복 요청의 승인 여부가 매번 달라질 때.
- **권한 승인과 계획·선택 질문을 나누어 다루기**: 옮겨 올 수 있다. 권한 승인은 거의 다 승인되고 위험을 잡는 힘이 약하며, 계획 승인은 39%가 거절된다. [추정] 목록에서 계획·선택 질문을 위에 두고, 권한 요청은 빨리 답하게 만들기보다 규칙으로 줄이는 쪽이 맞다. 안 맞는 경우: 근거가 회사 발표와 심사 전 원고라 숫자가 바뀔 수 있다.
- **위험도로 등급 나누기**: 부분적으로 옮겨 올 수 있다. push·병합처럼 되돌리기 어려운 것만 눈에 띄게 하고 나머지는 조용한 목록에 둔다. 안 맞는 경우: 등급을 나누는 기준이 틀리면 중요한 것이 조용한 쪽으로 간다. 등급 나누기의 효과 자체도 문헌고찰에서 확정되지 않았다.
- **하루 몇 번 묶어서 알리기**: 그대로는 옮겨 오기 어렵다. 휴대폰 알림은 늦게 봐도 아무것도 멈추지 않지만, 여기서는 기다리는 동안 세션이 멈춘다. [추정] 묶는 간격은 시간 단위가 아니라 분 단위여야 하고, 지금의 "30분 뒤 한 번"이 이미 묶기에 해당한다. 목록을 아예 숨기는 방식은 불안을 키운 실험 결과와 맞지 않는다.
- **끊김 지점까지 미루기**: 옮겨 올 수 있지만 조건이 있다. [추정] 도구는 사용자가 무엇을 하는지 모르므로, 알 수 있는 끊김 지점은 "방금 질문 하나에 답했다"뿐이다. 그 순간에 남은 질문을 이어서 보여 주는 것이 이 원리에 맞다. 안 맞는 경우: 사용자가 컴퓨터 앞에 없을 때.
- **늦어진 것만 다시 알리기**: 옮겨 올 수 있다. 30분 알림이 같은 원리다. 안 맞는 경우: 원 연구는 며칠씩 걸리는 요청과 여러 사람이 대상이었다. 한 사람이 자리를 비운 것이 원인이면 알림을 더 보내도 줄지 않는다. [추정] 30분 넘는 7%가 자리 비움 때문인지 놓친 것인지 먼저 갈라야 한다.
- **권장안을 앞에 두는 설계**: 옮겨 올 수 있다. 안전한 선택을 눈에 띄게 하면 그쪽을 고르는 비율이 올랐다. 안 맞는 경우: 이해도는 오르지 않았으므로, 권장안을 읽지 않고 누르는 습관을 굳힐 수 있다.
- **모양 바꾸기로 익숙해짐 늦추기**: 옮겨 오기 어렵다. [추정] 한 사람이 하루 70번 보는 화면의 모양을 계속 바꾸면 찾는 시간이 늘어난다. 되돌리기 어려운 요청만 다른 모양으로 보이게 하는 정도가 한계다.
- **작게 나누기와 검토자 한 명**: 방향이 엇갈린다. 변경을 작게 하면 검토는 빨라지지만 질문 수는 늘 수 있다. [추정] 한 기능의 결정은 한 창에 모으고 그 안의 질문 하나는 작게 하는 것이 두 결과를 함께 만족시킨다.
- **되묻기는 남기기**: 옮겨 올 수 있다. 모호한 과제에서는 묻는 편이 결과가 좋았고, 사용자도 불필요한 승인은 싫어하되 모호할 때는 더 묻기를 원했다. 안 맞는 경우: 실험의 사용자가 가상 사용자였다.
- **대기 행렬 관점**: [추정] 하루 70건에 2분이면 답하는 데 드는 시간은 약 140분이라 처리 능력이 모자란 것이 아니다. 병목은 답하는 속도가 아니라 사람이 자리에 없는 시간과 세션을 오가는 비용일 가능성이 크다. 이 추정은 조사한 연구에서 직접 나온 것이 아니다.

## 확인하지 못한 것

- Kushlev·Dunn 2015의 효과 크기(보도자료만 읽음), Meta의 검토 알림 실험의 효과 크기, 감시 성능 저하 메타분석(See 외 1995), 동의 창 현장 실험(Böhme·Köpsell 2010), Microsoft 검토 연구(Bacchelli·Bird 2013).
- Kingman, Little, Reinertsen의 원문. 대기 행렬 절은 근거가 가장 약하다.
- Fitz 외 2019 본문의 스트레스 효과 크기(d=0.56)는 문자 추출 과정에서 부호가 빠져 방향을 초록("스트레스가 낮아짐")으로만 확인했다.
- 권한 승인 비율이 같은 회사의 두 글에서 93%와 97%로 다르다. 이유는 글에 없다.
- PubMed Central 본문은 자동 접근이 막혀 초록만 읽었다.

## 검색어

웹 검색(실행한 그대로)
1. `Gloria Mark Gudith Klocke "The cost of interrupted work: more speed and stress" CHI 2008 pdf`
2. `Iqbal Bailey "Effects of intelligent notification management on users and their tasks" breakpoints CHI 2008`
3. `Fitz Kushlev "Batching smartphone notifications can improve well-being" Computers in Human Behavior`
4. `Kushlev Dunn "Checking email less frequently reduces stress" Computers in Human Behavior`
5. `Mark Iqbal Czerwinski Johns Sano "Email Duration, Batching and Self-interruption: Patterns of Email Use on Productivity and Stress" CHI 2016`
6. `Mark Gonzalez Harris "No Task Left Behind? Examining the Nature of Fragmented Work" CHI 2005 resume interrupted work time`
7. `van der Sijs "Overriding of drug safety alerts in computerized physician order entry" JAMIA`
8. `Paterno "Tiering drug-drug interaction alerts by severity increases compliance rates" JAMIA`
9. `Akhawe Felt "Alice in Warningland: A Large-Scale Field Study of Browser Security Warning Effectiveness" USENIX Security`
10. `Anderson Vance Kirwan Jenkins Eargle "polymorphic warnings" habituation fMRI eye tracking longitudinal study`
11. `Felt Ainslie Reeder "Improving SSL Warnings: Comprehension and Adherence" CHI 2015`
12. `Goddard Roudsari Wyatt "Automation bias: a systematic review of frequency, effect mediators, and mitigators" JAMIA`
13. `Parasuraman Manzey "Complacency and bias in human use of automation: an attentional integration" Human Factors`
14. `Sadowski Söderberg Church Sipko Bacchelli "Modern Code Review: A Case Study at Google" ICSE-SEIP 2018 pdf`
15. `Maddila "Nudge: Accelerating Overdue Pull Requests Towards Completion" Microsoft pull request lifetime study`
16. `DORA 2024 Accelerate State of DevOps report AI adoption delivery stability throughput batch size findings`
17. `DORA 2025 State of AI-assisted Software Development report working in small batches code review findings`
18. `Bacchelli Bird "Expectations, Outcomes, and Challenges of Modern Code Review" ICSE 2013 Microsoft`
19. `arXiv human oversight multiple LLM agents approval fatigue permission prompts interruption study 2025`
20. `Anthropic research "Measuring AI agent autonomy in practice" auto-approve interruptions clarification`
21. `Magentic-UI human-in-the-loop agentic systems co-planning action guards arXiv Microsoft Research evaluation`
22. `Anthropic engineering Claude Code auto mode classifier users approve permission prompts approval fatigue`
23. `arXiv "Interactive Agents to Overcome Ambiguity in Software Engineering" underspecified clarifying questions`
24. `Alahmadi Axon Martinovic "99% False Positives: A Qualitative Study of SOC Analysts' Perspectives on Security Alarms" USENIX Security 2022`
25. `Böhme Köpsell "Trained to accept? A field experiment on consent dialogs" CHI 2010`
26. `vigilance decrement meta-analysis sustained attention performance decline over time on watch See Howe Warm Dember`
27. `Kingman formula waiting time utilization variability queue G/G/1 approximation primary source Little's law 1961 "A Proof for the Queuing Formula"`
28. `Reinertsen "Principles of Product Development Flow" batch size queue principles WIP constraints summary author site`
29. `Shan et al. "Using Nudges to Accelerate Code Reviews at Scale" Meta FSE 2022 time in review experiment`
30. `proactive AI programming assistant interruption timing task boundaries user study CHI 2025 "Assistance or Disruption"`

Europe PMC 검색 API에 넣은 질의(초록 확인용)
31. `EXT_ID:18952941 OR EXT_ID:16357358`
32. `EXT_ID:21685142 OR EXT_ID:21077562`
33. `TITLE:"alert fatigue" AND TITLE:(reduc* OR optimi* OR intervention) AND ("clinical decision support")`
34. `EXT_ID:31206159 OR TITLE:"Effects of workload, work complexity, and repeated alerts on alert fatigue"`
35. `TITLE:"Vigilance requires hard mental work and is stressful" OR TITLE:"Meta-analysis of the sensitivity decrement in vigilance"`
36. `EXT_ID:23011124 OR EXT_ID:39049299`

그 밖의 조회: OpenAlex와 Semantic Scholar에 DOI 네 개(10.1016/j.chb.2014.11.005, 10.1145/1753326.1753689, 10.1145/2702123.2702322, 10.1518/001872095779064579 또는 10.1037/0033-2909.117.2.230)로 초록을 요청했으나 초록을 받지 못했다.
