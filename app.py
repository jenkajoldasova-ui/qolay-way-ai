import json
from pathlib import Path
from datetime import datetime

import pandas as pd
import streamlit as st
import folium
from streamlit_folium import st_folium

BASE = Path(__file__).parent
DATA_FILE = BASE / "data" / "sites.json"

st.set_page_config(page_title="QOLAY WAY AI", page_icon="♿", layout="wide")


def load_sites():
    if not DATA_FILE.exists():
        DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
        DATA_FILE.write_text("[]", encoding="utf-8")
    return json.loads(DATA_FILE.read_text(encoding="utf-8"))


def save_sites(items):
    DATA_FILE.write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")


def has_photos(site):
    return any((BASE / p).exists() for p in site.get("photos", []))


def has_coords(site):
    return site.get("lat") is not None and site.get("lon") is not None


def assessed(site):
    keys = ["ramp", "tactile", "handrail", "entrance", "path"]
    return any(site.get(k, "Тексеру қажет") != "Тексеру қажет" for k in keys)

def ai_analysis(site):
    """Далалық деректерге негізделген автоматты алдын ала талдау."""
    problems = []
    recommendations = []

    fields = {
        "Пандус": site.get("ramp", "Тексеру қажет"),
        "Тактильді жолақ": site.get("tactile", "Тексеру қажет"),
        "Тұтқа": site.get("handrail", "Тексеру қажет"),
        "Кіреберіс": site.get("entrance", "Тексеру қажет"),
        "Жаяу жүргінші жолы": site.get("path", "Тексеру қажет")
    }
    
    for name, value in fields.items():
        value = str(value).strip().lower()

        if value == "жоқ":
            problems.append(f"{name}: қолжетімділік жоқ")
            recommendations.append(
                f"{name} бойынша қолжетімділікті қамтамасыз ету қажет."
            )

        elif "тексеру қажет" in value:
            problems.append(f"{name}: жағдайы тексерілмеген")
            recommendations.append(
                f"{name} бойынша далалық тексеру жүргізу қажет."
            )

        elif "өлшеу қажет" in value:
            problems.append(f"{name}: өлшемі анықталмаған")
            recommendations.append(
                f"{name} бойынша нақты өлшем жүргізу қажет."
            )

        elif "бар" in value:
            recommendations.append(
                f"{name} бар деп белгіленген, нормативке сәйкестігін өлшеммен растау қажет."
            )

    if problems:
        status = "Қосымша тексеру және жақсарту қажет"
    else:
        status = "Бастапқы бағалау аяқталды. Нормативке сәйкестік расталмаған."

    return {
        "status": status,
        "problems": problems,
        "recommendations": recommendations
    }
sites = load_sites()
st.caption("Тасбөгеттегі қоғамдық нысандардың физикалық қолжетімділігін зерттеу платформасы")
st.info("Зерттеу фотосуреттерге, далалық бақылауға және нақты өлшемдерге сүйенеді. Фото бойынша бастапқы байқау ресми нормативтік қорытынды болып саналмайды.")

photo_count = sum(has_photos(s) for s in sites)
coord_count = sum(has_coords(s) for s in sites)
checked_count = sum(assessed(s) for s in sites)

m1, m2, m3, m4 = st.columns(4)
m1.metric("Зерттеу нысандары", len(sites))
m2.metric("Фотосы бар нысан", photo_count)
m3.metric("Координатасы бар", coord_count)
m4.metric("Бастапқы бағаланған", checked_count)

map_tab, list_tab, edit_tab, report_tab, about_tab = st.tabs([
    "🗺️ Карта", "📍 15 нысан", "✏️ Деректерді толықтыру", "📊 Есеп", "ℹ️ Жоба туралы"
])

with map_tab:
    st.subheader("Тасбөгет нысандарының картасы")
    mapped = [s for s in sites if has_coords(s)]
    if mapped:
        center = [sum(float(s["lat"]) for s in mapped) / len(mapped), sum(float(s["lon"]) for s in mapped) / len(mapped)]
        mp = folium.Map(location=center, zoom_start=14, control_scale=True)
        for s in mapped:
            popup = f"<b>{s['name']}</b><br>{s.get('category','')}<br>Пандус: {s.get('ramp','Тексеру қажет')}<br>Жол: {s.get('path','Тексеру қажет')}"
            folium.Marker(
                [float(s["lat"]), float(s["lon"])],
                tooltip=s["name"], popup=folium.Popup(popup, max_width=320),
                icon=folium.Icon(color="green" if assessed(s) else "blue", icon="info-sign")
            ).add_to(mp)
        st_folium(mp, use_container_width=True, height=560)
    else:
        st.warning("Әзірге координаталар енгізілмеген. Сондықтан картада жалған нүктелер көрсетілмейді.")
        mp = folium.Map(location=[44.85, 65.50], zoom_start=12, control_scale=True)
        st_folium(mp, use_container_width=True, height=400)
    st.caption(f"Картаға түскен нысан: {len(mapped)} / {len(sites)}. Көк белгі — дерегі толық емес; жасыл белгі — бастапқы бағалауы енгізілген.")

with list_tab:
    st.subheader("Зерттеуге енгізілген 15 нысан")
    categories = sorted({s.get("category", "Басқа") for s in sites})
    chosen_category = st.selectbox("Санат бойынша сүзу", ["Барлығы"] + categories)
    visible = [s for s in sites if chosen_category == "Барлығы" or s.get("category", "Басқа") == chosen_category]
    for i, s in enumerate(visible, start=1):
        photo_ok = has_photos(s)
        coord_ok = has_coords(s)
        with st.expander(f"{i}. {s['name']}  |  {s.get('category', 'Санат көрсетілмеген')}", expanded=False):
            a, b = st.columns([1, 1])
            with a:
                st.write("**Мекенжайы:**", s.get("address", "Нақтыланады"))
                st.write("**Пандус:**", s.get("ramp", "Тексеру қажет"))
                st.write("**Тактильді жолақ:**", s.get("tactile", "Тексеру қажет"))
                st.write("**Тұтқа:**", s.get("handrail", "Тексеру қажет"))
                st.write("**Кіреберіс:**", s.get("entrance", "Тексеру қажет"))
                st.write("**Жаяу жүргінші жолы:**", s.get("path", "Тексеру қажет"))
                st.write("**Бақылау:**", s.get("notes", "Әзірге жазба жоқ"))
                st.write("**Дерек күйі:**", f"Фото: {'бар' if photo_ok else 'жоқ'} · Координата: {'бар' if coord_ok else 'жоқ'}")
                if s.get("maps_url"):
                    st.link_button("Google Maps-та ашу", s["maps_url"])
            with b:
                photos = [BASE / p for p in s.get("photos", []) if (BASE / p).exists()]
                if photos:
                    st.image([str(p) for p in photos], caption=[p.name for p in photos], use_container_width=True)
                else:
                    st.caption("Бұл нысанға фотосурет әлі тіркелмеген.")

            st.divider()
            st.markdown("### 🤖 QOLAY WAY AI – автоматты талдау")

            result = ai_analysis(s)

            st.info(result["status"])

            st.markdown("**Анықталған мәселелер:**")
            for problem in result["problems"]:
                st.write("⚠️", problem)

            st.markdown("**AI ұсынатын шешімдер:**")
            for recommendation in result["recommendations"]:
                st.write("💡", recommendation)

with edit_tab:
    st.subheader("Нысанның деректерін енгізу немесе түзету")
    selected = st.selectbox("Нысанды таңдаңыз", range(len(sites)), format_func=lambda i: sites[i]["name"], key="edit_select")
    site = sites[selected]
    with st.form("site_edit_form"):
        st.markdown(f"**{site['name']}**")
        address = st.text_input("Нақты мекенжайы", value=site.get("address", ""))
        maps_url = st.text_input("Google Maps сілтемесі", value=site.get("maps_url", ""))
        c1, c2 = st.columns(2)
        with c1:
            lat = st.text_input("Ендік (latitude)", value="" if site.get("lat") is None else str(site["lat"]), placeholder="Мысалы: 44.8...")
        with c2:
            lon = st.text_input("Бойлық (longitude)", value="" if site.get("lon") is None else str(site["lon"]), placeholder="Мысалы: 65.5...")
        st.caption("Координатаны Google Maps-та нысан белгісін басып, ашылған ақпараттан көшіріңіз. Ендік пен бойлықты бөлек енгізіңіз.")
        ramp = st.selectbox("Пандус", ["Тексеру қажет", "Бар — өлшеу қажет", "Бар — талапқа сай деп алдын ала бағаланды", "Жоқ", "Көрінеді — өлшеу қажет"], index=["Тексеру қажет", "Бар — өлшеу қажет", "Бар — талапқа сай деп алдын ала бағаланды", "Жоқ", "Көрінеді — өлшеу қажет"].index(site.get("ramp", "Тексеру қажет")) if site.get("ramp", "Тексеру қажет") in ["Тексеру қажет", "Бар — өлшеу қажет", "Бар — талапқа сай деп алдын ала бағаланды", "Жоқ", "Көрінеді — өлшеу қажет"] else 0)
        tactile = st.text_input("Тактильді жолақ", value=site.get("tactile", "Тексеру қажет"))
        handrail = st.text_input("Тұтқа", value=site.get("handrail", "Тексеру қажет"))
        entrance = st.text_input("Кіреберіс", value=site.get("entrance", "Тексеру қажет"))
        path = st.text_input("Жаяу жүргінші жолы", value=site.get("path", "Тексеру қажет"))
        notes = st.text_area("Фото/далалық бақылау және ұсыныс", value=site.get("notes", ""), height=110)
        uploads = st.file_uploader("Осы нысанның фотосуреттерін қосу", type=["jpg", "jpeg", "png"], accept_multiple_files=True)
        save = st.form_submit_button("Сақтау", type="primary")
        if save:
            try:
                site["address"] = address
                site["maps_url"] = maps_url
                site["lat"] = float(lat.replace(",", ".")) if lat.strip() else None
                site["lon"] = float(lon.replace(",", ".")) if lon.strip() else None
                site["ramp"] = ramp
                site["tactile"] = tactile
                site["handrail"] = handrail
                site["entrance"] = entrance
                site["path"] = path
                site["notes"] = notes
                if uploads:
                    folder = BASE / "photos" / site["id"]
                    folder.mkdir(parents=True, exist_ok=True)
                    for f in uploads:
                        out = folder / f.name
                        out.write_bytes(f.getbuffer())
                        rel = str(out.relative_to(BASE)).replace("\\", "/")
                        if rel not in site.setdefault("photos", []):
                            site["photos"].append(rel)
                save_sites(sites)
                st.success("Деректер сақталды!")
                st.rerun()
            except ValueError:
                st.error("Координатаны сан түрінде енгізіңіз. Мысалы: 44.812345")

with report_tab:
    st.subheader("Зерттеу барысы")
    rows = []
    for s in sites:
        rows.append({
            "Нысан": s["name"], "Санат": s.get("category", ""),
            "Фото бар": "Иә" if has_photos(s) else "Жоқ",
            "Координата бар": "Иә" if has_coords(s) else "Жоқ",
            "Пандус": s.get("ramp", "Тексеру қажет"),
            "Тактильді жолақ": s.get("tactile", "Тексеру қажет"),
            "Тұтқа": s.get("handrail", "Тексеру қажет"),
            "Кіреберіс": s.get("entrance", "Тексеру қажет"),
            "Жаяу жол": s.get("path", "Тексеру қажет"),
        })
    df = pd.DataFrame(rows)
    st.dataframe(df, use_container_width=True, hide_index=True)
    st.download_button("📥 Зерттеу кестесін CSV форматында жүктеу", df.to_csv(index=False).encode("utf-8-sig"), file_name="qolay_way_tasboget_report.csv", mime="text/csv")
    st.caption("Кесте дерек енгізілген сайын жаңарады. 'Тексеру қажет' деген белгі нысан қолжетімсіз дегенді білдірмейді — ол әлі тексерілмегенін білдіреді.")

with about_tab:
    st.subheader("Жобаның мақсаты")
    st.write("QOLAY WAY AI — Тасбөгеттегі қоғамдық нысандар мен оларға апаратын жаяу жолдардың физикалық қолжетімділігін бағалауға арналған зерттеу платформасы.")
    st.markdown("**Негізгі зерттеу көрсеткіштері:**")
    st.markdown("- Пандус және оның өлшемдері\n- Тактильді жолақтардың болуы мен жағдайы\n- Тұтқалар мен қоршаулар\n- Кіреберіс, есік және табалдырық\n- Жаяу жүргінші жолы, бордюр және арық өткелі\n- Кедергілерді ескеретін маршрут")
    st.warning("ЖИ фотоға сүйеніп алдын ала белгі ұсына алады, бірақ көлбеулік, ені және нормативке сәйкестік сияқты өлшемдерді адам далалық жағдайда тексеруі керек.")
    st.caption("Жоба пилоты: Қызылорда қаласы, Тасбөгет кенті. Дерек саны: 15 нысан.")
