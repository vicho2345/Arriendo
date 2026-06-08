import requests
from bs4 import BeautifulSoup
import sqlite3
import smtplib
import schedule
import time
import os
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from datetime import datetime

# ─── CONFIGURACIÓN ────────────────────────────────────────────────
EMAIL_ORIGEN = "zgluper@gmail.com"
EMAIL_DESTINO = "zgluper@gmail.com"
APP_PASSWORD = os.environ.get("GMAIL_APP_PASSWORD", "")

FILTROS = {
    "precio_max": 550000,
    "total_max": 650000,
    "dormitorios": 1,
    "amoblado": True,
    "comunas": ["Providencia", "Ñuñoa", "Las Condes", "La Reina", "Santiago"],
    "deseables": ["aire acondicionado", "gym", "gimnasio", "bicicletero", "bicicleta"]
}

DB_PATH = "deptos.db"

# ─── BASE DE DATOS ─────────────────────────────────────────────────
def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""
        CREATE TABLE IF NOT EXISTS vistos (
            id TEXT PRIMARY KEY,
            fecha TEXT
        )
    """)
    conn.commit()
    conn.close()

def ya_visto(depto_id):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT id FROM vistos WHERE id = ?", (depto_id,))
    result = c.fetchone()
    conn.close()
    return result is not None

def marcar_visto(depto_id):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("INSERT OR IGNORE INTO vistos VALUES (?, ?)", (depto_id, datetime.now().isoformat()))
    conn.commit()
    conn.close()

# ─── SCRAPING ──────────────────────────────────────────────────────
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36"
}

def scrape_portalinmobiliario():
    deptos = []
    comunas_slugs = [
        "providencia-santiago-metropolitana",
        "nunoa-santiago-metropolitana",
        "las-condes-santiago-metropolitana",
        "la-reina-santiago-metropolitana",
        "santiago-santiago-metropolitana"
    ]
    for comuna in comunas_slugs:
        url = f"https://www.portalinmobiliario.com/arriendo/departamento/1-dormitorio/{comuna}"
        try:
            r = requests.get(url, headers=HEADERS, timeout=15)
            soup = BeautifulSoup(r.text, "html.parser")
            items = soup.select("li.ui-search-layout__item")
            for item in items:
                try:
                    titulo_el = item.select_one(".poly-component__title")
                    precio_el = item.select_one(".poly-price__current")
                    link_el = item.select_one("a.poly-component__title")
                    if not titulo_el or not precio_el or not link_el:
                        continue
                    titulo = titulo_el.text.strip()
                    precio_txt = precio_el.text.strip().replace("$", "").replace(".", "").replace("\xa0", "").strip()
                    precio = int(''.join(filter(str.isdigit, precio_txt))) if precio_txt else 0
                    link = link_el.get("href", "")
                    if not link.startswith("http"):
                        link = "https://www.portalinmobiliario.com" + link
                    depto_id = "pi_" + link.split("/")[-1]
                    deptos.append({
                        "id": depto_id,
                        "titulo": titulo,
                        "precio": precio,
                        "link": link,
                        "fuente": "Portal Inmobiliario",
                        "comuna": comuna.split("-")[0].capitalize()
                    })
                except Exception:
                    continue
        except Exception as e:
            print(f"Error Portal {comuna}: {e}")
    return deptos

def scrape_toctoc():
    deptos = []
    comunas_slugs = ["providencia", "nunoa", "las-condes", "la-reina", "santiago"]
    for comuna in comunas_slugs:
        url = f"https://www.toctoc.com/arriendo/departamento/metropolitana/{comuna}?dormitorios=1&amoblado=true"
        try:
            r = requests.get(url, headers=HEADERS, timeout=15)
            soup = BeautifulSoup(r.text, "html.parser")
            items = soup.select("div.listing-card")
            for item in items:
                try:
                    titulo_el = item.select_one("h2, h3, .listing-title")
                    precio_el = item.select_one(".listing-price, .price")
                    link_el = item.select_one("a")
                    if not titulo_el or not precio_el or not link_el:
                        continue
                    titulo = titulo_el.text.strip()
                    precio_txt = precio_el.text.strip()
                    precio = int(''.join(filter(str.isdigit, precio_txt))) if precio_txt else 0
                    link = link_el.get("href", "")
                    if not link.startswith("http"):
                        link = "https://www.toctoc.com" + link
                    depto_id = "tt_" + link.split("/")[-1]
                    deptos.append({
                        "id": depto_id,
                        "titulo": titulo,
                        "precio": precio,
                        "link": link,
                        "fuente": "TocToc",
                        "comuna": comuna.capitalize()
                    })
                except Exception:
                    continue
        except Exception as e:
            print(f"Error TocToc {comuna}: {e}")
    return deptos

def scrape_yapo():
    deptos = []
    comunas_ids = {
        "Providencia": "1406",
        "Ñuñoa": "1398",
        "Las Condes": "1394",
        "La Reina": "1393",
        "Santiago": "1404"
    }
    for comuna, cid in comunas_ids.items():
        url = f"https://www.yapo.cl/bienes-raices-alquiler-apartamentos/region-metropolitana-{comuna.lower().replace(' ', '-').replace('ñ', 'n')}?category=1020&rooms=1"
        try:
            r = requests.get(url, headers=HEADERS, timeout=15)
            soup = BeautifulSoup(r.text, "html.parser")
            items = soup.select("article.listing-card, li.listing")
            for item in items:
                try:
                    titulo_el = item.select_one("h2, h3, .listing-card-title")
                    precio_el = item.select_one(".price, .listing-card-price")
                    link_el = item.select_one("a")
                    if not titulo_el or not link_el:
                        continue
                    titulo = titulo_el.text.strip()
                    precio_txt = precio_el.text.strip() if precio_el else "0"
                    precio = int(''.join(filter(str.isdigit, precio_txt))) if precio_txt else 0
                    link = link_el.get("href", "")
                    if not link.startswith("http"):
                        link = "https://www.yapo.cl" + link
                    depto_id = "yp_" + link.split("/")[-1]
                    deptos.append({
                        "id": depto_id,
                        "titulo": titulo,
                        "precio": precio,
                        "link": link,
                        "fuente": "Yapo",
                        "comuna": comuna
                    })
                except Exception:
                    continue
        except Exception as e:
            print(f"Error Yapo {comuna}: {e}")
    return deptos

def scrape_emol():
    deptos = []
    url = "https://www.propiedades.emol.com/propiedades/buscar?o=Arriendo&tp=Departamento&c=Providencia,Nunoa,LasCondes,LaReina,Santiago&d=1"
    try:
        r = requests.get(url, headers=HEADERS, timeout=15)
        soup = BeautifulSoup(r.text, "html.parser")
        items = soup.select(".property-card, .listing-item")
        for item in items:
            try:
                titulo_el = item.select_one("h2, h3, .property-title")
                precio_el = item.select_one(".price, .property-price")
                link_el = item.select_one("a")
                if not titulo_el or not link_el:
                    continue
                titulo = titulo_el.text.strip()
                precio_txt = precio_el.text.strip() if precio_el else "0"
                precio = int(''.join(filter(str.isdigit, precio_txt))) if precio_txt else 0
                link = link_el.get("href", "")
                if not link.startswith("http"):
                    link = "https://www.propiedades.emol.com" + link
                depto_id = "em_" + link.split("/")[-1]
                deptos.append({
                    "id": depto_id,
                    "titulo": titulo,
                    "precio": precio,
                    "link": link,
                    "fuente": "Emol Propiedades",
                    "comuna": "Zona RM"
                })
            except Exception:
                continue
    except Exception as e:
        print(f"Error Emol: {e}")
    return deptos

# ─── FILTROS ───────────────────────────────────────────────────────
def cumple_filtros(depto):
    precio = depto.get("precio", 0)
    if precio <= 0 or precio > FILTROS["precio_max"]:
        return False
    return True

def score_deseables(depto):
    titulo = depto.get("titulo", "").lower()
    score = 0
    for palabra in FILTROS["deseables"]:
        if palabra in titulo:
            score += 1
    return score

# ─── EMAIL ─────────────────────────────────────────────────────────
def enviar_correo(nuevos):
    if not nuevos:
        print(f"[{datetime.now().strftime('%H:%M')}] Sin nuevos deptos.")
        return

    msg = MIMEMultipart("alternative")
    msg["Subject"] = f"🏠 {len(nuevos)} nuevo(s) depto(s) encontrado(s) — {datetime.now().strftime('%d/%m %H:%M')}"
    msg["From"] = EMAIL_ORIGEN
    msg["To"] = EMAIL_DESTINO

    html = """
    <html><body style="font-family:Arial,sans-serif;background:#f5f5f5;padding:20px;">
    <h2 style="color:#1a1a2e;">🏠 Nuevos departamentos encontrados</h2>
    <p style="color:#666;">Búsqueda: Providencia, Ñuñoa, Las Condes, La Reina, Santiago | Máx $550.000 arriendo</p>
    """

    for d in nuevos:
        score = score_deseables(d)
        badge = "⭐" * score if score > 0 else ""
        html += f"""
        <div style="background:white;border-radius:8px;padding:16px;margin:12px 0;border-left:4px solid #4CAF50;">
            <h3 style="margin:0 0 8px;color:#1a1a2e;">{badge} {d['titulo']}</h3>
            <p style="margin:4px 0;"><strong>💰 Arriendo:</strong> ${d['precio']:,}</p>
            <p style="margin:4px 0;"><strong>📍 Fuente:</strong> {d['fuente']} — {d['comuna']}</p>
            <a href="{d['link']}" style="display:inline-block;margin-top:8px;background:#4CAF50;color:white;padding:8px 16px;border-radius:4px;text-decoration:none;">Ver depto →</a>
        </div>
        """

    html += f"""
    <p style="color:#999;font-size:12px;margin-top:20px;">
        Próxima revisión en 6 horas. Total deptos nuevos esta búsqueda: {len(nuevos)}
    </p>
    </body></html>
    """

    msg.attach(MIMEText(html, "html"))

    try:
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
            server.login(EMAIL_ORIGEN, APP_PASSWORD)
            server.sendmail(EMAIL_ORIGEN, EMAIL_DESTINO, msg.as_string())
        print(f"[{datetime.now().strftime('%H:%M')}] ✅ Correo enviado con {len(nuevos)} deptos.")
    except Exception as e:
        print(f"Error enviando correo: {e}")

# ─── CICLO PRINCIPAL ───────────────────────────────────────────────
def buscar_y_notificar():
    print(f"\n[{datetime.now().strftime('%d/%m %H:%M')}] Iniciando búsqueda...")
    todos = []
    todos += scrape_portalinmobiliario()
    todos += scrape_toctoc()
    todos += scrape_yapo()
    todos += scrape_emol()

    print(f"  Total encontrados: {len(todos)}")

    nuevos = []
    for d in todos:
        if cumple_filtros(d) and not ya_visto(d["id"]):
            nuevos.append(d)
            marcar_visto(d["id"])

    nuevos.sort(key=lambda x: score_deseables(x), reverse=True)
    print(f"  Nuevos que cumplen filtros: {len(nuevos)}")
    enviar_correo(nuevos)

# ─── INICIO ────────────────────────────────────────────────────────
if __name__ == "__main__":
    init_db()
    print("🏠 Monitor de arriendos iniciado")
    print(f"📧 Notificaciones a: {EMAIL_DESTINO}")
    print("⏰ Revisión cada 6 horas\n")

    buscar_y_notificar()  # Primera búsqueda inmediata

    schedule.every(6).hours.do(buscar_y_notificar)
    while True:
        schedule.run_pending()
        time.sleep(60)
