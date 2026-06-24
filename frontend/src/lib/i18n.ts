export type Locale = "zh" | "en";

export const dictionaries = {
  zh: {
    languageLabel: "语言",
    common: {
      close: "关闭"
    },
    auth: {
      title: "登录 CittaMind",
      description: "请输入授权账号继续使用。",
      username: "账号",
      password: "密码",
      submit: "登录",
      checking: "检查登录状态",
      invalid: "账号或密码不正确。",
      logout: "退出登录"
    },
    header: {
      title: "今天想完成什么？"
    },
    status: {
      connecting: "连接中",
      online: "在线",
      unavailable: "服务不可用"
    },
    chat: {
      title: "新对话",
      running: "thinking...",
      initial: "我可以协助对话、研究、创作和项目执行。",
      starters: [
        { title: "分析项目", description: "梳理代码结构与风险", prompt: "请分析当前项目的结构、核心模块和主要风险。" },
        { title: "网页研究", description: "收集信息并整理来源", prompt: "研究商业 AI Agent 产品的主要方向，并整理关键结论。" },
        { title: "生成视觉", description: "创建产品视觉方案", prompt: "为 CittaMind 设计一套商业 AI 工作台视觉方案。" },
        { title: "编写代码", description: "规划并完成工程任务", prompt: "检查项目并提出下一步最有价值的工程优化。" }
      ],
      placeholder: "给 CittaMind 发送消息",
      send: "发送",
      inputLabel: "输入消息",
      backendDown: "服务暂时不可用，请稍后重试。",
      thinkingModes: {
        fast: "快速",
        auto: "自动",
        deep: "深思"
      }
    },
    capabilities: {
      title: "选择能力",
      names: {
        chat: "智能对话",
        vision: "视觉理解",
        image_generation: "图像生成",
        video_generation: "视频生成",
        speech: "语音合成",
        music: "音乐生成",
        coding_agent: "编码 Agent",
        project_automation: "项目自动化",
        web_research: "网页研究"
      },
      descriptions: {
        chat: "任务分解、知识问答与工作流编排。",
        vision: "图像理解、页面识别与多模态分析。",
        image_generation: "产品图、概念图与运营素材生成。",
        video_generation: "营销短片与流程演示生成。",
        speech: "播报、助手语音与内容分发。",
        music: "品牌音频与多媒体音乐生成。",
        coding_agent: "代码理解、实现规划与项目维护。",
        project_automation: "项目执行、任务追踪与流程自动化。",
        web_research: "信息检索、资料收集与竞品研究。"
      }
    }
  },
  en: {
    languageLabel: "Language",
    common: {
      close: "Close"
    },
    auth: {
      title: "Sign in to CittaMind",
      description: "Enter the authorized account to continue.",
      username: "Username",
      password: "Password",
      submit: "Sign in",
      checking: "Checking session",
      invalid: "Invalid username or password.",
      logout: "Sign out"
    },
    header: {
      title: "What would you like to accomplish?"
    },
    status: {
      connecting: "Connecting",
      online: "Online",
      unavailable: "Service unavailable"
    },
    chat: {
      title: "New chat",
      running: "thinking...",
      initial: "I can help with conversation, research, creation, and project execution.",
      starters: [
        { title: "Analyze project", description: "Map structure and risks", prompt: "Analyze the current project structure, core modules, and major risks." },
        { title: "Web research", description: "Gather and organize sources", prompt: "Research the main directions in commercial AI agents and summarize the findings." },
        { title: "Create visuals", description: "Develop a product visual", prompt: "Design a commercial AI workspace visual direction for CittaMind." },
        { title: "Write code", description: "Plan and execute engineering", prompt: "Inspect the project and propose the highest-value engineering improvement." }
      ],
      placeholder: "Message CittaMind",
      send: "Send",
      inputLabel: "Message input",
      backendDown: "The service is temporarily unavailable. Please try again.",
      thinkingModes: {
        fast: "Fast",
        auto: "Auto",
        deep: "Think"
      }
    },
    capabilities: {
      title: "Choose a capability",
      names: {
        chat: "Chat",
        vision: "Vision",
        image_generation: "Image Generation",
        video_generation: "Video Generation",
        speech: "Speech",
        music: "Music",
        coding_agent: "Coding Agent",
        project_automation: "Project Automation",
        web_research: "Web Research"
      },
      descriptions: {
        chat: "Task planning, knowledge work, and workflow orchestration.",
        vision: "Image understanding, screen analysis, and multimodal reasoning.",
        image_generation: "Product visuals, concepts, and operations assets.",
        video_generation: "Marketing clips and workflow demos.",
        speech: "Narration, assistant voice, and content distribution.",
        music: "Brand audio and multimedia music generation.",
        coding_agent: "Code understanding, implementation planning, and maintenance.",
        project_automation: "Project execution, task tracking, and automation.",
        web_research: "Research, source gathering, and competitive analysis."
      }
    }
  }
} as const;

export type AppCopy = (typeof dictionaries)[Locale];
