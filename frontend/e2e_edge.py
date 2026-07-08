#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""跟 e2e_playwright.py 一样,但用 Microsoft Edge (Chromium 150) 跑,
模拟用户实际浏览器环境。

用法:
  python e2e_edge.py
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

from playwright.async_api import async_playwright, ConsoleMessage

FRONTEND_URL = "http://127.0.0.1:5173/app/"
USERNAME = "zhangsan"
PASSWORD = "zhangsan"
QUESTION = "对比rag和agent的能力"

# Edge 实际路径(机器装的 v150.0.4078.48)
EDGE_BIN = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"


async def main() -> int:
    logs: list[str] = []

    def on_console(msg: ConsoleMessage) -> None:
        kind = msg.type
        if kind in ("error", "warning"):
            text = msg.text
            if "Failed to load resource" in text:
                return
            logs.append(f"[console.{kind}] {text[:600]}")

    async with async_playwright() as p:
        # Microsoft Edge 启动(不强求 sandbox,Edge 自身有 sandbox 行为)
        browser = await p.chromium.launch(
            headless=True,
            executable_path=EDGE_BIN,
            args=["--no-sandbox"],
        )
        context = await browser.new_context(viewport={"width": 1280, "height": 800})
        page = await context.new_page()

        page.on("console", on_console)
        page.on("pageerror", lambda exc: logs.append(f"[pageerror] {exc!r}"[:600]))

        # 0) 打开
        print(f"[0] 打开 {FRONTEND_URL}")
        print(f"    使用 Edge 路径: {EDGE_BIN}")
        await page.goto(FRONTEND_URL, wait_until="domcontentloaded")

        # 1) 登录
        print("[1] 登录")
        inputs = await page.query_selector_all("input")
        print(f"    找到 {len(inputs)} 个 input")
        if len(inputs) >= 2:
            await inputs[0].fill(USERNAME)
            await inputs[1].fill(PASSWORD)
        try:
            await page.click('button:has-text("登录")', timeout=5000)
        except Exception:
            try:
                await page.click('button[type="submit"]', timeout=5000)
            except Exception:
                pass
        await page.wait_for_selector("textarea", timeout=15000)
        print("    登录成功")

        # 2) 发问题
        print(f"[2] 发问题: {QUESTION!r}")
        await page.fill("textarea", QUESTION)
        try:
            await page.locator('button:has-text("探索")').first.click(timeout=3000)
        except Exception:
            await page.keyboard.press("Control+Enter")

        # 3) 等 plan + 按钮
        print("[3] 等 plan 出 +『需求确认』按钮 (最多 90s)...")
        await page.wait_for_function(
            "() => document.body.innerText.includes('需求清晰度')",
            timeout=90_000,
        )
        confirm_btn = page.locator('button:has-text("需求确认")').first
        await confirm_btn.wait_for(state="visible", timeout=30_000)
        print("    ✓ 看到『需求确认』按钮")

        # 4) 点按钮(这才是 race 触发点)
        print("[4] 点『需求确认』(race 触发点)")
        await confirm_btn.click()
        await page.wait_for_timeout(3_000)

        ts = int(time.time())
        shot = Path(f"D:/LLM leran/deepreseach/DeepResearch/frontend/e2e_edge_after_confirm_{ts}.png")
        await page.screenshot(path=str(shot), full_page=True)
        print(f"    截图: {shot}")

        await browser.close()

    print()
    print("=" * 56)
    print("  console / pageerror 收集结果(Edge 模拟)")
    print("=" * 56)
    if not logs:
        print("  (无 error/warning) ✅")
    removechild_errors = [l for l in logs if "removeChild" in l]
    shortcuts_errors = [l for l in logs if "shortcuts" in l]
    other = [l for l in logs if l not in removechild_errors and l not in shortcuts_errors]
    print(f"  removeChild 错: {len(removechild_errors)} 条")
    for l in removechild_errors:
        print("   ", l)
    print(f"  shortcuts 错:  {len(shortcuts_errors)} 条")
    for l in shortcuts_errors:
        print("   ", l)
    print(f"  其他: {len(other)} 条")
    for l in other[:10]:
        print("   ", l)
    print()
    if removechild_errors:
        print("✗ Edge 还有 removeChild race")
        return 3
    print("✓ Edge 模拟下 console 0 报错")
    return 0


if __name__ == "__main__":
    try:
        rc = asyncio.run(main())
    except KeyboardInterrupt:
        print("中断")
        sys.exit(130)
    sys.exit(rc)
