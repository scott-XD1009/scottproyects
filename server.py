from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import os
import html
from urllib.parse import parse_qs
from datetime import datetime

PUERTO = int(os.environ.get("PORT", 8000))
CLAVE_ADMIN = "lisseth854"  # <-- Cambia esto por tu contraseña
ARCHIVO_POSTS = "articulos.json"

if not os.path.exists(ARCHIVO_POSTS):
    with open(ARCHIVO_POSTS, "w", encoding="utf-8") as f:
        json.dump([
            {
                "fecha": "20/12/2026 14:40",
                "titulo": "¡Bienvenidos a mi web retro en vivo!",
                "texto": "Esta página carga rápido en celulares antiguos y se actualiza sola."
            }
        ], f, ensure_ascii=False, indent=2)

def generar_pagina(mensaje=""):
    with open(ARCHIVO_POSTS, "r", encoding="utf-8") as f:
        posts = json.load(f)

    lista_html = ""
    for p in posts:
        titulo = html.escape(p.get("titulo", ""))
        fecha = html.escape(p.get("fecha", ""))
        texto = html.escape(p.get("texto", "")).replace("\n", "<br>")
        lista_html += f"""
        <table width="100%" border="1" cellpadding="6" cellspacing="0">
          <tr>
            <td>
              <b><font color="#FF0000">{titulo}</font></b><br>
              <font size="2" color="#0000FF">Publicado: {fecha}</font>
              <p><font color="#000000">{texto}</font></p>
            </td>
          </tr>
        </table><br>"""

    aviso = f'<p><b><font color="#FF0000">{html.escape(mensaje)}</font></b></p>' if mensaje else ""

    return f"""<!DOCTYPE HTML PUBLIC "-//W3C//DTD HTML 4.01 Transitional//EN">
<html>
<head>
  <meta http-equiv="Content-Type" content="text/html; charset=UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <meta http-equiv="refresh" content="15">
  <title>Muro Retro en Vivo</title>
</head>
<body bgcolor="#FFFFFF" text="#000000" link="#0000FF">

<center>
  <h1><font color="#FF0000">MI MURO RETRO EN VIVO</font></h1>
  <p><font color="#0000FF">Actualización automática cada 15 segundos</font></p>
  {aviso}
  <hr>
</center>

<h2><font color="#0000FF">Artículos Recientes</font></h2>
{lista_html}

<hr>
<h3><font color="#FF0000">Publicar artículo (Solo Admin)</font></h3>
<form method="POST" action="/publicar">
  Título:<br>
  <input type="text" name="titulo" size="28" required><br><br>
  Contenido:<br>
  <textarea name="texto" rows="4" cols="28" required></textarea><br><br>
  Contraseña:<br>
  <input type="password" name="clave" size="15" required>
  <input type="submit" value="Publicar">
</form>

<hr>
<center><font size="2">HTML Clásico - Compatible con celulares antiguos</font></center>
</body>
</html>"""

class ServidorRetro(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/":
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(generar_pagina().encode("utf-8"))
        else:
            self.send_response(404)
            self.end_headers()
            self.wfile.write(b"No encontrado")

    def do_POST(self):
        if self.path == "/publicar":
            largo = int(self.headers.get("Content-Length", 0))
            datos_raw = self.rfile.read(largo).decode("utf-8")
            datos = parse_qs(datos_raw)

            clave = datos.get("clave", [""])[0]
            if clave != CLAVE_ADMIN:
                self.send_response(403)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.end_headers()
                self.wfile.write(generar_pagina("Error: Contraseña incorrecta.").encode("utf-8"))
                return

            titulo = datos.get("titulo", [""])[0].strip()
            texto = datos.get("texto", [""])[0].strip()

            if titulo and texto:
                with open(ARCHIVO_POSTS, "r", encoding="utf-8") as f:
                    posts = json.load(f)

                ahora = datetime.now().strftime("%d/%m/%Y %H:%M")
                posts.insert(0, {"fecha": ahora, "titulo": titulo, "texto": texto})

                with open(ARCHIVO_POSTS, "w", encoding="utf-8") as f:
                    json.dump(posts, f, ensure_ascii=False, indent=2)

            self.send_response(303)
            self.send_header("Location", "/")
            self.end_headers()

if __name__ == "__main__":
    server = HTTPServer(("0.0.0.0", PUERTO), ServidorRetro)
    print(f"Servidor activo en http://localhost:{PUERTO}")
    server.serve_forever()
