"use client";

import { useCallback, useEffect, useRef, useState } from "react";

const MSG_DITOLAK = "starbud:dashboard-akses-ditolak";
const MAKS_PERCOBAAN = 3; // batasi pembaruan otomatis agar tidak berulang tanpa henti

// Tinggi mengikuti layar (dikurangi header website); scroll terjadi di dalam dashboard. Ubah --header-h sesuai navbar.
const frameStyle: React.CSSProperties = {
  width: "100%",
  height: "calc(100dvh - var(--header-h, 96px))",
  minHeight: 720,
  border: 0,
  borderRadius: 16,
  background: "#FFFFFF",
  boxShadow: "0 1px 3px rgba(73,51,35,.12)",
};

export default function DashboardFrame({
  initialSrc,
  streamlitOrigin,
  loginPath,
}: {
  initialSrc: string;
  streamlitOrigin: string;
  loginPath: string;
}) {
  const [src, setSrc] = useState(initialSrc);
  const [versi, setVersi] = useState(0);
  const [loaded, setLoaded] = useState(false);
  const [gagal, setGagal] = useState(false);
  const percobaan = useRef(0);

  // Minta tiket baru ke server Next.js (hanya berhasil bila admin masih login di website).
  const muatUlang = useCallback(async () => {
    setGagal(false);
    setLoaded(false);
    try {
      const r = await fetch("/api/dashboard-ticket", { method: "POST", cache: "no-store" });
      if (r.status === 401) {
        window.location.href = `${loginPath}?next=/dashboard-analisis-produk`;
        return;
      }
      if (!r.ok) throw new Error(String(r.status));
      const { src: baru } = await r.json();
      setSrc(baru);
      setVersi((v) => v + 1);
    } catch {
      setGagal(true);
    }
  }, [loginPath]);

  // Streamlit memberi sinyal bila sesinya berakhir/ditolak. Origin pengirim diperiksa ketat.
  useEffect(() => {
    function onMessage(e: MessageEvent) {
      if (e.origin !== streamlitOrigin || e.data?.type !== MSG_DITOLAK) return;
      if (percobaan.current >= MAKS_PERCOBAAN) {
        setGagal(true);
        return;
      }
      percobaan.current += 1;
      void muatUlang();
    }
    window.addEventListener("message", onMessage);
    return () => window.removeEventListener("message", onMessage);
  }, [streamlitOrigin, muatUlang]);

  return (
    <div style={{ position: "relative" }}>
      {!loaded && !gagal && (
        <div aria-live="polite" style={{ position: "absolute", inset: 0, display: "grid", placeItems: "center", color: "#765139", fontWeight: 600 }}>
          Memuat Dashboard Analisis Produk...
        </div>
      )}
      {gagal && (
        <div role="alert" style={{ padding: 16, color: "#C65349" }}>
          Sesi dashboard berakhir atau tidak dapat dimuat.{" "}
          <button onClick={() => { percobaan.current = 0; void muatUlang(); }} style={{ textDecoration: "underline" }}>
            Muat ulang dashboard
          </button>
        </div>
      )}
      <iframe
        key={versi}
        title="Dashboard Analisis Produk Starbud"
        src={src}
        style={frameStyle}
        onLoad={() => setLoaded(true)}
        allow="clipboard-write"
        referrerPolicy="no-referrer"
      />
    </div>
  );
}
