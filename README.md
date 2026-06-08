# Monitor de Arriendos 🏠

Monitorea Portal Inmobiliario, TocToc, Yapo y Emol cada 6 horas y te manda un email con los deptos nuevos que cumplen tus filtros.

## Filtros configurados
- Arriendo máximo: $550.000
- Total con GC: $650.000
- 1 dormitorio
- Comunas: Providencia, Ñuñoa, Las Condes, La Reina, Santiago
- Deseables: aire acondicionado, gym, bicicletero

---

## Deploy en Railway (paso a paso)

### 1. Sube el código a GitHub
1. Ve a [github.com](https://github.com) y crea una cuenta si no tienes
2. Crea un repositorio nuevo → ponle nombre "monitor-arriendo" → público
3. Sube todos estos archivos (monitor.py, requirements.txt, Procfile, railway.toml)

### 2. Conecta Railway con GitHub
1. Ve a [railway.app](https://railway.app)
2. New Project → Deploy from GitHub repo
3. Selecciona "monitor-arriendo"

### 3. Agrega la variable de entorno (MUY IMPORTANTE)
1. En Railway, ve a tu proyecto → Settings → Variables
2. Agrega:
   - Name: `GMAIL_APP_PASSWORD`
   - Value: `qwvz nvyw okvo fohu` (sin espacios: `qwvznvywokvofohu`)

### 4. Deploy
Railway lo despliega solo. En los logs deberías ver:
```
🏠 Monitor de arriendos iniciado
📧 Notificaciones a: zgluper@gmail.com
⏰ Revisión cada 6 horas
```

---

## Cómo funciona
1. Cada 6 horas scrapea los 4 sitios
2. Filtra por precio y dormitorios
3. Guarda en SQLite los ya vistos (no te manda el mismo dos veces)
4. Manda email solo si hay deptos nuevos
5. Los deptos con gym, aire, bicicletero aparecen primero (⭐)
