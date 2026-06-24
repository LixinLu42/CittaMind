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
    usage: {
      label: "额度",
      daily: "今日",
      window5h: "5小时",
      depleted: "额度不足"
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
      title: "选择模式",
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
        chat: "通用对话，可按需求调用生成、搜索、识图和文件能力。",
        vision: "只启用图像理解工具，用于识图、OCR 与视觉问答。",
        image_generation: "只启用图像生成工具，结果会作为图片附件展示。",
        video_generation: "只启用视频生成/查询工具，适合创建或查询视频任务。",
        speech: "只启用语音合成工具，生成可播放音频。",
        music: "只启用音乐生成工具，生成可播放音乐。",
        coding_agent: "代码解释、编写与调试；长代码可附加为文件。",
        project_automation: "项目规划和执行建议，偏文本流程管理。",
        web_research: "只启用网页搜索工具，用于当前信息和资料整理。"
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
    usage: {
      label: "Quota",
      daily: "Today",
      window5h: "5h",
      depleted: "Low quota"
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
      title: "Choose mode",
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
        chat: "General chat that can call generation, search, vision, and file capabilities when needed.",
        vision: "Only image understanding tools for OCR and visual Q&A.",
        image_generation: "Only image generation tools; results render as image attachments.",
        video_generation: "Only video creation/status tools for video tasks.",
        speech: "Only speech synthesis tools; results render as audio.",
        music: "Only music generation tools; results render as playable music.",
        coding_agent: "Code explanation, writing, and debugging; long code can attach as files.",
        project_automation: "Text-first project planning and execution guidance.",
        web_research: "Only web search tools for current, source-backed research."
      }
    }
  }
} as const;

export type AppCopy = (typeof dictionaries)[Locale];
