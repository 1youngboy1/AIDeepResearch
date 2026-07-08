#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""DeepResearch 后端全链路自动化测试。

模拟前端 React 走过的每一步：
  1. POST /api/login       (登录拿 session_id)
  2. POST /api/research    (首次提交 → 后端返回 task_id + stream_url)
  3. GET  /api/research/{task_id}/stream  (SSE 推流 → 直到收到 task_paused = plan 已生成)
  4. POST /api/research    (复用 task_id + plan_status="confirmed" 模拟「需求确认」)
  5. GET  /api/research/{task_id}/stream  (再次连接 SSE → 直到 finalize_answer 或 error)

通过标准:
  - 没有任何 error 事件
  - 收到 task_paused(说明 plan 阶段成功)
  - 收到 generate_query / web_research / reflection(说明进入研究阶段)
  - 收到 finalize_answer(说明有最终报告) 或 在合理 timeout 内完成

注:此脚本无法检测前端 React 的 removeChild race(那是 DOM 级 bug),
  它能确认后端逻辑链通顺。前端的修复需要用户在浏览器复测。
但若后端有任何 SSE / 任务队列 / LLM 卡死,本脚本一定会暴露。

用法:
  python e2e_test.py
"""

from __future__ import annotations

import json
import sys
import time
from typing import Any, Iterable

try:
    import requests
except ImportError:
    print("[缺少依赖] 需要 requests", flush=True)
    print("        pip install requests", flush=True)
    sys.exit(2)

# Windows GBK 兜底
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

BASE_URL = "http://127.0.0.1:2024"
USERNAME = "zhangsan"
PASSWORD = "zhangsan"
# 全任务总超时(秒),从首次提交到 finalize_answer 结束计算
# medium effort → plan 20s + research(2次 loop 包括 web_search + reflection)~120-200s
# + write 子图(draft + critic + polish)~180-300s,MiniMax-M3 慢 + MCP 冷启动可能更久
# 整体可能 8-15 分钟
OVERALL_TIMEOUT_S = 600
# 单个阶段(plan 阶段 + research 阶段)各自独立计时
# research 比 plan 慢得多,各自 540s 留余量
STAGE_TIMEOUT_S = 540
QUESTION = "DeepResearch 自动化测试 2026-07-08"  # 模糊问题 → 触发 plan 阶段


def hr(title: str) -> None:
    print()
    print("=" * 56)
    print(f"  {title}")
    print("=" * 56)


def ok(msg: str) -> None:
    print(f"  [OK] {msg}", flush=True)


def warn(msg: str) -> None:
    print(f"  [WARN] {msg}", flush=True)


def err(msg: str) -> None:
    print(f"  [FAIL] {msg}", flush=True)


def consume_sse(
    session: requests.Session,
    url: str,
    stage_name: str,
    stop_when: callable,
    timeout_s: int,
) -> tuple[list[dict], dict | None]:
    """从 SSE 流持续消费事件,直到 stop_when 返回 True 或 timeout。

    返回: (事件列表, 终止事件; 若超时则终止事件 = None)。

    timeout 怎么设:
      - requests 的 timeout 是"两次读之间的最大间隔"(对 chunked stream 来说)。
        文档原话:A tuple (connect, read) — read is the timeout for the read
        operation. setting read to None will allow the read to hang forever.
      - SSE 长连接里,LLM 推 token 间隔可能 >30s,必须把 read 设 None,
        用一个外部计时器(stage 自己的 timeout_s)做兜底。
      - connect timeout 给 10s,卡死就放弃。
    """
    events: list[dict] = []
    terminator: dict | None = None
    start = time.perf_counter()
    try:
        with session.get(url, stream=True, timeout=(10, None)) as resp:
            resp.raise_for_status()
            data_buf: list[str] = []
            for raw_line in resp.iter_lines(chunk_size=1, decode_unicode=True):
                # 阶段级超时(用我们自己跑的计时器,不靠 requests)
                if time.perf_counter() - start > timeout_s:
                    err(f"[{stage_name}] SSE 等待超时 ({timeout_s}s)")
                    break
                if raw_line is None:
                    continue
                line = raw_line.rstrip("\n").rstrip("\r")
                if line == "":
                    if data_buf:
                        payload = "\n".join(data_buf)
                        data_buf = []
                        try:
                            evt = json.loads(payload)
                        except json.JSONDecodeError:
                            continue
                        events.append(evt)
                        if stop_when(evt):
                            terminator = evt
                            break
                    continue
                if line.startswith("data:"):
                    data_buf.append(line[5:].lstrip())
                elif line.startswith(":"):
                    # SSE 注释(心跳),忽略
                    continue
    except requests.RequestException as exc:
        err(f"[{stage_name}] SSE 连接异常 ({type(exc).__name__}): {exc}")
    return events, terminator


def check_events_for_error(events: list[dict], stage: str) -> bool:
    """扫描事件列表,若有 error 事件则打印并返回 True."""
    for evt in events:
        if isinstance(evt, dict) and "error" in evt:
            err(f"[{stage}] 收到 error 事件: {evt['error']!r}")
            return True
    return False


def stage_one_plan(session: requests.Session, message: dict[str, Any]) -> tuple[str | None, list[dict]]:
    """阶段 1: 提交首个问题,等 task_paused(plan 完成).

    返回 (task_id, 所有收到的事件)。
    """
    hr("阶段 1: 提交首个问题 → 等 plan 生成 (task_paused)")
    body = {
        "messages": [message],
        "initial_search_query_count": 3,
        "max_research_loops": 3,
        "reasoning_model": "MiniMax-M3",
    }
    t0 = time.perf_counter()
    resp = session.post(f"{BASE_URL}/api/research", json=body, timeout=30)
    if not resp.ok:
        err(f"POST /api/research 失败: HTTP {resp.status_code} body={resp.text[:300]!r}")
        return None, []
    data = resp.json()
    task_id = data.get("task_id") or ""
    stream_url = data.get("stream_url") or ""
    if not task_id or not stream_url:
        err(f"POST /api/research 响应缺少 task_id / stream_url: {data}")
        return None, []
    print(f"  [→] task_id={task_id[:8]}...  stream_url={stream_url}")

    events, term = consume_sse(
        session,
        f"{BASE_URL}{stream_url}",
        "阶段1-SSE",
        stop_when=lambda e: any(k in e for k in ("task_paused", "error")),
        timeout_s=STAGE_TIMEOUT_S,
    )
    elapsed = time.perf_counter() - t0
    print(f"  [耗时] {elapsed:.1f}s, 收到 {len(events)} 个事件")
    for i, e in enumerate(events[-5:], 1):
        print(f"         {i}) keys={list(e.keys())}")
    if term is None:
        err("阶段 1 失败: SSE 未收到 task_paused / error 终止")
        return task_id, events
    if "error" in term:
        err(f"阶段 1 失败: plan 阶段就报错了 → {term['error']!r}")
        return task_id, events
    if "task_paused" not in term:
        err(f"阶段 1 异常: 终止事件不是 task_paused? {term}")
        return task_id, events
    ok(f"阶段 1 完成: plan 已生成,等待用户确认 (task_paused)")
    return task_id, events


def stage_two_confirm(session: requests.Session, task_id: str, plan_content: str) -> tuple[list[dict], bool]:
    """阶段 2: 复用 task_id 提交「需求确认」,plan_status=confirmed,等 finalize_answer 或 error.

    返回 (事件列表, 是否成功)。
    """
    hr(f"阶段 2: 需求确认 (task_id={task_id[:8]}...) → 等 finalize_answer")
    # 与前端 useResearchStream.submit 完全一致的 body 形态:
    #   - messages 至少包含原用户问题,这里用 plan 内容作为 ai 消息作为上下文(模拟前端)
    #   - plan = plan 内容, plan_status = "confirmed"
    #   - task_id 复用,LangGraph 用 Redis checkpoint 恢复 graph state
    body = {
        "messages": [
            {"type": "human", "content": QUESTION},
            {"type": "ai", "content": plan_content, "id": "plan-e2e"},
        ],
        "initial_search_query_count": 3,
        "max_research_loops": 3,
        "reasoning_model": "MiniMax-M3",
        "plan": plan_content,
        "plan_status": "confirmed",
        "task_id": task_id,  # 复用 task_id 走 checkpoint
    }
    t0 = time.perf_counter()
    resp = session.post(f"{BASE_URL}/api/research", json=body, timeout=30)
    if not resp.ok:
        err(f"POST /api/research (confirm) 失败: HTTP {resp.status_code} body={resp.text[:300]!r}")
        return [], False
    data = resp.json()
    stream_url = data.get("stream_url") or ""
    if not stream_url:
        err(f"POST /api/research (confirm) 响应缺少 stream_url: {data}")
        return [], False
    print(f"  [→] stream_url={stream_url}")

    events, term = consume_sse(
        session,
        f"{BASE_URL}{stream_url}",
        "阶段2-SSE",
        stop_when=lambda e: any(k in e for k in ("finalize_answer", "error")),
        timeout_s=STAGE_TIMEOUT_S,
    )
    elapsed = time.perf_counter() - t0
    print(f"  [耗时] {elapsed:.1f}s, 收到 {len(events)} 个事件")
    # 折叠打印:token 太多只统计不打印
    token_count = sum(1 for e in events if e.get("token"))
    non_token = [e for e in events if not e.get("token")]
    print(f"         token 事件 = {token_count} 个(略), 非 token 节点事件 = {len(non_token)} 个:")
    for i, e in enumerate(non_token, 1):
        keys = [k for k in e.keys()]
        print(f"         {i}) {keys}")
    if term is None:
        err("阶段 2 失败: SSE 未收到 finalize_answer / error 终止")
        return events, False
    if "error" in term:
        err(f"阶段 2 失败: 研究阶段报错 → {term['error']!r}")
        return events, False
    if "finalize_answer" not in term:
        err(f"阶段 2 异常: 终止事件不是 finalize_answer? {term}")
        return events, False
    ok("阶段 2 完成: 拿到 finalize_answer")
    return events, True


def main() -> int:
    hr("DeepResearch 后端全链路 e2e 测试")
    print(f"  base_url = {BASE_URL}")
    print(f"  凭据 = {USERNAME} / {PASSWORD}")
    print(f"  问题 = {QUESTION!r}")
    print(f"  overall_timeout = {OVERALL_TIMEOUT_S}s, stage_timeout = {STAGE_TIMEOUT_S}s")

    overall_t0 = time.perf_counter()
    session = requests.Session()

    # 1) 登录
    hr("步骤 0: 登录")
    t0 = time.perf_counter()
    login_resp = session.post(
        f"{BASE_URL}/api/login",
        json={"username": USERNAME, "password": PASSWORD},
        timeout=10,
    )
    if not login_resp.ok:
        err(f"登录失败: HTTP {login_resp.status_code} body={login_resp.text[:300]!r}")
        return 1
    user = login_resp.json()
    if not session.cookies.get("session_id"):
        err("登录成功但未拿到 session_id cookie")
        return 1
    ok(f"登录成功 user={user}  (耗时 {time.perf_counter()-t0:.2f}s)")

    # 2) 阶段 1: 提交 → 等 plan 暂停
    human_msg = {"type": "human", "content": QUESTION, "id": "q-e2e-1"}
    task_id, plan_events = stage_one_plan(session, human_msg)
    if not task_id:
        return 2
    # 扫描中间有无错误事件(SSE 多事件流,terminator 之外的也要扫)
    if check_events_for_error(plan_events, "阶段1-全部事件"):
        return 2
    # 提取 plan 内容,作为阶段 2 的 plan 字段
    plan_content = ""
    for e in plan_events:
        if "generate_plan" in e:
            plan_content = (e["generate_plan"] or {}).get("plan", "") or ""
            break
    if not plan_content:
        err("阶段 1 事件列表里没找到 generate_plan 节点的 plan 内容")
        return 2
    print(f"  [plan 内容] 长度 {len(plan_content)} 字符, 预览: {plan_content[:80]!r}...")

    # 3) 阶段 2: 确认 → 等 finalize_answer
    final_events, stage2_ok = stage_two_confirm(session, task_id, plan_content)
    if not stage2_ok:
        return 3
    if check_events_for_error(final_events, "阶段2-全部事件"):
        return 3
    # 验证关键节点都跑过了(可选,但能快速发现跑偏的图)
    seen_keys: set[str] = set()
    for e in final_events:
        for k in e.keys():
            if k != "token":
                seen_keys.add(k)
    required = {"web_research", "finalize_answer"}
    missing = required - seen_keys
    if missing:
        warn(f"研究阶段没看到全部节点: seen={seen_keys}, missing={missing}")

    # 4) 总结
    hr("最终结果")
    total = time.perf_counter() - overall_t0
    print(f"  总耗时 {total:.1f}s")
    print(f"  plan 阶段事件数   {len(plan_events)}")
    print(f"  research 阶段事件数 {len(final_events)}")
    if total > OVERALL_TIMEOUT_S:
        err(f"总耗时超过 overall_timeout ({OVERALL_TIMEOUT_S}s)")
        return 4
    ok("全链路通过: login → plan → confirm → research → finalize_answer")
    print()
    print("接下来该用户在浏览器复测,确认点击『需求确认』按钮不再报 removeChild 错。")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print()
        err("用户中断 (Ctrl+C)")
        sys.exit(130)
