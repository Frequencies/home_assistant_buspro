# Ejemplos de configuración de dispositivos HDL Buspro
[🇧🇾 Беларуская](../be/DEVICE_EXAMPLES.md) | [🇩🇪 Deutsch](../de/DEVICE_EXAMPLES.md) | [🇬🇧 English](../en/DEVICE_EXAMPLES.md) | 🇪🇸 Español | [🇫🇷 Français](../fr/DEVICE_EXAMPLES.md) | [🇮🇹 Italiano](../it/DEVICE_EXAMPLES.md) | [🇳🇱 Nederlands](../nl/DEVICE_EXAMPLES.md) | [🇳🇴 Norsk](../no/DEVICE_EXAMPLES.md) | [🇷🇺 Русский](../ru/DEVICE_EXAMPLES.md) | [🇺🇦 Українська](../uk/DEVICE_EXAMPLES.md)

---

Esta guía ofrece ejemplos de interfaz y de YAML para cada tipo de dispositivo
de la integración HDL Buspro.

**Tabla de contenidos:**
- [Formatos de configuración](#configuration-formats)
- [Confirmación de comandos](#command-confirmation)
- [Dispositivos de relé](#relay-devices)
- [Dispositivos reguladores de luz](#dimmer-devices)
- [Dispositivos de persianas / cubiertas](#cover-devices)
- [Dispositivos de ventilador](#fan-devices)
- [Dispositivos de climatización](#climate-devices)
- [Dispositivos sensores](#sensor-devices)
- [Dispositivos sensores binarios](#binary-sensor-devices)
- [Ejemplo complejo con varios dispositivos](#complex-multi-device-example)
- [Consejos y buenas prácticas](#tips--best-practices)

---

<a id="configuration-formats"></a>

## Formatos de configuración

Primero añada la puerta de enlace desde la interfaz (**Ajustes > Dispositivos y
servicios > Añadir integración > HDL Buspro**). Después, los dispositivos se
pueden añadir de tres formas:

- **Interfaz**: **Configurar > Añadir dispositivo**. Recomendado para
  dispositivos nuevos.
- **YAML centrado en dispositivos**: una entrada `buspro: devices:` con
  `device_type` y `channels`. Se configura exactamente igual que un dispositivo
  añadido desde la interfaz, con los mismos ID de entidad. Consulte
  [DUAL_MODE_YAML.md](DUAL_MODE_YAML.md).
- **YAML de plataforma** (heredado): entradas `light:`, `switch:`, `sensor:` …
  con `platform: buspro`, una entidad por entrada. Es necesario para las
  opciones de [confirmación de comandos](#command-confirmation).

Un canal con el nombre vacío (interfaz), o que falta o tiene `enabled: false`
(YAML centrado en dispositivos), se crea como entidad desactivada.

Los ID de entidad de los dispositivos de la interfaz y de los centrados en
dispositivos son
`<domain>.hdl_buspro_<device_type>_<subnet>_<device>_<channel>`, por ejemplo
`switch.hdl_buspro_relay_1_10_1`. Puede renombrarlos en Home Assistant o
definir `object_id` por canal en YAML.

---

<a id="command-confirmation"></a>

## Confirmación de comandos

Con la confirmación activada, una acción espera hasta que el dispositivo
responde al comando. Si no hay respuesta dentro de `confirmation_timeout`, el
comando se envía de nuevo, hasta `confirmation_retries` veces más; después la
acción falla con un error y la entidad vuelve al último estado que informó el
dispositivo. Sin confirmación (el valor predeterminado), el comando se envía una
vez y Home Assistant muestra el nuevo estado de inmediato. Consulte el
[README](../../README.md#command-confirmation) para saber qué cuenta como
respuesta.

Las opciones están disponibles para los dispositivos YAML de plataforma
`light`, `switch`, `cover`, `fan` y `climate`.

### Para un relé crítico

```yaml
# configuration.yaml
switch:
  - platform: buspro
    devices:
      "1.10.1":
        name: "Emergency Stop Relay"
        enable_confirmation: true
        confirmation_timeout: 5.0
        confirmation_retries: 3
```

### Para varios dispositivos críticos

```yaml
# configuration.yaml
light:
  - platform: buspro
    devices:
      # Crítico: esperar a que el regulador confirme
      "1.5.1":
        name: "Main Ceiling Light"
        enable_confirmation: true

      # No crítico: predeterminado, sin confirmación
      "1.5.2":
        name: "Ambient Light"

cover:
  - platform: buspro
    devices:
      "2.10.1":
        name: "Bedroom Curtains"
        enable_confirmation: true
        confirmation_timeout: 10.0  # Más largo para dispositivos mecánicos
        confirmation_retries: 2

climate:
  - platform: buspro
    devices:
      - address: "3.1"
        name: "Living Room AC"
        type: ac
        enable_confirmation: true
        confirmation_timeout: 5.0
        confirmation_retries: 3
```

### Parámetros de configuración

| Parámetro | Tipo | Predeterminado | Rango | Finalidad |
|-----------|------|---------|-------|---------|
| `enable_confirmation` | boolean | `false` | `true`/`false` | Activar/desactivar la confirmación |
| `confirmation_timeout` | float | `5.0` | 0.1-60 segundos | Espera para cada respuesta |
| `confirmation_retries` | integer | `3` | 0-10 | Intentos adicionales después del primero |

### Recomendaciones por tipo de dispositivo

| Tipo de dispositivo | Tiempo de espera | Reintentos | Notas |
|------------|---------|---------|-------|
| Relé/Interruptor | 5.0s | 3 | Dispositivo electrónico rápido |
| Luz/Regulador | 5.0s | 3 | Dispositivo electrónico rápido |
| Ventilador | 5.0s | 3 | Dispositivo electrónico rápido |
| Persiana/Cortina | 10.0s | 2 | Dispositivo mecánico, más lento |
| Aire acondicionado | 5.0s | 3 | Dispositivo electrónico |
| Calefacción de suelo | 5.0s | 3 | Lee el estado antes de cada cambio |

---

<a id="relay-devices"></a>

## Dispositivos de relé

Los canales de relé son salidas de encendido/apagado para iluminación,
ventiladores y otras cargas. Cada canal se convierte en una entidad `switch`.

**Modelos compatibles:**
- `HDL-MR0410.431` - 4 canales de relé
- `HDL-MR0810.432` - 8 canales de relé
- `HDL-MR1210.433` - 12 canales de relé
- `HDL-MR1610.433` - 16 canales de relé
- Variantes de relé HDL de alta potencia y alta corriente (MR0416, MR0816, MR1216, MR1616, MR0420C, etc.)

### Ejemplo de configuración desde la interfaz

**Pasos:**
1. Vaya a **Ajustes > Dispositivos y servicios > HDL Buspro > Configurar**
2. Elija **Añadir dispositivo**
3. Tipo de dispositivo: **Relé**
4. Nombre del dispositivo: "Living Room Lights", dirección Buspro: `1.10`,
   modelo: **HDL-MR0410.431**
5. Asigne nombres a los canales:
   - Canal 1: "Ceiling Light"
   - Canal 2: "Table Lamp"
   - Canal 3: "Wall Sconce"
   - Canal 4: déjelo vacío (desactivado)
6. Seleccione **Enviar**

**Resultado:**
- `switch.hdl_buspro_relay_1_10_1` ("Ceiling Light")
- `switch.hdl_buspro_relay_1_10_2` ("Table Lamp")
- `switch.hdl_buspro_relay_1_10_3` ("Wall Sconce")
- `switch.hdl_buspro_relay_1_10_4` (desactivado)

### Ejemplo de configuración YAML

**Centrado en dispositivos:**

```yaml
# configuration.yaml
buspro:
  devices:
    - address: "1.10"
      name: "Living Room Lights"
      model: "HDL-MR0410.431"
      device_type: "relay"
      channels:
        - number: 1
          name: "Ceiling Light"
        - number: 2
          name: "Table Lamp"
        - number: 3
          name: "Wall Sconce"
          object_id: "wall_sconce"   # switch.wall_sconce
      # el canal 4 no aparece en la lista, así que está desactivado
```

**YAML de plataforma:**

```yaml
# configuration.yaml
switch:
  - platform: buspro
    devices:
      "1.10.1":
        name: "Living Room Ceiling Light"
        object_id: "ceiling_light"
      "1.10.2":
        name: "Living Room Table Lamp"
        object_id: "table_lamp"
      "1.10.3":
        name: "Living Room Wall Sconce"
        object_id: "wall_sconce"
```

**YAML de plataforma con confirmación:**

```yaml
# configuration.yaml
switch:
  - platform: buspro
    devices:
      # Dispositivo crítico: activar la confirmación
      "1.10.1":
        name: "Living Room Ceiling Light"
        object_id: "ceiling_light"
        enable_confirmation: true

      # No crítico: predeterminado, sin confirmación
      "1.10.2":
        name: "Living Room Table Lamp"
        object_id: "table_lamp"

      # Tiempo de espera más largo para un bus poco fiable
      "1.10.3":
        name: "Living Room Wall Sconce"
        object_id: "wall_sconce"
        enable_confirmation: true
        confirmation_timeout: 10.0
        confirmation_retries: 5
```

---

<a id="dimmer-devices"></a>

## Dispositivos reguladores de luz

Los canales de regulación fijan un brillo de 0-100 %. Cada canal se convierte
en una entidad `light`.

**Modelos compatibles:**
- `HDL-MD0206.432` - 2 canales de regulación
- `HDL-MD0403.432` - 4 canales de regulación
- `HDL-MD0602.432` - 6 canales de regulación
- Reguladores HDL de corte de fase descendente (MDT0203, MDT04015, MDT06015, etc.)
- `HDL-MDLED0605.432` - 6 canales de regulación con diagnóstico y ajustes de canal
- `HDL-MHIOU.432`, `HDL-MHIOU-II.432` - módulos mixtos: los canales 1-2 son
  reguladores (`light`), los canales 3-12 relés (`switch`); tipo de dispositivo
  **Módulo mixto regulador / relé**

### Ejemplo de configuración desde la interfaz

**Pasos:**
1. Vaya a **Ajustes > Dispositivos y servicios > HDL Buspro > Configurar**
2. Elija **Añadir dispositivo**
3. Tipo de dispositivo: **Regulador de luz**
4. Nombre del dispositivo: "Bedroom Dimmers", dirección Buspro: `1.5`,
   modelo: **HDL-MD0602.432**
5. Asigne nombres a los canales:
   - Canal 1: "Main Light"
   - Canal 2: "Bedside Left"
   - Canal 3: "Bedside Right"
   - Canales 4-6: déjelos vacíos (desactivados)
6. Seleccione **Enviar**

**Resultado:**
- `light.hdl_buspro_dimmer_1_5_1` ("Main Light")
- `light.hdl_buspro_dimmer_1_5_2` ("Bedside Left")
- `light.hdl_buspro_dimmer_1_5_3` ("Bedside Right")
- `light.hdl_buspro_dimmer_1_5_4` a `_6` (desactivados)

### Ejemplo de configuración YAML

**Centrado en dispositivos:**

```yaml
# configuration.yaml
buspro:
  devices:
    - address: "1.5"
      name: "Bedroom Dimmers"
      model: "HDL-MD0602.432"
      device_type: "dimmer"
      channels:
        - number: 1
          name: "Main Light"
          object_id: "hdl_dimmer_main"
        - number: 2
          name: "Bedside Left"
          object_id: "hdl_dimmer_left"
        - number: 3
          name: "Bedside Right"
          object_id: "hdl_dimmer_right"
        - number: 4
          name: "Spare"
          enabled: false        # desactivado aunque tiene nombre
```

**YAML de plataforma:**

```yaml
# configuration.yaml
light:
  - platform: buspro
    running_time: 1           # transición predeterminada, segundos
    devices:
      "1.5.1":
        name: "Bedroom Main Light"
      "1.5.2":
        name: "Bedroom Bedside Left"
      "1.5.3":
        name: "Bedroom Bedside Right"
        running_time: 0
```

<a id="colour-lights"></a>

### Luces de color (RGB / RGBW)

Agrupe tres (RGB) o cuatro (RGBW) canales de un regulador que controlan una tira
LED de color. El grupo se convierte en una sola entidad `light` con selector de
color; sus canales dejan de tener una luz propia.

**Interfaz:** en el paso de canales del regulador, rellene **Grupos de color
(RGB / RGBW)** con los canales en el orden rojo, verde, azul (y blanco). Para un
`HDL-MDLED0605.432` en `1.40` con una tira RGBW en los canales 1-4:

- Grupos de color: `1, 2, 3, 4`

**Resultado:**
- `light.hdl_buspro_color_light_1_40_1_2_3_4` ("Kitchen RGBW", color RGBW)
- `light.hdl_buspro_dimmer_1_40_5` y `_6` (canales de regulador normales)

Separe varios grupos con `;`, p. ej. `1, 2, 3; 4, 5, 6` para dos tiras RGB.

**Centrado en dispositivos:**

```yaml
buspro:
  devices:
    - address: "1.40"
      name: "Kitchen"
      model: "HDL-MDLED0605.432"
      device_type: "dimmer"
      color_groups:
        - channels: [1, 2, 3, 4]   # rojo, verde, azul, blanco
          name: "Under cabinet"
```

Un grupo no válido (tamaño incorrecto, canal desconocido o repetido) se omite
con una advertencia en el registro.

---

<a id="cover-devices"></a>

## Dispositivos de persianas / cubiertas

Los canales de persiana accionan cortinas, estores y persianas motorizados
(abrir, cerrar, detener; sin posición).

**Modelos compatibles:**
- `HDL-MW02.431` - 2 canales de cortina/persiana
- `HDL-MWM45.431` - Salidas de cortina/persiana (introduzca el número de canales)

### Ejemplo de configuración desde la interfaz

**Pasos:**
1. Vaya a **Ajustes > Dispositivos y servicios > HDL Buspro > Configurar**
2. Elija **Añadir dispositivo**
3. Tipo de dispositivo: **Controlador de persianas / cubierta**
4. Nombre del dispositivo: "Living Room Blinds", dirección Buspro: `2.10`,
   modelo: **HDL-MW02.431**
5. Asigne nombres a los canales:
   - Canal 1: "Windows"
   - Canal 2: "Patio Door"
6. Seleccione **Enviar**

**Resultado:**
- `cover.hdl_buspro_cover_2_10_1` ("Windows")
- `cover.hdl_buspro_cover_2_10_2` ("Patio Door")

### Ejemplo de configuración YAML

**Centrado en dispositivos:**

```yaml
# configuration.yaml
buspro:
  devices:
    - address: "2.10"
      name: "Living Room Blinds"
      model: "HDL-MW02.431"
      device_type: "cover"
      channels:
        - number: 1
          name: "Windows"
          object_id: "hdl_cover_windows"
        - number: 2
          name: "Patio Door"
          object_id: "hdl_cover_patio"
```

**YAML de plataforma:**

```yaml
# configuration.yaml
cover:
  - platform: buspro
    devices:
      "2.10.1":
        name: "Living Room Windows"
      "2.10.2":
        name: "Patio Door"
        invert: true            # intercambia abrir y cerrar
```

---

<a id="fan-devices"></a>

## Dispositivos de ventilador

Las salidas de ventilador son canales de regulación o de relé que accionan un
ventilador. Una salida de velocidad variable fija la velocidad en porcentaje;
una salida de encendido/apagado solo enciende y apaga.

**Modelos compatibles:**
- `HDL Buspro Variable-speed Fan Output` - salida genérica de velocidad variable
- `HDL Buspro On/Off Fan Output` - salida genérica de encendido/apagado

### Ejemplo de configuración desde la interfaz

**Pasos:**
1. Vaya a **Ajustes > Dispositivos y servicios > HDL Buspro > Configurar**
2. Elija **Añadir dispositivo**
3. Tipo de dispositivo: **Salida de ventilador**
4. Nombre del dispositivo: "Bathroom Exhaust Fan", dirección Buspro: `3.5`,
   modelo: **HDL Buspro Variable-speed Fan Output**, número de canales: `1`
5. Asigne al canal 1 el nombre "Main Fan"
6. Seleccione **Enviar**

**Resultado:**
- `fan.hdl_buspro_fan_3_5_1` ("Main Fan", velocidad en porcentaje)

### Ejemplo de configuración YAML

**Centrado en dispositivos:**

```yaml
# configuration.yaml
buspro:
  devices:
    - address: "3.5"
      name: "Bathroom Exhaust Fan"
      model: "HDL Buspro Variable-speed Fan Output"
      device_type: "fan"
      channels:
        - number: 1
          name: "Main Fan"
          object_id: "hdl_fan_exhaust"
```

**YAML de plataforma:**

```yaml
# configuration.yaml
fan:
  - platform: buspro
    devices:
      "3.5.1":
        name: "Bathroom Exhaust Fan"
      "3.5.2":
        name: "Kitchen Hood"
        dimmable: false         # solo encendido/apagado
```

---

<a id="climate-devices"></a>

## Dispositivos de climatización

Los dispositivos de climatización controlan paneles de aire acondicionado y la
calefacción de suelo.

**Modelos compatibles:**
- `HDL-MFH04.432` - 4 canales de calefacción de suelo
- `HDL-MFH06.432` - 6 canales de calefacción de suelo
- `HDL-M/HVAC8.1` - Control de climatización por aire acondicionado
- `HDL-MPED4.431` - Control de climatización por aire acondicionado
- `HDL Buspro AC Controller` - perfil genérico de aire acondicionado

### Ejemplo de configuración desde la interfaz: unidad de aire acondicionado

**Pasos:**
1. Vaya a **Ajustes > Dispositivos y servicios > HDL Buspro > Configurar**
2. Elija **Añadir dispositivo**
3. Tipo de dispositivo: **Controlador de aire acondicionado**
4. Nombre del dispositivo: "Living Room AC", dirección Buspro: `3.1`,
   modelo: **HDL-M/HVAC8.1**
5. Mantenga el nombre sugerido de la capacidad **Climatización**
6. Seleccione **Enviar**

**Resultado:**
- `climate.hdl_buspro_ac_3_1_climate` (temperatura objetivo, refrigeración, encendido/apagado)

### Ejemplo de configuración desde la interfaz: calefacción de suelo

**Pasos:**
1. Tipo de dispositivo: **Módulo de calefacción de suelo**
2. Nombre del dispositivo: "Master Bedroom Floor Heating", dirección Buspro: `4.2`,
   modelo: **HDL-MFH06.432**
3. Asigne al canal 1 el nombre "Zone 1" y al canal 2 "Zone 2"; deje vacíos los
   canales 3-6
4. Seleccione **Enviar**

**Resultado:**
- `climate.hdl_buspro_floor_heating_4_2_1` ("Zone 1")
- `climate.hdl_buspro_floor_heating_4_2_2` ("Zone 2")
- `climate.hdl_buspro_floor_heating_4_2_3` a `_6` (desactivados)

### Ejemplo de configuración YAML

**Centrado en dispositivos:**

```yaml
# configuration.yaml
buspro:
  devices:
    - address: "3.1"
      name: "Living Room AC"
      model: "HDL-M/HVAC8.1"
      device_type: "ac"
      # sin channels: la capacidad climate se crea con un nombre predeterminado

    - address: "4.2"
      name: "Master Bedroom Floor Heating"
      model: "HDL-MFH06.432"
      device_type: "floor_heating"
      channels:
        - number: 1
          name: "Zone 1"
        - number: 2
          name: "Zone 2"
```

**YAML de plataforma:**

```yaml
# configuration.yaml
climate:
  - platform: buspro
    devices:
      - address: "3.1"
        name: "Living Room AC"
        type: ac
      - address: "4.3"
        name: "Bathroom Floor"
        type: floor_heating
        preset_modes: [home, away, sleep]
        relay_address: "1.6.4"    # relé de calefacción, muestra calentando / inactivo
        min_temp: 15
        max_temp: 30
```

---

<a id="sensor-devices"></a>

## Dispositivos sensores

Los multisensores informan de temperatura, iluminancia, humedad y movimiento;
algunos también tienen dos contactos secos.

**Modelos compatibles:**
- `HDL-MSP02.4C` - Temperatura, iluminancia, movimiento
- `HDL-MSP07M.4C` - Temperatura, iluminancia, humedad, movimiento, 2 contactos
- `HDL-MS08M.4C` - Temperatura, iluminancia, movimiento
- `HDL-MS12M.4C` - Temperatura, iluminancia, humedad, movimiento, 2 contactos
- `HDL-MCLog.431` - Controlador lógico (diagnóstico de solo lectura)
- Sensores de temperatura de panel (MPTL, MP2B, MP4B, MPL8, etc.)

### Ejemplo de configuración desde la interfaz

**Pasos:**
1. Vaya a **Ajustes > Dispositivos y servicios > HDL Buspro > Configurar**
2. Elija **Añadir dispositivo**
3. Tipo de dispositivo: **Multisensor / sensor de panel**
4. Nombre del dispositivo: "Living Room Sensor", dirección Buspro: `2.5`,
   modelo: **HDL-MSP07M.4C**
5. Mantenga o cambie los nombres sugeridos de las capacidades; borre un nombre
   para desactivarla
6. Seleccione **Enviar**

**Resultado:**
- `sensor.hdl_buspro_multisensor_2_5_temperature`
- `sensor.hdl_buspro_multisensor_2_5_illuminance`
- `sensor.hdl_buspro_multisensor_2_5_humidity`
- `binary_sensor.hdl_buspro_multisensor_2_5_motion`
- `binary_sensor.hdl_buspro_multisensor_2_5_dry_contact_1` y `_2`

### Ejemplo de configuración YAML

**Centrado en dispositivos:**

```yaml
# configuration.yaml
buspro:
  devices:
    - address: "2.5"
      name: "Living Room Sensor"
      model: "HDL-MSP07M.4C"
      device_type: "multisensor"
      channels:
        - number: temperature
          name: "Temperature"
        - number: illuminance
          name: "Illuminance"
        - number: humidity
          name: "Humidity"
        - number: motion
          name: "Motion"
        - number: dry_contact_1
          name: "Door Contact"
      # dry_contact_2 no aparece en la lista, así que está desactivado
```

**Centrado en entidades:**

```yaml
# configuration.yaml
buspro:
  devices:
    - address: "2.5"
      name: "Living Room Sensor"
      model: "HDL-MSP07M.4C"
      entities:
        - type: temperature
          name: "Temperature"
          object_id: "hdl_temp_living_room"
        - type: illuminance
          name: "Illuminance"
          object_id: "hdl_lux_living_room"
        - type: humidity
          name: "Humidity"
          object_id: "hdl_humidity_living_room"
        - type: motion
          name: "Motion"
          object_id: "hdl_motion_living_room"
        - type: dry_contact_1
          name: "Door Contact"
          object_id: "hdl_door_contact"
        - type: dry_contact_2
          name: "Window Contact"
          object_id: "hdl_window_contact"
```

**YAML de plataforma:**

```yaml
# configuration.yaml
sensor:
  - platform: buspro
    devices:
      - address: "2.5"
        name: "Living Room Temperature"
        type: temperature
        device: sensors_in_one
        object_id: "hdl_temp_living_room"
      - address: "2.5"
        name: "Living Room Light Level"
        type: illuminance
        device: sensors_in_one
      - address: "2.5"
        name: "Living Room Humidity"
        type: humidity
        device: sensors_in_one

binary_sensor:
  - platform: buspro
    devices:
      - address: "2.5"
        name: "Living Room Motion"
        type: motion
        device: sensors_in_one
      - address: "2.5"
        name: "Door Contact"
        type: dry_contact_1
        device: sensors_in_one
      - address: "2.5"
        name: "Window Contact"
        type: dry_contact_2
        device: sensors_in_one
```

---

<a id="binary-sensor-devices"></a>

## Dispositivos sensores binarios

Los módulos de contacto seco informan de entradas de encendido/apagado, como
contactos de puertas y ventanas.

**Modelos compatibles:**
- `HDL-MS04.432` - 4 canales de contacto seco
- `HDL-MS24.232` - 24 canales de contacto seco
- Multisensores con contactos integrados (MSP07M, MS12M, consulte
  [Dispositivos sensores](#sensor-devices))
- `HDL Buspro Universal Switch` - entradas de interruptor universal (tipo de
  dispositivo **Entradas de interruptor universal**)

### Ejemplo de configuración desde la interfaz

**Pasos:**
1. Vaya a **Ajustes > Dispositivos y servicios > HDL Buspro > Configurar**
2. Elija **Añadir dispositivo**
3. Tipo de dispositivo: **Módulo de contacto seco**
4. Nombre del dispositivo: "Door & Window Sensors", dirección Buspro: `1.20`,
   modelo: **HDL-MS04.432**
5. Asigne nombres a los canales:
   - Canal 1: "Front Door"
   - Canal 2: "Garage Door"
   - Canal 3: "Living Room Window"
   - Canal 4: déjelo vacío (desactivado)
6. Seleccione **Enviar**

**Resultado:**
- `binary_sensor.hdl_buspro_dry_contact_1_20_1` ("Front Door")
- `binary_sensor.hdl_buspro_dry_contact_1_20_2` ("Garage Door")
- `binary_sensor.hdl_buspro_dry_contact_1_20_3` ("Living Room Window")
- `binary_sensor.hdl_buspro_dry_contact_1_20_4` (desactivado)

### Ejemplo de configuración YAML

**Centrado en dispositivos:**

```yaml
# configuration.yaml
buspro:
  devices:
    - address: "1.20"
      name: "Door & Window Sensors"
      model: "HDL-MS04.432"
      device_type: "dry_contact"
      channels:
        - number: 1
          name: "Front Door"
          object_id: "hdl_door_front"
        - number: 2
          name: "Garage Door"
          object_id: "hdl_door_garage"
        - number: 3
          name: "Living Room Window"
          object_id: "hdl_window_living_room"

    - address: "1.21"
      name: "Scene Switches"
      model: "HDL Buspro Universal Switch"
      device_type: "universal_switch"
      channels:
        - number: 5            # número de interruptor universal (1-64)
          name: "Night Mode"
```

**YAML de plataforma:**

```yaml
# configuration.yaml
binary_sensor:
  - platform: buspro
    devices:
      - address: "1.20.1"       # subnet.device.contacto
        name: "Front Door"
        type: dry_contact
        device_class: door
      - address: "1.21.5"       # subnet.device.número de interruptor
        name: "Night Mode"
        type: universal_switch
```

---

<a id="complex-multi-device-example"></a>

## Ejemplo complejo con varios dispositivos

Una configuración completa centrada en dispositivos con varios tipos de
dispositivo. La puerta de enlace se añade desde la interfaz.

```yaml
# configuration.yaml
buspro:
  devices:
    # Módulo de relés
    - address: "1.10"
      name: "Living Room Lights"
      model: "HDL-MR0410.431"
      device_type: "relay"
      channels:
        - number: 1
          name: "Ceiling Light"
        - number: 2
          name: "Table Lamp"
        - number: 3
          name: "Wall Sconce"

    # Módulo regulador
    - address: "1.5"
      name: "Bedroom Dimmers"
      model: "HDL-MD0602.432"
      device_type: "dimmer"
      channels:
        - number: 1
          name: "Main Light"
        - number: 2
          name: "Bedside Left"
        - number: 3
          name: "Bedside Right"

    # Cortinas
    - address: "2.10"
      name: "Blinds"
      model: "HDL-MW02.431"
      device_type: "cover"
      channels:
        - number: 1
          name: "Living Room"
        - number: 2
          name: "Patio"

    # Panel de aire acondicionado
    - address: "3.1"
      name: "AC Unit"
      model: "HDL-M/HVAC8.1"
      device_type: "ac"

    # Multisensor
    - address: "2.5"
      name: "Living Room Sensor"
      model: "HDL-MSP07M.4C"
      device_type: "multisensor"
      channels:
        - number: temperature
          name: "Temperature"
        - number: illuminance
          name: "Illuminance"
        - number: humidity
          name: "Humidity"
        - number: motion
          name: "Motion"

    # Contactos secos
    - address: "1.20"
      name: "Door Sensors"
      model: "HDL-MS04.432"
      device_type: "dry_contact"
      channels:
        - number: 1
          name: "Front Door"
        - number: 2
          name: "Garage Door"
```

---

<a id="tips--best-practices"></a>

## Consejos y buenas prácticas

### Configuración general

1. **Use la interfaz para los dispositivos nuevos** - No necesita YAML y permite
   renombrar, activar o desactivar canales y cambiar el modelo más adelante.

2. **Use YAML centrado en dispositivos para la configuración bajo control de
   versiones** - Crea las mismas entidades que la interfaz. Reinicie Home
   Assistant después de editar el YAML. Si una dirección también se añade desde
   la interfaz, se usa la definición de la interfaz.

3. **Formato de dirección** - Las direcciones de dispositivo son
   `subnet.device` (por ejemplo `1.5`, `2.10`); el YAML de plataforma para
   canales individuales usa `subnet.device.channel`.

4. **Numeración de canales** - Los canales se numeran desde 1. Un nombre vacío
   (interfaz), o un canal que falta o `enabled: false` (YAML centrado en
   dispositivos), crea una entidad desactivada.

5. **Nombres de dispositivos** - Use nombres descriptivos basados en la
   ubicación (por ejemplo "Luces del salón" en lugar de "Relés"). Así las
   automatizaciones y las escenas son más fáciles de entender.

6. **ID de objeto** - En YAML, `object_id` es opcional. Define el slug del ID
   de entidad; sin él, la integración genera uno
   (`hdl_buspro_<type>_<subnet>_<device>_<channel>`).

7. **ID únicos** - Defina `unique_id` solo si necesita conservar la identidad
   en el registro de una entidad existente, por ejemplo al trasladarla desde
   otra configuración.

### Buenas prácticas de confirmación de comandos

8. **Empiece con prudencia** - Deje la confirmación desactivada
   (predeterminado) y actívela solo donde sea necesaria:
   - Dispositivos críticos de automatización (paradas de emergencia,
     alimentación principal)
   - Dispositivos en un bus poco fiable
   - Dispositivos de calefacción y climatización donde el estado importa

9. **Vigile el bus** - Los fallos de confirmación frecuentes indican problemas
   del bus o de la puerta de enlace. Considere:
   - Aumentar `confirmation_timeout` (predeterminado 5.0 s)
   - Aumentar `confirmation_retries` (predeterminado 3)
   - Investigar interferencias en el bus
   - Comprobar la alimentación y el cableado del dispositivo

10. **Latencia** - Con confirmación, la acción termina solo cuando el
    dispositivo responde, normalmente en una fracción de segundo. Las
    automatizaciones que esperan a la acción también esperan ese tiempo.

11. **Consideraciones por tipo de dispositivo**:
    - **Dispositivos mecánicos** (persianas, cortinas): use un tiempo de espera
      más largo (10 s) y menos reintentos (2)
    - **Dispositivos electrónicos** (relés, luces): los valores predeterminados
      funcionan bien (5 s, 3 reintentos)
    - **Calefacción de suelo**: cada cambio lee primero el estado actual, así
      que deje los 5 s predeterminados o más

12. **Probar la confirmación**:
    - Actívela primero en un dispositivo no crítico
    - Compruebe que las acciones se completan correctamente
    - Busque errores "did not confirm" en el registro de Home Assistant
    - Después actívela en más dispositivos

13. **Solución de problemas**:
    - **Errores "did not confirm"**: compruebe la alimentación del dispositivo
      y el bus; aumente el tiempo de espera o los reintentos
    - **Acciones demasiado lentas**: desactive la confirmación en los
      dispositivos no críticos
    - **Comandos perdidos sin errores**: active la confirmación para obtener un
      error cuando un dispositivo no responde

Para más información sobre los formatos YAML, consulte [DUAL_MODE_YAML.md](DUAL_MODE_YAML.md).
