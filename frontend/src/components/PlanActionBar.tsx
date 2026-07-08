import { useState, useCallback } from "react";

interface PlanActionBarProps {
  /** "需求确认"按钮点击 → 触发走研究阶段（plan_status=confirmed） */
  onConfirm: () => void;
  /**
   * "重新生成计划"按钮点击 → 把 textarea 内容作为新一轮 plan 的"用户反馈"
   * 传给后端（plan_status=unconfirmed），后端会基于历史重新生成 plan。
   */
  onRevise: (text: string) => void;
  /** 已经开始研究后所有按钮禁用 */
  researchStarted?: boolean;
  /** 父组件正在加载（比如正在重发请求） */
  disabled?: boolean;
}

// PlanActionBar: 朴素组件,不收 hidden prop,不 memo。
// 渲染完全跟随父级 conditional JSX 控制显隐。
function PlanActionBar({
  onConfirm,
  onRevise,
  researchStarted,
  disabled,
}: PlanActionBarProps) {
  const [feedback, setFeedback] = useState("");

  const canRevise = feedback.trim().length > 0;
  const isLocked = Boolean(researchStarted) || Boolean(disabled);

  const handleRevise = useCallback(() => {
    if (!canRevise) return;
    onRevise(feedback.trim());
  }, [canRevise, feedback, onRevise]);

  const handleConfirm = useCallback(() => {
    onConfirm();
  }, [onConfirm]);

  const handleChange = useCallback(
    (e: React.ChangeEvent<HTMLTextAreaElement>) => {
      setFeedback(e.target.value);
    },
    [],
  );

  return (
    <div className="mt-3 space-y-2 border-t border-neutral-700 pt-3">
      {/* 补充信息输入框 */}
      <div>
        <div className="text-xs text-neutral-400 mb-1">
          补充信息（可选）：回答计划中的问题 2/3…，或调整研究方向
        </div>
        <textarea
          value={feedback}
          onChange={handleChange}
          placeholder='例如：按"软件测试"方向展开；时间范围限定 2025 年；附带对比 LangChain…'
          rows={2}
          disabled={isLocked}
          className={
            "flex w-full rounded-md border border-neutral-600 bg-neutral-700 " +
            "px-3 py-2 text-sm text-neutral-100 placeholder:text-neutral-500 " +
            "focus:outline-none focus:border-blue-500 focus:ring-1 " +
            "focus:ring-blue-500 disabled:opacity-50 resize-none"
          }
        />
      </div>

      {/* 双按钮 - 用原生 button */}
      <div className="flex items-center justify-between gap-2">
        <div className="text-xs text-neutral-500">
          {canRevise
            ? `已输入 ${feedback.trim().length} 字,可让 AI 重新生成计划`
            : "保持默认研究方向,或填写补充信息后点击重新生成"}
        </div>
        <div className="flex gap-2 shrink-0">
          <button
            type="button"
            onClick={handleRevise}
            disabled={!canRevise || isLocked}
            className="inline-flex items-center justify-center rounded-md text-sm font-medium transition-colors cursor-pointer select-none disabled:opacity-50 disabled:cursor-not-allowed h-9 px-3 border border-neutral-600 text-neutral-200 bg-transparent hover:bg-neutral-700"
          >
            重新生成计划
          </button>
          <button
            type="button"
            onClick={handleConfirm}
            disabled={isLocked}
            className="inline-flex items-center justify-center rounded-md text-sm font-medium transition-colors cursor-pointer select-none disabled:opacity-50 disabled:cursor-not-allowed h-9 px-3 bg-blue-600 text-white hover:bg-blue-500"
          >
            {researchStarted ? "研究中…" : "需求确认 →"}
          </button>
        </div>
      </div>
    </div>
  );
}

export { PlanActionBar };
