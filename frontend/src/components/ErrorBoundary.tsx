import { Component, ErrorInfo, ReactNode } from "react";
import { Button } from "@/components/ui/button";

interface ErrorBoundaryProps {
  children: ReactNode;
  /** 自定义错误标题（可选） */
  title?: string;
}

interface ErrorBoundaryState {
  hasError: boolean;
  error: Error | null;
}

/**
 * 全局 Error Boundary。
 * - 捕获 React 渲染阶段任意子组件抛出的错误
 * - 控制台打印错误,让开发者能看到
 * - 不再上报 Sentry(参考 DeepResearch-06-全面版,简化前端依赖)
 * - 渲染友好的降级 UI,而不是白屏
 */
export class ErrorBoundary extends Component<ErrorBoundaryProps, ErrorBoundaryState> {
  state: ErrorBoundaryState = { hasError: false, error: null };

  static getDerivedStateFromError(error: Error): Partial<ErrorBoundaryState> {
    return { hasError: true, error };
  }

  componentDidCatch(error: Error, info: ErrorInfo): void {
    // 控制台打印(本地/Playwright/任何前端脚本都能看到)
    // eslint-disable-next-line no-console
    console.error("[ErrorBoundary] 捕获到渲染异常:", error, info);
  }

  handleReload = () => {
    window.location.reload();
  };

  handleReset = () => {
    this.setState({ hasError: false, error: null });
  };

  render() {
    if (this.state.hasError) {
      return (
        <div className="flex flex-col items-center justify-center h-screen bg-neutral-800 text-neutral-100 px-6 gap-4">
          <div className="text-3xl font-bold text-red-400">出错了</div>
          <div className="text-sm text-neutral-400 max-w-xl text-center">
            页面渲染时出现异常。可以重试或刷新页面恢复。
          </div>
          <pre className="text-xs bg-neutral-900 p-3 rounded max-w-2xl overflow-auto max-h-40 text-red-300">
            {this.state.error?.message}
          </pre>
          <div className="flex gap-3">
            <Button variant="default" onClick={this.handleReset}>
              重试
            </Button>
            <Button variant="destructive" onClick={this.handleReload}>
              刷新页面
            </Button>
          </div>
        </div>
      );
    }
    return this.props.children;
  }
}
