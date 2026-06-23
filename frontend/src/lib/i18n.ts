export type Locale = "zh" | "en";

export const dictionaries = {
  zh: {
    languageLabel: "语言",
    languageChinese: "中文",
    languageEnglish: "EN",
    common: {
      close: "关闭"
    },
    nav: {
      workspace: "对话",
      tasks: "任务",
      capabilities: "能力",
      traces: "追踪"
    },
    header: {
      eyebrow: "CittaMind",
      title: "今天想完成什么？",
      subtitle: "描述目标，选择需要的能力，然后开始。"
    },
    status: {
      connecting: "连接中",
      online: "在线",
      unavailable: "服务未连接",
      sandbox: "沙盒验证",
      realReady: "生产通道就绪"
    },
    metrics: {
      api: "API 状态",
      engine: "智能引擎",
      capabilities: "能力入口",
      tasks: "任务记录"
    },
    chat: {
      title: "新对话",
      ready: "就绪",
      running: "处理中",
      initial: "我可以协助对话、研究、创作和项目执行。",
      starters: [
        { title: "分析项目", description: "梳理代码结构与风险", prompt: "请分析当前项目的结构、核心模块和主要风险。" },
        { title: "网页研究", description: "收集信息并整理来源", prompt: "研究商业 AI Agent 产品的主要方向，并整理关键结论。" },
        { title: "生成视觉", description: "创建产品视觉方案", prompt: "为 CittaMind 设计一套商业 AI 工作台视觉方案。" },
        { title: "编写代码", description: "规划并完成工程任务", prompt: "检查项目并提出下一步最有价值的工程优化。" }
      ],
      starter: "",
      placeholder: "给 CittaMind 发送消息",
      tools: "选择能力",
      send: "发送",
      inputLabel: "输入消息",
      backendDown: "服务暂时不可用，请稍后重试。",
      agentCompleted: (taskId: string) => `任务已完成，编号 ${taskId}。`,
      capabilityCompleted: (name: string) => `${name}已完成。`
    },
    tasks: {
      title: "任务",
      refresh: "刷新任务",
      empty: "暂无任务记录",
      completed: "已完成",
      running: "运行中",
      queued: "排队中",
      failed: "失败"
    },
    traces: {
      title: "执行追踪",
      empty: "完成一次对话或能力调用后，这里会显示执行记录。",
      step: "能力执行",
      completed: "执行完成",
      count: (count: number) => `${count} 条记录`
    },
    capabilities: {
      title: "选择能力",
      active: (count: number) => `${count} 个能力`,
      empty: "能力正在加载。",
      run: "运行",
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
      },
      prompts: {
        chat: "总结 CittaMind 的能力编排链路。",
        vision: "分析一张项目架构截图可能包含的信息。",
        image_generation: "生成一个商业 AI 工作台的产品视觉概念。",
        video_generation: "生成一个项目自动化流程演示短视频概念。",
        speech: "生成一段 CittaMind 产品状态播报文案。",
        music: "生成一段适合编码与项目自动化场景的专注音乐提示词。",
        coding_agent: "检查代码库并提出安全的实现计划。",
        project_automation: "为本地 MVP 验证创建一个任务工作流。",
        web_research: "研究商业化 Agent 产品的市场表达方式。"
      }
    }
  },
  en: {
    languageLabel: "Language",
    languageChinese: "中文",
    languageEnglish: "EN",
    common: {
      close: "Close"
    },
    nav: {
      workspace: "Chat",
      tasks: "Tasks",
      capabilities: "Tools",
      traces: "Activity"
    },
    header: {
      eyebrow: "CittaMind",
      title: "What would you like to accomplish?",
      subtitle: "Describe the goal, choose a capability, and begin."
    },
    status: {
      connecting: "Connecting",
      online: "Online",
      unavailable: "Service offline",
      sandbox: "Sandbox",
      realReady: "Production ready"
    },
    metrics: {
      api: "API Status",
      engine: "Intelligence Engine",
      capabilities: "Capabilities",
      tasks: "Tasks"
    },
    chat: {
      title: "New chat",
      ready: "Ready",
      running: "Working",
      initial: "I can help with conversation, research, creation, and project execution.",
      starters: [
        { title: "Analyze project", description: "Map structure and risks", prompt: "Analyze the current project structure, core modules, and major risks." },
        { title: "Web research", description: "Gather and organize sources", prompt: "Research the main directions in commercial AI agents and summarize the findings." },
        { title: "Create visuals", description: "Develop a product visual", prompt: "Design a commercial AI workspace visual direction for CittaMind." },
        { title: "Write code", description: "Plan and execute engineering", prompt: "Inspect the project and propose the highest-value engineering improvement." }
      ],
      starter: "",
      placeholder: "Message CittaMind",
      tools: "Choose a capability",
      send: "Send",
      inputLabel: "Message input",
      backendDown: "The service is temporarily unavailable. Please try again.",
      agentCompleted: (taskId: string) => `Task completed. ID: ${taskId}.`,
      capabilityCompleted: (name: string) => `${name} completed.`
    },
    tasks: {
      title: "Tasks",
      refresh: "Refresh tasks",
      empty: "No task records yet",
      completed: "Completed",
      running: "Running",
      queued: "Queued",
      failed: "Failed"
    },
    traces: {
      title: "Activity",
      empty: "Complete a chat or capability call to see execution activity.",
      step: "Capability execution",
      completed: "Completed",
      count: (count: number) => `${count} records`
    },
    capabilities: {
      title: "Choose a capability",
      active: (count: number) => `${count} capabilities`,
      empty: "Capabilities are loading.",
      run: "Run",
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
      },
      prompts: {
        chat: "Summarize the CittaMind capability orchestration flow.",
        vision: "Analyze what a project architecture screenshot might contain.",
        image_generation: "Generate a product visual concept for a commercial AI workspace.",
        video_generation: "Generate a short video concept for automated project execution.",
        speech: "Create a short spoken product status update for CittaMind.",
        music: "Create a focus music prompt for coding and project automation.",
        coding_agent: "Inspect a codebase and propose a safe implementation plan.",
        project_automation: "Create a task workflow for local MVP verification.",
        web_research: "Research market positioning for commercial Agent products."
      }
    }
  }
} as const;

export type AppCopy = (typeof dictionaries)[Locale];
