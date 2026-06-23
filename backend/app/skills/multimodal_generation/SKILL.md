# Multimodal Generation

Use this skill for image, video, speech, and music generation workflows.

Current behavior:

- Registers generation tools for image, video, speech, and music requests.
- Video generation is asynchronous: create a task first, then query status by task id.
- Generated audio is saved as a downloadable CittaMind artifact.
- Product-facing responses must describe only the CittaMind capability and returned artifact/task id.
