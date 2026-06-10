import tkinter as tk
from tkinter import messagebox, ttk
import psycopg2
import os

class AppInventarioMaderas:
    def __init__(self, root):
        self.root = root
        self.root.title("Minera Caserones - Control de Insumos de Madera")
        self.root.geometry("850x600")
        
        # Variables de control
        self.id_seleccionado = None
        self.tipo_madera_var = tk.StringVar()
        self.cantidad_var = tk.StringVar()
        self.precio_var = tk.StringVar()
        
        # Inicializar interfaz y cargar registros
        self.setup_ui()
        self.cargar_datos_rds()

    def setup_ui(self):
        # Encabezado Corporativo
        tk.Label(
            self.root, 
            text="SISTEMA DE TELEMETRÍA Y CONTROL DE MADERA - CASERONES", 
            font=("Arial", 14, "bold"), 
            fg="#1e3a8a"
        ).pack(pady=15)
        
        # Formulario de Entrada de Datos
        frame_form = tk.LabelFrame(self.root, text=" Registro y Cubicación de Material ", font=("Arial", 10, "bold"), padx=15, pady=15)
        frame_form.pack(pady=10, padx=25, fill="x")
        
        tk.Label(frame_form, text="Tipo de Madera:", font=("Arial", 10)).grid(row=0, column=0, sticky="e", pady=5)
        tk.Entry(frame_form, textvariable=self.tipo_madera_var, font=("Arial", 10), width=18).grid(row=0, column=1, padx=5, pady=5)
        
        tk.Label(frame_form, text="Cantidad (Metros):", font=("Arial", 10)).grid(row=0, column=2, sticky="e", pady=5)
        tk.Entry(frame_form, textvariable=self.cantidad_var, font=("Arial", 10), width=12).grid(row=0, column=3, padx=5, pady=5)
        
        tk.Label(frame_form, text="Costo Unitario ($):", font=("Arial", 10)).grid(row=0, column=4, sticky="e", pady=5)
        tk.Entry(frame_form, textvariable=self.precio_var, font=("Arial", 10), width=12).grid(row=0, column=5, padx=5, pady=5)

        # Panel de Control (Botones CRUD)
        frame_botones = tk.Frame(self.root)
        frame_botones.pack(pady=15)
        
        tk.Button(frame_botones, text="INGRESAR INSUMO", command=self.insertar_registro, bg="#218838", fg="white", font=("Arial", 10, "bold"), padx=10).grid(row=0, column=0, padx=8)
        tk.Button(frame_botones, text="MODIFICAR SELECCIÓN", command=self.actualizar_registro, bg="#e0a800", fg="black", font=("Arial", 10, "bold"), padx=10).grid(row=0, column=1, padx=8)
        tk.Button(frame_botones, text="ELIMINAR INSUMO", command=self.eliminar_registro, bg="#c82333", fg="white", font=("Arial", 10, "bold"), padx=10).grid(row=0, column=2, padx=8)

        # Tabla de Visualización de Datos (Treeview)
        self.tabla = ttk.Treeview(self.root, columns=("ID", "Tipo Madera", "Cantidad (m)", "Precio Unitario"), show="headings")
        self.tabla.heading("ID", text="ID Único")
        self.tabla.heading("Tipo Madera", text="Especificación de Madera")
        self.tabla.heading("Cantidad (m)", text="Volumen (Metros)")
        self.tabla.heading("Precio Unitario", text="Costo Base ($)")
        
        for col in ("ID", "Tipo Madera", "Cantidad (m)", "Precio Unitario"):
            self.tabla.column(col, anchor="center", width=150)
            
        self.tabla.pack(pady=15, padx=25, fill="both", expand=True)
        self.tabla.bind("<<TreeviewSelect>>", self.cargar_fila_seleccionada)

    def obtener_conexion_secops(self):
        """Abstracción criptográfica: Extracción de credenciales desde el entorno local"""
        try:
            return psycopg2.connect(
                host=os.getenv('DB_HOST'),
                port=os.getenv('DB_PORT'),
                user=os.getenv('DB_USER'),
                password=os.getenv('DB_PASS'),
                database=os.getenv('DB_NAME'),
                connect_timeout=3
            )
        except Exception as error:
            messagebox.showerror("Fallo SecOps", f"Error crítico de aislamiento de entorno: {error}\n\nVerifique que el canal systemd y el archivo .env_dataflow estén activos.")
            return None

    def cargar_datos_rds(self):
        conexion = self.obtener_conexion_secops()
        if conexion:
            cursor = conexion.cursor()
            # Asegurar la existencia de la tabla relacional orientada al proyecto de la madera
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS public.inventario_madera (
                    id SERIAL PRIMARY KEY,
                    tipo_madera VARCHAR(100) NOT None,
                    cantidad_metros INT NOT None,
                    precio_unitario DECIMAL(12,2) NOT None
                );
            """)
            conexion.commit()
            
            # Limpiar tabla visual
            for item in self.tabla.get_children():
                self.tabla.delete(item)
                
            # Cargar registros desde AWS
            cursor.execute("SELECT id, tipo_madera, cantidad_metros, precio_unitario FROM public.inventario_madera ORDER BY id DESC;")
            for fila in cursor.fetchall():
                self.tabla.insert("", "end", values=fila)
                
            cursor.close()
            conexion.close()

    def insertar_registro(self):
        conexion = self.obtener_conexion_secops()
        if conexion:
            cursor = conexion.cursor()
            cursor.execute(
                "INSERT INTO public.inventario_madera (tipo_madera, cantidad_metros, precio_unitario) VALUES (%s, %s, %s);",
                (self.tipo_madera_var.get(), self.cantidad_var.get(), self.precio_var.get())
            )
            conexion.commit()
            conexion.close()
            self.limpiar_formulario()
            self.cargar_datos_rds()

    def actualizar_registro(self):
        if not self.id_seleccionado:
            messagebox.showwarning("Atención", "Seleccione un insumo de madera de la tabla para modificar.")
            return
        conexion = self.obtener_conexion_secops()
        if conexion:
            cursor = conexion.cursor()
            cursor.execute(
                "UPDATE public.inventario_madera SET tipo_madera=%s, cantidad_metros=%s, precio_unitario=%s WHERE id=%s;",
                (self.tipo_madera_var.get(), self.cantidad_var.get(), self.precio_var.get(), self.id_seleccionado)
            )
            conexion.commit()
            conexion.close()
            self.limpiar_formulario()
            self.cargar_datos_rds()

    def eliminar_registro(self):
        if not self.id_seleccionado:
            messagebox.showwarning("Atención", "Seleccione un insumo de madera de la tabla para eliminar.")
            return
        if messagebox.askyesno("Confirmar", "¿Desea dar de baja este insumo de la base de datos centralizada de AWS?"):
            conexion = self.obtener_conexion_secops()
            if conexion:
                cursor = conexion.cursor()
                cursor.execute("DELETE FROM public.inventario_madera WHERE id = %s;", (self.id_seleccionado,))
                conexion.commit()
                conexion.close()
                self.limpiar_formulario()
                self.cargar_datos_rds()

    def cargar_fila_seleccionada(self, event):
        seleccion = self.tabla.selection()
        if seleccion:
            datos_fila = self.tabla.item(seleccion[0])['values']
            self.id_seleccionado = datos_fila[0]
            self.tipo_madera_var.set(datos_fila[1])
            self.cantidad_var.set(datos_fila[2])
            self.precio_var.set(datos_fila[3])

    def limpiar_formulario(self):
        self.id_seleccionado = None
        self.tipo_madera_var.set("")
        self.cantidad_var.set("")
        self.precio_var.set("")

if __name__ == "__main__":
    ventana = tk.Tk()
    app = AppInventarioMaderas(ventana)
    ventana.mainloop()