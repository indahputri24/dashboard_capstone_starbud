// Gabungkan ke next.config.js. frame-src hanya perlu bila website sudah memakai Content-Security-Policy.
const STREAMLIT = process.env.NEXT_PUBLIC_STREAMLIT_URL;

module.exports = {
  async headers() {
    return [
      {
        source: "/dashboard-analisis-produk",
        headers: [
          { key: "Content-Security-Policy", value: `frame-src 'self' ${STREAMLIT};` },
          { key: "Cache-Control", value: "no-store" },
        ],
      },
    ];
  },
};
