import MySQLdb
from datetime import datetime

# ==============================================================
# CONFIGURACIÓN DE RED LOCAL
# En la laptop Acer (Servidor) puedes usar: "127.0.0.1" o "localhost"
# En tu Computadora Principal de casa usa la IP de la Acer: "192.168.1.72"
# ==============================================================
IP_SERVIDOR_ACER = "192.168.1.72" 
USUARIO_DB = "edgar_admin"
PASSWORD_DB = "TIENDA"
NOMBRE_DB = "TIENDA"

def obtener_conexion():
    """Establece conexión con el servidor central MariaDB."""
    return MySQLdb.connect(
        host=IP_SERVIDOR_ACER,
        user=USUARIO_DB,
        passwd=PASSWORD_DB,
        db=NOMBRE_DB,
        connect_timeout=10
    )

def inicializar_base_datos():
    """Crea la estructura de tablas nativa en MariaDB si no existen."""
    conexion = obtener_conexion()
    try:
        cursor = conexion.cursor()
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS productos (
                codigo VARCHAR(50) PRIMARY KEY,
                nombre VARCHAR(150) NOT NULL,
                precio DOUBLE NOT NULL,
                stock INT NOT NULL,
                categoria VARCHAR(50) DEFAULT 'General'
            )
        """)
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS ventas (
                id INT AUTO_INCREMENT PRIMARY KEY,
                codigo VARCHAR(50),
                nombre VARCHAR(200),
                precio_venta DOUBLE,
                fecha_hora DATETIME
            )
        """)
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS clientes (
                id INT AUTO_INCREMENT PRIMARY KEY,
                nombre VARCHAR(150) NOT NULL UNIQUE,
                telefono VARCHAR(20) DEFAULT '',
                limite_credito DOUBLE DEFAULT 0.0
            )
        """)
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS deudas (
                id INT AUTO_INCREMENT PRIMARY KEY,
                cliente_id INT,
                monto_total DOUBLE,
                fecha_hora DATETIME,
                estado VARCHAR(20) DEFAULT 'PENDIENTE',
                FOREIGN KEY(cliente_id) REFERENCES clientes(id)
            )
        """)
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS detalles_deudas (
                id INT AUTO_INCREMENT PRIMARY KEY,
                deuda_id INT,
                producto_nombre VARCHAR(150),
                precio_unitario DOUBLE,
                FOREIGN KEY(deuda_id) REFERENCES deudas(id)
            )
        """)
        
        # Inserción de productos demo esenciales si la tabla está vacía
        cursor.execute("SELECT COUNT(*) FROM productos")
        if cursor.fetchone()[0] == 0:
            productos_prueba = [
                ('7501055305123', 'Refresco Coca-Cola 600ml', 18.50, 50, 'Bebidas'),
                ('7501000111205', 'Papas Sabritas Originales 42g', 17.00, 30, 'Botanas'),
                ('7501031301071', 'Galletas Chokis Clásicas 57g', 16.50, 25, 'Dulcería')
            ]
            cursor.executemany("INSERT INTO productos (codigo, nombre, precio, stock, categoria) VALUES (%s, %s, %s, %s, %s)", productos_prueba)
            
        conexion.commit()
    finally:
        conexion.close()

def obtener_producto(codigo):
    conexion = obtener_conexion()
    try:
        cursor = conexion.cursor()
        cursor.execute("SELECT nombre, precio, stock, categoria FROM productos WHERE codigo = %s", (codigo,))
        return cursor.fetchone()
    finally:
        conexion.close()

def registrar_producto(codigo, nombre, precio, stock, categoria="General"):
    conexion = obtener_conexion()
    try:
        cursor = conexion.cursor()
        cursor.execute("""
            INSERT INTO productos (codigo, nombre, precio, stock, categoria) 
            VALUES (%s, %s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE 
                nombre=VALUES(nombre), precio=VALUES(precio), 
                stock=stock + VALUES(stock), categoria=VALUES(categoria)
        """, (codigo, nombre, precio, stock, categoria))
        conexion.commit()
        return True
    except Exception:
        return False
    finally:
        conexion.close()

def actualizar_producto_completo(codigo, nombre, precio, stock, categoria):
    conexion = obtener_conexion()
    try:
        cursor = conexion.cursor()
        cursor.execute("UPDATE productos SET nombre = %s, precio = %s, stock = %s, categoria = %s WHERE codigo = %s", (nombre, precio, stock, categoria, codigo))
        conexion.commit()
        return True
    except Exception:
        return False
    finally:
        conexion.close()

def eliminar_producto_db(codigo):
    """Borra permanentemente un artículo del catálogo."""
    conexion = obtener_conexion()
    try:
        cursor = conexion.cursor()
        cursor.execute("DELETE FROM productos WHERE codigo = %s", (codigo,))
        conexion.commit()
        return True
    except Exception:
        return False
    finally:
        conexion.close()

def obtener_clientes():
    conexion = obtener_conexion()
    try:
        cursor = conexion.cursor()
        cursor.execute("SELECT id, nombre, telefono, limite_credito FROM clientes ORDER BY nombre ASC")
        return cursor.fetchall()
    finally:
        conexion.close()

def guardar_cliente(nombre, telefono, limite):
    conexion = obtener_conexion()
    try:
        cursor = conexion.cursor()
        cursor.execute("INSERT INTO clientes (nombre, telefono, limite_credito) VALUES (%s, %s, %s)", (nombre, telefono, limite))
        conexion.commit()
        return True
    except Exception:
        return False
    finally:
        conexion.close()

def modificar_cliente_db(id_cliente, nombre, telefono, limite):
    conexion = obtener_conexion()
    try:
        cursor = conexion.cursor()
        cursor.execute("UPDATE clientes SET nombre=%s, telefono=%s, limite_credito=%s WHERE id=%s", (nombre, telefono, limite, id_cliente))
        conexion.commit()
        return True
    except Exception:
        return False
    finally:
        conexion.close()

def registrar_credito_completo(cliente_id, monto_total, lista_productos):
    conexion = obtener_conexion()
    try:
        cursor = conexion.cursor()
        fecha_actual = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        cursor.execute("INSERT INTO deudas (cliente_id, monto_total, fecha_hora) VALUES (%s, %s, %s)", (cliente_id, monto_total, fecha_actual))
        deuda_id = cursor.lastrowid
        for p in lista_productos:
            cursor.execute("INSERT INTO detalles_deudas (deuda_id, producto_nombre, precio_unitario) VALUES (%s, %s, %s)", (deuda_id, p["nombre"], p["precio"]))
        conexion.commit()
    finally:
        conexion.close()

def obtener_resumen_deudores():
    conexion = obtener_conexion()
    try:
        cursor = conexion.cursor()
        cursor.execute("""
            SELECT c.id, c.nombre, SUM(d.monto_total) 
            FROM clientes c
            JOIN deudas d ON c.id = d.cliente_id
            WHERE d.estado = 'PENDIENTE'
            GROUP BY c.id
        """)
        return cursor.fetchall()
    finally:
        conexion.close()

def obtener_detalles_compras_cliente(cliente_id):
    conexion = obtener_conexion()
    try:
        cursor = conexion.cursor()
        cursor.execute("""
            SELECT dd.producto_nombre, dd.precio_unitario, d.fecha_hora 
            FROM detalles_deudas dd
            JOIN deudas d ON dd.deuda_id = d.id
            WHERE d.cliente_id = %s AND d.estado = 'PENDIENTE'
            ORDER BY d.fecha_hora DESC
        """, (int(cliente_id),))
        return cursor.fetchall()
    finally:
        conexion.close()

def liquidar_deudas_cliente(cliente_id):
    conexion = obtener_conexion()
    try:
        cursor = conexion.cursor()
        cursor.execute("UPDATE deudas SET estado = 'PAGADO' WHERE cliente_id = %s", (cliente_id,))
        conexion.commit()
    finally:
        conexion.close()

def restar_stock(codigo, cantidad=1):
    conexion = obtener_conexion()
    try:
        cursor = conexion.cursor()
        cursor.execute("UPDATE productos SET stock = GREATEST(0, stock - %s) WHERE codigo = %s", (cantidad, codigo))
        conexion.commit()
    finally:
        conexion.close()

def registrar_venta_historica(codigo, nombre, precio):
    conexion = obtener_conexion()
    try:
        cursor = conexion.cursor()
        fecha_actual = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        cursor.execute("INSERT INTO ventas (codigo, nombre, precio_venta, fecha_hora) VALUES (%s, %s, %s, %s)", (codigo, nombre, precio, fecha_actual))
        conexion.commit()
    finally:
        conexion.close()

def obtener_todo_el_inventario():
    conexion = obtener_conexion()
    try:
        cursor = conexion.cursor()
        cursor.execute("SELECT codigo, nombre, precio, stock, categoria FROM productos")
        return cursor.fetchall()
    finally:
        conexion.close()

def obtener_ventas_por_mes_entero(filtro_mes):
    conexion = obtener_conexion()
    try:
        cursor = conexion.cursor()
        cursor.execute("SELECT nombre, precio_venta, fecha_hora FROM ventas WHERE LEFT(fecha_hora, 7) = %s", (filtro_mes,))
        return cursor.fetchall()
    finally:
        conexion.close()

def obtener_ventas_del_mes_actual():
    conexion = obtener_conexion()
    try:
        cursor = conexion.cursor()
        mes_actual = datetime.now().strftime("%Y-%m")
        cursor.execute("SELECT nombre, precio_venta, fecha_hora FROM ventas WHERE LEFT(fecha_hora, 7) = %s", (mes_actual,))
        return cursor.fetchall()
    finally:
        conexion.close()

def obtener_ventas_por_rango(fecha_inicio, fecha_fin):
    conexion = obtener_conexion()
    try:
        cursor = conexion.cursor()
        cursor.execute("SELECT nombre, precio_venta, fecha_hora FROM ventas WHERE DATE(fecha_hora) BETWEEN %s AND %s", (fecha_inicio, fecha_fin))
        return cursor.fetchall()
    finally:
        conexion.close()