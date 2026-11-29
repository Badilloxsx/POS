from flask import Flask, request, jsonify
import requests
from urllib.parse import parse_qs, unquote  # Importamos unquote para decodificar

app = Flask(__name__)

PUERTO_INTERFAZ = 5001

@app.route('/escanear', methods=['POST'])
def recibir_codigo():
    """Recibe los datos de Binary Eye, los decodifica y extrae el código real."""
    
    # 1. Leemos los datos en bruto
    texto_recibido = request.get_data(as_text=True).strip()
    
    if not texto_recibido:
        return jsonify({"status": "error", "message": "Petición vacía"}), 400

    # 2. DECODIFICAMOS el texto (Transforma los %3A, %23, etc., a texto normal)
    texto_decodificado = unquote(texto_recibido)
    print(f"[Servidor] Texto decodificado: {texto_decodificado}")
    
    codigo_limpio = None

    # 3. CASO A: Si el texto contiene 'content='
    if "content=" in texto_decodificado:
        datos_parseados = parse_qs(texto_decodificado)
        if 'content' in datos_parseados:
            codigo_limpio = datos_parseados['content'][0].strip()
            
    # 4. CASO B: Si viene como JSON real
    elif request.is_json:
        datos_json = request.get_json(force=True, silent=True)
        if datos_json and 'content' in datos_json:
            codigo_limpio = str(datos_json['content']).strip()
            
    # 5. CASO C: Texto directo suelto
    else:
        codigo_limpio = texto_decodificado

    # --- VALIDACIÓN FINAL ---
    if not codigo_limpio:
        print("[Servidor] Error: No se pudo extraer el código tras decodificar.")
        return jsonify({"status": "error", "message": "Código vacío"}), 400
        
    print(f"[Servidor] ¡Código extraído con éxito!: {codigo_limpio}")
    
    # 6. Envío a la interfaz de Tkinter
    try:
        url_interfaz = f"http://127.0.0.1:{PUERTO_INTERFAZ}/insertar"
        respuesta = requests.post(url_interfaz, json={"codigo": codigo_limpio}, timeout=2)
        if respuesta.status_code == 200:
            return jsonify({"status": "ok", "message": "Enviado a la caja"}), 200
    except Exception as e:
        print(f"[Servidor] Error al conectar con la interfaz: {e}")
        
    return jsonify({"status": "ok", "message": "Procesado en servidor"}), 200

if __name__ == "__main__":
    app.run(host='0.0.0.0', port=5000, debug=True)