import { NextRequest, NextResponse } from "next/server";

const BACKEND_URL = process.env.BACKEND_URL || process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
const BACKEND_API_TOKEN = process.env.BACKEND_API_TOKEN || "ladorani-dev-token-change-in-production";

async function proxyRequest(
  req: NextRequest,
  context: { params: Promise<{ path: string[] }> }
): Promise<NextResponse> {
  const { path } = await context.params;
  const targetPath = path.join("/");
  const search = req.nextUrl.search || "";
  const targetUrl = `${BACKEND_URL.replace(/\/$/, "")}/api/${targetPath}${search}`;

  const headers = new Headers();
  headers.set("X-API-Token", BACKEND_API_TOKEN);
  const contentType = req.headers.get("content-type");
  if (contentType) {
    headers.set("Content-Type", contentType);
  }

  const init: RequestInit = {
    method: req.method,
    headers,
    cache: "no-store",
  };

  if (!["GET", "HEAD"].includes(req.method)) {
    const body = await req.arrayBuffer();
    init.body = body;
  }

  try {
    const upstream = await fetch(targetUrl, init);
    if (upstream.status === 204) {
      return new NextResponse(null, { status: 204 });
    }
    const respHeaders = new Headers();
    const upType = upstream.headers.get("content-type");
    if (upType) respHeaders.set("Content-Type", upType);
    const disp = upstream.headers.get("content-disposition");
    if (disp) respHeaders.set("Content-Disposition", disp);

    const data = await upstream.arrayBuffer();
    return new NextResponse(data, { status: upstream.status, headers: respHeaders });
  } catch (err) {
    return NextResponse.json(
      { detail: err instanceof Error ? err.message : "Backend service unavailable" },
      { status: 502 }
    );
  }
}

export async function GET(req: NextRequest, ctx: { params: Promise<{ path: string[] }> }) {
  return proxyRequest(req, ctx);
}
export async function POST(req: NextRequest, ctx: { params: Promise<{ path: string[] }> }) {
  return proxyRequest(req, ctx);
}
export async function PUT(req: NextRequest, ctx: { params: Promise<{ path: string[] }> }) {
  return proxyRequest(req, ctx);
}
export async function PATCH(req: NextRequest, ctx: { params: Promise<{ path: string[] }> }) {
  return proxyRequest(req, ctx);
}
export async function DELETE(req: NextRequest, ctx: { params: Promise<{ path: string[] }> }) {
  return proxyRequest(req, ctx);
}
