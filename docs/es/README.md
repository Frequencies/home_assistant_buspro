# HDL Buspro para Home Assistant

[🇧🇾 Беларуская](../be/README.md) | [🇩🇪 Deutsch](../de/README.md) | [🇬🇧 English](../../README.md) | 🇪🇸 Español | [🇫🇷 Français](../fr/README.md) | [🇮🇹 Italiano](../it/README.md) | [🇳🇱 Nederlands](../nl/README.md) | [🇳🇴 Norsk](../no/README.md) | [🇷🇺 Русский](../ru/README.md) | [🇺🇦 Українська](../uk/README.md)

---

# La integración HDL Buspro permite controlar su sistema HDL Buspro desde Home Assistant.

## Instalación

### HACS (recomendado)

[![Open your Home Assistant instance and open a repository inside the Home Assistant Community Store.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=Frequencies&repository=home_assistant_buspro&category=integration)

1. Abra **HACS > Integraciones**.
2. Abra el menú de tres puntos y seleccione **Repositorios personalizados**.
3. Añada `https://github.com/Frequencies/home_assistant_buspro` con la categoría
   **Integración**.
4. Busque **HDL Buspro**, ábralo y seleccione **Descargar**.
5. Reinicie Home Assistant cuando HACS lo solicite.

Las versiones futuras se podrán instalar desde **HACS > Integraciones**.
Reinicie Home Assistant después de cada actualización de la integración.

### Instalación manual

1. Descargue el repositorio de la integración.
2. Copie su directorio `custom_components/buspro` en
   `/config/custom_components/buspro` de Home Assistant.
3. Reinicie Home Assistant.

## Primera configuración

### Configuración de la puerta de enlace
1. Abra **Ajustes > Dispositivos y servicios > Añadir integración** y
   seleccione **HDL Buspro**.
2. Introduzca el host de la puerta de enlace y los puertos UDP. El puerto
   predeterminado normal es `6000`.
3. Introduzca una dirección Buspro libre para Home Assistant en formato
   `subnet.device`. El valor predeterminado es `200.200`; no debe pertenecer
   a otro dispositivo Buspro.

### Añadir dispositivos
Después de completar la configuración de la puerta de enlace:

1. Abra **Ajustes > Dispositivos y servicios > HDL Buspro > Configurar**.
2. Elija **Añadir dispositivo** para añadir un módulo físico Buspro.
3. **Seleccione el tipo de dispositivo** (Relé, Regulador de luz, Controlador de
   persianas / cubierta, Módulo de calefacción de suelo, Multisensor / sensor de
   panel, etc.).
4. **Introduzca el nombre del dispositivo** (p. ej., "Luces del salón"), la
   **dirección Buspro** en formato `subnet.device` (p. ej., `1.5`) y el
   **modelo exacto** que corresponda a su hardware.
5. **Asigne un nombre a cada canal**; deje el nombre vacío para desactivar un canal.
6. Seleccione **Enviar**.

Home Assistant agrupa automáticamente las entidades por módulo físico en el Registro de dispositivos.

**Para ejemplos de configuración UI y YAML de todos los tipos de dispositivos, consulte [DEVICE_EXAMPLES.md](DEVICE_EXAMPLES.md).**

### Editar dispositivos

Para cambiar un dispositivo existente, abra **Configurar > Editar dispositivo**. Puede:
- Renombrar el dispositivo
- Renombrar, activar o desactivar canales individuales
- Cambiar el modelo (esto puede cambiar la cantidad de canales)
- Eliminar el dispositivo por completo

Los dispositivos administrados desde la interfaz admiten edición completa. Los
dispositivos YAML heredados pueden mostrar controles de nombres del registro,
pero su configuración de protocolo debe seguir cambiándose en YAML. Reinicie
Home Assistant después de cambiar el YAML.

### Ejemplo rápido: añadir un módulo de relés de 4 canales

1. Modelo: `HDL-MR0410.431` (4 canales de relé)
2. Dirección Buspro: `1.10`
3. Nombre del dispositivo: "Relés de la habitación"
4. Nombres de canales: "Luz del techo", "Lámpara de pared", "", "Ventilador"
5. Seleccione **Enviar**

Home Assistant crea un interruptor por cada canal con nombre: `switch.hdl_buspro_relay_1_10_1`,
`switch.hdl_buspro_relay_1_10_2` y `switch.hdl_buspro_relay_1_10_4`, con los
nombres "Luz del techo", "Lámpara de pared" y "Ventilador". El canal 3 no tiene
nombre, así que queda desactivado. Los ID de entidad se pueden renombrar en
Home Assistant.

Para ejemplos completos de UI y YAML de todos los tipos de dispositivos, consulte **[DEVICE_EXAMPLES.md](DEVICE_EXAMPLES.md)**.

## Opciones de configuración

La integración buspro admite tanto la **configuración desde la interfaz** como la **configuración YAML**:

### Configuración desde la interfaz
La forma más sencilla de añadir dispositivos. Consulte **[DEVICE_EXAMPLES.md](DEVICE_EXAMPLES.md)** para ver ejemplos paso a paso de todos los tipos de dispositivos.

### Configuración YAML
Los dispositivos también se pueden indicar en `buspro: devices:` en
`configuration.yaml`, en dos formatos que se pueden combinar:
- **Centrado en dispositivos**: un dispositivo con su `device_type` y sus
  `channels`; se configura exactamente igual que un dispositivo añadido desde
  la interfaz, con los mismos ID de entidad
- **Centrado en entidades**: un dispositivo sensor con una lista de `entities`
  (temperatura, iluminancia, humedad, movimiento, contactos secos)

Las entradas de plataforma más antiguas (`light:` con `platform: buspro` …) se
describen en [Configuración YAML de plataforma](#platform-yaml-configuration-legacy).

**Para la documentación YAML completa, ejemplos y buenas prácticas, consulte [DUAL_MODE_YAML.md](DUAL_MODE_YAML.md)** (también disponible en [Беларуская](../be/DUAL_MODE_YAML.md) | [Deutsch](../de/DUAL_MODE_YAML.md) | [Español](DUAL_MODE_YAML.md) | [Français](../fr/DUAL_MODE_YAML.md) | [Italiano](../it/DUAL_MODE_YAML.md) | [Nederlands](../nl/DUAL_MODE_YAML.md) | [Norsk](../no/DUAL_MODE_YAML.md) | [Русский](../ru/DUAL_MODE_YAML.md) | [Українська](../uk/DUAL_MODE_YAML.md))

<a id="command-confirmation"></a>

## Confirmación de comandos

Los dispositivos definidos como entradas YAML de plataforma pueden esperar a que
el dispositivo confirme cada comando.

- **Sin confirmación** (predeterminado): el comando se envía una vez y Home
  Assistant muestra el nuevo estado de inmediato. Las luces y los ventiladores
  reenvían el comando una vez si el dispositivo no ha respondido en 0,8 s
  (`ack_retry_enabled`).
- **Con confirmación:** la acción espera hasta que el dispositivo responda. Un
  comando se considera confirmado cuando el dispositivo envía su respuesta a
  ese comando: la respuesta de canal con éxito para luces, interruptores y
  ventiladores, la respuesta de cortina del canal indicado para cortinas, y la
  respuesta de control para paneles de aire acondicionado y calefacción de
  suelo. Si no hay respuesta dentro de `confirmation_timeout`, el comando se
  envía de nuevo, hasta `confirmation_retries` veces más. Si aun así no se
  confirma, la acción falla con un error en Home Assistant y la entidad vuelve
  al último estado que informó el dispositivo.

Úsela donde importe perder un comando: cargas importantes, calefacción o un bus
con interferencias.

### Configuración

Disponible para entradas YAML de plataforma `light`, `switch`, `cover`, `fan` y
`climate` (los dispositivos añadidos desde la interfaz o como YAML centrado en
dispositivos no tienen estas opciones):

```yaml
light:
  - platform: buspro
    devices:
      "1.10.1":
        name: "Critical Light"
        enable_confirmation: true
        confirmation_timeout: 5.0        # seconds
        confirmation_retries: 3          # extra attempts
```

**Parámetros:**
- `enable_confirmation` (boolean, predeterminado: `false`): activa o desactiva la confirmación
- `confirmation_timeout` (float, predeterminado: `5.0`): segundos de espera para cada respuesta (0.1-60)
- `confirmation_retries` (integer, predeterminado: `3`): intentos adicionales después del primero (0-10)

**Ajustes recomendados:**
- Relé/Interruptor/Luz/Ventilador: `timeout: 5.0`, `retries: 3`
- Cubierta/Cortina: `timeout: 10.0`, `retries: 2` (mecánico, más lento)
- Climatización: `timeout: 5.0`, `retries: 3`

Para ejemplos completos, consulte **[DEVICE_EXAMPLES.md](DEVICE_EXAMPLES.md)**.

## Cambios incompatibles en 2.2.0

Lea esta sección antes de actualizar desde 2.1.x.

> [!WARNING]
> Esta versión cambia la propiedad de los dispositivos, la creación de
> canales, la semántica de los eventos de panel y el constructor de Python
> integrado. Complete la lista de comprobación de actualización antes de
> eliminar el YAML heredado.

1. **Los dispositivos propios de cada instalación ya no vienen incluidos en la integración.**
   Las direcciones, los nombres, las asignaciones de canales y la cantidad de
   dispositivos pertenecen ahora a las opciones de la entrada de configuración
   o al Registro de dispositivos de Home Assistant. El catálogo de
   dispositivos solo contiene las capacidades del hardware.

2. **Los módulos de relés administrados desde la interfaz usan su cantidad física de canales.**
   `HDL-MR1210.433` siempre expone 12 posiciones de canal y
   `HDL-MR1610.433` siempre expone 16. Un dispositivo existente no puede
   reducirse por debajo de la cantidad física de canales de su modelo.

3. **Un nombre de canal vacío desactiva el canal.**
   Los canales desactivados no se instancian, no crean objetos de protocolo y
   la integración los marca como desactivados en el Registro de entidades. Al
   introducir un nombre, el canal se vuelve a activar.

4. **El modelo exacto determina las entidades generadas.**
   Un `HDL panel` genérico no tiene una cantidad de botones conocida.
   Seleccione el modelo físico para crear eventos de botón. Cambiar el modelo
   recarga la entrada de configuración.

5. **Home Assistant tiene su propia dirección Buspro.**
   Las entradas de configuración existentes se migran a `200.200`. Esta
   dirección debe estar libre en la red Buspro y se puede cambiar en
   **Configurar > Ajustes de la puerta de enlace**.

6. **La IP de origen de los paquetes ya no está fijada en el código.**
   La integración la obtiene de la ruta hacia la puerta de enlace configurada.
   Un host de Home Assistant con varias interfaces debe enrutar la puerta de
   enlace a través de la interfaz LAN prevista.

7. **Los eventos de acción de panel ahora se decodifican.**
   Revise las automatizaciones que usan los antiguos valores de acción en
   bruto. Los eventos usan `channel_on`, `channel_off`, `channel_level`,
   `scene`, `universal_switch_on` o `universal_switch_off`, con atributos de
   destino y de resumen cuando se pueden resolver.

8. **La API de Python integrada ha cambiado.**
   Quien use `pybuspro.Buspro` directamente debe proporcionar
   `client_address`; consulte
   [pybuspro/README.md](../../custom_components/buspro/pybuspro/README.md).

La integración sigue leyendo las entidades YAML heredadas durante la migración.
No mantenga el mismo canal físico en YAML y en la configuración administrada
desde la interfaz, porque eso puede crear entidades duplicadas y suscripciones
de protocolo duplicadas.

## Lista de comprobación de actualización

1. Reinicie Home Assistant después de reemplazar el componente personalizado.
2. Abra **Ajustes > Dispositivos y servicios > HDL Buspro > Configurar**.
3. Compruebe el host de la puerta de enlace, los puertos y la dirección Buspro
   libre de Home Assistant.
4. Abra cada dispositivo físico y seleccione su modelo exacto.
5. Revise el nombre de cada canal de relé. Los canales vacíos quedan
   desactivados de forma intencionada.
6. Verifique las automatizaciones que usan eventos de acción de panel.
7. Elimine o comente las entidades YAML migradas solo cuando sus reemplazos
   administrados desde la interfaz conserven los ID de entidad esperados.

## Configuración de la puerta de enlace

Añada **HDL Buspro** desde **Ajustes > Dispositivos y servicios** y configure:

- **Dirección IP del host**: nombre de host o dirección IPv4 de la puerta de enlace IP de HDL.
- **Número de puerto**: puerto UDP principal, normalmente `6000`.
- **Puerto UDP de envío/recepción**: cámbielos solo para una puerta de enlace no estándar.
- **Dirección Buspro de Home Assistant**: una identidad `subnet.device` libre,
  como el valor predeterminado de migración `200.200`.

UDP no tiene un intercambio inicial de conexión. La configuración valida la
resolución de direcciones, el enrutamiento y la creación del socket de recepción
local, sin suponer que exista un dispositivo en una dirección Buspro fijada en
el código.

## Gestión de dispositivos

Abra **Configurar** en la integración y elija:

- **Ajustes de la puerta de enlace** para actualizar los ajustes de red y la
  identidad del cliente.
- **Añadir dispositivo** para seleccionar un tipo de dispositivo, un modelo, una
  dirección Buspro y los nombres de los canales o capacidades.
- **Editar dispositivo** para renombrar canales, activar o desactivar canales,
  eliminar un dispositivo administrado desde la interfaz o corregir el modelo de
  un dispositivo existente del registro.

Home Assistant muestra las direcciones físicas como número de serie del
dispositivo. Las entidades de un mismo módulo físico se asocian a la misma
entrada del Registro de dispositivos.

## Modelos compatibles

| Modelo | Compatibilidad con Home Assistant |
| --- | --- |
| `HDL-MBUS01IP.431` | Metadatos del dispositivo de puerta de enlace |
| `HDL-MCLog.431` | Conectividad, consulta de firmware, última comunicación, eventos lógicos |
| `HDL-MR0410.431` | 4 canales de relé |
| `HDL-MR0810.432` | 8 canales de relé |
| `HDL-MR1210.433` | 12 canales de relé |
| `HDL-MR1610.433` | 16 canales de relé |
| `HDL-MR0416.431` | 4 canales de relé de alta potencia |
| `HDL-MR0416C.431` | 4 canales de relé de alta potencia |
| `HDL-MR0416D.431` | 4 canales de relé de alta potencia |
| `HDL-MR0816.432` | 8 canales de relé de alta potencia |
| `HDL-MR0816C.232` | 8 canales de relé de alta potencia |
| `HDL-MR0816D.432` | 8 canales de relé de alta potencia |
| `HDL-MR1216.433` | 12 canales de relé de alta potencia |
| `HDL-MR1616.434` | 16 canales de relé de alta potencia |
| `HDL-MR1216D.433` | 12 canales de relé de alta potencia |
| `HDL-MR0420C.431`, `HDL-MR0820C.432`, `HDL-MR1220C.433` | 4/8/12 canales de relé de alta corriente |
| `HDL-MD0206.432` | 2 canales de regulación |
| `HDL-MD0403.432` | 4 canales de regulación |
| `HDL-MD0602.432` | 6 canales de regulación |
| `HDL-MDT0203.433` | 2 canales de regulación por corte de fase descendente |
| `HDL-MDT0203.532` | 2 canales de regulación por corte de fase descendente |
| `HDL-MDT04015.433` | 4 canales de regulación por corte de fase descendente |
| `HDL-MDT04015.532` | 4 canales de regulación por corte de fase descendente |
| `HDL-MDT06015.433` | 6 canales de regulación por corte de fase descendente |
| `HDL-MDT06015.533` | 6 canales de regulación por corte de fase descendente |
| `HDL-MDLED0605.432` | 6 canales de regulación y diagnóstico; ajustes por canal: límite inferior, límite superior, regulación máxima, curva de regulación |
| `HDL-MRDA0610.432` | 6 canales de regulación con control de balasto |
| `HDL-MRDA0610.433` | 6 canales de regulación con control de balasto |
| `HDL-MHIOU.432`, `HDL-MHIOU-II.432` | 2 canales de regulación (1-2) y 10 canales de relé (3-12) |
| `SB-DN-DALI64` | Hasta 64 canales DALI; ajustes por canal (desactivados de forma predeterminada; active los que use): límite inferior, límite superior, nivel de fallo, nivel de encendido |
| `HDL-MS04.432` | 4 canales de contacto seco |
| `HDL-MS24.232` | 24 canales de contacto seco |
| `HDL-MSP02.4C` | Temperatura, iluminancia, movimiento; ajustes: sensibilidad del PIR, compensación de temperatura e iluminancia, activación de sensores, LED del PIR, iluminación constante |
| `HDL-MSP07M.4C` | Temperatura, iluminancia, humedad, movimiento, dos contactos; ajustes: sensibilidad del PIR, compensación de temperatura, activación de sensores y contactos secos, LED, iluminación constante |
| `HDL-MS08M.4C` | Temperatura, iluminancia, movimiento |
| `HDL-MS12M.4C` | Temperatura, iluminancia, humedad, movimiento, dos contactos |
| `HDL-MPTL3C.48`, `HDL-MPTL4C.48` | Temperatura y acciones de panel |
| `HDL-MPTL4.460` | Temperatura y acciones de panel |
| `HDL-MP4S/TILE.48` | Temperatura, cuatro eventos de botón, acciones de panel; ajustes: los mismos que `HDL-MP2B/TILE.48` |
| `HDL-MP2B/TILE.48` | Temperatura, dos eventos de botón, acciones de panel; ajustes: brillo / colores / modo RGB del indicador, retroiluminación, modo eco, tiempos de pulsación, regulación mínima, bloqueo, activación, proximidad, envío / compensación de temperatura |
| `HDL-MP4B-A/TILE.48` | Temperatura, cuatro eventos de botón, acciones de panel; ajustes: los mismos que `HDL-MP2B/TILE.48` |
| `HDL-MP4B/TILE.48` | Temperatura, cuatro eventos de botón, acciones de panel; ajustes: los mismos que `HDL-MP2B/TILE.48` |
| `HDL-MP2B.480` | Temperatura, dos eventos de botón, acciones de panel |
| `HDL-MP4B.480` | Temperatura, cuatro eventos de botón, acciones de panel |
| `HDL-MPL8.431` | Temperatura, ocho eventos de botón, acciones de panel |
| `HDL-M/PT4.1` | Temperatura, cuatro eventos de botón, acciones de panel |
| `HDL-MFH04.432` | 4 canales de calefacción de suelo |
| `HDL-MFH06.432` | 6 canales de calefacción de suelo |
| `HDL-M/HVAC8.1` | Entidades de climatización de aire acondicionado |
| `HDL-MPED4.431` | Entidades de climatización de aire acondicionado |
| `HDL-MW02.431` | 2 canales de cortina / cubierta |
| `HDL-MWM45.431` | Entidades de cortina / cubierta (canales configurables) |

También hay perfiles genéricos de aire acondicionado, cortina, ventilador de
velocidad variable, ventilador de encendido/apagado, interruptor universal y
panel. El usuario indica su dirección física y, si procede, la cantidad
configurable de salidas; no forman parte del inventario de la instalación.

Algunos modelos se añaden mediante asignación por familia o compatibilidad
genérica de protocolo. Al iniciarse la integración, Buspro registra notas
explícitas de compatibilidad para esos modelos (por ejemplo, comportamiento
validado para el modelo frente a comportamiento asignado por familia) junto con
las direcciones físicas detectadas.

En los dispositivos YAML heredados, la integración ahora completa los perfiles
que faltan con los metadatos de modelo del catálogo. Los modelos desconocidos y
las cadenas de perfil no admitidas se notifican como advertencias al iniciar y
luego recurren al comportamiento genérico `sensor_status` para que la
configuración siga funcionando.

## Herramienta de mantenimiento del catálogo

Para comparar el catálogo de la integración con la lista oficial de modelos HDL
que se mantiene, ejecute:

```bash
python3 custom_components/buspro/tools/check_catalog_models.py
```

La herramienta lee `custom_components/buspro/catalog/official_models.json` y
muestra:

- los modelos oficiales que faltan en `DEVICE_CATALOG`
- los modelos del catálogo que no están en la lista oficial
- los modelos genéricos virtuales que solo existen en la integración

Use el modo estricto para comprobaciones de tipo CI (código de salida distinto
de cero cuando faltan modelos oficiales en el catálogo):

```bash
python3 custom_components/buspro/tools/check_catalog_models.py --strict
```

## Comportamiento de las entidades

### Relés

Un coordinador compartido consulta el estado de los relés una vez por módulo
físico y distribuye la respuesta a todas las entidades de canal activadas. Los
canales desactivados no se suscriben al bus ni lo consultan.

### Paneles

Los paneles de botones conocidos crean una entidad `event` por botón físico, un
evento `Action` y un sensor `Last action`. Las entidades de evento de botón de
la interfaz representan telegramas de botón físicos de Buspro recibidos; no
simulan una pulsación en el hardware.

Los paneles con ajustes en la tabla de modelos también reciben entidades de
configuración (números, interruptores y selectores para brillo, colores, modo
eco, tiempos de pulsación, etc.), un sensor de diagnóstico por botón con su
nombre y destinos, y una entidad de texto por acción de botón con su lista de
destinos, por ejemplo `2.5:4, 2.5:5=50` (`subnet.device:channel`, `=level`
opcional). Al editar el texto se reescriben los destinos del panel, como en la
pestaña Button setting de HDL Buspro Setup Tool. Las acciones
`buspro.set_panel_button_target` y `buspro.clear_panel_button_target` cambian
destinos individuales.

### Reguladores

Los reguladores compatibles pueden exponer la conectividad, el brillo máximo
por canal, el tipo de carga y el brillo mínimo que informa el protocolo.
`Not reported` significa que el dispositivo devolvió el valor centinela del
protocolo en lugar de un valor utilizable. Los reguladores con ajustes en la
tabla de modelos los exponen como entidades de número y de selección, que se
leen al iniciar y se vuelven a leer después de cada escritura confirmada.

### Luces de color (RGB / RGBW)

Tres o cuatro canales de un regulador que controlan una tira LED de color se
pueden agrupar en una sola entidad `light` con selector de color RGB o RGBW.
Introduzca los canales en **Grupos de color (RGB / RGBW)** en el paso de canales
del regulador, en el orden rojo, verde, azul (y blanco), separando los grupos
con `;`, por ejemplo `1, 2, 3; 4, 5, 6`. Los canales agrupados dejan de tener
una luz propia. Cada color se envía como un nivel de canal normal, por lo que
funciona con cualquier regulador. Consulte
[DEVICE_EXAMPLES.md](DEVICE_EXAMPLES.md#colour-lights).

**DALI:** en un `SB-DN-DALI64`, una luminaria que usa una dirección DALI por
color (drivers DT6 multicanal) se agrupa del mismo modo, con sus canales DALI.
Las luminarias que reciben el color o la temperatura de color en una sola
dirección (DALI-2 DT8, p. ej. detrás de un HDL-MDL64-BP.53) no son
compatibles: el comando de color de Buspro no está documentado públicamente.
Si tiene un controlador de este tipo, abra una incidencia **Unsupported
device** con un registro de depuración de `buspro.telegram` mientras ajusta
algunos colores y temperaturas de color desde el software de HDL.

### Multisensores

Los multisensores con ajustes en la tabla de modelos los exponen como entidades
de número y de interruptor (sensibilidad del PIR, compensación, activación de
sensores, LED, iluminación constante).

### Controlador lógico

`HDL-MCLog.431` expone entidades de solo lectura de conectividad, versión de
firmware, última comunicación y eventos lógicos. Algunos firmware no responden a
la consulta de firmware estándar; en ese caso, la entidad de firmware sigue no
disponible. Los bloques lógicos no se pueden escribir, porque cambiarlos puede
sobrescribir la programación del controlador.

## Servicios

Con más de una pasarela Buspro, añada `gateway` a la llamada del servicio: el
ID de la entrada de configuración, su título, el host de la pasarela o `yaml`.
Una llamada que podría ir a varias pasarelas se rechaza y no envía nada. Los
servicios de paneles encuentran por sí mismos la pasarela del panel cuando
solo una lo tiene.

- `buspro.activate_scene`: ejecuta una escena: `address` (`[subnet, device]`),
  `scene_address` (`[area, scene]`).
- `buspro.set_universal_switch`: establece un interruptor universal: `address`,
  `switch_number`, `status` (`1` encendido, `0` apagado).
- `buspro.send_message`: envía un telegrama en bruto: `address`, `operate_code`
  (dos bytes), `payload` (lista de bytes).
- `buspro.set_panel_button_target`: establece un destino de un botón de panel:
  `address`, `button`, `action` (`first`/`second`), `position` (empieza en 1;
  sin ella, el destino se añade al final), `target_address`, `channel`,
  `level` (predeterminado 100).
- `buspro.clear_panel_button_target`: elimina el destino en `position` (los
  destinos siguientes suben una posición) o, sin `position`, todos los destinos
  de esa acción.

`buspro.send_message` envía un comando de protocolo en bruto y solo debe usarse
con un código de operación HDL y una carga útil verificados.

<a id="platform-yaml-configuration-legacy"></a>

## Configuración YAML de plataforma (heredada)

Las entradas de plataforma definen entidades individuales en los dominios de
Home Assistant (`light`, `switch`, `cover`, `fan`, `climate`, `sensor`,
`binary_sensor`) mientras la puerta de enlace se gestiona desde la interfaz.

**Nota**: Los dispositivos nuevos deben añadirse con **Configurar > Añadir
dispositivo** o con [YAML centrado en dispositivos](DUAL_MODE_YAML.md), que
agrupan las entidades bajo su dispositivo y usan las capacidades del modelo.
Las entradas de plataforma son útiles para:
- Dispositivos con perfiles no estándar o heredados
- Migración desde integraciones Buspro antiguas
- Las opciones de [confirmación de comandos](#command-confirmation), que solo
  tienen las entradas de plataforma

### Ejemplo de sintaxis YAML

Añada a su `configuration.yaml`:

```yaml
light:
  - platform: buspro
    running_time: 2              # default transition, seconds
    devices:
      "1.5.1":
        name: "Ceiling light"
      "1.5.2":
        name: "Wall lamp"
        dimmable: false
        running_time: 0

switch:
  - platform: buspro
    devices:
      "1.6.3":
        name: "Pump"

cover:
  - platform: buspro
    devices:
      "2.10.1":
        name: "Living room curtain"
        invert: false

fan:
  - platform: buspro
    devices:
      "1.7.1":
        name: "Bathroom fan"
        dimmable: false

climate:
  - platform: buspro
    devices:
      - address: "3.1"
        name: "Bedroom AC"
        type: ac
      - address: "3.2"
        name: "Bathroom floor"
        type: floor_heating
        preset_modes: [home, away, sleep]
        relay_address: "1.6.4"

sensor:
  - platform: buspro
    devices:
      - address: "1.20"
        name: "Hall temperature"
        type: temperature

binary_sensor:
  - platform: buspro
    devices:
      - address: "1.20"
        name: "Hall motion"
        type: motion
      - address: "1.21.5"
        name: "Scene switch 5"
        type: universal_switch
```

### Configuración de plataforma

`light`, `switch`, `cover` y `fan` reciben un mapeo `devices` cuyas claves
tienen el formato `subnet.device.channel` (por ejemplo `"1.5.2"`). `climate`,
`sensor` y `binary_sensor` reciben una lista `devices` cuyos elementos tienen
un `address`.

| Plataforma | Opciones |
| --- | --- |
| `light`, `fan` | Plataforma: `running_time` (transición predeterminada, segundos), `ack_retry_enabled` (predeterminado `true`). Dispositivo: `name`, `running_time`, `dimmable` (predeterminado `true`), `ack_retry_enabled`. |
| `switch` | Dispositivo: `name`. |
| `cover` | Dispositivo: `name`, `invert` (intercambia abrir y cerrar). |
| `climate` | `address` (`subnet.device`), `name`, `type` (`floor_heating` predeterminado, o `ac`), `floor_heating_device_type` (`dlp` o `module`), `channel` (1-6, canal del módulo), `preset_modes` (`none`, `home`, `sleep`, `away`), `relay_address` (`subnet.device.channel` del relé de calefacción, para el estado calentando/inactivo), `min_temp`, `max_temp`, `precision` (`1`, `0.5` o `0.1`). |
| `sensor` | `address`, `name`, `type` (`temperature`, `illuminance`, `humidity`), `device` (perfil del sensor, p. ej. `12in1`, `sensors_in_one`, `dlp`), `offset`, `unit_of_measurement`, `device_class`, `scan_interval` (segundos, `0` = sin sondeo). |
| `binary_sensor` | `address`, `name`, `type` (`motion`, `dry_contact_1`, `dry_contact_2`, o `universal_switch`, `single_channel`, `dry_contact` con `address` `subnet.device.number`), `device`, `device_class`, `scan_interval`. |

Todos los dispositivos aceptan además `object_id` (slug del ID de entidad) y
`unique_id`; `light`, `switch`, `cover`, `fan` y `climate` aceptan las opciones
de [confirmación de comandos](#command-confirmation).

## Desarrollo

### Ejecutar los conjuntos de pruebas

Las pruebas se ejecutan sin tener Home Assistant instalado (usan stubs ligeros).
Cada archivo se ejecuta como un script independiente, igual que en CI; desde la
raíz del repositorio:

```bash
export PYTHONPATH="$PWD:$PWD/custom_components/buspro"
for f in $(find custom_components/buspro/tests -name 'test_*.py' | sort); do
  python3 "$f" || echo "FAIL: $f"
done

# Or a single file
python3 custom_components/buspro/tests/buspro_protocol/test_command_confirmation.py
```

`tests/buspro_protocol/` cubre la biblioteca `pybuspro`: análisis de
telegramas, protocolos de ajustes, confirmación de comandos y transporte.
`tests/buspro_integration/` cubre la parte de Home Assistant: flujo de
configuración, puesta en marcha, plataformas, servicios, el catálogo de
dispositivos y la normalización de YAML.
