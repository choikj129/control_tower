"""시험 서버에 답할 순서를 넣거나 상태를 본다.

사용: python plan.py state | stop | <실험 이름>
"""
import json
import sys
import urllib.request

URL = "http://127.0.0.1:8791/control/"
A, D = {"do": "allow", "delay": 10}, {"do": "deny", "delay": 10}
W = ["월요일", "파란색", "세 번", "직접 쓴 답: 오전 7시 30분, 주말은 빼고", "두 번째 안"]
PLANS = {
    "clear": {"permission": [], "question": [], "wake": []},
    # 바깥에서만 답하기
    "permission5": {"permission": [A, D, A, D, A]},
    # 1분씩 5번, 그 뒤 15분 기다린 답 1번
    "wake5": {"wake": [{"text": t, "delay": 60} for t in W] + [{"text": "오래 기다린 답: 수요일", "delay": 900}]},
    # 앱에서 먼저 답하기
    "permission-hold": {"permission": [{"do": "hold"}] * 3},
    # 앱에서 먼저 답한 뒤 서버가 늦게 반대로 답한다
    "permission-late": {"permission": [{"do": "deny", "delay": 40}, {"do": "allow", "delay": 40}]},
    # 앞의 다섯은 서버가 답하고, 여섯째는 앱에서 답한 뒤 서버가 늦게 다르게 답하고, 일곱째는 앱에서만 답한다
    "question7": {"question": [{"pick": [2], "delay": 10}, {"pick": [3], "delay": 10}, {"pick": [1, 3], "delay": 10},
                               {"text": "직접 쓴 답: 고양이 두 마리", "delay": 10}, {"pick": [2], "delay": 10},
                               {"pick": [3], "delay": 40}, {"do": "hold"}]},
    # 마지막 실험: 다른 길(PreToolUse)로 질문 2번, 이어서 30초씩 깨우기 5번
    "final": {"question": [{"pick": [2], "delay": 15}] * 2, "wake": [{"text": t, "delay": 30} for t in W]},
    # 웹에서 답하기를 만들기 전 시험 1: 네 번 모두 앱에서 답한다. 연결 끝내기 2번, 서버 멈춤, 서버 꺼짐
    # 멈춘 90초 안에 넷째 창까지 답하면 넷째 창에서는 서버가 꺼지지 않는다(실제로 그랬다). 그래서 꺼짐은 시험 2 끝에도 있다
    "web-faults": {"question": [{"do": "release"}, {"do": "release"}, {"do": "freeze", "delay": 90}, {"do": "die"}]},
    # 시험 2: 40분 기다린 답, 한 창에 질문 셋(하나, 여러 개, 직접 쓰기), 창이 떠 있을 때 서버 꺼짐(앱에서 답한다)
    "web-long": {"question": [{"pick": [2], "delay": 2400}, {"answers": [[2], [1, 3], "직접 쓴 답: 토요일은 빼고"], "delay": 15},
                              {"do": "die"}]},
    # 명령줄 점검
    "smoke-permission": {"permission": [{"do": "allow", "delay": 2}, {"do": "deny", "delay": 2}]},
}


def call(path, body=None):
    data = None if body is None else json.dumps(body).encode("utf-8")
    req = urllib.request.Request(URL + path, data=data, headers={"Content-Type": "application/json"})
    with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(req, timeout=5) as r:
        print(r.read().decode("utf-8"))


if __name__ == "__main__":
    name = sys.argv[1] if len(sys.argv) == 2 else ""
    if name == "state":
        call("state")
    elif name == "stop":
        call("stop", {})
    elif name in PLANS:
        call("plan", {**PLANS["clear"], **PLANS[name]})
    else:
        sys.exit(__doc__ + "실험 이름: " + ", ".join(PLANS))
