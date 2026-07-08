import { createRoot } from "react-dom/client";
import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import "./global.css";
import { AuthProvider, useAuth } from "./context/AuthContext.tsx";
import App from "./App.tsx";
import { LoginPage } from "./components/LoginPage.tsx";
import { ErrorBoundary } from "./components/ErrorBoundary.tsx";
import type { ReactNode } from "react";

// Sentry 已移除(对齐 DeepResearch-06-全面版)。
// 历史原因: Sentry replayIntegration() 在 React 18 + Radix Slot unmount race
// 时会监听 DOM mutation 与 React reconciler 抢节点,触发 removeChild 错误 + shortcuts undefined。
// 当前改为:ErrorBoundary 捕获前端渲染异常,只 console.error 让开发者看到;
// 不再连 Sentry 后端。如果以后重新接入,先确保只集成 errors + tracing,
// 永远不要再加 replay/session-replay。

function ProtectedRoute({ children }: { children: ReactNode }) {
  const { loggedIn, loading } = useAuth();

  if (loading) {
    return (
      <div className="h-screen flex items-center justify-center bg-neutral-800">
        <div className="text-neutral-400 text-lg">加载中...</div>
      </div>
    );
  }

  if (!loggedIn) {
    return <Navigate to="/login" replace />;
  }

  return <>{children}</>;
}

function PublicRoute({ children }: { children: ReactNode }) {
  const { loggedIn, loading } = useAuth();

  if (loading) {
    return (
      <div className="h-screen flex items-center justify-center bg-neutral-800">
        <div className="text-neutral-400 text-lg">加载中...</div>
      </div>
    );
  }

  if (loggedIn) {
    return <Navigate to="/" replace />;
  }

  return <>{children}</>;
}

createRoot(document.getElementById("root")!).render(
  // 注意：去掉 <StrictMode>！
  // React 19 + Radix 老版本组合下,StrictMode 的 double-invoke 会触发
  // `shortcuts` undefined 等内部 race，最终导致 React 19 默认 unmount 整个 root（白屏）。
  // 真正的兜底由 ErrorBoundary 完成。
  <ErrorBoundary>
    <BrowserRouter>
      <AuthProvider>
        <Routes>
          <Route
            path="/login"
            element={
              <PublicRoute>
                <LoginPage />
              </PublicRoute>
            }
          />
          <Route
            path="/*"
            element={
              <ProtectedRoute>
                <App />
              </ProtectedRoute>
            }
          />
        </Routes>
      </AuthProvider>
    </BrowserRouter>
  </ErrorBoundary>
);
