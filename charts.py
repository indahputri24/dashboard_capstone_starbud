"""Fungsi pembuat grafik Plotly. Semua menerima DataFrame hasil metrics.py."""
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from theme import PALETTE as P, WARNA_KATEGORI, WARNA_TIPE_HARI, style_fig
from data_loader import URUT_HARI, URUT_SLOT

RP_TICK = dict(tickprefix="Rp", tickformat=",.0f")


def tren_omzet(h, height=380):
    f = go.Figure()
    f.add_trace(go.Scatter(x=h["Tanggal"], y=h["Omzet"], name="Omzet harian", mode="lines",
                           line=dict(color=P["sand"], width=1.5),
                           hovertemplate="%{x|%d %b %Y}<br>Omzet: Rp%{y:,.0f}<extra></extra>"))
    f.add_trace(go.Scatter(x=h["Tanggal"], y=h["MA7"], name="Rata-rata 7 hari", mode="lines",
                           line=dict(color=P["espresso"], width=3),
                           hovertemplate="%{x|%d %b %Y}<br>Rata-rata 7 hari: Rp%{y:,.0f}<extra></extra>"))
    f.update_layout(title="Tren Omzet Harian")
    f.update_yaxes(**RP_TICK)
    return style_fig(f, height=height)


def omzet_bulanan(b):
    f = make_subplots(specs=[[{"secondary_y": True}]])
    f.add_bar(x=b["Bulan"], y=b["Minuman"], name="Minuman", marker_color=P["espresso"],
              hovertemplate="%{x}<br>Minuman: Rp%{y:,.0f}<extra></extra>")
    f.add_bar(x=b["Bulan"], y=b["Makanan"], name="Makanan", marker_color=P["amber"],
              hovertemplate="%{x}<br>Makanan: Rp%{y:,.0f}<extra></extra>")
    f.add_trace(go.Scatter(x=b["Bulan"], y=b["Omzet_per_Hari"], name="Rata-rata omzet/hari", mode="lines+markers",
                           line=dict(color=P["teal"], width=2.5),
                           hovertemplate="%{x}<br>Rata-rata/hari: Rp%{y:,.0f}<extra></extra>"), secondary_y=True)
    f.update_layout(barmode="stack", title="Omzet Bulanan: Minuman vs Makanan")
    f.update_yaxes(**RP_TICK, secondary_y=False)
    f.update_yaxes(**RP_TICK, secondary_y=True, showgrid=False)
    return style_fig(f)


def top_menu(m, n=10, height=420):
    t = m.head(n).iloc[::-1]
    f = px.bar(t, x="Omzet", y="Nama_Produk", orientation="h", color="Kategori",
               color_discrete_map=WARNA_KATEGORI, custom_data=["Persen", "Unit"],
               title=f"{len(t)} Menu dengan Omzet Tertinggi")
    f.update_traces(hovertemplate="%{y}<br>Omzet: Rp%{x:,.0f}<br>Kontribusi: %{customdata[0]:.2f}%<br>Unit: %{customdata[1]:,}<extra></extra>")
    f.update_xaxes(**RP_TICK, title="")
    f.update_yaxes(title="", categoryorder="array", categoryarray=t["Nama_Produk"].tolist())  # urut sesuai omzet, bukan per warna
    return style_fig(f, height=height)


def pareto(m):
    f = make_subplots(specs=[[{"secondary_y": True}]])
    f.add_bar(x=m["Rank"], y=m["Persen"], name="Kontribusi per menu (%)", marker_color=P["sand"],
              customdata=m["Nama_Produk"], hovertemplate="#%{x} %{customdata}<br>%{y:.2f}%<extra></extra>")
    f.add_trace(go.Scatter(x=m["Rank"], y=m["Kumulatif"], name="Kumulatif (%)", mode="lines+markers",
                           line=dict(color=P["amber"], width=2.5), customdata=m["Nama_Produk"],
                           hovertemplate="s.d. #%{x} %{customdata}<br>Kumulatif %{y:.1f}%<extra></extra>"),
                secondary_y=True)
    f.add_hline(y=80, line_dash="dash", line_color=P["danger"], secondary_y=True)
    f.update_layout(title="Kurva Pareto Kontribusi Omzet Menu")
    f.update_xaxes(title="Peringkat menu")
    f.update_yaxes(title="Kontribusi (%)", secondary_y=False)
    f.update_yaxes(title="Kumulatif (%)", range=[0, 105], secondary_y=True, showgrid=False)
    return style_fig(f, height=420)


def donut_kategori(k, height=380):
    f = px.pie(k, names="Kategori", values="Omzet", hole=0.55, color="Kategori", color_discrete_map=WARNA_KATEGORI,
               title="Kontribusi Kategori terhadap Omzet")
    f.update_traces(textinfo="percent", sort=False, textfont=dict(size=12),
                    hovertemplate="%{label}<br>Rp%{value:,.0f} (%{percent})<extra></extra>")
    return style_fig(f, height=height)


def unit_kategori(k, height=380):
    t = k.sort_values("Unit")
    f = px.bar(t, x="Unit", y="Kategori", orientation="h", color="Kategori", color_discrete_map=WARNA_KATEGORI,
               title="Unit Terjual per Kategori")
    f.update_traces(hovertemplate="%{y}<br>%{x:,} unit<extra></extra>")
    f.update_xaxes(title="Unit")
    f.update_yaxes(title="")
    return style_fig(f, height=height, legend=False)


def omzet_hari(r, rata_all):
    warna = [P["amber"] if h in ("Sabtu", "Minggu") else P["espresso"] for h in r.index]
    f = go.Figure(go.Bar(x=r.index, y=r.values, marker_color=warna,
                         hovertemplate="%{x}<br>Rata-rata: Rp%{y:,.0f}<extra></extra>"))
    f.add_hline(y=rata_all, line_dash="dash", line_color=P["teal"],
                annotation_text=f"Rata-rata Rp{rata_all:,.0f}".replace(",", "."), annotation_position="top left")
    f.update_layout(title="Rata-rata Omzet Harian menurut Hari")
    f.update_yaxes(**RP_TICK)
    return style_fig(f, legend=False)


def sebaran_tipe_hari(h):
    f = px.box(h, x="Tipe_Hari", y="Omzet", color="Tipe_Hari", color_discrete_map=WARNA_TIPE_HARI,
               points="all", category_orders={"Tipe_Hari": ["Hari Kerja", "Akhir Pekan"]},
               title="Sebaran Omzet Harian: Hari Kerja vs Akhir Pekan")
    f.update_traces(marker=dict(opacity=0.45, size=4))
    f.update_yaxes(**RP_TICK, title="")
    f.update_xaxes(title="")
    return style_fig(f, legend=False)


def slot_grouped(rata):
    f = go.Figure()
    for tipe in rata.columns:
        f.add_bar(x=rata.index, y=rata[tipe], name=tipe, marker_color=WARNA_TIPE_HARI.get(tipe),
                  text=rata[tipe].round(1), textposition="outside",
                  hovertemplate="%{x}<br>" + tipe + ": %{y:.1f} transaksi/hari<extra></extra>")
    f.update_layout(barmode="group", title="Rata-rata Transaksi per Hari menurut Slot Jam")
    f.update_xaxes(categoryorder="array", categoryarray=URUT_SLOT)
    f.update_yaxes(title="Transaksi/hari")
    return style_fig(f)


def heatmap(m):
    f = px.imshow(m, aspect="auto", color_continuous_scale=["#F7F3EC", "#E3D5C0", "#C9853B", "#493323"],
                  labels=dict(x="Jam", y="Hari", color="Transaksi"), title="Rata-rata Transaksi per Hari dan Jam")
    f.update_traces(hovertemplate="%{y}, jam %{x}:00<br>%{z:.1f} transaksi<extra></extra>")
    f.update_xaxes(dtick=1)
    return style_fig(f, legend=False)


def scatter_menu(s, top_nama):
    s = s.assign(Kelompok=s["Nama_Produk"].isin(top_nama).map({True: "10 menu teratas", False: "Menu lainnya"}))
    f = px.scatter(s, x="Rata2_Unit", y="StdDev_Unit", color="Kelompok", hover_name="Nama_Produk",
                   color_discrete_map={"10 menu teratas": P["amber"], "Menu lainnya": P["muted"]},
                   hover_data={"Rata2_Unit": ":.2f", "StdDev_Unit": ":.2f", "CV": ":.2f", "Kelompok": False},
                   title="Permintaan vs Fluktuasi Harian per Menu")
    f.update_traces(marker=dict(size=11, line=dict(color=P["espresso"], width=1)))
    f.add_vline(x=s["Rata2_Unit"].median(), line_dash="dash", line_color=P["muted"])
    f.add_hline(y=s["StdDev_Unit"].median(), line_dash="dash", line_color=P["muted"])
    f.update_xaxes(title="Rata-rata unit/hari")
    f.update_yaxes(title="Simpangan baku unit/hari")
    return style_fig(f, height=420)


def komposisi_bar(k, kolom, judul):
    f = px.bar(k, x=kolom, y="Persen", text=k["Persen"].round(1).astype(str) + "%",
               color_discrete_sequence=[P["espresso"]], title=judul,
               hover_data={"Omzet": ":,.0f", "Transaksi": ":,"})
    f.update_yaxes(title="% omzet")
    f.update_xaxes(title="")
    return style_fig(f, height=320, legend=False)


def top_prioritas(s, n=10):
    """10 menu dengan permintaan tertinggi: rata-rata unit/hari dengan batang galat = simpangan baku (pindahan dari app.py)."""
    t = s.head(n).iloc[::-1]
    f = go.Figure(go.Bar(x=t["Rata2_Unit"], y=t["Nama_Produk"], orientation="h", marker_color=P["espresso"],
                         error_x=dict(type="data", array=t["StdDev_Unit"], color=P["amber"]),
                         hovertemplate="%{y}<br>Rata-rata %{x:.2f} unit/hari<extra></extra>"))
    f.update_layout(title=f"{len(t)} Menu dengan Permintaan Harian Tertinggi (rata-rata ± simpangan baku)")
    f.update_xaxes(title="Unit terjual per hari")
    return style_fig(f, height=420, legend=False)


# ---------------------------------------------------------------- Analisis Produk
PALET_PRODUK = ["#493323", "#C9853B", "#548579", "#A9805F", "#D99A42", "#7E8F8A", "#B79B7D", "#8C5A3C"]


def bar_produk(t, kolom, judul, height=420):
    """Bar horizontal peringkat produk. t sudah terurut dari atas ke bawah; warna = kategori."""
    f = px.bar(t, x=kolom, y="Nama_Produk", orientation="h", color="Kategori", color_discrete_map=WARNA_KATEGORI,
               custom_data=["Kategori", "Unit", "Omzet", "Kontribusi"], title=judul)
    f.update_traces(
        hovertemplate="%{y}<br>Kategori: %{customdata[0]}<br>Unit: %{customdata[1]:,}<br>"
                      "Omzet: Rp%{customdata[2]:,.0f}<br>Kontribusi omzet: %{customdata[3]:.2f}%<extra></extra>",
        texttemplate="%{x:,.0f}" if kolom == "Unit" else "Rp%{x:,.0f}", textposition="outside", cliponaxis=False)
    mx = float(t[kolom].max()) if len(t) else 0
    f.update_xaxes(title="Unit terjual" if kolom == "Unit" else "Total omzet",
                   range=[0, mx * (1.22 if kolom == "Unit" else 1.4) if mx > 0 else 1],
                   **({} if kolom == "Unit" else dict(tickprefix="Rp", tickformat=",.0f", nticks=4, tickangle=0)))
    # urutan baris dikunci sesuai peringkat (tanpa ini, bar dikelompokkan per kategori warna)
    f.update_yaxes(title="", autorange="reversed", categoryorder="array", categoryarray=t["Nama_Produk"].tolist())
    return style_fig(f, height=height)


def treemap_kontribusi(m, height=480):
    t = m[m["Omzet"] > 0]
    f = px.treemap(t, path=[px.Constant("Semua produk"), "Kategori", "Nama_Produk"], values="Omzet", color="Kategori",
                   color_discrete_map={**WARNA_KATEGORI, "(?)": "#EDE4D6"}, title="Peta Kontribusi Omzet: Kategori dan Produk")
    f.update_traces(texttemplate="%{label}<br>%{percentRoot:.1%}", textfont=dict(size=12, color="#FFFFFF"),
                    hovertemplate="%{label}<br>Omzet: Rp%{value:,.0f}<br>%{percentRoot:.2%} dari total omzet<extra></extra>",
                    marker=dict(line=dict(color="#FFFFFF", width=2)), root_color="#EDE4D6")
    return style_fig(f, height=height, legend=False)


def bar_kontribusi(m, height=None):
    t = m[m["Omzet"] > 0].sort_values("Kontribusi", ascending=False)
    f = px.bar(t, x="Kontribusi", y="Nama_Produk", orientation="h", color="Kategori", color_discrete_map=WARNA_KATEGORI,
               custom_data=["Kategori", "Omzet"], title="Kontribusi Omzet per Produk (%)")
    f.update_traces(hovertemplate="%{y}<br>Kontribusi: %{x:.2f}%<br>Omzet: Rp%{customdata[1]:,.0f}<extra></extra>",
                    texttemplate="%{x:.2f}%", textposition="outside", cliponaxis=False)
    rata = 100 / len(t) if len(t) else 0
    f.add_vline(x=rata, line_dash="dash", line_color=P["teal"])
    f.add_annotation(x=rata, y=1.0, yref="paper", text=f"Rata-rata {rata:.2f}%".replace(".", ","), showarrow=False,
                     yanchor="bottom", xanchor="left", font=dict(size=11, color=P["teal"]))
    mx = float(t["Kontribusi"].max()) if len(t) else 1
    f.update_xaxes(title="% dari total omzet", range=[0, mx * 1.2])
    f.update_yaxes(title="", autorange="reversed", categoryorder="array", categoryarray=t["Nama_Produk"].tolist())
    return style_fig(f, height=height or max(480, 22 * len(t) + 130))


def tren_produk_chart(w, metrik, granularitas):
    long = w.reset_index().melt(id_vars="Periode", var_name="Nama_Produk", value_name="Nilai")
    f = px.line(long, x="Periode", y="Nilai", color="Nama_Produk", markers=granularitas != "Harian",
                color_discrete_sequence=PALET_PRODUK, title=f"Tren Penjualan Produk ({granularitas.lower()}, {metrik.lower()})")
    pre = "Rp" if metrik == "Omzet" else ""
    f.update_traces(line=dict(width=2.4),
                    hovertemplate="%{fullData.name}<br>%{x|%d %b %Y}<br>" + metrik + ": " + pre + "%{y:,.0f}<extra></extra>")
    f.update_xaxes(title="")
    f.update_yaxes(title="Unit terjual" if metrik == "Unit" else "Omzet",
                   **({} if metrik == "Unit" else dict(tickprefix="Rp", tickformat=",.0f")))
    return style_fig(f, height=420)


def kategori_gabungan(k):
    f = make_subplots(specs=[[{"secondary_y": True}]])
    f.add_bar(x=k["Kategori"], y=k["Omzet"], name="Omzet", marker_color=[WARNA_KATEGORI.get(x, P["muted"]) for x in k["Kategori"]],
              customdata=k[["Kontribusi", "Jumlah_Produk"]],
              hovertemplate="%{x}<br>Omzet: Rp%{y:,.0f}<br>Kontribusi: %{customdata[0]:.1f}%<br>%{customdata[1]} produk<extra></extra>")
    f.add_trace(go.Scatter(x=k["Kategori"], y=k["Unit"], name="Unit terjual", mode="lines+markers",
                           line=dict(color=P["gold"], width=2.5), marker=dict(size=9, color=P["gold"]),
                           hovertemplate="%{x}<br>Unit: %{y:,.0f}<extra></extra>"), secondary_y=True)
    f.update_layout(title="Omzet dan Unit Terjual per Kategori")
    f.update_yaxes(tickprefix="Rp", tickformat=",.0f", secondary_y=False)
    f.update_yaxes(title="Unit", tickformat=",.0f", secondary_y=True, showgrid=False)
    return style_fig(f, height=420)


def sebaran_kategori(p, urut):
    t = p[p["Unit"] > 0]
    f = px.box(t, x="Kategori", y="Unit", color="Kategori", color_discrete_map=WARNA_KATEGORI, points="all",
               hover_name="Nama_Produk", hover_data={"Kategori": False, "Unit": ":,", "Omzet": ":,.0f"},
               category_orders={"Kategori": urut}, title="Sebaran Unit Terjual antarproduk dalam Kategori")
    f.update_traces(marker=dict(size=6, opacity=0.8))
    f.update_xaxes(title="")
    f.update_yaxes(title="Unit terjual per produk")
    return style_fig(f, height=420, legend=False)
