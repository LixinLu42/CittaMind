const BACKEND_URL = process.env.BACKEND_INTERNAL_URL ?? "http://127.0.0.1:8100";

export const dynamic = "force-dynamic";
export const runtime = "nodejs";

export async function POST(request: Request) {
  const cookie = request.headers.get("cookie");
  const upstream = await fetch(`${BACKEND_URL}/api/chat/stream`, {
    method: "POST",
    headers: {
      "Content-Type": request.headers.get("content-type") ?? "application/json",
      ...(cookie ? { Cookie: cookie } : {})
    },
    body: await request.text(),
    cache: "no-store"
  });

  return new Response(upstream.body, {
    status: upstream.status,
    statusText: upstream.statusText,
    headers: {
      "Cache-Control": "no-cache, no-transform",
      "Content-Type": upstream.headers.get("content-type") ?? "text/event-stream",
      "X-Accel-Buffering": "no"
    }
  });
}
