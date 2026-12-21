import os
import streamlit as st
import requests
from datetime import date, datetime


API_URL = os.getenv("API_URL", "http://127.0.0.1:8000").rstrip("/")

st.set_page_config(
    page_title="Akıllı Buzdolabım",
    page_icon="🥑",
    layout="wide",
    initial_sidebar_state="expanded"
)

# TASARIM

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&display=swap');

html, body, [class*="css"] {
    font-family: 'DM Sans', sans-serif;
}

.stApp { background-color: #E9EDE5; }

[data-testid="stSidebar"] { background-color: #1F3A32; }

[data-testid="stSidebar"] * { color: #FFFFFF !important; }

.main-title {
    font-size: 36px;
    font-weight: 800;
    color: #203A31;
    margin-bottom: 5px;
}

.subtitle {
    color: #68796E;
    font-size: 15px;
    margin-bottom: 28px;
}

.metric-card {
    background: #D6E1D3;
    padding: 23px;
    border-radius: 17px;
    border: 1px solid #C2D1BF;
    min-height: 125px;
    margin-bottom: 15px;
}

.metric-label {
    color: #52695A;
    font-size: 14px;
    font-weight: 600;
}

.metric-value {
    color: #203A31;
    font-size: 30px;
    font-weight: 800;
    margin-top: 8px;
}

.section-title {
    color: #203A31;
    font-size: 24px;
    font-weight: 800;
    margin-top: 25px;
    margin-bottom: 15px;
}

.s-score-badge {
    display: inline-block;
    background-color: #203A31;
    color: #FFFFFF;
    padding: 6px 14px;
    border-radius: 999px;
    font-size: 14px;
    font-weight: 700;
    margin-top: 6px;
}

[data-testid="stVerticalBlockBorderWrapper"] {
    background-color: #F0F1E9;
    border: 1px solid #CFD9CB;
    border-radius: 16px;
    padding: 5px;
}

.product-name {
    color: #203A31;
    font-size: 20px;
    font-weight: 800;
}

div.stButton > button {
    background-color: #496B56;
    color: white;
    border: none;
    border-radius: 10px;
    font-weight: 700;
}

div.stButton > button:hover {
    background-color: #203A31;
    color: white;
}

div[data-testid="stForm"] {
    background-color: #DDE5D8;
    padding: 22px;
    border-radius: 17px;
    border: 1px solid #C2D1BF;
}

.stTextInput input,
.stNumberInput input,
.stTextArea textarea {
    background-color: #F5F6F0;
    border-radius: 9px;
}

div[data-testid="stAlert"] { border-radius: 12px; }

hr { border-color: #C8D3C6; }
</style>
""", unsafe_allow_html=True)


# YARDIMCI FONKSİYONLAR

def tarih_donustur(tarih_metni):
    for fmt in [
        "%d.%m.%Y", "%d/%m/%Y", "%d-%m-%Y",
        "%Y-%m-%d", "%Y/%m/%d", "%Y.%m.%d"
    ]:
        try:
            return datetime.strptime(tarih_metni.strip(), fmt).date()
        except ValueError:
            pass
    return None


def guvenli_sayi(deger, varsayilan):
    try:
        return float(deger)
    except (TypeError, ValueError):
        return float(varsayilan)


def fis_formunu_temizle():
    """Yeni fiş analizinde önceki widget değerlerini temizler."""
    anahtarlar = [
        key for key in st.session_state.keys()
        if key.startswith((
            "fis_ad_",
            "fis_kat_",
            "fis_raf_",
            "fis_miktar_",
            "fis_birim_",
            "fis_fiyat_",
            "fis_onay_"
        ))
    ]

    for key in anahtarlar:
        del st.session_state[key]


# BİLDİRİM

if "bildirim" in st.session_state:
    st.success(st.session_state.pop("bildirim"))


# API

def api_istek_yap(method, endpoint, **kwargs):
    try:
        cevap = requests.request(
            method,
            f"{API_URL}{endpoint}",
            timeout=120,
            **kwargs
        )

        if not cevap.ok:
            st.error(f"HTTP Hatası: {cevap.status_code}")

            try:
                detay = cevap.json()
            except ValueError:
                detay = cevap.text

            st.error(f"Sunucu yanıtı: {detay}")
            return None

        return cevap

    except requests.RequestException as hata:
        st.error(f"Bağlantı hatası: {hata}")
        return None


def urunleri_getir():
    cevap = api_istek_yap("GET", "/items/")
    return cevap.json() if cevap else []


def tarifleri_goster(tarifler):
    if not tarifler:
        st.warning("Henüz tarif oluşturulamadı.")
        return

    st.markdown("## 🍽️ Önerilen Tarifler")

    for i, tarif in enumerate(tarifler, start=1):
        with st.container(border=True):
            s_score = tarif.get("s_score")
            baslik_col, skor_col = st.columns([4, 1.4])

            with baslik_col:
                st.markdown(f"### {i}. {tarif.get('title', 'Tarif')}")

            with skor_col:
                if s_score is not None:
                    skor_deger = guvenli_sayi(s_score, 0.0)
                    skor_yuzde = round(skor_deger * 100)
                    st.markdown(
                        f'<div style="text-align:right;">'
                        f'<span class="s-score-badge">'
                        f'⭐ S-Score: {skor_deger:.2f} (%{skor_yuzde})'
                        f'</span></div>',
                        unsafe_allow_html=True
                    )

            c1, c2 = st.columns(2)

            with c1:
                st.write(
                    f"⏱️ {tarif.get('prep_time_minutes', '-')} dakika"
                )

            with c2:
                st.write(
                    f"🥗 {tarif.get('dietary_note', '-')}"
                )

            if any(k in tarif for k in ("I", "M", "T", "H")):
                with st.expander("📊 Puan Detayları (I, M, T, H)"):
                    p1, p2, p3, p4 = st.columns(4)
                    with p1:
                        i_val = guvenli_sayi(tarif.get("I"), 0.0)
                        st.metric("İsraf Kurtarma (%40)", f"%{round(i_val * 100)}")
                    with p2:
                        m_val = guvenli_sayi(tarif.get("M"), 0.0)
                        st.metric("Malzeme Uyumu (%25)", f"%{round(m_val * 100)}")
                    with p3:
                        t_val = guvenli_sayi(tarif.get("T"), 0.0)
                        st.metric("Diyet Tercihi (%20)", f"%{round(t_val * 100)}")
                    with p4:
                        h_val = guvenli_sayi(tarif.get("H"), 0.0)
                        st.metric("Hazırlama Süresi (%15)", f"%{round(h_val * 100)}")

            st.markdown("**Kullanılan Malzemeler**")

            for malzeme in tarif.get("used_ingredients", []):
                st.write(f"• {malzeme}")

            st.markdown("**Hazırlanışı**")

            for adim_no, adim in enumerate(tarif.get("steps", []), 1):
                st.write(f"{adim_no}. {adim}")


# YAN MENÜ

with st.sidebar:
    st.markdown("# 🥑 Akıllı Mutfak")
    st.caption("Buzdolabı ve stok yönetimi")
    st.divider()

    sayfa = st.radio(
        "MENÜ",
        [
            "Ana Sayfa",
            "Ürün Ekle",
            "Yapay Zekâ ile Tarif",
            "Market Fişi Oku"
        ]
    )

    st.divider()
    st.markdown("### 🌱 Akıllı Yaşam")
    st.caption("Daha az israf, daha fazla tasarruf.")


# VERİLER

urunler = urunleri_getir()

toplam = len(urunler)

tuketilen = sum(
    1 for u in urunler if u["is_consumed"]
)

israf = sum(
    1 for u in urunler if u["is_wasted"]
)

stokta = sum(
    1 for u in urunler
    if not u["is_consumed"] and not u["is_wasted"]
)

stok_degeri = sum(
    float(u["price_tl"]) * float(u["quantity"])
    for u in urunler
    if not u["is_consumed"] and not u["is_wasted"]
)


# ANA SAYFA

if sayfa == "Ana Sayfa":

    st.markdown(
        '<div class="main-title">Merhaba! 👋</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        '<div class="subtitle">Mutfağındaki ürünleri takip et, '
        'israfı azalt ve tasarruf et.</div>',
        unsafe_allow_html=True
    )

    kartlar = [
        ("📦 Toplam Ürün", toplam),
        ("🧊 Aktif Stok", stokta),
        ("🥗 Tüketilen", tuketilen),
        ("⚠️ İsraf Edilen", israf)
    ]

    cols = st.columns(4)

    for col, (baslik, deger) in zip(cols, kartlar):
        with col:
            st.markdown(f"""
            <div class="metric-card">
                <div class="metric-label">{baslik}</div>
                <div class="metric-value">{deger}</div>
            </div>
            """, unsafe_allow_html=True)

    st.markdown(f"""
    <div class="metric-card">
        <div class="metric-label">💰 Aktif Stok Değeri</div>
        <div class="metric-value">{stok_degeri:,.2f} TL</div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("## 🧊 Buzdolabındaki Ürünler")

    if urunler:

        arama = st.text_input("🔍 Ürün ara")

        filtre = st.selectbox(
            "Ürün durumuna göre filtrele",
            ["Tümü", "Stokta", "Tüketildi", "İsraf Edildi"]
        )

        for urun in urunler:

            if arama.lower() not in urun["name"].lower():
                continue

            if filtre == "Stokta" and (
                urun["is_consumed"] or urun["is_wasted"]
            ):
                continue

            if filtre == "Tüketildi" and not urun["is_consumed"]:
                continue

            if filtre == "İsraf Edildi" and not urun["is_wasted"]:
                continue

            if urun["is_consumed"]:
                durum = "🥗 Tüketildi"
            elif urun["is_wasted"]:
                durum = "⚠️ İsraf Edildi"
            else:
                durum = "🟢 Stokta"

            with st.container(border=True):

                sol, orta, sag = st.columns([3, 2, 2])

                with sol:
                    st.markdown(
                        f'<div class="product-name">{urun["name"]}</div>',
                        unsafe_allow_html=True
                    )

                    st.caption(urun["category"])

                    st.write(
                        f'Miktar: {urun["quantity"]} {urun["unit"]}'
                    )

                with orta:
                    st.write(f'💰 {urun["price_tl"]} TL')
                    st.write(f'📅 SKT: {urun["expiration_date"]}')

                with sag:
                    st.write(durum)

                    if not urun["is_consumed"] and not urun["is_wasted"]:

                        if st.button(
                            "Tüketildi",
                            key=f'tuket_{urun["id"]}'
                        ):
                            sonuc = api_istek_yap(
                                "PATCH",
                                f'/items/{urun["id"]}/consume'
                            )

                            if sonuc:
                                st.session_state["bildirim"] = "Ürün tüketildi."
                                st.rerun()

                        if st.button(
                            "İsraf Edildi",
                            key=f'israf_{urun["id"]}'
                        ):
                            sonuc = api_istek_yap(
                                "PATCH",
                                f'/items/{urun["id"]}/waste'
                            )

                            if sonuc:
                                st.session_state["bildirim"] = "Ürün israf edildi."
                                st.rerun()

                    if st.button(
                        "🗑️ Sil",
                        key=f'sil_{urun["id"]}'
                    ):
                        sonuc = api_istek_yap(
                            "DELETE",
                            f'/items/{urun["id"]}'
                        )

                        if sonuc:
                            st.session_state["bildirim"] = "Ürün silindi."
                            st.rerun()

    else:
        st.info("Henüz kayıtlı ürün bulunmuyor.")


# ÜRÜN EKLE
elif sayfa == "Ürün Ekle":

    st.markdown(
        '<div class="main-title">➕ Yeni Ürün Ekle</div>',
        unsafe_allow_html=True
    )

    with st.form("urun_formu"):

        ad = st.text_input("Ürün Adı")

        kategori = st.selectbox(
            "Kategori",
            [
                "Süt Ürünleri", "Et Ürünleri", "Sebze",
                "Meyve", "İçecek", "Bakliyat", "Diğer"
            ]
        )

       
        r1_sol, r1_sag = st.columns(2)

        with r1_sol:
            m_col, o_col = st.columns([1.8, 1.2], gap="small")

            with m_col:
                miktar = st.number_input(
                    "Miktar",
                    min_value=0.01,
                    value=1.0
                )

            with o_col:
                olcu = st.selectbox(
                    "Ölçü",
                    [
                        "—","kg", "g", "mg",
                        "L","mL","cL"
                    ],
                    index=0
                )

        with r1_sag:
            birim = st.text_input("Birim", value="adet")

        # 2. Satır: Birim Fiyatı (TL) | Son Kullanma Tarihi
        r2_sol, r2_sag = st.columns(2)

        with r2_sol:
            fiyat = st.number_input(
                "Birim Fiyatı (TL)",
                min_value=0.0,
                value=0.0
            )

        with r2_sag:
            skt_metni = st.text_input(
                "Son Kullanma Tarihi",
                value=date.today().strftime("%d.%m.%Y")
            )

        kaydet = st.form_submit_button(
            "💾 Ürünü Kaydet",
            use_container_width=True
        )

        if kaydet:
            skt = tarih_donustur(skt_metni)

            secilen_olcu = "" if olcu == "—" else olcu.strip()
            yazilan_birim = birim.strip()

            if secilen_olcu and (
                not yazilan_birim or yazilan_birim.lower() == "adet"
            ):
                kaydedilecek_birim = secilen_olcu
            elif secilen_olcu and yazilan_birim:
                kaydedilecek_birim = (
                    secilen_olcu
                    if secilen_olcu.lower() == yazilan_birim.lower()
                    else f"{secilen_olcu} ({yazilan_birim})"
                )
            else:
                kaydedilecek_birim = yazilan_birim

            if not ad.strip() or not kaydedilecek_birim:
                st.warning("Ürün adı ve birim zorunludur.")

            elif skt is None:
                st.error("Geçersiz tarih.")

            else:
                sonuc = api_istek_yap(
                    "POST",
                    "/items/",
                    params={
                        "name": ad.strip(),
                        "category": kategori,
                        "quantity": miktar,
                        "unit": kaydedilecek_birim,
                        "price_tl": fiyat,
                        "expiration_date": skt.isoformat()
                    }
                )

                if sonuc:
                    st.session_state["bildirim"] = "Ürün kaydedildi."
                    st.rerun()

# YAPAY ZEKÂ İLE TARİF

elif sayfa == "Yapay Zekâ ile Tarif":

    st.markdown(
        '<div class="main-title">🍳 Yapay Zekâ ile Tarif</div>',
        unsafe_allow_html=True
    )

    aktif_urunler = [
        u for u in urunler
        if not u["is_consumed"] and not u["is_wasted"]
    ]

    secilenler = st.multiselect(
        "Buzdolabındaki ürünler",
        options=[u["name"] for u in aktif_urunler]
    )

    manuel = st.text_input(
        "Ek malzemeler (virgülle ayır)"
    )

    diyet = st.selectbox(
        "Beslenme tercihi",
        [
            "Belirtilmedi", "Vejetaryen",
            "Vegan", "Glutensiz", "Laktozsuz"
        ]
    )

    if st.button("✨ Tarifleri Oluştur"):

        malzemeler = list(secilenler)

        malzemeler.extend([
            x.strip() for x in manuel.split(",") if x.strip()
        ])

        malzemeler = list(dict.fromkeys(malzemeler))

        if not malzemeler:
            st.warning("En az bir malzeme seçmelisin.")

        else:
            sonuc = api_istek_yap(
                "POST",
                "/ai/generate-recipes",
                json={
                    "expiring_items": malzemeler,
                    "diet_preference": (
                        None if diyet == "Belirtilmedi" else diyet
                    )
                }
            )

            if sonuc:
                tarifleri_goster(sonuc.json())


# MARKET FİŞİ OKU

elif sayfa == "Market Fişi Oku":

    st.markdown(
        '<div class="main-title">🧾 Market Fişi Oku</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        '<div class="subtitle">Market fişindeki ürünleri analiz et '
        've tek tıkla stoklarına ekle.</div>',
        unsafe_allow_html=True
    )

    st.info(
        "Fiş metnini gir. Yapay zekâ ürün adını, kategorisini, "
        "miktarını, birimini, fiyatını ve tahmini raf ömrünü belirlesin."
    )

    fis_metni = st.text_area(
        "Market fişi içeriği",
        height=180,
        placeholder=(
            "DOMATES 45,00 TL\n"
            "SÜT 32,50 TL\n"
            "YUMURTA 85,00 TL"
        )
    )

    if st.button("🔍 Fişi Analiz Et", use_container_width=True):

        if not fis_metni.strip():
            st.warning("Lütfen fiş içeriğini gir.")

        else:
            with st.spinner("Fiş analiz ediliyor..."):

                sonuc = api_istek_yap(
                    "POST",
                    "/ai/parse-receipt",
                    json={"receipt_text": fis_metni}
                )

            if sonuc:
                fis_formunu_temizle()

                st.session_state["fis_urunleri"] = sonuc.json()

    # ANALİZ SONUÇLARI

    fis_urunleri = st.session_state.get("fis_urunleri", [])

    if fis_urunleri:

        st.markdown("## 📦 Fişten Okunan Ürünler")

        st.caption(
            "Yapay zekânın fişten okuduğu ürün bilgileri otomatik "
            "doldurulmuştur. Kaydetmeden önce kontrol edebilirsin."
        )

        duzenlenmis_urunler = []

        for i, urun in enumerate(fis_urunleri):

            with st.container(border=True):

                st.markdown(
                    f"### {i + 1}. {urun.get('product_name', 'Ürün')}"
                )

                c1, c2 = st.columns(2)

                with c1:

                    ad = st.text_input(
                        "Ürün adı",
                        value=urun.get("product_name", ""),
                        key=f"fis_ad_{i}"
                    )

                    kategori = st.text_input(
                        "Kategori",
                        value=urun.get("category", "Diğer"),
                        key=f"fis_kat_{i}"
                    )

                    raf_omru = st.number_input(
                        "Tahmini raf ömrü (gün)",
                        min_value=1,
                        max_value=365,
                        value=max(
                            1,
                            int(urun.get("shelf_life_days", 3) or 3)
                        ),
                        key=f"fis_raf_{i}"
                    )

                with c2:

                    # FİŞTEN OKUNAN MİKTAR
                    varsayilan_miktar = guvenli_sayi(
                        urun.get("quantity"),
                        1.0
                    )

                    miktar = st.number_input(
                        "Miktar",
                        min_value=0.01,
                        value=max(0.01, varsayilan_miktar),
                        step=0.1,
                        key=f"fis_miktar_{i}"
                    )

                    # FİŞTEN OKUNAN BİRİM
                    varsayilan_birim = str(
                        urun.get("unit") or "adet"
                    ).strip()

                    birim_secenekleri = [
                        "adet",
                        "kg",
                        "gram",
                        "litre",
                        "ml",
                        "paket",
                        "demet",
                        "kutu",
                        "şişe",
                        "düzine"
                    ]

                    if varsayilan_birim not in birim_secenekleri:
                        birim_secenekleri.append(varsayilan_birim)

                    birim = st.selectbox(
                        "Birim",
                        birim_secenekleri,
                        index=birim_secenekleri.index(varsayilan_birim),
                        key=f"fis_birim_{i}"
                    )

                    # FİŞTEN OKUNAN FİYAT
                    varsayilan_fiyat = guvenli_sayi(
                        urun.get("price_tl"),
                        0.0
                    )

                    fiyat = st.number_input(
                        "Birim fiyatı (TL)",
                        min_value=0.0,
                        value=max(0.0, varsayilan_fiyat),
                        step=0.5,
                        key=f"fis_fiyat_{i}"
                    )

                onay = st.checkbox(
                    "Bu ürünü stoklarıma ekle",
                    value=True,
                    key=f"fis_onay_{i}"
                )

                if onay and ad.strip():

                    duzenlenmis_urunler.append({
                        "product_name": ad.strip(),
                        "category": kategori.strip() or "Diğer",
                        "shelf_life_days": int(raf_omru),
                        "quantity": float(miktar),
                        "unit": birim,
                        "price_tl": float(fiyat)
                    })

        st.divider()

        st.write(
            f"**Kaydedilmeye hazır ürün sayısı: "
            f"{len(duzenlenmis_urunler)}**"
        )

        if st.button(
            "💾 Onaylanan Ürünleri Buzdolabıma Kaydet",
            use_container_width=True
        ):

            if not duzenlenmis_urunler:
                st.warning("Önce en az bir ürünü onaylamalısın.")

            else:

                with st.spinner("Ürünler stoklara kaydediliyor..."):

                    kayit = api_istek_yap(
                        "POST",
                        "/ai/save-receipt-items",
                        json={"items": duzenlenmis_urunler}
                    )

                if kayit:

                    cevap = kayit.json()

                    st.success(
                        f'{cevap.get("saved_count", 0)} ürün '
                        "buzdolabına kaydedildi!"
                    )

                    st.session_state.pop("fis_urunleri", None)

                    fis_formunu_temizle()

                    st.session_state["bildirim"] = (
                        "Market fişi ürünleri stoklara eklendi."
                    )

                    st.rerun()

        if st.button("🗑️ Analizi Temizle"):

            st.session_state.pop("fis_urunleri", None)

            fis_formunu_temizle()

            st.rerun()