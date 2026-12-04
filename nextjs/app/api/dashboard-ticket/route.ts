import { NextResponse } from "next/server";
import { buatTiket, getSession, urlDashboard } from "@/lib/dashboard-access";

export const dynamic = "force-dynamic";

// Dipanggil DashboardFrame untuk mendapat tiket baru (mis. sesi dashboard berakhir). Hanya admin yang sedang login.
export async function POST(request: Request) {
  const site = request.headers.get("sec-fetch-site");
  if (site && site !== "same-origin") return NextResponse.json({ error: "forbidden" }, { status: 403 });
  const { user, isAdmin } = await getSession();
  if (!user) return NextResponse.json({ error: "unauthenticated" }, { status: 401 });
  if (!isAdmin) return NextResponse.json({ error: "forbidden" }, { status: 403 });
  const src = urlDashboard(await buatTiket(user));
  return NextResponse.json({ src }, { headers: { "Cache-Control": "no-store" } });
}
