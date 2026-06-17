import smtplib
from email.message import EmailMessage
import dotenv
import os
import json
import getpass
import time

dotenv.load_dotenv()

# --- 1. Credenciales y Detalles del Correo ---
# ATENCIÓN: Por seguridad, NO uses tu contraseña principal aquí.
# Debes generar una "Contraseña de Aplicación" específica en la configuración de seguridad de tu cuenta de Microsoft.
EMAIL_ORIGEN = os.getenv("EMAIL_ORIGEN")    
EMAIL_PASSWORD = os.getenv("EMAIL_PASSWORD")
#EMAIL_PASSWORD = getpass.getpass(prompt="Introduce la contraseña de la cuenta de correo origen: ")  

# --- 2. Configuración del Servidor SMTP ---
SMTP_SERVER = "smtp.gmail.com"
SMTP_PORT = 587

alumnes=json.load(open("urls_examens_test.json"))

for alumne in alumnes:
    ASUNTO = "URL d'accès per a l'examen"
    DESTINO = alumne['email']
    CUERPO = f"""
    Hola {alumne['name']},

    El link per a fer l'examen de programació es el següent:
    {alumne['url']}

    Copia i enganxa aquest enllaç al teu navegador per accedir a la màquina virtual on realitzaràs l'examen. 

    Bona sort!

    Joan Gerard Camarena Estruch
    """



    # --- 3. Construcción del Mensaje ---
    msg = EmailMessage()
    msg.set_content(CUERPO)

    # Establecer encabezados (Headers)
    msg['Subject'] = ASUNTO
    msg['From'] = EMAIL_ORIGEN
    msg['To'] = DESTINO

    # --- 4. Conexión, Autenticación y Envío ---
    try:
        print("✉️ Conectando al servidor SMTP...")
        time.sleep(0.5)  # Pequeña pausa para mejor legibilidad en la salida
        
        # 1. Crear conexión SMTP. Usamos SMTP y no SMTP_SSL porque usaremos STARTTLS.
        with smtplib.SMTP(SMTP_SERVER, SMTP_PORT) as server:
            
            # 2. Iniciar el cifrado TLS (necesario para el puerto 587)
            server.starttls()
            
            # 3. Iniciar sesión con tus credenciales de Outlook
            print("🔑 Autenticando...")
            print(f"<{EMAIL_ORIGEN}>-<{EMAIL_PASSWORD}>")
            server.login(EMAIL_ORIGEN, EMAIL_PASSWORD)
            time.sleep(0.5)  # Pequeña pausa para mejor legibilidad en la salida
            
            # 4. Enviar el correo
            print("📤 Enviando correo...")
            time.sleep(0.5)  # Pequeña pausa para mejor legibilidad en la salida
            server.send_message(msg)

            print(f"✅ ¡Correo enviado con éxito a {DESTINO}!")

    except Exception as e:
        print("⚠️ Ha ocurrido un error durante el proceso de envío.")
        print("Detalles del error:")
        print(type(e).__name__, str(e))
        print(f"❌ Ocurrió un error al enviar el correo: {e}")