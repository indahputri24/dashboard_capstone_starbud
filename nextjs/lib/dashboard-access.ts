import "server-only";
import { SignJWT } from "jose";
import { createClient } from "./supabase-server";

const ADMIN_ROLE = process.env.STARBUD_ADMIN_ROLE ?? "admin";
// "app_metadata" (disarankan): user.app_metadata.role. "profiles": tabel public.profiles(id, role).
// Harus sama dengan ADMIN_ROLE_SOURCE di Streamlit.
const ROLE_SOURCE = process.env.STARBUD_ADMIN_ROLE_SOURCE ?? "app_metadata";
const TICKET_TTL_SECONDS = 60;

export type SessionInfo = { user: { id: string; email: string } | null; isAdmin: boolean };

/** Verifikasi sesi di server Next.js. getUser() memvalidasi token ke server Supabase Auth (bukan sekadar membaca cookie). */
export async function getSession(): Promise<SessionInfo> {
  const supabase = await createClient();
  const { data, error } = await supabase.auth.getUser();
  if (error || !data.user) return { user: null, isAdmin: false };
  const u = data.user;
  let role: unknown;
  if (ROLE_SOURCE === "profiles") {
    const { data: p } = await supabase.from("profiles").select("role").eq("id", u.id).single();
    role = p?.role;
  } else {
    role = u.app_metadata?.role; // JANGAN pakai user_metadata: bisa diubah pengguna sendiri
  }
  return { user: { id: u.id, email: u.email ?? "" }, isAdmin: role === ADMIN_ROLE };
}

/** Tiket sekali pakai untuk Streamlit. Bukan token Supabase; berlaku 60 detik; hanya untuk audience dashboard. */
export async function buatTiket(user: { id: string; email: string }): Promise<string> {
  const secret = process.env.DASHBOARD_TICKET_SECRET;
  if (!secret || secret.length < 32) throw new Error("DASHBOARD_TICKET_SECRET belum diatur (minimal 32 karakter).");
  return new SignJWT({ role: ADMIN_ROLE, email: user.email })
    .setProtectedHeader({ alg: "HS256", typ: "JWT" })
    .setSubject(user.id)
    .setIssuer("starbud-website")
    .setAudience("starbud-dashboard")
    .setIssuedAt()
    .setExpirationTime(`${TICKET_TTL_SECONDS}s`)
    .setJti(crypto.randomUUID())
    .sign(new TextEncoder().encode(secret));
}

export function urlDashboard(tiket: string): string {
  const base = (process.env.NEXT_PUBLIC_STREAMLIT_URL ?? "").replace(/\/$/, "");
  return `${base}/?embed=true&tiket=${encodeURIComponent(tiket)}`;
}
