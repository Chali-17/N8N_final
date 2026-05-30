# Sistema Florycell - Automatización de Ventas e Inventario Local

Este repositorio contiene la solución automatizada **"Florycell"**, un sistema local diseñado para la gestión dinámica de inventarios, procesamiento de catálogos interactivos y validación inteligente de confirmaciones de pago mediante Inteligencia Artificial.

El proyecto está diseñado para ejecutarse en un entorno **100% local e independiente**, eliminando costos operativos y dependencias de infraestructuras de pago en la nube.

---

## 🚀 Arquitectura e Infraestructura (Nota de Despliegue)
Para este proyecto se optó deliberadamente por una **arquitectura de ejecución nativa** sobre el sistema operativo host utilizando Node.js, prescindiendo de contenedores virtuales (como Docker). Esto permite un control directo de los recursos de la máquina local, la gestión nativa de los puertos de red y garantiza una infraestructura ligera.

---

## 🛠️ Requisitos Previos

Antes de iniciar la ejecución, asegúrese de tener instalados los siguientes componentes en su sistema local:
1. **Node.js** (Versión LTS de 18 o superior).
2. **PostgreSQL** (Versión 14 o superior) ejecutándose localmente en el puerto `5432`.
3. Un Bot de Telegram activo (creado mediante `@BotFather`) y su respectivo `Token API`.
4. Una llave de acceso API válida para **Groq AI**.

---

## 🔧 Instalación y Configuración Paso a Paso

### 1. Configuración de la Base de Datos (PostgreSQL)
Abra su consola de PostgreSQL (o una herramienta gráfica como pgAdmin / DBeaver) y ejecute el siguiente script DDL para construir el modelo relacional:

```sql
CREATE TABLE inventario (
    id_producto SERIAL PRIMARY KEY,
    nombre_producto VARCHAR(150) NOT NULL,
    stock INTEGER NOT NULL CHECK (stock >= 0),
    precio_venta NUMERIC(10,2) NOT NULL,
    sucursal VARCHAR(100) NOT NULL
);

CREATE TABLE pedidos_pendientes (
    telegram_id BIGINT PRIMARY KEY,
    id_producto INTEGER NOT NULL,
    CONSTRAINT fk_producto FOREIGN KEY (id_producto) REFERENCES inventario(id_producto) ON DELETE CASCADE
);

-- Inserción de datos de prueba
INSERT INTO inventario (nombre_producto, stock, precio_venta, sucursal) VALUES
('Audífonos Pro', 15, 250.00, 'Sucursal Central'),
('Teclado Mecánico', 8, 450.00, 'Sucursal Norte'),
('Mouse Gamer', 20, 180.00, 'Sucursal Central');
