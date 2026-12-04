# Presentador Fotos NAS · Windows v2.7 / Ubuntu v2.6

Presentador de fotos para Ubuntu y Windows pensado para la biblioteca del NAS de Ricardo.

- Fuente predeterminada: `smb://dsplay214.local/photo/`.
- Busca recursivamente fotos cuyo nombre contenga `copia` o `ENC` (sin distinguir mayusculas).
- Filtra por un intervalo inclusivo de anos (por ejemplo, 2003-2005).
- Duracion configurable; valor inicial: 5 segundos y minimo seguro de 2 segundos.
- Presentacion de una foto, mosaico 2x1 de dos fotos o mosaico 2x2 de cuatro fotos Full HD.
- Primero indexa todo el intervalo y despues realiza una baraja global; asi elimina el sesgo cronologico de carpetas y meses.
- Cada foto aparece una sola vez por ciclo. En el mosaico no hay duplicados y tampoco se reutilizan las cuatro fotos de la pantalla inmediatamente anterior.
- Cuenta atras visible y parada automatica configurable; el valor predeterminado es 1 hora.
- Visor a pantalla completa, sin crear copias de las fotos.
- Modo ligero v2.3: decodifica cada foto directamente al tamano de su celda
  (maximo 1920x1080), evita recargas durante el redimensionado y conserva solo
  40 pasos de historial.
- El lanzador usa prioridad baja y limita el proceso al 70 % de un nucleo, con
  aviso de memoria a 600 MB y limite absoluto de 850 MB para proteger GNOME.

## Controles en Ubuntu

- `Espacio`: pausa/reanuda.
- Flecha derecha o clic: siguiente grupo.
- Flecha izquierda: grupo anterior.
- `F` o `F11`: alterna pantalla completa.
- `Esc` o `Q`: cierra el pase.

## Comportamiento de la v2.4

Los años se indexan en paralelo. El pase comienza al disponer de una reserva inicial y los lotes posteriores se incorporan ya barajados, reduciendo la espera del NAS sin recorrer los años secuencialmente.

## Índice persistente en Ubuntu (desde v2.5)

- Guarda localmente el catálogo de fotos del NAS; no copia ni modifica imágenes.
- Recupera inmediatamente las fotos de cualquier intervalo inclusivo de años.
- **Crear nuevo índice** vuelve a recorrer la fototeca únicamente cuando se añaden o eliminan fotos.
- Si todavía no existe índice, conserva el arranque progresivo de la v2.4.

## Instalacion

```bash
./instalar-ubuntu.sh
```

El instalador crea el comando `presentador-fotos` y el acceso directo `Presentador Fotos NAS` en el escritorio y en el menu de aplicaciones.

Requisitos de Ubuntu: Python 3, PyGObject/GTK 3 y GdkPixbuf (incluidos habitualmente en Ubuntu).

## Windows v2.7 · Índice de fotos del NAS

1. Elige la carpeta raíz, por ejemplo `\\dsplay214.local\photo`, y pulsa **Crear índice** una vez. Incluye todos los años, aunque el pase tenga otro intervalo. Conserva las fotos compatibles con `ENC` o `copia` en el nombre y un año reconocible en el nombre o la ruta.
2. Elige los años, una foto, dos en horizontal o cuatro en mosaico y pulsa **Iniciar presentación**. Con índice, la selección se obtiene del PC. Los originales se abren desde el NAS al mostrarlos. Sin índice, sigue disponible el barrido progresivo.
3. Si has copiado fotos a `2026/12 diciembre`, pulsa **Actualizar una carpeta…** y elige esa carpeta. Revisa solo ese árbol, incorpora las altas y retira del catálogo los archivos que han desaparecido en él. Si mueves archivos entre dos carpetas, actualiza ambas o su carpeta común.
4. Si desconoces qué carpetas han cambiado, pulsa **Actualizar índice**. Enumera los nombres de toda la biblioteca y solo escribe las diferencias. Los botones de mantenimiento funcionan en segundo plano.
5. La pantalla muestra el total, fecha de creación, última revisión completa y fecha y alcance de la última actualización. Tras una revisión verás los añadidos y retirados, incluso si son cero. Una actualización interrumpida conserva el catálogo y las fechas anteriores.

El índice se guarda en SQLite bajo `%LOCALAPPDATA%\PresentadorFotosNAS\indices`, separado por ruta de origen y usuario de Windows. Usa siempre la misma ruta UNC o letra de unidad para reutilizarlo. El catálogo no contiene imágenes. Los cambios del NAS se incorporan al pulsar uno de los botones.

## Instalar o actualizar en Windows

1. Descargar o clonar el repositorio.
2. Ejecutar `instalar-windows.bat`.
3. Abrir `Presentador Fotos NAS` desde el acceso directo del Escritorio.

El instalador requiere Python 3.10 o posterior con Tkinter y añade Pillow y `pillow-heif`. La aplicacion permite elegir una carpeta local, una unidad de red o una ruta UNC (`\\servidor\\carpeta`). La configuracion se guarda en `%APPDATA%\\PresentadorFotosNAS`.
