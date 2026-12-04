import type { Metadata } from "next";
import { redirect } from "next/navigation";
import { buatTiket, getSession, urlDashboard } from "@/lib/dashboard-access";
import DashboardFrame from "./DashboardFrame";

export const metadata: Metadata = {
  title: "Dashboard Analisis Produk | Starbud",
  robots: { index: false, follow: false },
};
export const dynamic = "force-dynamic"; // jangan pernah di-cache: tiap kunjungan menerbitkan tiket baru

const LOGIN_PATH = "/login"; // sesuaikan dengan halaman login website Starbud

export default async function DashboardAnalisisProdukPage() {
  // Perlindungan di server: visitor tidak pernah menerima tiket, jadi tidak ada jalan ke dashboard.
  const { user, isAdmin } = await getSession();
  if (!user) redirect(`${LOGIN_PATH}?next=/dashboard-analisis-produk`);
  if (!isAdmin) redirect("/");

  const streamlit = process.env.NEXT_PUBLIC_STREAMLIT_URL;
  if (!streamlit) throw new Error("NEXT_PUBLIC_STREAMLIT_URL belum diatur.");
  const src = urlDashboard(await buatTiket(user));

  return (
    <main style={{ background: "#F7F3EC", minHeight: "100dvh" }}>
      <div style={{ maxWidth: 1400, margin: "0 auto", padding: "16px 12px 24px" }}>
        <DashboardFrame initialSrc={src} streamlitOrigin={new URL(streamlit).origin} loginPath={LOGIN_PATH} />
      </div>
    </main>
  );
}
