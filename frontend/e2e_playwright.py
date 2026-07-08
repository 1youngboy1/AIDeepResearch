#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Playwright 端到端测试:模拟真实用户在浏览器里点按钮,抓 console 报错。

用法:
  python e2e_playwright.py
"""
from __future__ import annotations

import asyncio
import sys
import time
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

from playwright.async_api import async_playwright, ConsoleMessage, Page

FRONTEND_URL = "http://127.0.0.1:5173/app/"
USERNAME = "zhangsan"
PASSWORD = "zhangsan"
# 模糊问题,跟用户报的原始报错场景一致(需求确认按钮触发)
QUESTION = "对比rag和agent的能力"


async def main() -> int:
    # 收集页面的 console 消息和 pageerror
    logs: list[str] = []

    def on_console(msg: ConsoleMessage) -> None:
        kind = msg.type
        if kind in ("error", "warning"):
            text = msg.text
            # 过滤掉 Sentry 内部的 noise 和 vite 的污染提醒
            if "Failed to load resource" in text:
                return
            logs.append(f"[console.{kind}] {text[:500]}")

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True, args=["--no-sandbox"])
        context = await browser.new_context(viewport={"width": 1280, "height": 800})
        page = await context.new_page()

        page.on("console", on_console)
        page.on("pageerror", lambda exc: logs.append(f"[pageerror] {exc!r}"[:500]))

        # 0) 打开首页
        print(f"[0] 打开 {FRONTEND_URL}")
        await page.goto(FRONTEND_URL, wait_until="domcontentloaded")

        # 1) 登录
        print("[1] 登录")
        # 输入用户名密码
        try:
            await page.wait_for_selector('input[name="username"], input[type="text"]:not([type="password"])', timeout=10000)
            await page.fill('input[name="username"]', USERNAME) if await page.query_selector('input[name="username"]') else await page.fill('input[type="text"]:first-of-type', USERNAME)
        except Exception:
            pass
        inputs = await page.query_selector_all("input")
        print(f"    找到 {len(inputs)} 个 input 框")
        if len(inputs) >= 2:
            await inputs[0].fill(USERNAME)
            await inputs[1].fill(PASSWORD)
        # 点登录按钮
        try:
            await page.click('button:has-text("登录")', timeout=5000)
        except Exception:
            try:
                await page.click('button[type="submit"]', timeout=5000)
            except Exception:
                pass
        # 登录成功后 SPA 会从 /login 跳到 /app/,把状态变成 loggedIn
        # 这里不再 wait_for_url(URL 可能变化慢),改等 WelcomeScreen 的 textarea 出现
        await page.wait_for_selector("textarea", timeout=15000)
        print("    登录成功,WelcomeScreen 出现")

        # 2) 发模糊问题
        print(f"[2] 发模糊问题: {QUESTION!r}")
        # 找 textarea
        await page.wait_for_selector("textarea", timeout=10000)
        await page.fill("textarea", QUESTION)
        # 按 Ctrl+Enter 提交,或者找"探索"/"发送"按钮
        try:
            await page.locator('button:has-text("探索")').first.click(timeout=3000)
        except Exception:
            try:
                await page.keyboard.press("Control+Enter")
            except Exception:
                pass
        print("    等待 plan 出炉 (最多 30s)")
        await page.wait_for_timeout(5_000)

        # 3) 等 plan 出,即"需求确认"按钮出现
        # 后端 18-25s 出 plan,但 worker 是单线程,前面任务可能让 plan 排队 → 等久点
        print("[3] 等 plan 出 + 『需求确认』按钮出现 (最多 90s)...")
        try:
            await page.wait_for_function(
                "() => document.body.innerText.includes('需求清晰度')",
                timeout=90_000,
            )
            print("    ✓ 检测到 plan 文本")
        except Exception as e:
            print(f"    ✗ 90s 内 plan 没出来: {e}")
            ts = int(time.time())
            shot = Path(f"D:/LLM leran/deepreseach/DeepResearch/frontend/e2e_screenshot_noplan_{ts}.png")
            await page.screenshot(path=str(shot), full_page=True)
            print(f"    截图: {shot}")
            try:
                txt = await page.evaluate("document.body.innerText")
                print(f"    页面文本(前 1500 字):\n{txt[:1500]}")
            except Exception:
                pass
            await browser.close()
            print_section("已收集的 logs:")
            for line in logs:
                print("  ", line)
            return 2

        # 等『需求确认』按钮可点击 — 30s 应该够
        confirm_btn = page.locator('button:has-text("需求确认")').first
        try:
            await confirm_btn.wait_for(timeout=30_000, state="visible")
            print("    ✓ 看到『需求确认』按钮")
        except Exception as e:
            print(f"    ✗ plan 出了但『需求确认』按钮还没出现: {e}")
            ts = int(time.time())
            shot = Path(f"D:/LLM leran/deepreseach/DeepResearch/frontend/e2e_screenshot_noconfirm_{ts}.png")
            await page.screenshot(path=str(shot), full_page=True)
            print(f"    截图: {shot}")
            await browser.close()
            print_section("已收集的 logs:")
            for line in logs:
                print("  ", line)
            return 2

        # 4) 点"需求确认" — 这是关键 race 触发点
        print("[4] 点『需求确认』(触发 unmount race)")
        await confirm_btn.click()
        # 让渲染稳定 + 继续收集 console(这是 race 最可能爆发的时间窗口)
        await page.wait_for_timeout(3_000)
        ts = int(time.time())
        shot_after = Path(f"D:/LLM leran/deepreseach/DeepResearch/frontend/e2e_screenshot_after_confirm_{ts}.png")
        await page.screenshot(path=str(shot_after), full_page=True)
        print(f"    截图: {shot_after}")

        await browser.close()

    print()
    print("=" * 56)
    print("  console / pageerror 收集结果")
    print("=" * 56)
    if not logs:
        print("  (无 error/warning) ✅")
    removechild_errors = [l for l in logs if "removeChild" in l or "removeChildNode" in l]
    shortcuts_errors = [l for l in logs if "shortcuts" in l]
    other = [l for l in logs if l not in removechild_errors and l not in shortcuts_errors]
    print(f"  removeChild 错: {len(removechild_errors)} 条")
    for l in removechild_errors:
        print("   ", l)
    print(f"  shortcuts 错:  {len(shortcuts_errors)} 条")
    for l in shortcuts_errors:
        print("   ", l)
    print(f"  其他 console.error/warning: {len(other)} 条")
    for l in other:
        print("   ", l)
    print()
    if removechild_errors:
        print("✗ 还有 removeChild race — 前端修复还没真的落地")
        return 3
    print("✓ console 里没有 removeChild — 修好了(或至少这次没触发)")
    return 0


def print_section(t: str) -> None:
    print()
    print("=" * 56)
    print(f"  {t}")
    print("=" * 56)


if __name__ == "__main__":
    try:
        rc = asyncio.run(main())
    except KeyboardInterrupt:
        print("中断")
        sys.exit(130)
    sys.exit(rc)
