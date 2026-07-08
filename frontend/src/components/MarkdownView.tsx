import { Component, ErrorInfo, ReactNode } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

interface MarkdownViewProps {
  /** markdown 文本内容 */
  content: string;
  /** message.id,作为 React fiber 的稳定 key */
  messageId?: string;
  /** 自定义元素组件 map (比如 a / h1 / table 等) */
  components?: any;
}

/**
 * ReactMarkdown 的安全包装。
 *
 * 修复问题:React 19 + react-markdown 9 在 commitDeletion 阶段对部分 node subtree
 * 做删除时,出现 "NotFoundError: Failed to execute 'removeChild' on 'Node':
 * The node to be removed is not a child of this node."。stack 显示 React 在
 * commitMutationEffects → recursivelyTraverseMutationEffects 时,某个 fiber 的
 * DOM 节点已不在父节点 children 内。回退导致整页 ErrorBoundary 崩溃。
 *
 * 修复策略(两层防御):
 *
 * 1. MessageErrorBoundary:react-markdown 在某条消息失败时,
 *    只这条降级显示纯文本,不影响其他消息或外层 UI。
 *
 * 2. key={messageId}:让 React 把整条 markdown 树视为不可分割的单元,
 *    父组件状态变化导致 re-render 时,React 不会在内部状态机里保留过时 fiber,
 *    而是整体替换。这避免了 partial DOM detach 的窗口期。
 */
class MessageErrorBoundary extends Component<
  { children: ReactNode; fallback: ReactNode },
  { hasError: boolean }
> {
  state = { hasError: false };

  static getDerivedStateFromError() {
    return { hasError: true };
  }

  componentDidCatch(error: Error, _info: ErrorInfo) {
    // 单条消息降级,不再用 _info(React 给的 componentStack 上传到 Sentry 由外层 ErrorBoundary 做)
    // eslint-disable-next-line no-console
    console.warn(
      "[MarkdownView] 单条消息渲染失败,降级为纯文本:",
      error.message
    );
  }

  render() {
    if (this.state.hasError) {
      return this.props.fallback;
    }
    return this.props.children;
  }
}

export function MarkdownView({ content, messageId, components }: MarkdownViewProps) {
  // 把 messageId 变成稳定 key,React 用它区分 message 子树
  const safeContent =
    typeof content === "string" ? content : JSON.stringify(content ?? "");

  // 用 messageId + 一个简单 hash 让每次消息内容变化时整块 subtree 重建,
  // 避开了 React 19 fiber 在 commitDeletion 找不到 DOM 的 race
  // 用 length + 头尾字符做 fingerprint,避免每次解析 content 算 hash
  const fp = `${safeContent.length}-${safeContent.slice(0, 16)}-${safeContent.slice(-16)}`;
  const stableKey = `${messageId || "anon"}::${fp}`;

  // 内容极短(loading 占位)时不显示 markdown 解析,直接显示纯文本避免触发 react-markdown
  const fallback = (
    <pre className="whitespace-pre-wrap text-sm text-neutral-200">
      {safeContent}
    </pre>
  );

  return (
    <MessageErrorBoundary fallback={fallback}>
      <div key={stableKey}>
        <ReactMarkdown
          remarkPlugins={[remarkGfm]}
          components={components}
        >
          {safeContent}
        </ReactMarkdown>
      </div>
    </MessageErrorBoundary>
  );
}
