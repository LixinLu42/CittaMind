export type Locale = "zh" | "en";

export const dictionaries = {
  zh: {
    languageLabel: "语言",
    languageChinese: "中文",
    languageEnglish: "EN",
    nav: {
      workspace: "工作台",
      tasks: "任务",
      capabilities: "能力",
      traces: "追踪"
    },
    header: {
      eyebrow: "商业化 AI Agent 工作台",
      title: "智能运营中枢",
      subtitle: "统一调度企业级多模态能力，面向团队任务执行、项目自动化和 AI 工作流编排。"
    },
    status: {
      connecting: "连接中",
      online: "在线",
      unavailable: "后端未连接",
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
      title: "对话执行",
      ready: "就绪",
      running: "执行中",
      initial: "CittaMind 已进入本地 MVP 模式。输入任务后，可以看到智能能力、任务编排与工具链路的执行追踪。",
      starter: "帮我规划一个商业化 AI Agent 工作流，并触发网页研究与多模态能力入口。",
      send: "发送",
      inputLabel: "输入任务",
      backendDown: "后端暂时不可用，请确认 8100 端口已启动。",
      agentCompleted: (taskId: string) => `任务已提交并完成本地编排。任务编号：${taskId}。当前通过沙盒能力验证链路，生产通道可在本地配置中开启。`
    },
    tasks: {
      title: "任务面板",
      refresh: "刷新任务",
      empty: "暂无任务记录",
      completed: "已完成",
      running: "运行中",
      queued: "排队中",
      failed: "失败"
    },
    traces: {
      title: "工具追踪",
      empty: "运行一次对话或能力后，这里会展示工具调用链路。",
      count: (count: number) => `${count} 条追踪`
    },
    capabilities: {
      title: "能力矩阵",
      active: (count: number) => `${count} 个入口`,
      empty: "正在等待能力元数据。",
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
        chat: "面向任务分解、知识问答和工作流编排的统一对话入口。",
        vision: "面向图像理解、页面识别和多模态分析的能力入口。",
        image_generation: "面向产品图、概念图和运营素材的生图能力入口。",
        video_generation: "面向营销短片、流程演示和自动化视频生成的能力入口。",
        speech: "面向播报、助手语音和内容分发的语音合成入口。",
        music: "面向品牌音频、氛围音乐和多媒体内容的音乐生成入口。",
        coding_agent: "面向代码理解、实现规划和项目维护的工程智能入口。",
        project_automation: "面向项目执行、任务追踪和内部流程自动化的工作流入口。",
        web_research: "面向信息检索、资料收集和竞品研究的搜索能力入口。"
      },
      prompts: {
        chat: "总结 CittaMind 商业化工作台的能力编排链路。",
        vision: "分析一张项目架构截图可能包含的信息。",
        image_generation: "生成一个商业 AI 工作台的产品视觉概念。",
        video_generation: "生成一个项目自动化流程演示短视频概念。",
        speech: "生成一段 CittaMind 产品状态播报文案。",
        music: "生成一段适合编码与项目自动化场景的专注音乐提示词。",
        coding_agent: "检查代码库并提出安全的实现计划。",
        project_automation: "为本地 MVP 验证创建一个任务工作流。",
        web_research: "搜索商业化 Agent 产品的接入要点与市场表达方式。"
      }
    }
  },
  en: {
    languageLabel: "Language",
    languageChinese: "中文",
    languageEnglish: "EN",
    nav: {
      workspace: "Workspace",
      tasks: "Tasks",
      capabilities: "Capabilities",
      traces: "Traces"
    },
    header: {
      eyebrow: "Commercial AI Agent Workspace",
      title: "Operations Console",
      subtitle: "A unified workspace for enterprise multimodal capabilities, task execution, project automation, and AI workflows."
    },
    status: {
      connecting: "Connecting",
      online: "Online",
      unavailable: "Backend offline",
      sandbox: "Sandbox",
      realReady: "Production ready"
    },
    metrics: {
      api: "API Status",
      engine: "Intelligence Engine",
      capabilities: "Capability Entrypoints",
      tasks: "Task Records"
    },
    chat: {
      title: "Chat Execution",
      ready: "Ready",
      running: "Running",
      initial: "CittaMind is running in local MVP mode. Send a task to inspect intelligent capabilities, orchestration, and tool traces.",
      starter: "Plan a commercial AI Agent workflow and trigger web research plus multimodal capability routing.",
      send: "Send",
      inputLabel: "Task input",
      backendDown: "Backend is not reachable. Check that port 8100 is running.",
      agentCompleted: (taskId: string) => `Task completed through local orchestration. Task ID: ${taskId}. Sandbox capabilities validate the flow; production channels can be enabled in local configuration.`
    },
    tasks: {
      title: "Task Panel",
      refresh: "Refresh tasks",
      empty: "No task records yet",
      completed: "Completed",
      running: "Running",
      queued: "Queued",
      failed: "Failed"
    },
    traces: {
      title: "Tool Trace",
      empty: "Run chat or a capability to inspect tool traces.",
      count: (count: number) => `${count} traces`
    },
    capabilities: {
      title: "Capability Matrix",
      active: (count: number) => `${count} entries`,
      empty: "Waiting for capability metadata.",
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
        chat: "Unified entrypoint for task planning, knowledge work, and workflow orchestration.",
        vision: "Capability entrypoint for image understanding, screen analysis, and multimodal reasoning.",
        image_generation: "Image generation entrypoint for product visuals, concepts, and operations assets.",
        video_generation: "Video generation entrypoint for marketing clips and workflow demos.",
        speech: "Speech synthesis entrypoint for narration, assistant voice, and content distribution.",
        music: "Music generation entrypoint for brand audio and multimedia content.",
        coding_agent: "Engineering intelligence entrypoint for code understanding, implementation planning, and project maintenance.",
        project_automation: "Workflow entrypoint for project execution, task tracking, and internal automation.",
        web_research: "Search boundary for research, source gathering, and competitive analysis."
      },
      prompts: {
        chat: "Summarize the CittaMind commercial workspace orchestration flow.",
        vision: "Analyze what a project architecture screenshot might contain.",
        image_generation: "Generate a product visual concept for a commercial AI workspace.",
        video_generation: "Generate a short video concept for automated project execution.",
        speech: "Create a short spoken product status update for CittaMind.",
        music: "Create a focus music prompt for coding and project automation.",
        coding_agent: "Inspect a codebase and propose a safe implementation plan.",
        project_automation: "Create a task workflow for local MVP verification.",
        web_research: "Search for commercial Agent product integration considerations and market positioning."
      }
    }
  }
} as const;

export type AppCopy = (typeof dictionaries)[Locale];
