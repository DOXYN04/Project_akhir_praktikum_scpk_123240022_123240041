import pandas as pd
import numpy as np
import streamlit as st
import matplotlib.pyplot as plt
import warnings
warnings.filterwarnings("ignore")

# load data
file = 'menu.csv'
df = pd.read_csv(file, sep=';')
df.columns = df.columns.str.strip()
df.replace(['None', 'none', ''], np.nan, inplace=True)

kriteria = ['Calories', 'Total Fat', 'Saturated Fat', 'Dietary Fiber', 'Protein', 'Calcium']

for k in kriteria:
    df[k] = pd.to_numeric(df[k], errors='coerce')
    df[k].fillna(df[k].median(), inplace=True)

label = {
    'Calories':      'Calories',
    'Total Fat':     'Total Fat',
    'Saturated Fat': 'Saturated Fat',
    'Dietary Fiber': 'Dietary Fiber',
    'Protein':       'Protein',
    'Calcium':       'Calcium',
}
jenis = {
    'Calories':      'cost',
    'Total Fat':     'cost',
    'Saturated Fat': 'cost',
    'Dietary Fiber': 'benefit',
    'Protein':       'benefit',
    'Calcium':       'benefit',
}

RI = {1: 0.00, 2: 0.00, 3: 0.58, 4: 0.90, 5: 1.12,
      6: 1.24, 7: 1.32, 8: 1.41, 9: 1.45, 10: 1.49}

n     = len(kriteria)
pairs = [(i, j) for i in range(n) for j in range(i+1, n)]


def hitung_ahp(matrix):
    col_sum = matrix.sum(axis=0)
    norm    = matrix / col_sum
    bobot   = norm.mean(axis=1)
    bobot   = bobot / bobot.sum()
    weighted_sum = matrix @ bobot
    lambda_max   = (weighted_sum / bobot).mean()
    CI = (lambda_max - n) / (n - 1)
    if abs(CI) < 1e-9:
        CI = 0.0
    CR = CI / RI[n] if RI[n] != 0 else 0.0
    if abs(CR) < 1e-9:
        CR = 0.0
    return bobot, lambda_max, CI, CR, norm


def norm_minmax(data):
    hasil = pd.DataFrame(index=data.index)
    for c in kriteria:
        mn, mx = data[c].min(), data[c].max()
        if mx == mn:
            hasil[c] = 1.0
        elif jenis[c] == 'benefit':
            hasil[c] = (data[c] - mn) / (mx - mn)
        else:
            hasil[c] = (mx - data[c]) / (mx - mn)
    return hasil


# session state
if 'sl_vals' not in st.session_state:
    st.session_state.sl_vals = {f"{i}_{j}": 1 for i, j in pairs}
if 'sl_dir' not in st.session_state:
    st.session_state.sl_dir  = {f"{i}_{j}": 'Kiri' for i, j in pairs}


st.sidebar.title("Navigasi")
page = st.sidebar.radio("Pilih Halaman:", [
    "Home", "Data Menu", "Perhitungan AHP", "Hasil SPK", "Grafik Hasil", "Profil Kelompok"
])


# ---- HOME ----
if page == "Home":
    st.title("Sistem Pendukung Keputusan Pemilihan Menu Makanan Sehat di McDonald's Menggunakan Metode AHP")
    st.markdown("""
    Aplikasi ini menggunakan metode **Analytical Hierarchy Process (AHP)** untuk membantu menentukan
    menu makanan paling sehat dari McDonald's berdasarkan 6 kriteria nutrisi.

    Pengguna dapat mengatur perbandingan kepentingan antar kriteria menggunakan skala Saaty 1–9,
    lalu sistem akan menghitung bobot prioritas dan menghasilkan ranking menu secara otomatis.
    """)

    st.subheader("Kriteria yang Digunakan")
    df_krit = pd.DataFrame({
        'Kriteria':   [label[k] for k in kriteria],
        'Jenis':      ['Cost 🔻' if jenis[k] == 'cost' else 'Benefit 🔺' for k in kriteria],
        'Keterangan': [
            'Lower calories = healthier choice',
            'Total fat should be limited',
            'Saturated fat increases heart disease risk',
            'Higher dietary fiber is better for digestion',
            'Protein is important for muscle and metabolism',
            'Calcium is important for bones and teeth',
        ]
    })
    st.dataframe(df_krit, use_container_width=True, hide_index=True)


# ---- DATA MENU ----
elif page == "Data Menu":
    st.title("Data Menu McDonald's")

    st.subheader("Data Asli")
    st.dataframe(
        df[['Item'] + kriteria].rename(columns=label),
        use_container_width=True, height=400
    )
    st.caption(f"Total: {len(df)} menu")

    st.subheader("Data Hasil Normalisasi")
    ndf_all = norm_minmax(df)
    tampil_norm = pd.concat([df[['Item']], ndf_all.rename(columns=label)], axis=1)
    tampil_norm[list(label.values())] = tampil_norm[list(label.values())].round(4)
    st.dataframe(tampil_norm, use_container_width=True, height=400)
    st.caption(f"Normalisasi min-max 0–1. Total: {len(tampil_norm)} baris")

    st.subheader("Keterangan Kriteria")
    df_ket = pd.DataFrame({
        'Kriteria':   [label[k] for k in kriteria],
        'Jenis':      ['Cost 🔻' if jenis[k] == 'cost' else 'Benefit 🔺' for k in kriteria],
        'Penjelasan': [
            'Minimized — lower calories is healthier',
            'Minimized — total fat should be limited',
            'Minimized — saturated fat increases heart disease risk',
            'Maximized — higher dietary fiber is better',
            'Maximized — protein is important for the body',
            'Maximized — calcium is important for bones',
        ]
    })
    st.dataframe(df_ket, use_container_width=True, hide_index=True)


# ---- PERHITUNGAN AHP ----
elif page == "Perhitungan AHP":
    st.title("Perhitungan AHP")
    st.subheader("Input Perbandingan Berpasangan (Skala Saaty 1–9)")
    st.caption("1 = Sama penting | 3 = Sedikit lebih penting | 5 = Lebih penting | 7 = Sangat penting | 9 = Mutlak lebih penting")

    col1, col2 = st.columns(2)
    for idx, (i, j) in enumerate(pairs):
        ci  = label[kriteria[i]]
        cj  = label[kriteria[j]]
        col = col1 if idx % 2 == 0 else col2
        with col:
            st.markdown(f"**{ci}** vs **{cj}**")
            ka, kb = st.columns([2, 1])
            with ka:
                val = st.slider(f"{ci} - {cj}", 1, 9,
                                st.session_state.sl_vals.get(f"{i}_{j}", 1),
                                key=f"sl_{i}_{j}")
            with kb:
                pilih = st.selectbox("Lebih penting:", [ci, cj],
                                     index=0 if st.session_state.sl_dir.get(f"{i}_{j}", 'Kiri') == 'Kiri' else 1,
                                     key=f"dir_{i}_{j}")
                arah = 'Kiri' if pilih == ci else 'Kanan'
            st.session_state.sl_vals[f"{i}_{j}"] = val
            st.session_state.sl_dir[f"{i}_{j}"]  = arah

            if val == 1:
                st.caption("= 1, sama penting")
            elif arah == 'Kiri':
                st.caption(f"= {val}, {ci} lebih penting")
            else:
                st.caption(f"= 1/{val}, {cj} lebih penting")

    # bangun matriks
    matrix = np.ones((n, n))
    for i, j in pairs:
        v  = st.session_state.sl_vals.get(f"{i}_{j}", 1)
        d  = st.session_state.sl_dir.get(f"{i}_{j}", 'Kanan')
        sv = float(v) if d == 'Kiri' else 1.0 / float(v)
        matrix[i, j] = sv
        matrix[j, i] = 1.0 / sv

    st.session_state.ahp_matrix = matrix
    lbl = [label[c] for c in kriteria]

    st.subheader("Matriks Perbandingan Berpasangan")
    df_mat = pd.DataFrame(matrix, index=lbl, columns=lbl)
    st.dataframe(df_mat.map(lambda x: f"{x:.4f}"), use_container_width=True)

    bobot, lambda_max, CI, CR, norm_mat = hitung_ahp(matrix)

    st.subheader("Matriks Ternormalisasi & Bobot Prioritas")
    df_norm = pd.DataFrame(norm_mat, index=lbl, columns=lbl)
    df_norm['Bobot'] = bobot
    st.dataframe(df_norm.map(lambda x: f"{x:.4f}"), use_container_width=True)

    df_bobot = pd.DataFrame({
        'Kriteria':   lbl,
        'Bobot':      [round(w, 4) for w in bobot],
        'Persentase': [f"{w*100:.2f}%" for w in bobot],
        'Jenis':      ['Cost 🔻' if jenis[c] == 'cost' else 'Benefit 🔺' for c in kriteria]
    })
    st.dataframe(df_bobot, use_container_width=True, hide_index=True)
    st.caption(f"Total bobot: {bobot.sum():.4f}")

    st.subheader("Uji Konsistensi")
    df_cr = pd.DataFrame({
        'Parameter': ['λ max', 'CI', 'RI', 'CR', 'Status'],
        'Rumus': [
            'rata-rata eigenvalue tertimbang',
            '(λmax - n) / (n - 1)',
            f'nilai acak untuk n = {n}',
            'CI / RI',
            'konsisten jika CR ≤ 0.10'
        ],
        'Hasil': [
            f"{lambda_max:.4f}",
            f"{CI:.4f}",
            f"{RI[n]}",
            f"{CR:.4f}",
            '✅ Konsisten' if CR <= 0.1 else '❌ Tidak Konsisten'
        ]
    })
    st.dataframe(df_cr, use_container_width=True, hide_index=True)

    if CR <= 0.10:
        st.success(f"CR = {CR:.4f} — matriks konsisten.")
    else:
        st.error(f"CR = {CR:.4f} — tidak konsisten, sesuaikan perbandingan.")


# ---- HASIL SPK ----
elif page == "Hasil SPK":
    st.title("Hasil Perangkingan AHP")

    if 'ahp_matrix' not in st.session_state:
        st.warning("Belum ada data AHP. Isi dulu di halaman Perhitungan AHP.")
        st.stop()

    bobot, _, CI, CR, _ = hitung_ahp(st.session_state.ahp_matrix)

    if CR > 0.10:
        st.error(f"CR = {CR:.4f} — matriks tidak konsisten. Perbaiki dulu di halaman Perhitungan AHP.")
        st.stop()

    with st.expander("ℹ️ Bagaimana cara menghitung peringkat ini?"):
        st.markdown("""
        **Langkah perhitungan skor AHP:**
        1. Nilai nutrisi tiap menu dinormalisasi ke skala 0–1
           - Kriteria **Cost** (Calories, Total Fat, Saturated Fat): nilai lebih rendah → skor normalisasi lebih tinggi
           - Kriteria **Benefit** (Dietary Fiber, Protein, Calcium): nilai lebih tinggi → skor normalisasi lebih tinggi
        2. Skor tiap menu = jumlah dari (bobot kriteria × nilai normalisasi)
        3. Menu dengan skor tertinggi = menu paling sehat
        """)

    if st.button("Hitung & Tampilkan Hasil"):
        df_spk = df.copy()
        ndf    = norm_minmax(df_spk)
        df_spk['Skor AHP'] = sum(bobot[i] * ndf[kriteria[i]] for i in range(n))
        df_spk = df_spk.sort_values('Skor AHP', ascending=False).reset_index(drop=True)
        df_spk.index += 1
        df_spk.index.name = 'Peringkat'

        st.session_state.df_ranked = df_spk

        # top 3
        st.subheader("3 Menu Teratas")
        top3 = df_spk.head(3).reset_index()
        for idx in range(min(3, len(top3))):
            row = top3.iloc[idx]
            no  = ['1', '2', '3'][idx]
            st.markdown(f"**#{no} {row['Item']}**")
            st.markdown(f"Skor: {row['Skor AHP']:.4f} | {int(row['Calories'])} kcal | Protein {row['Protein']}g | Dietary Fiber {row['Dietary Fiber']}g | Calcium {row['Calcium']}mg")
            st.markdown("---")

        # tabel semua 260 baris
        st.subheader("Peringkat Semua Menu (260 baris)")
        tampil = df_spk[['Item'] + kriteria + ['Skor AHP']].copy()
        tampil = tampil.rename(columns=label)
        tampil['Skor AHP'] = tampil['Skor AHP'].round(4)
        st.dataframe(tampil, use_container_width=True, height=500)
        st.caption(f"Total {len(tampil)} menu diurutkan dari skor tertinggi")

        st.success(f"Menu terbaik: **{df_spk.iloc[0]['Item']}** (Skor: {df_spk.iloc[0]['Skor AHP']:.4f})")


# ---- GRAFIK HASIL ----
elif page == "Grafik Hasil":
    st.title("Grafik Hasil Perangkingan AHP")

    if 'df_ranked' not in st.session_state:
        st.warning("Belum ada hasil. Jalankan dulu di halaman Hasil SPK.")
        st.stop()

    top_v = st.session_state.df_ranked.head(10)

    st.subheader("Top 10 Menu Berdasarkan Skor AHP")
    warna_b = ['gold' if i == 0 else ('silver' if i == 1 else ('#cd7f32' if i == 2 else 'steelblue'))
               for i in range(len(top_v))]
    items  = [f"{k+1}. {r['Item'][:25]}" for k, (_, r) in enumerate(top_v.iterrows())]
    scores = top_v['Skor AHP'].values

    fig1, ax1 = plt.subplots(figsize=(12, 5))
    bars = ax1.bar(items, scores, color=warna_b, width=0.6)
    ax1.set_ylabel("Skor AHP")
    ax1.set_title("Top 10 Menu Sehat McDonald's — Skor AHP")
    ax1.set_xticklabels(items, rotation=40, ha='right', fontsize=8)
    ax1.spines['top'].set_visible(False)
    ax1.spines['right'].set_visible(False)
    for bar in bars:
        ax1.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.005,
                 f"{bar.get_height():.4f}", ha='center', fontsize=7)
    plt.tight_layout()
    st.pyplot(fig1)
    plt.close()
    st.caption("🥇 Emas = peringkat 1 | 🥈 Abu = peringkat 2 | 🥉 Coklat = peringkat 3 | Biru = peringkat lainnya")

    # radar bobot
    if 'ahp_matrix' in st.session_state:
        st.subheader("Radar Bobot Prioritas Kriteria")
        bobot, *_ = hitung_ahp(st.session_state.ahp_matrix)
        lbl_rad   = [label[c] for c in kriteria]
        N      = len(lbl_rad)
        angles = np.linspace(0, 2 * np.pi, N, endpoint=False).tolist()
        vals   = bobot.tolist()
        angles += angles[:1]
        vals   += vals[:1]

        c1, c2 = st.columns([2, 1])
        with c1:
            fig2, ax2 = plt.subplots(figsize=(6, 6), subplot_kw=dict(polar=True))
            ax2.plot(angles, vals, 'o-', linewidth=2, color='#da291c')
            ax2.fill(angles, vals, alpha=0.2, color='#da291c')
            ax2.set_xticks(angles[:-1])
            ax2.set_xticklabels(lbl_rad, size=9)
            ax2.set_title("Radar Bobot Kriteria AHP", pad=20)
            plt.tight_layout()
            st.pyplot(fig2)
            plt.close()
        with c2:
            st.markdown("**Bobot Prioritas:**")
            for lb, w in zip(lbl_rad, bobot):
                st.markdown(f"- **{lb}**: {w:.4f} ({w*100:.1f}%)")
            st.markdown(f"**Total: {bobot.sum():.4f} ✅**")


# ---- PROFIL KELOMPOK ----
elif page == "Profil Kelompok":
    st.title("Profil Kelompok")

    st.subheader("Informasi Tugas")
    st.markdown("""
    - **Mata Kuliah:** Sistem Pendukung Keputusan
    - **Judul:** Sistem Pendukung Keputusan Pemilihan Menu Makanan Sehat di Restoran Fast Food Menggunakan Metode AHP
    - **Metode:** Analytical Hierarchy Process (Saaty, 1980)
    - **Dataset:** McDonald's Nutritional Facts — 260 item, 6 kriteria
    - **Tools:** Python, Streamlit, Pandas, NumPy, Matplotlib
    """)

    st.subheader("Anggota Kelompok")
    anggota = pd.DataFrame({
        'No':    [1, 2],
        'NIM':   ['123240022', '123240041'],
        'Nama':  ['Diandraa', 'Hasan'],
        'Peran': ['Ketua', 'Anggota']
    })
    st.dataframe(anggota, use_container_width=True, hide_index=True)

    
