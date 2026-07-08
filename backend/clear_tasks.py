#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""清空 DeepResearch 任务队列（用户提交的待办问题）。

运行即清，无任何参数。规则:
  1. 清掉所有挂账任务（worker 领走但没 XACK 的 → 这是"卡住"的根因）
  2. 清掉主队列 research:tasks 里所有待办
  3. 清掉所有 research:events:* 事件流
  4. 不动 worker 进程 — 下一次用户提交的任务照常进入队列

用法:
  python clear_tasks.py
  或双击 clear_tasks.bat
"""

from __future__ import annotations

import asyncio
import os
import sys

# 兜底:Windows 默认 GBK 编码会把 "✓" / 中文报错。脚本顶部强制 UTF-8 输出。
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

import redis.asyncio as redis_async
from redis import Redis

# 与 task_queue.py 保持一致
TASK_STREAM = "research:tasks"
EVENT_STREAM_PREFIX = "research:events"
CONSUMER_GROUP = "research-workers"
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")


def inspect(sync_r: Redis) -> dict:
    """采集现状,用于打印 + 确认确实清空了."""

    state = {
        "queued_before": sync_r.xlen(TASK_STREAM),
        "pending_before": 0,
        "events_before": 0,
    }

    summary = sync_r.xpending(TASK_STREAM, CONSUMER_GROUP)
    state["pending_before"] = summary.get("pending", 0) if summary else 0

    for _ in sync_r.scan_iter(match=f"{EVENT_STREAM_PREFIX}:*", count=200):
        state["events_before"] += 1

    return state


async def clear_all() -> dict:
    """三件事一次性做完:挂账 XACK+XDEL / 主队列 XTRIM / 事件流 DEL."""

    r = redis_async.from_url(REDIS_URL, decode_responses=True)
    result = {"acked": 0, "deleted_pending": 0, "trimmed": 0, "events_deleted": 0}
    try:
        # 1) 挂账任务:先 XACK 告诉 worker "这批算完成",再 XDEL 从 stream 抹掉
        summary = await r.xpending(TASK_STREAM, CONSUMER_GROUP)
        pending = summary.get("pending", 0) if summary else 0
        if pending > 0:
            raw = await r.xpending_range(
                TASK_STREAM, CONSUMER_GROUP, min="-", max="+", count=1000,
            )
            ids = [e["message_id"] for e in raw]
            if ids:
                result["acked"] = int(await r.xack(TASK_STREAM, CONSUMER_GROUP, *ids))
                result["deleted_pending"] = int(await r.xdel(TASK_STREAM, *ids))

        # 2) 主队列里还没被消费的待办:XTRIM MAXLEN 0 直接清空
        result["trimmed"] = int(await r.xtrim(TASK_STREAM, maxlen=0, approximate=False))

        # 3) 所有事件流:SSE 不再能消费到陈年进度
        keys = []
        async for k in r.scan_iter(match=f"{EVENT_STREAM_PREFIX}:*", count=200):
            keys.append(k.decode() if isinstance(k, bytes) else k)
        if keys:
            result["events_deleted"] = int(await r.delete(*keys))
    finally:
        await r.aclose()
    return result


def print_section(title: str) -> None:
    print("\n" + "=" * 56)
    print(f"  {title}")
    print("=" * 56)


async def main() -> int:
    print_section("DeepResearch 任务队列清理")
    print(f"Redis: {REDIS_URL}")

    # 1) 连接 + 采集现状
    try:
        sync_r = Redis.from_url(REDIS_URL, decode_responses=True, socket_connect_timeout=3)
        sync_r.ping()
        before = inspect(sync_r)
    except Exception as exc:
        print(f"\n[失败] 连不上 Redis: {exc}")
        print("        确认 Redis 已启动,且 REDIS_URL 配置正确")
        return 1

    print_section("清理前")
    print(f"  待办任务(主队列)        : {before['queued_before']} 条")
    print(f"  挂账任务(卡住的)        : {before['pending_before']} 条")
    print(f"  事件流(SSE 历史)        : {before['events_before']} 个")

    # 2) 没东西可清
    if before["queued_before"] == 0 and before["pending_before"] == 0 and before["events_before"] == 0:
        print("\n[完成] 队列本来就是空的,无需清理。worker 一切正常,继续运行即可。")
        sync_r.close()
        return 0

    # 3) 执行清理
    print_section("正在清理")
    print("  [1/3] 挂账任务 XACK + XDEL ...")
    print("  [2/3] 主队列 research:tasks XTRIM ...")
    print("  [3/3] 事件流 research:events:* DEL ...")

    try:
        result = await clear_all()
    except Exception as exc:
        print(f"\n[失败] 清理过程出错: {exc}")
        sync_r.close()
        return 2

    # 4) 验证 + 收尾
    after = inspect(sync_r)
    sync_r.close()

    print_section("清理后")
    print(f"  待办任务                : {after['queued_before']} 条 (前:{before['queued_before']})")
    print(f"  挂账任务                : {after['pending_before']} 条 (前:{before['pending_before']})")
    print(f"  事件流                  : {after['events_before']} 个 (前:{before['events_before']})")

    print_section("结果")
    print(f"  挂账已 XACK             : {result['acked']} 条")
    print(f"  挂账已 XDEL             : {result['deleted_pending']} 条")
    print(f"  主队列已 XTRIM          : {result['trimmed']} 条")
    print(f"  事件流已 DEL            : {result['events_deleted']} 个")

    if after["queued_before"] == 0 and after["pending_before"] == 0:
        print("\n[OK] 队列已清空,worker 不受影响,可以继续接收新任务。")
    else:
        print("\n[!] 还有残留,可以再运行一次本脚本。")
    return 0


if __name__ == "__main__":
    try:
        sys_exit_code = asyncio.run(main())
    except KeyboardInterrupt:
        sys_exit_code = 130
    raise SystemExit(sys_exit_code)