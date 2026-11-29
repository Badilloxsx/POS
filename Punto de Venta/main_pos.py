import tkinter as tk
from tkinter import ttk, messagebox
import threading
from flask import Flask, request, jsonify
from datetime import datetime, timedelta
import database

class PuntoDeVenta:
    def __init__(self, ventana):
        self.ventana = ventana
        self.ventana.title("Punto de Venta Profesional")
        
        # --- MAXIMIZADO UNIVERSAL (WINDOWS Y LINUX) ---
        try:
            self.ventana.state('zoomed')
        except tk.TclError:
            self.ventana.attributes('-zoomed', True)
            
        database.inicializar_base_datos()
        
        self.carrito = []
        self.total_pagar = 0.0
        
        # --- FUENTES OPTIMIZADAS PANTALLA ACER ---
        self.fuente_gigante = ("Arial", 20, "bold")
        self.fuente_grande = ("Arial", 16, "bold")
        self.fuente_mediana = ("Arial", 14)
        
        self.categorias_lista = ["General", "Abarrotes", "Bebidas", "Botanas", "Lácteos", "Limpieza", "Dulcería"]
        
        self.estilo = ttk.Style()
        self.estilo.theme_use("clam")
        self.estilo.configure("TNotebook.Tab", font=("Arial", 16, "bold"), padding=[15, 10])
        self.estilo.configure("Treeview.Heading", font=("Arial", 15, "bold"), background="#e0e0e0")
        self.estilo.configure("Treeview", font=self.fuente_mediana, rowheight=40) 
        
        self.notebook = ttk.Notebook(self.ventana)
        self.notebook.pack(fill="both", expand=True)
        
        self.pestaña_caja = tk.Frame(self.notebook)
        self.pestaña_reportes = tk.Frame(self.notebook)
        
        self.notebook.add(self.pestaña_caja, text=" 🛒 [F5] Caja de Cobro ")
        self.notebook.add(self.pestaña_reportes, text=" 📊 [F6] Almacén y Créditos ")
        
        self.notebook.bind("<<NotebookTabChanged>>", self.al_cambiar_pestaña)

        # --- TECLAS RÁPIDAS ---
        self.ventana.bind("<F1>", lambda event: self.finalizar_cobro_efectivo())
        self.ventana.bind("<F4>", lambda event: self.abrir_ventana_altas())
        self.ventana.bind("<F5>", lambda event: self.notebook.select(0))
        self.ventana.bind("<F6>", lambda event: self.notebook.select(1))
        self.ventana.bind("<F2>", lambda event: self.abrir_ventana_cobro_credito())
        self.ventana.bind("<F3>", lambda event: self.finalizar_cobro_transferencia())
        self.ventana.bind("<Key>", self.redirigir_al_escaner)

        # ==================== CAJA DE COBRO ====================
        frame_superior = tk.Frame(self.pestaña_caja, pady=15)
        frame_superior.pack(fill="x")
        tk.Label(frame_superior, text="CÓDIGO:", font=("Arial", 22, "bold")).pack(side="left", padx=15)
        self.entry_codigo = tk.Entry(frame_superior, font=("Arial", 28, "bold"), width=15, bg="#fffde7")
        self.entry_codigo.pack(side="left", padx=5)
        self.entry_codigo.focus()
        self.entry_codigo.bind("<Return>", lambda event: self.procesar_codigo(self.entry_codigo.get().strip()))
        
        tk.Button(frame_superior, text="[F4] Registrar Artículo", font=self.fuente_grande, bg="#008CBA", fg="white", command=self.abrir_ventana_altas, pady=5).pack(side="right", padx=15)
        tk.Button(frame_superior, text="[Supr] Eliminar", font=self.fuente_grande, bg="#d9534f", fg="white", command=self.eliminar_articulo_seleccionado, pady=5).pack(side="right", padx=5)
        
        frame_tabla = tk.Frame(self.pestaña_caja, padx=10, pady=5)
        frame_tabla.pack(fill="both", expand=True)
        self.tabla = ttk.Treeview(frame_tabla, columns=("Nombre", "Precio"), show="headings")
        self.tabla.heading("Nombre", text="Producto / Artículo")
        self.tabla.heading("Precio", text="Precio Unitario")
        self.tabla.column("Nombre", width=500)
        self.tabla.column("Precio", width=150, anchor="center")
        self.tabla.pack(fill="both", expand=True)
        self.tabla.bind("<Delete>", lambda event: self.eliminar_articulo_seleccionado())
        
        frame_total = tk.Frame(self.pestaña_caja, pady=20, bg="#e0f2f1")
        frame_total.pack(fill="x")
        self.lbl_total = tk.Label(frame_total, text="TOTAL: $0.00", font=("Arial", 40, "bold"), bg="#e0f2f1", fg="#004d40")
        self.lbl_total.pack(side="right", padx=30)
        
        tk.Button(frame_total, text="💵 [F1] Efectivo", font=self.fuente_gigante, bg="#4CAF50", fg="white", padx=10, pady=10, command=self.finalizar_cobro_efectivo).pack(side="left", padx=10)
        tk.Button(frame_total, text="📝 [F2] Crédito", font=self.fuente_gigante, bg="#f0ad4e", fg="white", padx=10, pady=10, command=self.abrir_ventana_cobro_credito).pack(side="left", padx=10)
        tk.Button(frame_total, text="💳 [F3] Transferencia", font=self.fuente_gigante, bg="#008CBA", fg="white", padx=10, pady=10, command=self.finalizar_cobro_transferencia).pack(side="left", padx=5)

        # ==================== REPORTES ====================
        self.sub_notebook = ttk.Notebook(self.pestaña_reportes)
        self.sub_notebook.pack(fill="both", expand=True, padx=5, pady=5)
        
        self.sub_inventario = tk.Frame(self.sub_notebook)
        self.sub_ventas = tk.Frame(self.sub_notebook)
        self.sub_creditos = tk.Frame(self.sub_notebook)
        
        self.sub_notebook.add(self.sub_inventario, text=" 📋 Inventario Bodega ")
        self.sub_notebook.add(self.sub_ventas, text=" 💰 Historial Ventas ")
        self.sub_notebook.add(self.sub_creditos, text=" ⚠️ Estado de Cuentas / Deudores ")

        # --- INVENTARIO ---
        frame_inv_top = tk.Frame(self.sub_inventario, pady=5)
        frame_inv_top.pack(fill="x", padx=10)
        tk.Label(frame_inv_top, text="🔍 Buscar Producto:", font=self.fuente_grande).pack(side="left")
        self.entry_busq_inv = tk.Entry(frame_inv_top, font=self.fuente_grande, width=30)
        self.entry_busq_inv.pack(side="left", padx=10)
        self.entry_busq_inv.bind("<KeyRelease>", self.filtrar_inventario)
        tk.Button(frame_inv_top, text="✏️ Editar Producto Seleccionado", font=self.fuente_grande, bg="#f0ad4e", fg="white", command=self.abrir_ventana_editar_producto).pack(side="right")
        tk.Button(frame_inv_top, text="❌ Eliminar Producto", font=self.fuente_grande, bg="#d9534f", fg="white", command=self.eliminar_producto_seleccionado_inventario).pack(side="right", padx=10)

        self.tabla_inventario = ttk.Treeview(self.sub_inventario, columns=("Codigo", "Nombre", "Cat", "Precio", "Stock"), show="headings")
        self.tabla_inventario.heading("Codigo", text="Código")
        self.tabla_inventario.heading("Nombre", text="Descripción")
        self.tabla_inventario.heading("Cat", text="Categoría")
        self.tabla_inventario.heading("Precio", text="Precio")
        self.tabla_inventario.heading("Stock", text="Stock")
        self.tabla_inventario.column("Cat", width=120, anchor="center")
        self.tabla_inventario.column("Stock", width=80, anchor="center")
        self.tabla_inventario.pack(fill="both", expand=True, padx=5, pady=5)

        # --- VENTAS ---
        frame_v_head = tk.Frame(self.sub_ventas, pady=10, bg="#f5f5f5")
        frame_v_head.pack(fill="x")
        self.lbl_ventas_mes = tk.Label(frame_v_head, text="💰 TOTAL MES: $0.00", font=self.fuente_grande, bg="#f5f5f5")
        self.lbl_ventas_mes.pack(side="left", padx=10)
        self.combo_semanas = ttk.Combobox(frame_v_head, font=self.fuente_mediana, state="readonly", width=35)
        self.combo_semanas.pack(side="left", padx=15)
        self.combo_semanas.bind("<<ComboboxSelected>>", self.filtrar_por_tiempo_seleccionado)
        self.lbl_ventas_semana_total = tk.Label(frame_v_head, text="Suma Filtro: $0.00", font=self.fuente_grande, fg="green", bg="#f5f5f5")
        self.lbl_ventas_semana_total.pack(side="right", padx=15)
        
        self.tabla_ventas = ttk.Treeview(self.sub_ventas, columns=("Nombre", "Precio", "Fecha"), show="headings")
        self.tabla_ventas.heading("Nombre", text="Producto Vendido")
        self.tabla_ventas.heading("Precio", text="Importe")
        self.tabla_ventas.heading("Fecha", text="Fecha y Hora")
        self.tabla_ventas.pack(fill="both", expand=True, padx=5, pady=5)

        # --- CRÉDITOS ---
        frame_c_head = tk.Frame(self.sub_creditos, pady=5)
        frame_c_head.pack(fill="x")
        tk.Button(frame_c_head, text="👥 Agregar / Editar Clientes", font=self.fuente_grande, bg="#008CBA", fg="white", command=self.abrir_gestor_clientes, pady=5).pack(side="left", padx=10)
        tk.Button(frame_c_head, text="✅ Marcar Cuenta Seleccionada como PAGADA", font=self.fuente_grande, bg="#5cb85c", fg="white", command=self.marcar_credito_pagado_completo, pady=5).pack(side="right", padx=10)

        frame_c_izq = tk.Frame(self.sub_creditos, width=350, padx=5)
        frame_c_izq.pack(side="left", fill="both", expand=True)
        frame_c_der = tk.Frame(self.sub_creditos, padx=5)
        frame_c_der.pack(side="right", fill="both", expand=True)
        
        tk.Label(frame_c_izq, text="Clientes con Saldo Pendiente:", font=self.fuente_grande).pack(anchor="w", pady=5)
        self.tabla_deudores_resumen = ttk.Treeview(frame_c_izq, columns=("ID", "Nombre", "TotalDeuda"), show="headings", height=8)
        self.tabla_deudores_resumen.heading("ID", text="ID")
        self.tabla_deudores_resumen.heading("Nombre", text="Nombre del Deudor")
        self.tabla_deudores_resumen.heading("TotalDeuda", text="Deuda Total ($)")
        self.tabla_deudores_resumen.column("ID", width=50, anchor="center")
        self.tabla_deudores_resumen.column("TotalDeuda", width=120, anchor="center")
        self.tabla_deudores_resumen.pack(fill="both", expand=True)
        self.tabla_deudores_resumen.bind("<<TreeviewSelect>>", self.ver_desglose_compras_cliente)

        tk.Label(frame_c_der, text="Desglose de Artículos de la Cuenta Seleccionada:", font=self.fuente_grande, fg="#c9302c").pack(anchor="w", pady=5)
        self.tabla_detalles_deuda_cliente = ttk.Treeview(frame_c_der, columns=("Art", "Pre", "Fec"), show="headings")
        self.tabla_detalles_deuda_cliente.heading("Art", text="Artículo Fiado")
        self.tabla_detalles_deuda_cliente.heading("Pre", text="Precio")
        self.tabla_detalles_deuda_cliente.heading("Fec", text="Fecha de Compra")
        self.tabla_detalles_deuda_cliente.column("Pre", width=110, anchor="center")
        self.tabla_detalles_deuda_cliente.column("Fec", width=180, anchor="center")
        self.tabla_detalles_deuda_cliente.pack(fill="both", expand=True)

        self.hilo_servidor = threading.Thread(target=self.iniciar_receptor_remoto, daemon=True)
        self.hilo_servidor.start()

    def procesar_codigo(self, codigo):
        if codigo:
            producto = database.obtener_producto(codigo)
            if producto:
                nombre, precio, stock, cat = producto
                if stock <= 0:
                    self.ventana.after(0, lambda: messagebox.showwarning("Sin Stock", f"¡Alerta! '{nombre}' tiene 0 existencias."))
                self.tabla.insert("", "end", values=(nombre, f"${precio:.2f}"))
                self.carrito.append({"codigo": codigo, "nombre": nombre, "precio": precio})
                self.total_pagar += precio
                self.lbl_total.config(text=f"TOTAL: ${self.total_pagar:.2f}")
            else:
                self.ventana.after(0, lambda: self.abrir_ventana_altas(codigo))
        self.entry_codigo.delete(0, tk.END)
        self.entry_codigo.binf("<Return>", lambda event: self.procesar_codigo(self.entry_codigo.get().strip()))
        self.entry_codigo.binf("<KP_Enter>", lambda event: self.procesar_codigo(self.entry_codigo.get().strip()))
    
    def redirigir_al_escaner(self, event):
        # 1. Solo actuar si estamos físicamente en la pestaña de la Caja (índice 0)
        if self.notebook.index(self.notebook.select()) != 0:
            return
            
        foco_actual = self.ventana.focus_get()
        
        # 2. Si el cursor ya está en la caja amarilla, no hacemos nada
        if foco_actual == self.entry_codigo:
            return
            
        # 3. Si tienes una ventana emergente abierta y estás escribiendo en otra caja (ej. la feria), respetamos eso
        if isinstance(foco_actual, tk.Entry):
            return
            
        # 4. Si el escáner manda un número o letra, teletransportamos el cursor
        if event.char and event.char.isprintable():
            self.entry_codigo.focus() # Mueve el cursor a la caja amarilla
            self.entry_codigo.insert(tk.END, event.char) # Atrapa el primer número escaneado
            return "break" # Evita que el primer número se escriba dos veces
   
    def finalizar_cobro_efectivo(self):
        if self.notebook.index(self.notebook.select()) != 0: return
        if not self.carrito: 
            messagebox.showwarning("Aviso", "El carrito está vacío, no hay nada que cobrar.")
            return

        # --- VENTANA EMERGENTE PARA CALCULAR FERIA ---
        v_cobro = tk.Toplevel(self.ventana)
        v_cobro.title("Cobro en Efectivo")
        v_cobro.geometry("380x300")
        v_cobro.grab_set() 

        tk.Label(v_cobro, text=f"TOTAL A PAGAR: ${self.total_pagar:.2f}", font=self.fuente_gigante, fg="#004d40").pack(pady=15)
        tk.Label(v_cobro, text="¿Con cuánto billete/efectivo te pagan?", font=self.fuente_grande).pack()
        
        entry_pago = tk.Entry(v_cobro, font=("Arial", 20, "bold"), justify="center", bg="#fffde7")
        entry_pago.pack(pady=10)
        entry_pago.focus()
        
        lbl_cambio = tk.Label(v_cobro, text="Feria a entregar: $0.00", font=("Arial", 16, "bold"), fg="#d9534f")
        lbl_cambio.pack(pady=15)

        # Calcula la feria limpiando espacios y signos extraños
        def calcular_feria(event=None):
            try:
                texto = entry_pago.get().replace("$", "").strip()
                if not texto:
                    lbl_cambio.config(text="Esperando cantidad...", fg="#d9534f")
                    return
                recibido = float(texto)
                cambio = recibido - self.total_pagar
                if cambio >= 0:
                    lbl_cambio.config(text=f"Feria a entregar: ${cambio:.2f}", fg="#4CAF50") 
                else:
                    lbl_cambio.config(text="Efectivo Insuficiente", fg="#d9534f") 
            except ValueError:
                lbl_cambio.config(text="Cantidad inválida", fg="#d9534f")

        entry_pago.bind("<KeyRelease>", calcular_feria)
        
        # Guarda la venta y atrapa cualquier error del servidor
        def confirmar_venta(event=None):
            try:
                texto_pago = entry_pago.get().replace("$", "").strip()
                if not texto_pago:
                    return
                    
                recibido = float(texto_pago)
                if recibido < self.total_pagar:
                    messagebox.showerror("Error", "Falta dinero para cubrir la venta.", parent=v_cobro)
                    return
                
                articulos = list(self.carrito)
                
                # 🔥 AQUI ESTÁ EL DETECTOR DE ERRORES BLINDADO
                for item in articulos:
                    database.restar_stock(item["codigo"], 1)
                    database.registrar_venta_historica(item["codigo"], item["nombre"], item["precio"])
                
                # Si llega hasta aquí, todo salió perfecto
                self.limpiar_pantalla_caja()
                v_cobro.destroy() 
                self.entry_codigo.focus() 
                
            except ValueError:
                messagebox.showerror("Error", "Ingresa números válidos.", parent=v_cobro)
            except Exception as e:
                # Si MariaDB rechaza la venta, saltará esta alerta con el motivo exacto
                messagebox.showerror("Error Crítico de Base de Datos", f"El servidor rechazó el guardado. Motivo:\n\n{e}", parent=v_cobro)

        tk.Button(v_cobro, text="✔ CONFIRMAR COBRO [Enter]", font=self.fuente_grande, bg="#4CAF50", fg="white", command=confirmar_venta).pack(pady=5)
        v_cobro.bind("<Return>", confirmar_venta)
        v_cobro.bind("<KP_Enter>", confirmar_venta)
        v_cobro.bind("<Escape>", lambda e: v_cobro.destroy())
    
    def finalizar_cobro_transferencia(self):
        if self.notebook.index(self.notebook.select()) != 0: return
        if not self.carrito: 
            messagebox.showwarning("Aviso", "El carrito está vacío, no hay nada que cobrar.")
            return
            
        articulos = list(self.carrito)
        self.limpiar_pantalla_caja()
        
        for item in articulos:
            database.restar_stock(item["codigo"], 1)
            nombre_etiquetado = f"{item['nombre']} (Transferencia)"
            database.registrar_venta_historica(item["codigo"], nombre_etiquetado, item["precio"])
            
        messagebox.showinfo("Caja", "Venta por transferencia registrada correctamente.")
        self.entry_codigo.focus()

    # --- TABLA DE CRÉDITO SIN LA COLUMNA DE TELÉFONO ---
    def abrir_ventana_cobro_credito(self):
        if self.notebook.index(self.notebook.select()) != 0: return
        if not self.carrito: return

        ventana_lista = tk.Toplevel(self.ventana)
        ventana_lista.title("Seleccionar Cliente a Crédito")
        ventana_lista.geometry("550x450")
        ventana_lista.grab_set()

        frame_busq = tk.Frame(ventana_lista, pady=10)
        frame_busq.pack(fill="x")
        tk.Label(frame_busq, text="Buscar Cliente:", font=self.fuente_grande).pack(side="left", padx=10)
        entry_busq = tk.Entry(frame_busq, font=self.fuente_grande)
        entry_busq.pack(side="left", fill="x", expand=True, padx=5)

        frame_tabla_credito = tk.Frame(ventana_lista)
        frame_tabla_credito.pack(fill="both", expand=True, padx=10, pady=5)
        
        # Eliminada la columna 'Tel' de la vista
        tabla_cat = ttk.Treeview(frame_tabla_credito, columns=("ID", "Nom"), show="headings", height=8)
        tabla_cat.heading("ID", text="ID")
        tabla_cat.heading("Nom", text="Nombre del Cliente")
        tabla_cat.column("ID", width=60, anchor="center")
        tabla_cat.pack(fill="both", expand=True)

        def cargar_catalogo(filtro=""):
            for row in tabla_cat.get_children(): tabla_cat.delete(row)
            for c in database.obtener_clientes():
                if filtro.lower() in c[1].lower():
                    tabla_cat.insert("", "end", values=(c[0], c[1]))

        entry_busq.bind("<KeyRelease>", lambda e: cargar_catalogo(entry_busq.get().strip()))

        def vincular_compra_y_cerrar(e=None):
            ventana_lista.unbind("<Return>")
            sel = tabla_cat.selection()
            if not sel:
                ventana_lista.bind("<Return>", lambda e: vincular_compra_y_cerrar())
                return
                
            id_cliente = tabla_cat.item(sel[0], "values")[0]
            nombre_cliente = tabla_cat.item(sel[0], "values")[1]

            art = list(self.carrito)
            total = self.total_pagar
            self.limpiar_pantalla_caja()
            database.registrar_credito_completo(id_cliente, total, art)
            
            for item in art:
                database.restar_stock(item["codigo"], 1)
                database.registrar_venta_historica(item["codigo"], f"{item['nombre']} (Fiado: {nombre_cliente})", item["precio"])

            ventana_lista.destroy()

        frame_btn_inferior = tk.Frame(ventana_lista)
        frame_btn_inferior.pack(side="bottom", fill="x", pady=10)
        btn_confirmar = tk.Button(frame_btn_inferior, text="📝 Confirmar Crédito [Enter]", font=self.fuente_gigante, bg="#f0ad4e", fg="white", command=vincular_compra_y_cerrar, pady=10)
        btn_confirmar.pack(fill="x", padx=10)
        
        cargar_catalogo()
        entry_busq.focus()
        ventana_lista.bind("<Escape>", lambda e: ventana_gestion.destroy() if 'ventana_gestion' in locals() else ventana_lista.destroy())
        ventana_lista.bind("<Return>", vincular_compra_y_cerrar)
        ventana_lista.bind("<KP_Enter>", vincular_compra_y_cerrar)

    def abrir_ventana_altas(self, codigo_sugerido=""):
        ventana_altas = tk.Toplevel(self.ventana)
        ventana_altas.title("Registrar Nuevo Producto")
        ventana_altas.geometry("500x500")
        ventana_altas.grab_set()
        
        tk.Label(ventana_altas, text="Código de Barras:", font=self.fuente_grande).pack(pady=5)
        txt_cod = tk.Entry(ventana_altas, font=self.fuente_grande, justify="center")
        txt_cod.pack(pady=2); txt_cod.insert(0, codigo_sugerido)
        
        tk.Label(ventana_altas, text="Nombre:", font=self.fuente_grande).pack(pady=5)
        txt_nom = tk.Entry(ventana_altas, font=self.fuente_grande, width=28)
        txt_nom.pack(pady=2)
        if codigo_sugerido: txt_nom.focus()
        
        tk.Label(ventana_altas, text="Categoría:", font=self.fuente_grande).pack(pady=5)
        combo_cat = ttk.Combobox(ventana_altas, font=self.fuente_grande, values=self.categorias_lista, state="readonly")
        combo_cat.pack(pady=2); combo_cat.current(0)
        
        tk.Label(ventana_altas, text="Precio ($):", font=self.fuente_grande).pack(pady=5)
        txt_pre = tk.Entry(ventana_altas, font=self.fuente_grande, justify="center")
        txt_pre.pack(pady=2)
        
        tk.Label(ventana_altas, text="Stock:", font=self.fuente_grande).pack(pady=5)
        txt_stk = tk.Entry(ventana_altas, font=self.fuente_grande, justify="center")
        txt_stk.pack(pady=2); txt_stk.insert(0, "10")
        
        def guardar(e=None):
            c, n, cat, p, s = txt_cod.get().strip(), txt_nom.get().strip(), combo_cat.get(), txt_pre.get().strip(), txt_stk.get().strip()
            if not c or not n or not p or not s: return
            try:
                if database.registrar_producto(c, n, float(p), int(s), cat):
                    ventana_altas.destroy(); self.entry_codigo.focus()
            except ValueError:
                pass
                
        tk.Button(ventana_altas, text="💾 GUARDAR [Enter]", font=self.fuente_grande, bg="#4CAF50", fg="white", command=guardar, pady=10).pack(pady=15)
        ventana_altas.bind("<Escape>", lambda e: ventana_altas.destroy())
        ventana_altas.bind("<Return>", guardar)

    def abrir_ventana_editar_producto(self):
        sel = self.tabla_inventario.selection()
        if not sel: return
        vals = self.tabla_inventario.item(sel[0], "values")
        codigo, nombre, cat, precio, stock = vals[0], vals[1], vals[2], vals[3].replace("$", ""), vals[4]
        
        ventana_ed = tk.Toplevel(self.ventana)
        ventana_ed.title("Editar Producto")
        ventana_ed.geometry("500x500")
        ventana_ed.grab_set()
        
        tk.Label(ventana_ed, text=f"Código: {codigo}", font=self.fuente_grande).pack(pady=5)
        tk.Label(ventana_ed, text="Nombre:", font=self.fuente_grande).pack(pady=5)
        txt_nom = tk.Entry(ventana_ed, font=self.fuente_grande, width=28)
        txt_nom.pack(pady=2); txt_nom.insert(0, nombre)
        
        tk.Label(ventana_ed, text="Categoría:", font=self.fuente_grande).pack(pady=5)
        combo_cat = ttk.Combobox(ventana_ed, font=self.fuente_grande, values=self.categorias_lista, state="readonly")
        combo_cat.pack(pady=2)
        if cat in self.categorias_lista: combo_cat.set(cat)
        else: combo_cat.set("General")
        
        tk.Label(ventana_ed, text="Precio ($):", font=self.fuente_grande).pack(pady=5)
        txt_pre = tk.Entry(ventana_ed, font=self.fuente_grande, justify="center")
        txt_pre.pack(pady=2); txt_pre.insert(0, precio)
        
        tk.Label(ventana_ed, text="Stock:", font=self.fuente_grande).pack(pady=5)
        txt_stk = tk.Entry(ventana_ed, font=self.fuente_grande, justify="center")
        txt_stk.pack(pady=2); txt_stk.insert(0, stock)
        
        def guardar(e=None):
            n, c_cat, p, s = txt_nom.get().strip(), combo_cat.get(), txt_pre.get().strip(), txt_stk.get().strip()
            if not n or not p or not s: return
            try:
                database.actualizar_producto_completo(codigo, n, float(p), int(s), c_cat)
                ventana_ed.destroy()
                self.al_cambiar_pestaña(None)
            except ValueError:
                pass
                
        tk.Button(ventana_ed, text="💾 Guardar Cambios [Enter]", font=self.fuente_grande, bg="#4CAF50", fg="white", command=guardar, pady=10).pack(pady=15)
        ventana_ed.bind("<Escape>", lambda e: ventana_ed.destroy())
        ventana_ed.bind("<Return>", guardar)
        txt_nom.focus()

    def filtrar_inventario(self, event):
        termino = self.entry_busq_inv.get().strip().lower()
        for item in self.tabla_inventario.get_children(): self.tabla_inventario.delete(item)
        for prod in database.obtener_todo_el_inventario():
            if termino in prod[1].lower() or termino in prod[4].lower() or termino in prod[0].lower():
                self.tabla_inventario.insert("", "end", values=(prod[0], prod[1], prod[4], f"${prod[2]:.2f}", prod[3]))

    def ver_desglose_compras_cliente(self, event):
        sel = self.tabla_deudores_resumen.selection()
        for item in self.tabla_detalles_deuda_cliente.get_children(): self.tabla_detalles_deuda_cliente.delete(item)
        if not sel: return
        cliente_id = int(self.tabla_deudores_resumen.item(sel[0], "values")[0])
        compras = database.obtener_detalles_compras_cliente(cliente_id)
        for c in compras: self.tabla_detalles_deuda_cliente.insert("", "end", values=(c[0], f"${c[1]:.2f}", c[2]))

    # --- GESTOR DE CLIENTES SIN INPUT DE TELÉFONO NI COLUMNA ---
    def abrir_gestor_clientes(self):
        ventana_gestion = tk.Toplevel(self.ventana)
        ventana_gestion.title("Administración de Clientes")
        ventana_gestion.geometry("550x450")
        ventana_gestion.grab_set()

        frame_form = tk.LabelFrame(ventana_gestion, text=" Datos del Cliente ", font=self.fuente_grande, pady=10)
        frame_form.pack(fill="x", padx=10, pady=10)
        
        tk.Label(frame_form, text="Nombre del Cliente:", font=self.fuente_mediana).grid(row=0, column=0, padx=5, pady=5)
        ent_nom = tk.Entry(frame_form, font=self.fuente_mediana, width=28)
        ent_nom.grid(row=0, column=1, padx=5, pady=5)

        # Eliminado el campo 'Teléfono' de los inputs
        tabla_cat = ttk.Treeview(ventana_gestion, columns=("ID", "Nom"), show="headings", height=8)
        tabla_cat.heading("ID", text="ID")
        tabla_cat.heading("Nom", text="Nombre del Cliente")
        tabla_cat.column("ID", width=60, anchor="center")
        tabla_cat.pack(fill="both", expand=True, padx=10, pady=10)

        def cargar_catalogo():
            for row in tabla_cat.get_children(): tabla_cat.delete(row)
            for c in database.obtener_clientes(): tabla_cat.insert("", "end", values=(c[0], c[1]))

        def agregar():
            n = ent_nom.get().strip()
            if not n: return
            # Mandamos un texto vacío ("") de forma interna en lugar del teléfono
            if database.guardar_cliente(n, "", 0.0):
                ent_nom.delete(0, tk.END)
                cargar_catalogo()
            else: messagebox.showerror("Error", "Nombre duplicado o inválido.", parent=ventana_gestion)

        def modificar():
            sel = tabla_cat.selection()
            if not sel: return
            id_c = tabla_cat.item(sel[0], "values")[0]
            n = ent_nom.get().strip()
            if n and database.modificar_cliente_db(id_c, n, "", 0.0):
                cargar_catalogo()

        tabla_cat.bind("<<TreeviewSelect>>", lambda e: (
            ent_nom.delete(0, tk.END), 
            ent_nom.insert(0, tabla_cat.item(tabla_cat.selection()[0], "values")[1])
        ) if tabla_cat.selection() else None)

        frame_btns = tk.Frame(frame_form)
        frame_btns.grid(row=1, column=0, columnspan=2, pady=10)
        tk.Button(frame_btns, text="➕ Agregar Nuevo [Enter]", font=self.fuente_mediana, bg="#008CBA", fg="white", command=agregar).pack(side="left", padx=10)
        tk.Button(frame_btns, text="✏️ Guardar Modificación", font=self.fuente_mediana, bg="#f0ad4e", fg="white", command=modificar).pack(side="left", padx=10)

        cargar_catalogo()
        ent_nom.focus()
        ventana_gestion.bind("<Escape>", lambda e: ventana_gestion.destroy())
        ventana_gestion.bind("<Return>", lambda e: agregar())

    def limpiar_pantalla_caja(self):
        for item in self.tabla.get_children(): self.tabla.delete(item)
        self.carrito.clear()
        self.total_pagar = 0.0
        self.lbl_total.config(text="TOTAL: $0.00")
        self.entry_codigo.focus()

    def eliminar_articulo_seleccionado(self):
        if self.notebook.index(self.notebook.select()) != 0: return
        sel = self.tabla.selection()
        if not sel: return
        for item_id in sel:
            idx = self.tabla.index(item_id)
            self.total_pagar -= self.carrito[idx]["precio"]
            if self.total_pagar < 0: self.total_pagar = 0.0
            self.carrito.pop(idx); self.tabla.delete(item_id)
        self.lbl_total.config(text=f"TOTAL: ${self.total_pagar:.2f}")
        self.entry_codigo.focus()

    def marcar_credito_pagado_completo(self):
        sel = self.tabla_deudores_resumen.selection()
        if not sel: return
        vals = self.tabla_deudores_resumen.item(sel[0], "values")
        if messagebox.askyesno("Confirmar Pago", f"¿Confirmas que {vals[1]} liquidó {vals[2]}?"):
            database.liquidar_deudas_cliente(vals[0])
            self.al_cambiar_pestaña(None)

    def calcular_tiempos_dinamicos(self):
        opciones = ["-- Mostrar todo el Mes Actual --"]
        self.rangos_fechas = {}
        hoy = datetime.now()
        inicio_semana = hoy - timedelta(days=hoy.weekday())
        for i in range(3):
            inicio = inicio_semana - timedelta(weeks=i)
            fin = inicio + timedelta(days=6)
            txt = f"Esta semana ({inicio.strftime('%d-%b')} al {fin.strftime('%d-%b')})" if i==0 else f"Semana pasada ({inicio.strftime('%d-%b')} al {fin.strftime('%d-%b')})" if i==1 else f"Semana: {inicio.strftime('%d-%b')} al {fin.strftime('%d-%b')}"
            opciones.append(txt)
            self.rangos_fechas[txt] = ("RANGO", inicio.strftime("%Y-%m-%d"), fin.strftime("%Y-%m-%d"))

        meses = ["", "Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio", "Julio", "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre"]
        y, m = hoy.year, hoy.month
        for _ in range(6):
            m -= 1
            if m == 0: m = 12; y -= 1
            txt_m = f"Mes Completo: {meses[m]} {y}"
            opciones.append(txt_m)
            self.rangos_fechas[txt_m] = ("MES_ENTERO", f"{y}-{m:02d}")
            
        self.combo_semanas["values"] = opciones
        self.combo_semanas.current(0)

    def filter_por_tiempo_seleccionado(self, event):
        self.filtrar_por_tiempo_seleccionado(event)

    def filtrar_por_tiempo_seleccionado(self, event):
        sel = self.combo_semanas.get()
        for item in self.tabla_ventas.get_children(): self.tabla_ventas.delete(item)
        tot = 0.0
        
        if sel == "-- Mostrar todo el Mes Actual --":
            ventas = database.obtener_ventas_del_mes_actual()
        elif self.rangos_fechas[sel][0] == "RANGO":
            _, i, f = self.rangos_fechas[sel]
            ventas = database.obtener_ventas_por_rango(i, f)
        else:
            _, f_m = self.rangos_fechas[sel]
            ventas = database.obtener_ventas_por_mes_entero(f_m)
            
        for v in ventas:
            self.tabla_ventas.insert("", "end", values=(v[0], f"${v[1]:.2f}", v[2]))
            tot += v[1]
        self.lbl_ventas_semana_total.config(text=f"Suma Filtro: ${tot:.2f}")

    def al_cambiar_pestaña(self, event):
        p_activa = self.notebook.index(self.notebook.select())
        if p_activa == 0:
            self.entry_codigo.focus()
        elif p_activa == 1:  
            self.entry_busq_inv.delete(0, tk.END)
            for item in self.tabla_inventario.get_children(): self.tabla_inventario.delete(item)
            for p in database.obtener_todo_el_inventario():
                self.tabla_inventario.insert("", "end", values=(p[0], p[1], p[4], f"${p[2]:.2f}", p[3]))
                
            self.calcular_tiempos_dinamicos()
            vm = database.obtener_ventas_del_mes_actual()
            self.lbl_ventas_mes.config(text=f"💰 TOTAL MES ACTUAL: ${sum(v[1] for v in vm):.2f}")
            self.filtrar_por_tiempo_seleccionado(None)
            
            for item in self.tabla_deudores_resumen.get_children(): self.tabla_deudores_resumen.delete(item)
            for d in database.obtener_resumen_deudores():
                self.tabla_deudores_resumen.insert("", "end", values=(d[0], d[1], f"${d[2]:.2f}"))
            for item in self.tabla_detalles_deuda_cliente.get_children(): self.tabla_detalles_deuda_cliente.delete(item)
    
    def eliminar_producto_seleccionado_inventario(self):
        sel = self.tabla_inventario.selection()
        if not sel:
            messagebox.showwarning("Atención", "Por favor, selecciona un producto de la tabla para eliminar.")
            return
            
        vals = self.tabla_inventario.item(sel[0], "values")
        codigo_prod = vals[0]
        nombre_prod = vals[1]
        
        if messagebox.askyesno("Confirmar Eliminación", f"¿Seguro que deseas eliminar el producto:\n'{nombre_prod}'?"):
            if database.eliminar_producto_db(codigo_prod):
                self.al_cambiar_pestaña(None) # Esto recarga tu tabla visualmente
            else:
                messagebox.showerror("Error", "No se pudo eliminar el producto de la base de datos.")

    def iniciar_receptor_remoto(self):
        app_receptor = Flask("ReceptorInterfaz")
        
        @app_receptor.route('/insertar', methods=['POST', 'GET'])
        def insertar_codigo_remoto():
            codigo = None
            
            # 1. Intenta extraerlo si Binary Eye lo manda como JSON
            if request.is_json:
                datos = request.get_json(silent=True)
                if datos:
                    # Busca las etiquetas más comunes de los escáneres
                    codigo = datos.get('codigo') or datos.get('content') or datos.get('text')
            
            # 2. Si no es JSON, intenta extraerlo si viene como formulario web
            if not codigo:
                codigo = request.form.get('codigo') or request.form.get('content')
                
            # 3. Fuerza bruta: Si Binary Eye mandó el código de barras como texto puro
            if not codigo:
                codigo = request.get_data(as_text=True).strip()
                # Limpiamos cosas raras que a veces mandan las apps ("codigo=12345" -> "12345")
                if "=" in codigo:
                    codigo = codigo.split("=")[-1]

            # Si logramos rescatar el código, lo mandamos a la caja registradora
            if codigo:
                self.ventana.after(0, self.procesar_codigo, codigo)
                return jsonify({"status": "recibido", "leido": codigo}), 200
            else:
                return jsonify({"status": "error", "detalle": "Vino vacío"}), 400

        # Mantenemos el servidor abierto a la red local
        app_receptor.run(host='0.0.0.0', port=5001, debug=False, use_reloader=False)

if __name__ == "__main__":
    ventana_principal = tk.Tk()
    app = PuntoDeVenta(ventana_principal)
    ventana_principal.mainloop()