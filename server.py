from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import os
import html
import re
from datetime import datetime

PUERTO = int(os.environ.get("PORT", 8000))
CLAVE_ADMIN = "lisseth854"
ARCHIVO_POSTS = "articulos.json"
CARPETA_ZIPS = "archivos_zip"

if not os.path.exists(CARPETA_ZIPS):
    os.makedirs(CARPETA_ZIPS)

if not os.path.exists(ARCHIVO_POSTS):
    with open(ARCHIVO_POSTS, "w", encoding="utf-8") as f:
        json.dump([], f, ensure_ascii=False, indent=2)

def parsear_multipart(body, boundary):
    campos = {}
    archivo = None
    partes = body.split(b"--" + boundary)
    for parte in partes:
        if b"Content-Disposition" not in parte:
            continue
        cabecera, _, contenido = parte.partition(b"\r\n\r\n")
        if contenido.endswith(b"\r\n"):
            contenido = contenido[:-2]
        cab_str = cabecera.decode("utf-8", errors="ignore")
        m_name = re.search(r'name="([^"]+)"', cab_str)
        if not m_name:
            continue
        nombre_campo = m_name.group(1)
        m_file = re.search(r'filename="([^"]*)"', cab_str)
        if m_file:
            nombre_archivo = os.path.basename(m_file.group(1))
            if nombre_archivo and contenido:
                archivo = (nombre_archivo, contenido)
        else:
            campos[nombre_campo] = contenido.decode("utf-8", errors="ignore")
    return campos, archivo

def generar_pagina(mensaje=""):
    with open(ARCHIVO_POSTS, "r", encoding="utf-8") as f:
        posts = json.load(f)

    lista_html = ""
    for p in posts:
        titulo = html.escape(p.get("titulo", ""))
        fecha = html.escape(p.get("fecha", ""))
        texto = html.escape(p.get("texto", "")).replace("\n", "<br>")
        zip_nombre = p.get("zip", "")

        bloque_zip = ""
        if zip_nombre:
            zip_esc = html.escape(zip_nombre)
            bloque_zip = f'<p><a href="/descargar/{zip_esc}"><b>[Descargar ZIP: {zip_esc}]</b></a></p>'

        lista_html += f"""
        <table width="100%" border="1" cellpadding="6" cellspacing="0">
          <tr>
            <td>
              <b><font color="#FF0000">{titulo}</font></b><br>
              <font size="2" color="#0000FF">{fecha}</font>
              <p><font color="#000000">{texto}</font></p>
              {bloque_zip}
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
  <title>scottproyects</title>
</head>
<body bgcolor="#FFFFFF" text="#000000" link="#0000FF" vlink="#800080">

<center>
  <h1><font color="#FF0000">scottproyects</font></h1>
  {aviso}
  <hr>
</center>

<h2><font color="#0000FF">Publicaciones</font></h2>
{lista_html if lista_html else '<p><font color="#000000">Aún no hay publicaciones.</font></p>'}

<hr>
<h3><font color="#FF0000">Publicar artículo o subir archivo</font></h3>
<form method="POST" action="/publicar" enctype="multipart/form-data">
  Título:<br>
  <input type="text" name="titulo" size="28" required><br><br>
  Contenido:<br>
  <textarea name="texto" rows="4" cols="28" required></textarea><br><br>
  Archivo (.zip opcional):<br>
  <input type="file" name="archivo_zip" accept=".zip"><br><br>
  Contraseña:<br>
  <input type="password" name="clave" size="15" required>
  <input type="submit" value="Publicar">
</form>

<hr>
<center><font size="2">scottproyects</font></center>
</body>
</html>"""

class ServidorRetro(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/":
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(generar_pagina().encode("utf-8"))
        elif self.path.startswith("/descargar/"):
            nombre = os.path.basename(self.path[len("/descargar/"):])
            ruta = os.path.join(CARPETA_ZIPS, nombre)
            if nombre.lower().endswith(".zip") and os.path.exists(ruta):
                self.send_response(200)
                self.send_header("Content-Type", "application/zip")
                self.send_header("Content-Disposition", f'attachment; filename="{nombre}"')
                self.end_headers()
                with open(ruta, "rb") as f:
                    self.wfile.write(f.read())
            else:
                self.send_response(404)
                self.end_headers()
                self.wfile.write(b"Archivo no encontrado")
        else:
            self.send_response(404)
            self.end_headers()
            self.wfile.write(b"No encontrado")

    def do_POST(self):
        if self.path == "/publicar":
            content_type = self.headers.get("Content-Type", "")
            largo = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(largo)

            m_bound = re.search(r"boundary=([^\s;]+)", content_type)
            if not m_bound:
                self.send_response(400)
                self.end_headers()
                return

            campos, archivo = parsear_multipart(body, m_bound.group(1).encode("utf-8"))
            clave = campos.get("clave", "")

            if clave != CLAVE_ADMIN:
                self.send_response(403)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.end_headers()
                self.wfile.write(generar_pagina("Error: Contraseña incorrecta.").encode("utf-8"))
                return

            nombre_zip_guardado = ""
            if archivo:
                nombre_orig, datos_bin = archivo
                if not nombre_orig.lower().endswith(".zip"):
                    self.send_response(400)
                    self.send_header("Content-Type", "text/html; charset=utf-8")
                    self.end_headers()
                    self.wfile.write(generar_pagina("Error: Solo se permiten archivos .zip").encode("utf-8"))
                    return
                nombre_limpio = re.sub(r"[^a-zA-Z0-9._-]", "_", nombre_orig)
                with open(os.path.join(CARPETA_ZIPS, nombre_limpio), "wb") as f:
                    f.write(datos_bin)
                nombre_zip_guardado = nombre_limpio

            titulo = campos.get("titulo", "").strip()
            texto = campos.get("texto", "").strip()

            if titulo and texto:
                with open(ARCHIVO_POSTS, "r", encoding="utf-8") as f:
                    posts = json.load(f)

                ahora = datetime.now().strftime("%d/%m/%Y %H:%M")
                posts.insert(0, {
                    "fecha": ahora,
                    "titulo": titulo,
                    "texto": texto,
                    "zip": nombre_zip_guardado
                })

                with open(ARCHIVO_POSTS, "w", encoding="utf-8") as f:
                    json.dump(posts, f, ensure_ascii=False, indent=2)

            self.send_response(303)
            self.send_header("Location", "/")
            self.end_headers()

if __name__ == "__main__":
    server = HTTPServer(("0.0.0.0", PUERTO), ServidorRetro)
    print(f"Servidor activo en http://localhost:{PUERTO}")
    server.serve_forever()
