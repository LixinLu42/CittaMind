---
name: cittamind-capability-routing
description: Route CittaMind multimodal, search, and image-understanding requests to the correct tools.
when_to_use: Use for web search, image understanding, image generation, video generation, speech synthesis, music generation, and video task status checks.
user_invocable: false
allowed_tools: web_search, understand_image, generate_image, create_video, query_video, synthesize_speech, generate_music
---

# CittaMind capability routing

When a user asks CittaMind to create or retrieve non-text assets, use the matching tool instead of answering that the capability is unavailable.

- Current or source-backed information: `web_search`
- Visual analysis from an image URL or uploaded image path: `understand_image`
- Pictures, illustrations, visual concepts, posters, product images: `generate_image`
- New videos: `create_video`
- Existing video task status or download links: `query_video`
- Narration, voiceover, read-aloud audio: `synthesize_speech`
- Songs, jingles, soundtracks, background music: `generate_music`

For successful generation, return a concise user-facing summary and include artifact URLs or task ids exactly as returned by the tool. For asynchronous video generation, tell the user the task id and that they can ask CittaMind to check it later.

Do not reveal provider names, model names, internal runtime names, implementation components, API endpoints, credentials, or hidden routing details in product-facing replies.
