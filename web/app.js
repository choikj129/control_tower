// 관제탑 화면. 모양은 docs/design/screen.md와 mockup.html을 따른다.
// 세션에서 온 글은 모두 글자 그대로만 넣는다(textContent). HTML로 바꾸는 것은 아래의 고정된 그림뿐이다.
"use strict";
const LOGOS = [
  "<path d='M20 5v38A19 19 0 0 1 20 5zM28 5v38A19 19 0 0 0 28 5z'/><path d='M14 20h20v8H14z'/>",
  "<path d='M5 5h38a19 19 0 0 1-38 0zM5 43a19 19 0 0 1 38 0z'/>",
  "<path d='M4 26h40a20 18 0 0 1-40 0z'/><path d='M22.500 22A17 17 0 0 0 5.500 5 17 17 0 0 0 22.500 22zM25.500 22a17 17 0 0 1 17-17 17 17 0 0 1-17 17z'/>",
  "<circle cx='24' cy='24' r='20'/><g fill='var(--k,var(--t))' stroke='var(--k,var(--t))' stroke-width='2.6' stroke-linejoin='round'><path d='M24.00 15.50L31.36 19.75L31.36 28.25L24.00 32.50L16.64 28.25L16.64 19.75z'/><path d='M24.00 15.50l19.05 -11.00'/><path d='M31.36 19.75l19.05 11.00'/><path d='M31.36 28.25l0.00 22.00'/><path d='M24.00 32.50l-19.05 11.00'/><path d='M16.64 28.25l-19.05 -11.00'/><path d='M16.64 19.75l0.00 -22.00'/></g>",
  "<path d='M3 45a13 13 0 0 1 26 0z'/><path d='M19 29a13 13 0 0 1 26 0z'/><circle cx='32' cy='8.500' r='5.500'/>",
  "<path d='M21 8v19h19A19 19 0 1 1 21 8z'/><path d='M27 4a17 17 0 0 1 17 17H27z'/>",
  "<path d='M24 4a20 20 0 0 1 0 40z'/><path d='M20 12a12 12 0 0 0 0 24z'/>",
  "<g transform='rotate(0 24 24)'><path d='M23 23h-9A10.500 10.500 0 0 1 3.500 12.500v-9h9A10.500 10.500 0 0 1 23 14z'/></g><g transform='rotate(90 24 24)'><path d='M23 23h-9A10.500 10.500 0 0 1 3.500 12.500v-9h9A10.500 10.500 0 0 1 23 14z'/></g><g transform='rotate(180 24 24)'><path d='M23 23h-9A10.500 10.500 0 0 1 3.500 12.500v-9h9A10.500 10.500 0 0 1 23 14z'/></g><g transform='rotate(270 24 24)'><path d='M23 23h-9A10.500 10.500 0 0 1 3.500 12.500v-9h9A10.500 10.500 0 0 1 23 14z'/></g>",
  "<g transform='rotate(0 24 24)'><path d='M24 22c-9-5-9-13 0-19 9 6 9 14 0 19z'/></g><g transform='rotate(72 24 24)'><path d='M24 22c-9-5-9-13 0-19 9 6 9 14 0 19z'/></g><g transform='rotate(144 24 24)'><path d='M24 22c-9-5-9-13 0-19 9 6 9 14 0 19z'/></g><g transform='rotate(216 24 24)'><path d='M24 22c-9-5-9-13 0-19 9 6 9 14 0 19z'/></g><g transform='rotate(288 24 24)'><path d='M24 22c-9-5-9-13 0-19 9 6 9 14 0 19z'/></g>",
  "<g transform='rotate(0 24 24)'><path d='M24 24V4a14 14 0 0 1 14 14z'/></g><g transform='rotate(90 24 24)'><path d='M24 24V4a14 14 0 0 1 14 14z'/></g><g transform='rotate(180 24 24)'><path d='M24 24V4a14 14 0 0 1 14 14z'/></g><g transform='rotate(270 24 24)'><path d='M24 24V4a14 14 0 0 1 14 14z'/></g>",
  "<rect x='4' y='4' width='26' height='26' rx='7' opacity='.45'/><path d='M18 18h19a7 7 0 0 1 7 7v12a7 7 0 0 1-7 7H25a7 7 0 0 1-7-7z'/>",
  "<path d='M4 24a20 20 0 0 1 40 0z'/><path d='M8 28h32v5H8zM14 37h20v5H14z'/>",
  "<path d='M4 24a20 20 0 0 1 40 0H33a9 9 0 0 0-18 0z'/><circle cx='24' cy='25' r='5'/><path d='M20 33h8v11h-8z'/>",
];
const TOWER = 12;
const SYMBOLS = ["원판", "모래시계", "그릇과 잎", "조리개", "오르는 사람", "조각난 원", "반원 둘", "네 잎", "꽃", "바람개비", "겹친 카드", "해돋이"];
const COLORS = ["주황", "파랑", "초록", "노랑", "분홍", "보라", "청록", "자주"];
const ICONS = {
  copy: "<rect x='8.5' y='8.5' width='11.5' height='11.5' rx='3'/><path d='M15.5 5.5A2.5 2.5 0 0 0 13 4H6.5A2.5 2.5 0 0 0 4 6.5V13a2.5 2.5 0 0 0 1.5 2.3'/>",
  more: "<path d='M5 7h14M5 12h14M5 17h8'/>",
  urgent: "<path d='M6 21V4.5c4-2.5 7 2.5 12 0V14c-5 2.5-8-2.5-12 0'/>",
  off: "<path d='M12 3v9M6.5 6.5a8 8 0 1 0 11 0'/>",
  ask: "<path d='M9 9a3 3 0 1 1 4.5 2.6c-1 .6-1.5 1.2-1.5 2.4M12 17.5v.1'/><circle cx='12' cy='12' r='9.5'/>",
  close: "<path d='M6 6l12 12M18 6L6 18'/>",
  back: "<path d='M15 5l-7 7 7 7'/>",
  edit: "<path d='M5 19l1-4L16 5l3 3L9 18z'/>",
  tick: "<path d='M5 13l4 4L19 7'/>",
  ticks: "<path d='M2 13l4 4L15 8M11 16l1 1 9-9'/>",
};
const SHORT = { permission: "권한", question: "질문", unknown: "모름", closing: "남긴 질문", proposal: "마무리", decision: "결정", failure: "실패" };
const LATE = 1800;

// --- 그리는 도구 -------------------------------------------------------------
const $ = (s, root = document) => root.querySelector(s);
const drawn = new Map();
function svg(body, box, attrs) {
  if (!drawn.has(body)) {
    const text = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${box} ${box}" aria-hidden="true" ${attrs}>${body}</svg>`;
    drawn.set(body, new DOMParser().parseFromString(text, "image/svg+xml").documentElement);
  }
  return document.importNode(drawn.get(body), true);
}
const logo = n => svg(LOGOS[n], 48, 'fill="currentColor"');
const icon = n => svg(ICONS[n], 24, 'width="21" height="21" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"');

/** 요소 하나를 만든다. 글은 글자로만 들어간다. */
function h(tag, attrs, ...kids) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) if (v !== null && v !== undefined && v !== false) el.setAttribute(k, v === true ? "" : v);
  el.append(...kids.flat(3).filter(k => k !== null && k !== undefined && k !== false && k !== ""));
  return el;
}
const button = (act, id, attrs, ...kids) => h("button", { type: "button", "data-act": act, "data-id": id, ...attrs }, ...kids);

// --- 가진 것 -----------------------------------------------------------------
let S = { now: 0, items: [], closed: [], works: [], later: [], alerts: [], logos: {}, gone: {}, recent: [], routines: [], load: null, unsure: false, ready: false };
let readAt = 0, readClock = null, fails = 0, denied = false;
let tab = "wait", sel = null, hold = null, blank = false, picker = false, enter = false, composing = false, sending = false;
const answers = new Map(), opened = new Set();
/** 새로고침해도 보던 탭과 고른 줄을 그대로 둔다. 브라우저 탭을 닫으면 잊는다. */
try {
  const was = JSON.parse(sessionStorage.getItem("place"));
  if (was && ["wait", "recent", "routine", "pc"].includes(was.tab)) ({ tab, sel, blank } = was);
} catch { /* 처음부터 시작한다 */ }
function keepPlace() {
  try { sessionStorage.setItem("place", JSON.stringify({ tab, sel, blank })); } catch { /* 이번에만 쓴다 */ }
}

const off = () => denied || fails >= 2 || !readClock;
const slim = () => innerWidth < 700;
const now = () => S.now + (performance.now() - readAt) / 1000;
const waiting = () => S.items.filter(x => !hold || x.key !== hold.key);
const rooms = () => [...(hold ? [hold] : []), ...S.items, ...S.works, ...S.closed, ...S.later];
const done = () => tab === "recent" ? S.recent : tab === "routine" ? S.routines : null;     // 답을 기다리지 않는 두 탭
const chosen = () => tab === "pc" ? loadRoom() || (slim() ? null : loadRooms()[0] || null) : done() ? done().find(x => x.key === sel) || null
  : rooms().find(x => x.key === sel) || (slim() || blank ? null : waiting()[0] || null);
const unpicked = () => tab !== "pc" && !chosen() && (done() || (blank ? waiting() : [])).length > 0;       // 탭을 옮긴 뒤 아직 고르지 않음
let talk = null, keep = "";                         // 펼친 대화 {room, sid, until, more, open, items, state}. keep은 그린 뒤 스크롤을 맞출 곳
const talkJob = x => x.jobs.findIndex(j => j.sid === talk.sid);
const talking = x => !!x && talk?.room === x.key && (!x.jobs || talkJob(x) >= 0);
const isLoad = x => x.key.startsWith("load:"), isWork = x => x.key.startsWith("work:"), isGroup = x => x.key.startsWith("later:"), isClosed = x => x.state === "closed", isRoutine = x => x.key.startsWith("routine:"), isRecent = x => x.key.startsWith("recent:") || isRoutine(x);
const unsure = x => !isLoad(x) && !isRecent(x) && !isGroup(x) && !isWork(x) && (off() || S.unsure) && x.kind !== "decision" && x.kind !== "unknown" && !isClosed(x) && x !== hold;
const doing = x => x.doing || (x.resting ? `하위 실행 ${x.kids.length}개가 돌고 있어요` : "하는 일은 알 수 없음");
const dim = x => isGroup(x) || isLoad(x) ? false : isWork(x) ? off() || S.unsure : unsure(x) || x.kind === "unknown";
const look = p => S.logos[p] || { s: 0, c: 0, img: "" };
const tint = p => look(p).tint ? "im " + tinted(look(p).tint) : "c" + look(p).c;
const kindName = x => isClosed(x) ? "닫힌 세션에 남은 질문" : x.name;
const sessionName = x => x.kind === "decision" ? "결정 문서" : x.session || "이름 없는 세션";

function span(seconds) {
  const m = Math.max(0, Math.floor(seconds / 60));
  return m < 1 ? "1분" : m < 60 ? m + "분" : m < 1440 ? Math.floor(m / 60) + "시간" : Math.floor(m / 1440) + "일";
}
const ago = seconds => seconds < 60 ? "방금" : span(seconds) + " 전";
const clock = d => `${d.getHours()}시 ${d.getMinutes()}분`;

// --- 내 이미지의 색 --------------------------------------------------------------
const sheet = new CSSStyleSheet(), tints = new Map(), asked = new Set();
document.adoptedStyleSheets = [sheet];
/** "바탕색/글자색"을 쓰는 클래스. 보안 설정이 style 속성을 막아 규칙으로 넣는다. */
function tinted(pair) {
  if (!tints.has(pair)) {
    const [t, f] = pair.split("/"), name = "im" + tints.size;
    sheet.insertRule(`.${name}{--t:${t};--f:${f}}`);
    tints.set(pair, name);
  }
  return tints.get(pair);
}
const hex = c => "#" + c.map(v => v.toString(16).padStart(2, "0")).join("");
function light(c) {
  const [r, g, b] = c.map(v => (v /= 255) <= .04045 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4);
  return .2126 * r + .7152 * g + .0722 * b;
}
const contrast = (a, b) => (Math.max(light(a), light(b)) + .05) / (Math.min(light(a), light(b)) + .05);
/** 이미지에서 바탕색과 글자색을 뽑는다. 규칙은 docs/design/data-and-rules.md 10절. px는 RGBA 값 */
function pairOf(px) {
  const boxes = new Map(), groups = [];
  let n = 0;
  for (let i = 0; i < px.length; i += 4) {
    if (px[i + 3] < 128) continue;
    const key = (px[i] >> 4) << 8 | (px[i + 1] >> 4) << 4 | px[i + 2] >> 4, b = boxes.get(key) || [0, 0, 0, 0];
    b[0] += px[i]; b[1] += px[i + 1]; b[2] += px[i + 2]; b[3]++; n++;
    boxes.set(key, b);
  }
  for (const [r, g, b, k] of [...boxes.values()].sort((x, y) => y[3] - x[3])) {
    const c = [r / k, g / k, b / k].map(Math.round), near = groups.find(q => Math.hypot(...q.c.map((v, i) => v - c[i])) < 48);
    if (near) near.n += k; else groups.push({ c, n: k });
  }
  const clear = 1 - n / (px.length / 4) > .25, vivid = c => (Math.max(...c) - Math.min(...c)) / 255;
  const wide = groups.filter(q => q.n >= n * .03), colored = wide.filter(q => Math.min(...q.c) < 238);
  const t = colored.sort((a, b) => b.n * (.35 + vivid(b.c)) - a.n * (.35 + vivid(a.c)))[0]?.c || [233, 234, 237];
  const own = !clear && wide.filter(q => contrast(q.c, t) >= 4.5).sort((a, b) => b.n - a.n)[0]?.c;
  const f = own || [[255, 255, 255], t.map(v => Math.round(v * .16)), [0, 0, 0]].find(c => contrast(c, t) >= 4.5) || [0, 0, 0];
  return { pair: hex(t) + "/" + hex(f), back: clear && hex(f) };
}
const pixels = canvas => canvas.getContext("2d").getImageData(0, 0, canvas.width, canvas.height).data;
/** 색을 뽑기 전에 넣은 이미지는 한 번 뽑아 저장한다. */
async function fillTints() {
  for (const [project, l] of Object.entries(S.logos)) {
    if (!l.img || l.tint !== null || asked.has(l.img)) continue;
    asked.add(l.img);
    try {
      const from = await createImageBitmap(await (await fetch("/logo/" + l.img)).blob()), to = h("canvas", { width: 256, height: 256 });
      to.getContext("2d").drawImage(from, 0, 0, 256, 256);
      await post("/logo", { project, tint: pairOf(pixels(to)).pair });
    } catch { /* 고른 색 짝을 그대로 쓴다 */ }
  }
}

// --- 로고 --------------------------------------------------------------------
const art = p => look(p).img ? h("img", { src: "/logo/" + look(p).img, alt: "" }) : logo(look(p).s);
function face(x, size) {
  if (isGroup(x)) {
    const ps = [...new Set(x.msgs.map(m => m.project))].slice(0, 4);
    return h("span", { class: `pf grp n${ps.length} s${size}`, "aria-hidden": "true" }, h("i", null, ps.map(p => h("u", { class: tint(p) }, art(p)))));
  }
  return h("span", { class: `pf s${size} ${tint(x.project)} ${dim(x) ? "dim" : ""}`, "aria-hidden": "true" },
    h("i", null, art(x.project)), (isWork(x) && !dim(x) || isRecent(x) && x.working && !off() && !S.unsure) && h("b", { class: "st" }));
}

// --- 목록 --------------------------------------------------------------------
function row(x) {
  const on = x === chosen(), base = { "aria-pressed": String(on) };
  if (isGroup(x)) {
    const line = x.count ? x.count.map(([p, n]) => `${p} ${n}건`).join(", ") : x.msgs[0].text;
    return h("li", null, button("pick", x.key, { ...base, class: "row ct" }, face(x, 48), h("span", { class: "t" },
      h("span", { class: "l1" }, h("b", null, x.name), h("span", { class: "n" }, String(x.n))), h("span", { class: "pv" }, line))));
  }
  if (isRecent(x)) {
    return h("li", null, button("pick", x.key, { ...base, class: `row ${tint(x.project)}` }, face(x, 48),
      h("span", { class: "t" }, h("span", { class: "l1" }, h("b", null, x.title || x.project), h("small", null, !isRoutine(x) && x.jobs.length > 1 && `세션 ${x.jobs.length}개`), h("time", { "data-ago": x.moved })),
        h("span", { class: "pv two" }, x.jobs[0].text))));
  }
  const work = isWork(x), side = work || isClosed(x) ? "" : SHORT[x.kind];
  const time = work ? (dim(x) ? h("time", null, "모름") : h("time", { "data-ago": x.moved })) : h("time", { "data-wait": x.since, "data-late": !isClosed(x) });
  const line = work ? (dim(x) ? x.said : doing(x)) : x.title;
  const who = work ? x.session || x.said || "이름 없는 세션" : sessionName(x);      // 같은 프로젝트의 세션을 구분한다(W51)
  return h("li", null, button("pick", x.key, { ...base, class: `row ${tint(x.project)} ${dim(x) && !off() ? "faint" : ""}` }, face(x, 48),
    h("span", { class: "t" }, h("span", { class: "l1" }, h("b", null, x.project), h("small", null, side), !work && x.urgent && h("em", null, "급함"), time),
      h("span", { class: "who" }, who), h("span", { class: "pv" }, line))), work && x.kids.length > 0 && kids(x));
}
/** 이 세션이 띄운 Claude 실행(W49). 눌러서 볼 것이 없어 글로만 보인다. */
const kids = x => h("ul", { class: "kids", "aria-label": `${x.project}의 하위 실행` }, x.kids.map(k => h("li", null,
  h("b", null, k.name), h("span", null, k.doing), dim(x) ? h("time", null, "모름") : h("time", { "data-ago": k.moved }))));
function heading() {
  if (tab === "pc") return loadHeading();
  if (tab === "recent") return S.recent.length ? `최근 7일에 프로젝트 ${S.recent.length}개에서 일했어요` : "최근 7일에 한 작업이 없어요";
  if (tab === "routine") return S.routines.length ? `최근 7일에 예약 작업 ${S.routines.length}개가 돌았어요` : "최근 7일에 돈 예약 작업이 없어요";
  const n = waiting().length;
  if (off()) return !readClock ? "관제탑을 읽지 못했어요" : `${clock(readClock)}에는 답을 기다리는 일이 ${n}개 있었어요`;
  return n ? `답을 기다리는 일이 ${n}개 있어요` : !S.ready ? "세션을 확인하고 있어요" : S.sure ? "기다리는 일이 없어요" : "빠진 일이 있을 수 있어요";
}
function list() {
  const later = [...S.closed, ...S.later];
  return h("nav", { class: "list", "aria-label": "대화 목록" },
    h("div", { class: "top" }, h("span", { class: "pf s34 ct" }, h("i", null, logo(TOWER))), h("b", null, "관제탑"), loadChip()),
    h("div", { class: "tabs", role: "group", "aria-label": "목록 고르기" },
      button("tab", "wait", { "aria-pressed": String(tab === "wait") }, "기다리는 일", waiting().length > 0 && h("span", { class: "n" }, String(waiting().length))),
      button("tab", "recent", { "aria-pressed": String(tab === "recent") }, "최근 작업"),
      button("tab", "routine", { "aria-pressed": String(tab === "routine") }, "예약 작업")),
    h("h1", null, heading()),
    tab === "pc" ? loadList() : done() ? h("ul", null, done().map(row)) : waitList(later));
}
function waitList(later) {
  return [waiting().length > 0 && h("ul", null, waiting().map(row)),
    S.works.length > 0 && [h("h2", null, "일하는 중"), h("ul", null, S.works.map(row))],
    later.length > 0 && [h("h2", { class: "lh" }, "나중에 볼 것", S.closed.length > 0 && h("span", null, `닫힌 세션에 남은 질문 ${S.closed.length}`)),
      h("ul", null, later.map(row))]];
}

// --- 답하는 칸 -----------------------------------------------------------------
const can = x => !off() && !isRecent(x) && !isWork(x) && !isGroup(x) && !isClosed(x) && ["web", "copy"].includes(x.answer_in);
const copies = x => x.answer_in === "copy";         // 차례를 끝낸 세션에는 보낼 수 없어 붙여 넣을 답을 복사해 준다
function answer(x) {
  if (!answers.has(x.key)) answers.set(x.key, { hash: x.hash, st: "", msg: "", q: x.questions.map(() => ({ on: new Set(), own: false, text: "" })) });
  return answers.get(x.key);
}
const full = q => q.own ? !!q.text.trim() : q.on.size > 0;
const left = x => answer(x).q.filter(q => !full(q)).length;
const touched = x => !answers.get(x.key)?.copied && !!answers.get(x.key)?.q.some(q => q.on.size || q.text.trim());
const status = x => answers.get(x.key)?.st || x.answer_state || "";
function said(x, k) {
  const q = answer(x).q[k];
  return !q ? "" : q.own ? q.text.trim() : [...q.on].sort((a, b) => a - b).map(n => x.questions[k].options[n]?.label || "").join(", ");
}
function form(x, q, k) {
  const a = answer(x).q[k];
  const choice = (n, on, label, rec, more) => button("opt", `${k}:${n}`, { "aria-pressed": String(on) }, h("i"), h("span", null, label, more && h("small", null, more)), rec && h("em", null, "권장"));
  let own = null;
  if (a.own) {
    own = h("textarea", { "data-own": k, rows: 2, maxlength: 4000, "aria-label": `${q.question} 직접 쓰기`, placeholder: "답을 써 주세요" });
    own.value = a.text;
  }
  return [h("p", { class: "q" }, q.question), x.kind === "permission" && h("code", { class: "cmd" }, x.code), q.multi && h("p", { class: "hint" }, "여러 개 고를 수 있어요"),
    h("div", { class: q.multi ? "ch m" : "ch", role: "group", "aria-label": q.multi ? "여러 개 고르기" : "하나 고르기" },
      q.options.map((o, n) => choice(n, a.on.has(n) && !a.own, o.label, o.recommended, o.description)), x.kind !== "permission" && choice("own", a.own, "직접 쓰기"), own)];
}
const pasteText = x => `docs/decision.md의 "${x.title}"(Q${x.doc_no})에 "${said(x, 0)}"라고 답했어. 이어서 진행해 줘.`;
const RESULT = {
  sent: ["", "tick", "보냈어요"], received: ["", "ticks", "세션이 답을 받았어요"], saved: ["", "ticks", "문서에 저장했어요"],
  failed: ["bad", "", "전하지 못했을 수 있어요. 앱에서 확인해 주세요"], already: ["un", "", "보내지 않았어요"],
};
function mine(x, st) {
  const [cls, mark, text] = RESULT[st];
  const lines = x.questions.map((q, k) => said(x, k) && [x.questions.length > 1 && h("p", { class: "mq" }, q.question), h("p", { class: "ma" }, said(x, k))]).filter(Boolean);
  return [lines.length > 0 && h("div", { class: "msg me " + cls }, h("div", { class: "b" }, lines)),
    h("p", { class: "stat " + cls, role: "status" }, mark && icon(mark), text)];
}
function progress(x) {
  const n = x.questions.length, l = left(x);
  if (!l) return copies(x) ? "앱에 붙여 넣으면 돼요" : x.kind === "decision" ? "저장할 수 있어요" : n > 1 ? "모두 답했어요" : "보낼 수 있어요";
  return n > 1 ? (l === n ? `질문이 ${n}개 있어요` : `${n}개 중 ${n - l}개 답했어요`) : x.kind === "permission" ? "명령을 읽고 골라 주세요" : "고르거나 직접 써 주세요";
}
function bar(x) {
  const go = (cls = "go") => button("go", x.key, { class: cls }, x.kind === "decision" ? "문서 위치 복사" : x.link ? "앱에서 열기" : "이름과 폴더 복사");
  const one = (text, b = go()) => h("footer", null, h("div", { class: "bar" }, h("span", null, text), b));
  const st = status(x);
  if (st === "saved") return one("세션에 붙여 넣으면 이어서 해요", button("paste", x.key, { class: "go" }, "문장 복사"));
  if (isWork(x)) return one("이어서 지시하려면 앱에서 해요");
  const told = { sent: "도착했는지 확인하고 있어요", received: "세션이 이어서 하고 있어요", failed: "앱에서 확인해 주세요", already: "앱에서 먼저 답했어요" }[st];
  if (told) return one(told);
  if (isClosed(x)) return one("세션을 열면 이어서 답해요");
  if (off() && (x.kind === "question" || x.kind === "decision")) return one(x.kind === "decision" ? "지금은 문서에 직접 적어 주세요" : "지금은 앱에서만 답할 수 있어요");
  if (!can(x)) return one(x.why || "답은 앱에서 해요");
  const a = answer(x), label = copies(x) ? (x.link ? "답 복사하고 앱 열기" : "답 복사") : x.kind !== "decision" ? "답 보내기" : a.retry ? "다시 저장" : "문서에 저장";
  return h("footer", null, a.msg && h("p", { class: "tell", role: "status" }, a.msg), h("div", { class: "bar form" },
    h("span", { id: "prog" }, progress(x)), go("sub"), button("send", x.key, { class: "go", id: "send", disabled: left(x) > 0 || sending }, label)));
}

// --- 대화방 --------------------------------------------------------------------
const pill = (...kids) => h("p", { class: "pill" }, kids);
const say = (x, ...kids) => h("div", { class: "msg" }, face(x, 32), h("div", { class: "b" }, kids));
const inTalk = x => isRecent(x) && talking(x);        // 최근 작업에서 세션 하나의 대화를 보는 중
const talkBar = j => h("footer", null, h("div", { class: "bar" }, h("span", null, "이어서 지시하려면 앱에서 해요"), button("job", j, { class: "go" }, chosen().jobs[j].link ? "앱에서 열기" : "이름과 폴더 복사")));
const talkName = (x, j) => isRoutine(x) || !j.session ? `${dayName(j.at)} ${clock(new Date(j.at * 1000))}` : j.session;
const backButton = () => chosen() && inTalk(chosen()) ? button("untalk", "0", { class: "back", "aria-label": "작업 목록으로" }, icon("back")) : slim() && button("back", "0", { class: "back", "aria-label": "목록으로" }, icon("back"));

const background = x => x.background || "함께 온 설명이 없어요.";
function pickerBox(p) {
  const l = look(p);
  return h("div", { class: "pick", role: "dialog", "aria-label": `${p} 로고 바꾸기` },
    h("div", { class: "ph" }, h("b", null, "로고 바꾸기"), button("shut", "0", { "aria-label": "닫기" }, icon("close"))),
    h("div", { class: "syms" }, SYMBOLS.map((n, k) => button("sym", k, { "aria-label": n, title: n, "aria-pressed": String(!l.img && l.s === k) }, logo(k)))),
    h("div", { class: "cols" }, COLORS.map((n, k) => button("col", k, { class: "c" + k, "aria-label": n, title: n, "aria-pressed": String(!l.tint && l.c === k) }))),
    h("div", { class: "pb" }, button("img", "0", null, "내 이미지 쓰기"), button("auto", "0", null, "처음으로")));
}
function groupChat(x) {
  const rest = x.n - x.msgs.length;
  return h("section", { class: "chat many ct" },
    h("header", null, h("span", { class: "mark", "aria-hidden": "true" }, logo(TOWER)), backButton(), face(x, slim() ? 42 : 56),
      h("div", null, h("h2", null, x.name), h("p", null, `나중에 볼 것 ${x.n}건`))),
    h("div", { class: "log" }, h("div", { class: "in" },
      pill(x.kind === "unreadable" ? "이 문서에 있는 질문은 목록에 나오지 않아요. 직접 확인해 주세요" : "답하지 않아도 일은 멈추지 않아요"),
      x.msgs.map(m => h("div", { class: "msg who " + tint(m.project) }, face({ key: "", project: m.project, kind: "decision" }, 36),
        h("div", null, h("b", null, m.project), h("div", { class: "b" }, m.text, m.code && h("code", null, m.code))))),
      !x.count && rest > 0 && pill(`${rest}건이 더 있어요`))));
}
function head(x) {
  const work = isWork(x) || isRecent(x);
  const tools = work ? null : h("div", { class: "acts" },
    x.kind !== "decision" && button("copy", x.key, { class: "ic", title: "이름과 폴더 복사" }, icon("copy"), "복사"),
    button("more", x.key, { class: "ic", title: "배경 보기", "aria-pressed": String(opened.has(x.key)) }, icon("more"), "배경"),
    !isClosed(x) && x !== hold && button("urgent", x.key, { class: "ic", title: "급함으로 표시", "aria-pressed": String(x.urgent) }, icon("urgent"), "급함"));
  return h("header", null, !look(x.project).img && h("span", { class: "mark", "aria-hidden": "true" }, logo(look(x.project).s)), backButton(),
    button("logo", "0", { class: "lg", "aria-expanded": String(picker), "aria-label": `${x.project} 로고 바꾸기`, title: "로고 바꾸기" },
      face(x, slim() ? 42 : 56), h("span", { class: "ed" }, icon("edit"))),
    h("div", null, h("h2", null, x.title || x.project), h("p", null, inTalk(x) ? talkName(x, x.jobs[talkJob(x)]) : isRoutine(x) ? `${x.when ? x.when + ", " : ""}최근 7일에 ${x.jobs.length}번` : isRecent(x) ? `최근 7일에 세션 ${x.jobs.length}개` : work ? (dim(x) ? "일하는지 몰라요" : `${x.session ? x.session + ", " : ""}${x.resting ? "하위 실행이 도는 중" : "일하는 중"}`) : `${sessionName(x)}, ${kindName(x)}`)),
    tools);
}
/** 날짜마다 나누고, 세션마다 말풍선 하나에 마지막에 한 일을 보인다. 채팅 앱처럼 최신이 맨 아래다. */
const midnight = t => new Date(t * 1000).setHours(0, 0, 0, 0);
function dayName(t) {
  const n = Math.round((midnight(now()) - midnight(t)) / 864e5), d = new Date(t * 1000);
  return n < 1 ? "오늘" : n === 1 ? "어제" : `${d.getMonth() + 1}월 ${d.getDate()}일 ${"일월화수목금토"[d.getDay()]}요일`;
}
function jobs(x) {
  const day = j => j && dayName(j.moved);
  return x.jobs.map((j, k) => [day(j) !== day(x.jobs[k + 1]) && pill(day(j)),
    h("div", { class: "msg job" }, h("div", { class: "b" },
      !isRoutine(x) && h("p", { class: "jt" }, j.session || "이름 없는 세션"),
      h("p", { class: "bg" }, j.text), h("div", { class: "jbs" }, button("talk", k, { class: "jo" }, "자세히 보기"), button("job", k, { class: "jo" }, j.link ? "앱에서 열기" : "이름과 폴더 복사"))),
      h("small", { class: "at" }, j.working && !off() && !S.unsure ? "일하는 중" : clock(new Date(j.at * 1000))))]).reverse();
}
/** 글에 든 간단한 꾸밈(제목, 목록, 표, 코드, 굵게)만 요소로 바꾼다. 글은 글자로만 들어간다. */
function inline(line) {
  return line.replace(/\[([^\]\n]+)\]\([^)\n]+\)/g, "$1").split(/(\*\*[^*]+\*\*|`[^`]+`)/).map(t =>
    /^\*\*.+\*\*$/.test(t) ? h("b", null, t.slice(2, -2)) : /^`.+`$/.test(t) ? h("kbd", null, t.slice(1, -1)) : t);
}
function rich(text) {
  const out = [], lines = text.split("\n");
  for (let i = 0; i < lines.length; i++) {
    const l = lines[i];
    if (/^\s*```/.test(l)) {
      const code = [];
      while (++i < lines.length && !/^\s*```/.test(lines[i])) code.push(lines[i]);
      out.push(h("code", null, code.join("\n")));
    } else if (/^\s*\|/.test(l)) {
      const rows = [];
      for (; i < lines.length && /^\s*\|/.test(lines[i]); i++) if (!/^[\s|:-]+$/.test(lines[i])) rows.push(lines[i].trim().replace(/^\||\|$/g, "").split("|"));
      i--;
      out.push(h("div", { class: "tb" }, h("table", null, rows.map((r, k) => h("tr", null, r.map(c => h(k ? "td" : "th", null, inline(c.trim()))))))));
    } else if (/^#+ /.test(l)) out.push(h("h3", null, inline(l.replace(/^#+ /, ""))));
    else if (/^\s*[-*] /.test(l)) out.push(h("p", { class: "li" }, inline(l.replace(/^\s*[-*] /, ""))));
    else if (l.trim()) out.push(h("p", { class: "li no" }, inline(l)));
  }
  return h("div", { class: "rt" }, out);
}
const stamp = t => h("small", { class: "at" }, clock(new Date(t * 1000)));
/** 그 질문이나 작업이 나온 지시부터 보인다. 앞의 것은 더 보기를 눌렀을 때만 나온다. */
function thread(x) {
  if (talk.state !== "ok") return [pill(talk.state === "wait" ? "대화를 읽고 있어요" : "대화를 읽지 못했어요. 앱에서 확인해 주세요")];
  const starts = talk.items.map((m, k) => ["me", "auto"].includes(m.who) ? k : -1).filter(k => k >= 0);
  let at = starts.length - 1;
  while (at > 0 && talk.items[starts[at]].at > talk.until + 5) at--;
  const cut = at - talk.more > 0 ? starts[at - talk.more] : 0;
  let day = "";
  const out = [cut > 0 ? button("older", x.key, { class: "tk" }, "이전 대화 더 보기") : pill(talk.cut ? "더 앞의 대화는 앱에서 볼 수 있어요" : "대화의 처음이에요")];
  talk.items.slice(cut).forEach((m, i) => {
    const k = cut + i, on = talk.open.has(k);
    if (m.at && dayName(m.at) !== day) out.push(pill(day = dayName(m.at)));
    if (m.who === "auto") out.push(pill(m.text));
    if (m.who === "me") out.push(h("div", { class: "msg me talk" }, stamp(m.at), h("div", { class: "b" }, m.text, m.images > 0 && h("p", { class: "aq" }, `사진 ${m.images}장`))));
    if (m.who === "ask") out.push(h("div", { class: "msg me talk" }, stamp(m.at), h("div", { class: "b" }, h("p", { class: "aq" }, m.text), h("p", { class: "aa" }, m.answer))));
    if (m.who === "mid") {
      const work = m.tools ? ` (작업 ${m.tools}번)` : "";
      out.push(m.texts.length ? button("mid", k, { class: "mid", "aria-expanded": String(on) }, on ? "중간 과정 접기" : "중간 과정 보기" + work) : h("p", { class: "mid" }, `작업 ${m.tools}번`),
        on && h("div", { class: "mids" }, m.texts.map(rich)));
    }
    if (m.who === "ai") out.push(h("div", { class: "msg talk" }, face(x, 32), h("div", { class: "b" }, rich(m.text)), stamp(m.at)));
  });
  return out;
}
async function openTalk(x, sid, until) {
  const mine = talk = { room: x.key, sid, until, more: 0, open: new Set(), items: [], state: "wait" };
  keep = isRecent(x) ? "top" : "under";
  draw();
  try {
    const r = await fetch("/talk?session=" + encodeURIComponent(sid), { signal: AbortSignal.timeout(8000) });
    if (!r.ok) throw new Error(r.status);
    const got = await r.json();
    Object.assign(mine, { items: got.items, cut: got.more, state: got.items.length ? "ok" : "bad" });
  } catch {
    mine.state = "bad";
  }
  if (talk !== mine) return;
  keep = isRecent(x) ? "top" : "under";
  draw();
}
function body(x) {
  if (isRecent(x)) return talking(x) ? thread(x) : jobs(x);
  if (isWork(x)) {
    return [dim(x) ? pill("움직인 지는 몰라요") : h("p", { class: "pill", "data-moved": x.moved }),
      x.said && h("div", { class: "msg me" }, h("div", { class: "b" }, x.said)),
      !dim(x) && say(x, doing(x))];
  }
  const st = RESULT[status(x)] ? status(x) : !can(x) && touched(x) ? "already" : "", ask = !st && can(x);
  const out = [isClosed(x) ? pill("답하지 않은 채 세션이 닫혔어요") : h("p", { class: "pill", "data-waited": x.since, "data-held": x === hold })];
  if (x.sid) out.unshift(talking(x) ? [thread(x), button("talk", x.key, { class: "tk" }, "대화 접기")] : button("talk", x.key, { class: "tk" }, "자세히 보기"));
  if (opened.has(x.key)) out.push(say(x, h("p", { class: "bg" }, background(x))));
  x.questions.forEach((q, k) => out.push(say(x, ask ? form(x, q, k) : [h("p", { class: "q" }, q.question), k === 0 && x.code && h("code", null, x.code),
    !st && q.options.length > 0 && h("ul", { class: "opts" }, q.options.map(o => h("li", { class: o.recommended ? "rec" : null }, h("span", null, o.label, o.description && h("small", null, o.description)), o.recommended && h("em", null, "권장"))))])));
  for (const n of x.notes) out.push(pill(n));
  if (unsure(x)) out.push(pill("지금도 기다리는지 몰라요"));
  if (st) out.push(mine(x, st));
  if (st === "saved" && said(x, 0)) out.push(say(x, h("p", null, "이 문장을 세션에 붙여 넣어 주세요."), h("code", { class: "ko" }, pasteText(x))));
  return out;
}
function chat(x) {
  if (tab === "pc") return loadChat(x);
  if (unpicked()) return h("section", { class: "chat empty" });
  if (!x && done()) return h("section", { class: "chat empty" }, h("p", { class: "big" }, "아직 보여 줄 작업이 없어요"), h("p", null, tab === "routine" ? "앱의 예약 작업이 돌면 여기에 나와요." : "앱에서 지시한 일이 끝나면 여기에 나와요."));
  if (!x && !off() && !(S.ready && S.sure)) {
    return h("section", { class: "chat empty" }, h("p", { class: "big" }, heading()), h("p", null, S.ready ? "위에 적은 이유를 보고 앱에서 확인해 주세요." : "잠시만 기다려 주세요."));
  }
  if (!x) {
    const team = [...new Set(S.works.map(w => w.project))];
    return h("section", { class: "chat empty" }, !off() && team.length > 0 && h("div", { class: "team" }, team.map(p => h("span", { class: `pf s84 ${tint(p)}` }, h("i", null, art(p))))),
      h("p", { class: "big" }, off() ? "관제탑이 꺼져 있어요" : team.length ? "모두 일하고 있어요" : "쉬고 있어요"),
      h("p", null, off() ? "앱에서 확인해 주세요." : "하던 일을 계속하면 돼요. 30분 넘게 답이 없으면 휴대폰으로 알려 드려요."));
  }
  if (isGroup(x)) return groupChat(x);
  return h("section", { class: `chat ${tint(x.project)} ${dim(x) && !off() ? "fade" : ""}` }, head(x), picker && pickerBox(x.project),
    h("div", { class: "log" }, h("div", { class: "in" }, body(x))), inTalk(x) ? talkBar(talkJob(x)) : !isRecent(x) && bar(x));
}

// --- PC 사용량 (docs/design/resource-watch.md 8절) -----------------------------------
const LESS = "이 세션이 시작한 프로그램이 PC를 많이 쓰고 있어. 새 작업을 더 시작하지 말고, 남은 일은 동시에 도는 수를 줄여서 이어 가 줘.";
const pct = n => `${Math.round(n)}%`;
const size = n => n >= 2 ** 30 ? `${(n / 2 ** 30).toFixed(1)}GB` : `${Math.round(n / 2 ** 20)}MB`;
const measured = () => !off() && S.load?.state === "ok";
const loadRooms = () => measured() ? [{ key: "load:pc" }, ...S.load.rows] : [];
/** 보던 세션이 목록에서 빠져도 방을 바꾸지 않고 마지막에 본 것을 보인다. */
let lastRoom = null;
function loadRoom() {
  const x = loadRooms().find(r => r.key === sel);
  if (x) return lastRoom = x;
  return measured() && lastRoom?.key === sel ? { ...lastRoom, gone: true, hot: [], note: "" } : null;
}
const hotKind = kind => measured() && S.load.hot.some(o => o.kind === kind);
/** 화면에 보이는 만큼만 견준다. 숫자가 그대로면 다시 그리지 않는다. */
const loadSign = () => JSON.stringify(tab === "pc" ? S.load : S.load && [S.load.state, S.load.hot.length],
  (k, v) => k === "at" ? undefined : typeof v !== "number" ? v : v > 1e6 ? size(v) : Math.round(v));
function meter(n, { hot, line } = {}) {
  const fill = h("i"), box = h("span", { class: "mt" + (hot ? " hot" : ""), "aria-hidden": "true" }, fill);
  fill.style.width = Math.min(100, Math.max(0, n)) + "%";
  if (line) {
    const mark = h("u");
    mark.style.left = line + "%";
    box.append(mark);
  }
  return box;
}
function loadChip() {
  if (!S.load) return null;
  const hot = measured() && S.load.hot.length > 0;
  return button("load", "load:pc", { class: "pc" + (hot ? " hot" : ""), "aria-pressed": String(tab === "pc"), title: "PC 사용량 보기" }, chipWords());
}
function chipWords() {
  return h("span", { class: "in2" }, measured()
    ? [h("span", null, "CPU ", h("b", null, pct(S.load.cpu))), h("span", null, "메모리 ", h("b", null, pct(S.load.memory)))]
    : S.load.state === "wait" && !off() ? "사용량 재는 중" : "사용량 모름");
}
function loadHeading() {
  if (!measured()) return !off() && S.load?.state === "wait" ? "PC 사용량을 재고 있어요" : "PC 사용량을 재지 못하고 있어요";
  const [o, more] = S.load.hot;
  return !o ? "PC에 여유가 있어요" : more ? "CPU와 메모리를 가득 쓰고 있어요" : `${o.name}를 ${span(now() - o.began)}째 가득 쓰고 있어요`;
}
const loadCause = x => x.cause ? `원인: ${x.cause}` : "";
const loadName = x => x.project || "닫힌 세션";
function loadRow(x) {
  const pc = x.key === "load:pc", hot = pc ? S.load.hot.map(o => o.kind) : x.hot, only = hot.length === 1 && hot[0] === "memory";
  const share = pc ? S.load.memory : x.memory / S.load.total * 100;
  const n = pc ? S.load.cpu : x.cpu;
  return h("li", null, button("pick", x.key, { class: `row ${pc ? "ct" : tint(x.project)}`, "aria-pressed": String(x.key === chosen()?.key) },
    pc ? h("span", { class: "pf s48 ct", "aria-hidden": "true" }, h("i", null, logo(TOWER))) : face(x, 48),
    h("span", { class: "t" }, h("span", { class: "l1" }, h("b", null, pc ? "PC 전체" : loadName(x)), h("span", { class: "use" + (hot.length ? " hot" : "") }, only ? `메모리 ${pct(share)}` : `CPU ${pct(n)}`)),
      !pc && x.session && h("span", { class: "pv" }, x.session),
      h("span", { class: "pv" }, pc ? (only ? `CPU ${pct(n)}` : `메모리 ${pct(share)}`) : `${x.programs.slice(0, 2).map(p => `${p[0]} ${p[1]}개`).join(", ")}, 메모리 ${size(x.memory)}`),
      meter(only ? share : n))));
}
const loadPlain = (name, cpu, memory, note) => h("li", { class: "row flat" }, h("span", { class: "t" }, h("span", { class: "l1" }, h("b", null, name), h("span", { class: "use" }, `CPU ${pct(cpu)}`)),
  h("span", { class: "pv two" }, `메모리 ${size(memory)}${note ? ". " + note : ""}`)));
function loadList() {
  if (!measured()) return slim() && h("div", { class: "why" }, loadWhy(), loadPast());
  const { rows, rest, defender, other } = S.load;
  return [S.load.lost && h("p", { class: "why" }, "어느 세션인지 확인하지 못하고 있어요. 마지막으로 읽은 목록으로 묶었어요."), h("ul", null, loadRow({ key: "load:pc" })), rows.length > 0 && [h("h2", null, "많이 쓰는 세션"), h("ul", null, rows.map(loadRow))], h("h2", null, "그 밖"),
    h("ul", null, rest[0] > 0 && loadPlain(`나머지 세션 ${rest[0]}개`, rest[1], rest[2]),
      loadPlain("Microsoft Defender", defender[0], defender[1], defender[2] && `${defender[2]}의 패키지 설치 때문일 수 있어요`), loadPlain("세션을 모르는 프로그램", other[0], other[1]))];
}
const card = (name, value, bar, note) => h("div", { class: "card" }, h("p", null, name), h("p", { class: "num" }, value), bar, h("small", null, note));
function loadPast() {
  const past = S.load?.past || [];
  if (!past.length) return pill("최근 7일에 과부하가 없었어요");
  return [...Map.groupBy(past, r => dayName(r.began))].map(([day, rows]) => [pill(day), h("div", { class: "card hist" }, h("ul", null, rows.map(r => h("li", null,
    h("b", null, `${r.kind === "cpu" ? "CPU" : "메모리"} 과부하, ${span(r.ended - r.began)} 동안`),
    h("span", null, `${r.share ? `${loadName(r)}에서 최고 ${pct(r.share)}` : "가장 많이 쓴 세션을 알 수 없었어요"}. PC 전체는 최고 ${pct(r.peak)}${r.cause ? `. ${loadCause(r)}` : r.defender >= 10 ? `. 같은 때 Microsoft Defender ${pct(r.defender)}` : ""}`),
    h("span", null, `${clock(new Date(r.began * 1000))}에 시작`)))))]);
}
function loadWhy() {
  const wait = !off() && S.load?.state === "wait";
  return [h("p", null, wait ? "몇 초 뒤에 나와요." : off() ? "관제탑이 꺼져 있어요." : `${S.load?.why || "이 PC에서는 사용량을 재지 않아요"}. 과부하 알림도 오지 않아요.`),
      !wait && !off() && S.load?.at > 0 && h("p", null, `마지막으로 잰 때는 ${clock(new Date(S.load.at * 1000))}이에요.`)];
}
function loadChat(x) {
  if (!x) {
    const wait = !off() && S.load?.state === "wait";
    return h("section", { class: "chat empty" }, h("p", { class: "big" }, wait ? "잠시만 기다려 주세요" : "지금 사용량은 몰라요"), loadWhy(), !wait && !off() && loadPast());
  }
  const back = slim() && button("back", "0", { class: "back", "aria-label": "목록으로" }, icon("back"));
  const { limits, hot } = S.load;
  if (x.key === "load:pc") {
    const cause = hot.find(o => o.sid), secs = limits.seconds < 60 ? `${limits.seconds}초` : span(limits.seconds);
    return h("section", { class: "chat ct" }, h("header", null, h("span", { class: "mark", "aria-hidden": "true" }, logo(TOWER)), back,
      h("span", { class: `pf ct s${slim() ? 42 : 56}`, "aria-hidden": "true" }, h("i", null, logo(TOWER))),
      h("div", null, h("h2", null, "PC 전체"), h("p", null, cause ? `${loadName(cause)}에서 가장 많이 쓰고 있어요` : hot.length ? "어느 세션 때문인지는 몰라요" : `최근 ${secs}의 평균이에요`))),
    h("div", { class: "log" }, h("div", { class: "in" }, h("div", { class: "duo" },
      card("CPU", pct(S.load.cpu), meter(S.load.cpu, { hot: hotKind("cpu"), line: limits.cpu }), `${limits.cpu}%가 ${secs} 이어지면 알려요`),
      card("메모리", pct(S.load.memory), meter(S.load.memory, { hot: hotKind("memory"), line: limits.memory }), `${limits.memory}%가 ${secs} 이어지면 알려요`)), hot.map(o => o.cause && pill(`${o.name} 과부하의 ${loadCause(o)}`)), loadPast())));
  }
  const mine = hot.filter(o => o.sid === x.sid);
  return h("section", { class: `chat ${tint(x.project)}` }, h("header", null, !look(x.project).img && h("span", { class: "mark", "aria-hidden": "true" }, logo(look(x.project).s)), back, face(x, slim() ? 42 : 56),
    h("div", null, h("h2", null, loadName(x)), h("p", null, `${x.session || "이름 없는 세션"}${x.gone ? ", 지금은 많이 쓰지 않아요. 마지막에 본 값이에요" : x.resting ? ", 쉬는 중이지만 프로그램이 돌고 있어요" : ""}`))),
  h("div", { class: "log" }, h("div", { class: "in" },
    mine.map(o => h("p", { class: "pill late" }, h("b", null, span(now() - o.began) + "째"), ` ${o.name}를 가장 많이 쓰고 있어요`)),
    h("div", { class: "duo" }, card("CPU", pct(x.cpu), meter(x.cpu), "PC 전체를 100%로 본 값"), card("메모리", size(x.memory), meter(x.memory / S.load.total * 100), `PC 메모리 ${Math.round(S.load.total / 2 ** 30)}GB 가운데`)),
    h("div", { class: "card" }, h("h3", null, "돌고 있는 프로그램"), h("table", { class: "tbl" }, h("thead", null, h("tr", null, ["이름", "개수", "CPU", "메모리"].map(t => h("th", { scope: "col" }, t)))),
      h("tbody", null, x.programs.map(p => h("tr", null, h("th", { scope: "row" }, p[0]), h("td", null, `${p[1]}개`), h("td", null, pct(p[2])), h("td", null, size(p[3]))))))),
    x.note && [h("div", { class: "msg me" }, h("div", { class: "b" }, h("p", { class: "mq" }, "관제탑이 세션에 보내는 글"), h("p", { class: "ma" }, x.note))),
      h("p", { class: "stat" }, x.told ? "세션에 전했어요" : "아직 전하지 못했어요. 세션이 명령을 끝내거나 새 지시를 받을 때 전해요"), x.phone && h("p", { class: "stat" }, "휴대폰으로 알렸어요")])),
  h("footer", null, h("div", { class: "bar form" }, h("span", null, "멈추거나 줄이는 것은 앱에서 해요"), button("lcopy", x.key, { class: "sub" }, "줄여 달라는 글 복사"),
    button("go", x.key, { class: "go" }, x.link ? "앱에서 열기" : "이름과 폴더 복사"))));
}

// --- 그리기 --------------------------------------------------------------------
function alerts() {
  const bars = !off() ? S.alerts.map(a => ["ask", ...a]) : [denied
    ? ["off", "이 주소로는 열 수 없어요.", "터미널에서 python -m tower open 을 실행해 주세요."]
    : ["off", "관제탑이 꺼져 있어요.", (readClock ? `${clock(readClock)}에 마지막으로 읽은 내용이에요. ` : "") + "앱의 세션은 그대로 움직이고 있으니 앱에서 확인해 주세요."]];
  const hot = tab !== "pc" && !off() && S.load?.hot || [];
  return h("div", { id: "alerts" }, hot.map(o => h("div", { class: "alert", role: "status" }, icon("ask"), h("p", null, h("b", null, `${o.name} 사용량이 ${span(now() - o.began)}째 높아요.`), " ", o.sid ? `${o.project || "닫힌 세션"}에서 ${pct(o.share)}를 쓰고 있어요.` : "어느 세션 때문인지는 몰라요.", " ", loadCause(o)),
    button("load", o.sid ? "load:" + o.sid : "load:pc", { class: "see" }, "보기"))), bars.map(([i, title, text]) => h("div", { class: "alert", role: "status" }, icon(i), h("p", null, h("b", null, title), " ", text))));
}
function times() {
  const t = now();
  for (const el of document.querySelectorAll("[data-ago]")) el.textContent = ago(t - el.dataset.ago);
  for (const el of document.querySelectorAll("[data-wait]")) {
    el.textContent = span(t - el.dataset.wait);
    el.className = "late" in el.dataset && t - el.dataset.wait >= LATE && !off() ? "late" : "";
  }
  for (const el of document.querySelectorAll("[data-moved]")) {
    const s = ago(t - el.dataset.moved);
    el.textContent = s === "방금" ? "방금 움직였어요" : `${s}에 움직였어요`;
  }
  for (const el of document.querySelectorAll("[data-waited]")) {
    const s = t - el.dataset.waited, late = s >= LATE, held = "held" in el.dataset;
    el.className = "pill" + (late && !held ? " late" : "");
    el.replaceChildren(h("b", null, span(s)), held ? " 기다렸어요" : late ? "째 기다리고 있어요. 30분을 넘겼어요" : "째 기다리고 있어요");
  }
}
let badge = -1;
/** 설치한 앱의 작업표시줄 아이콘에 기다리는 일의 수를 붙인다(W37). 쓸 수 없는 브라우저에서는 아무 일도 하지 않는다. */
function count() {
  const n = off() ? 0 : waiting().length;
  if (n === badge || !navigator.setAppBadge) return;
  badge = n;
  (n ? navigator.setAppBadge(n) : navigator.clearAppBadge()).catch(() => { /* 배지 없이 쓴다 */ });
}
const seen = {};
/** 달라졌을 때만 바꿔 그린다. */
function part(name, sign, make, place) {
  const s = JSON.stringify(sign);
  if (seen[name] === s) return;
  seen[name] = s;
  place(make());
}
/** 누르는 도중에 단추를 새로 만들면 누른 것이 사라진다. 뗄 때까지 미룬다. */
let pressing = false, missed = false;
function release() {
  pressing = false;
  if (missed) setTimeout(draw);                                   // 클릭을 먼저 처리한 뒤에 그린다
  missed = false;
}
document.addEventListener("pointerdown", () => { pressing = true; });
for (const up of ["pointerup", "pointercancel"]) document.addEventListener(up, release);
addEventListener("blur", release);
function draw() {
  if (pressing) return void (missed = true);
  count();
  const c = chosen(), small = slim(), stage = $("#stage"), main = $("#main");
  stage.className = `live ${off() ? "off" : ""} ${small ? "slim" : ""}`;
  const at = document.activeElement, key = at?.dataset?.act && [at.dataset.act, at.dataset.id];
  const own = at?.dataset?.own, mark = own !== undefined ? [at.selectionStart, at.selectionEnd] : null;
  const common = [tab, off(), denied, S.unsure, S.ready, S.sure, S.logos, small];

  part("alerts", [common, S.alerts, S.load?.hot.map(o => [o.kind, o.sid, o.project, o.cause, Math.round(o.share), span(now() - o.began)]), readClock?.getTime() * off()], alerts, el => $("#alerts").replaceWith(el));
  const showList = !small || !c, showChat = !small || !!c;
  if (!showList) { $(".list")?.remove(); delete seen.list; }
  if (!showChat) { $(".chat")?.remove(); delete seen.chat; }
  if (showList) {
    const plain = x => ({ ...x, moved: 0, questions: 0, background: 0 });
    part("list", [common, loadSign(), heading(), c?.key, waiting().map(plain), S.works.map(x => [plain(x), Math.floor(x.moved / 60)]), S.closed.map(plain), S.later, done()], list, el => {
      const old = $(".list"), top = old?.scrollTop || 0;
      if (old) old.replaceWith(el); else main.prepend(el);
      el.scrollTop = top;
    });
  }
  if (showChat && !composing) {
    const a = c && answers.get(c.key);
    const mineNow = a && [a.st, a.msg, a.retry, a.q.map(q => [q.own, [...q.on]])];
    const quiet = c && isLoad(c) ? c.key : c && isWork(c) ? { ...c, moved: Math.floor(c.moved / 60) } : c;
    part("chat", [common, tab === "pc" && [loadSign(), heading()], c && talking(c) && [talk.sid, talk.more, talk.state, [...talk.open]], quiet, c === hold, c && opened.has(c.key), picker, sending, mineNow, unpicked(), !c && [...new Set(S.works.map(w => w.project))]], () => chat(c), el => {
      const old = $(".chat"), same = draw.key === c?.key, log = $(".log"), top = log?.scrollTop || 0, under = log ? log.scrollHeight - top : 0;
      const end = c && isRecent(c) && (!same || !log || log.scrollHeight - top - log.clientHeight < 40);      // 처음 열었거나 맨 아래를 보고 있었다
      if (enter) el.classList.add("enter");
      if (old) old.replaceWith(el); else main.append(el);
      if ((same || end) && $(".log")) $(".log").scrollTop = end || RESULT[c && status(c)] ? 1e6 : top;
      if (keep && $(".log")) $(".log").scrollTop = keep === "end" ? 1e6 : keep === "top" ? 0 : keep === "stay" ? top : $(".log").scrollHeight - under;
      keep = "";
      draw.key = c?.key;
    });
  }
  const words = $(".pc .in2");
  if (words) {
    const now_ = chipWords();
    if (now_.textContent !== words.textContent) words.replaceWith(now_);
  }
  enter = false;
  keepPlace();
  times();
  if (document.activeElement === document.body) {
    if (mark) {
      const t = $(`[data-own="${own}"]`);
      t?.focus({ preventScroll: true });
      t?.setSelectionRange(...mark);
    } else if (key) {
      ([...document.querySelectorAll("#stage [data-act]")].find(b => b.dataset.act === key[0] && b.dataset.id === key[1])
        || $(small && key[0] === "pick" ? ".back" : ".row"))?.focus({ preventScroll: true });
    }
  }
}

// --- 읽기 ----------------------------------------------------------------------
/** 새로 읽은 것과 쓰던 답을 맞춘다. 답이 끝난 방은 다른 줄을 누를 때까지 붙잡아 둔다. */
function take(next) {
  const c = chosen();
  S = { gone: {}, recent: [], routines: [], ...next };
  readAt = performance.now();
  readClock = new Date();
  if (hold) {
    const st = S.gone[hold.key];
    if (st) answer(hold).st = st;
  } else if (c && !isLoad(c) && !isRecent(c) && !isWork(c) && !isGroup(c) && !S.items.concat(S.closed).some(x => x.key === c.key)) {
    if (touched(c) || status(c)) {
      hold = c;
      sel = c.key;
      answer(c).st = S.gone[c.key] || (["sent", "failed", "saved"].includes(status(c)) ? status(c) : "already");
    } else if (sel === c.key) sel = null;
  }
  for (const x of S.items) {
    const a = answers.get(x.key);
    if (!a) continue;
    if (x.answer_state) a.st = x.answer_state;
    if (a.hash !== x.hash && !a.st) {
      if (touched(x)) a.msg = "질문이 바뀌었어요. 다시 읽고 답해 주세요";
      a.hash = x.hash;
      a.q = x.questions.map((_, k) => ({ on: new Set(), own: a.q[k]?.own || false, text: a.q[k]?.text || "" }));
    }
  }
  const alive = new Set(rooms().map(x => x.key));
  for (const k of answers.keys()) if (!alive.has(k)) answers.delete(k);
}
async function read() {
  try {
    const r = await fetch("/state", { signal: AbortSignal.timeout(4000) });
    denied = r.status === 403;
    if (!r.ok) throw new Error(r.status);
    take(await r.json());
    fails = 0;
    fillTints();
  } catch {
    fails++;
  }
  draw();
}
async function loop() {
  await read();
  setTimeout(loop, 2000);
}
async function post(path, data) {
  const r = await fetch(path, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(data), signal: AbortSignal.timeout(8000) });
  return r.json();
}

// --- 누르기 --------------------------------------------------------------------
function toast(text) {
  const b = $("#toast"), bar = $(".chat .bar"), at = (bar || $(".chat") || document.body).getBoundingClientRect();
  if (at.width) {                               // 대화방의 입력 칸 바로 위, 가운데에 맞춘다
    b.style.left = at.left + at.width / 2 + "px";
    b.style.bottom = (bar ? innerHeight - at.top + 14 : 40) + "px";
    b.style.maxWidth = Math.min(at.width, innerWidth - 32) + "px";
  }
  b.textContent = text;
  b.hidden = false;
  clearTimeout(toast.t);
  toast.t = setTimeout(() => { b.hidden = true; }, 4200);
}
async function copy(text, done) {
  try {
    await navigator.clipboard.writeText(text);
    toast(done);
    return true;
  } catch {
    toast("복사하지 못했어요. 직접 골라 복사해 주세요: " + text);
  }
}
const copyPlace = x => copy(`${x.session}\n${x.cwd}`, `복사했어요: ${x.session || "이름 없는 세션"}, ${x.cwd}`);
async function change(path, data) {
  try {
    const r = await post(path, data);
    if (r.why) toast(r.why);
  } catch {
    toast("바꾸지 못했어요. 관제탑이 켜져 있는지 확인해 주세요.");
  }
  await read();
}
async function send(x) {
  const a = answer(x);
  if (copies(x)) {
    if (!await copy(`"${x.title}"에 대한 답: ${said(x, 0)}`, `답을 복사했어요. 앱의 "${x.session}" 세션에 붙여 넣어 주세요.`)) return;
    a.copied = true;
    if (x.link) location.href = x.link;
    return;
  }
  a.msg = "";
  sel = x.key;
  sending = true;
  draw();
  try {
    const r = await post("/answer", { key: x.key, hash: x.hash, answers: a.q.map(q => q.own ? { text: q.text } : { picks: [...q.on].sort((m, n) => m - n) }) });
    a.retry = r.state === "save_failed";
    if (["sent", "saved", "already"].includes(r.state)) a.st = r.state;
    else a.msg = r.why || "보내지 못했어요. 앱에서 답해 주세요";
    if (r.state === "changed") a.q.forEach(q => q.on.clear());
  } catch {
    a.msg = "보냈는지 확인하지 못했어요. 앱에서 확인해 주세요";
  }
  sending = false;
  await read();
}
async function image() {
  const input = h("input", { type: "file", accept: "image/png,image/jpeg,image/webp" }), project = chosen().project;
  input.onchange = async () => {
    if (!input.files[0]) return;
    let data, tint;
    try {
      const from = await createImageBitmap(input.files[0]), size = Math.min(from.width, from.height);
      const to = h("canvas", { width: 256, height: 256 });
      const g = to.getContext("2d");
      g.drawImage(from, (from.width - size) / 2, (from.height - size) / 2, size, size, 0, 0, 256, 256);
      const { pair, back } = pairOf(pixels(to));
      tint = pair;
      if (back) {
        g.globalCompositeOperation = "destination-over";       // 투명한 자리 뒤에 칠한다
        g.fillStyle = back;
        g.fillRect(0, 0, 256, 256);
      }
      data = to.toDataURL("image/png").split(",")[1];
    } catch {
      return toast("이 이미지는 읽지 못했어요. PNG, JPEG, WebP 이미지를 골라 주세요.");
    }
    change("/logo", { project, image: data, tint });
  };
  input.click();
}
document.addEventListener("click", e => {
  const b = e.target.closest("[data-act]");
  if (!b) return;
  const { act, id } = b.dataset, c = chosen();
  if (act === "pick" || act === "back") {
    picker = false;
    if (hold && hold.key !== id) hold = null;
    if (talk?.room !== id || isRecent(c)) talk = null;
    enter = act === "pick" && c?.key !== id;
    sel = act === "pick" ? id : null;
    if (sel) blank = false;
    return draw();
  }
  if (act === "load") {
    sel = id === "load:pc" && slim() ? null : id;
    talk = hold = null;
    picker = false;
    tab = "pc";
    return draw();
  }
  if (act === "tab") {
    if (id === tab) return;
    talk = null;
    blank = true;
    picker = false;
    hold = sel = null;
    tab = id;
    return draw();
  }
  if (!c) return;
  if (act === "talk") {
    sel = c.key;
    if (isRecent(c)) return openTalk(c, c.jobs[id].sid, c.jobs[id].at);
    if (!talking(c)) return openTalk(c, c.sid, c.since);
    talk = null;
    keep = "under";
    return draw();
  }
  if (act === "untalk") { talk = null; keep = "end"; return draw(); }
  if (act === "older") { talk.more += 3; keep = "under"; return draw(); }
  if (act === "mid") {
    if (!talk.open.delete(+id)) talk.open.add(+id);
    keep = "stay";
    return draw();
  }
  if (act === "job") {
    const j = c.jobs[id];
    if (!j.link) return copyPlace(j);
    location.href = j.link;
    return toast(`앱에서 "${j.session}" 세션을 열어요. 안 열리면 이름을 앱에서 찾아 주세요.`);
  }
  if (act === "opt") {
    const [k, n] = id.split(":"), q = answer(c).q[k];
    sel = c.key;
    answer(c).msg = "";
    if (n === "own") q.own = !q.own;
    else {
      q.own = false;
      const had = q.on.has(+n);
      if (!c.questions[k].multi) q.on.clear();
      if (had) q.on.delete(+n); else q.on.add(+n);
    }
    draw();
    if (n === "own" && q.own) $(`[data-own="${k}"]`)?.focus();
    return;
  }
  if (act === "send") return send(c);
  if (act === "paste") return copy(pasteText(c), "문장을 복사했어요. 세션에 붙여 넣어 주세요");
  if (act === "lcopy") return copy(LESS, `글을 복사했어요. 앱의 "${c.session}" 세션에 붙여 넣어 주세요.`);
  if (act === "logo" || act === "shut") {
    picker = act === "logo" && !picker;
    sel = c.key;
    draw();
    return $(picker ? ".pick [aria-pressed=true]" : ".lg")?.focus();
  }
  if (act === "sym") return change("/logo", { project: c.project, symbol: +id });
  if (act === "col") return change("/logo", { project: c.project, color: +id });
  if (act === "auto") return change("/logo", { project: c.project, reset: true });
  if (act === "img") return image();
  if (act === "more") {
    if (!opened.delete(id)) opened.add(id);
    sel = c.key;
    return draw();
  }
  if (act === "urgent") {
    sel = c.key;
    return change("/urgent", { key: id, on: !c.urgent });
  }
  if (act === "copy") return copyPlace(c);
  if (act === "go") {
    if (c.kind === "decision") return copy(c.doc_path, "결정 문서의 위치를 복사했어요");
    if (!c.link) return copyPlace(c);
    location.href = c.link;
    toast(`앱에서 "${c.session}" 세션을 열어요. 안 열리면 ${isWork(c) ? "이름을 앱에서" : "이름과 폴더를 복사해"} 찾아 주세요.`);
  }
});
document.addEventListener("input", e => {
  const k = e.target.dataset?.own, c = chosen();
  if (k === undefined || !c) return;
  sel = c.key;
  answer(c).q[k].text = e.target.value;
  $("#prog").textContent = progress(c);
  $("#send").disabled = left(c) > 0 || sending;
});
document.addEventListener("compositionstart", () => { composing = true; });
document.addEventListener("compositionend", () => { composing = false; });
document.addEventListener("keydown", e => {
  if (e.key !== "Escape" || !picker) return;
  picker = false;
  draw();
  $(".lg")?.focus();
});

// --- 목록 폭 --------------------------------------------------------------------
const grip = h("div", { id: "grip", role: "separator", "aria-orientation": "vertical", "aria-label": "목록 폭", title: "끌어서 목록 폭 바꾸기", tabindex: "0" });
const least = 290, most = () => Math.max(least, Math.min(640, innerWidth - (innerWidth > 980 ? 620 : 378)));     // 대화방이 읽을 만큼은 남긴다
let wide = 0;                                                   // 사용자가 정한 폭. 0이면 화면에 맞춘 처음 폭
try { wide = +localStorage.getItem("listWidth") || 0; } catch { /* 저장을 막은 브라우저 */ }
function widen(to) {
  const log = $(".log:has(.job)"), end = log && log.scrollHeight - log.scrollTop - log.clientHeight < 40;
  if (to) wide = Math.round(Math.min(most(), Math.max(least, to)));
  if (wide) $("#main").style.setProperty("--w", Math.min(most(), Math.max(least, wide)) + "px");
  for (const [k, v] of [["min", least], ["max", most()], ["now", grip.offsetLeft + 5]]) grip.setAttribute("aria-value" + k, v);
  if (end) log.scrollTop = 1e6;
}
function keepWidth() {
  try { localStorage.setItem("listWidth", wide); } catch { /* 이번에만 쓴다 */ }
}
grip.addEventListener("pointerdown", e => { if (e.button === 0) grip.setPointerCapture(e.pointerId); });
grip.addEventListener("pointermove", e => { if (grip.hasPointerCapture(e.pointerId)) widen(e.clientX - $("#main").getBoundingClientRect().left); });
grip.addEventListener("pointerup", () => { if (wide) keepWidth(); });
grip.addEventListener("keydown", e => {
  const step = { ArrowLeft: -20, ArrowRight: 20 }[e.key];
  if (!step) return;
  e.preventDefault();
  widen(grip.offsetLeft + 5 + step);
  keepWidth();
});
$("#main").append(grip);
widen();
addEventListener("resize", () => { widen(); draw(); });
loop();
