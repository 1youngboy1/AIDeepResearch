// API配置 - 使用相对路径，通过 Vite 代理转发到后端
// 开发模式走 Vite proxy (/api → localhost:2024)
// 生产模式由 LangGraph runtime 直接服务
export const API_BASE_URL = "";

// 模型配置接口
export interface ModelConfig {
  model_id: string;
  display_name: string;
  icon: string;
  icon_color: string;
}

// 获取可用模型列表
export async function fetchAvailableModels(): Promise<ModelConfig[]> {
  try {
    const response = await fetch(`${API_BASE_URL}/api/models`, {
      credentials: "include",
    });
    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`);
    }
    const data = await response.json();
    return data.models || [];
  } catch (error) {
    console.error("获取模型列表失败:", error);
    // 返回默认模型列表作为降级方案
    return [
      { model_id: "MiniMax-M2.7-highspeed", display_name: "MiniMax M2.7 极速版", icon: "Zap", icon_color: "yellow-400" },
      { model_id: "MiniMax-M2.7",          display_name: "MiniMax M2.7",         icon: "Zap", icon_color: "orange-400" },
      { model_id: "MiniMax-M3",            display_name: "MiniMax M3",           icon: "Cpu",  icon_color: "purple-400" },
    ];
  }
}
