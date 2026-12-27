# Configuración YAML en modo dual

[🇧🇾 Беларуская](../be/DUAL_MODE_YAML.md) | [🇩🇪 Deutsch](../de/DUAL_MODE_YAML.md) | [🇬🇧 English](../en/DUAL_MODE_YAML.md) | 🇪🇸 Español | [🇫🇷 Français](../fr/DUAL_MODE_YAML.md) | [🇮🇹 Italiano](../it/DUAL_MODE_YAML.md) | [🇳🇱 Nederlands](../nl/DUAL_MODE_YAML.md) | [🇳🇴 Norsk](../no/DUAL_MODE_YAML.md) | [🇷🇺 Русский](../ru/DUAL_MODE_YAML.md) | [🇺🇦 Українська](../uk/DUAL_MODE_YAML.md)

---

La sección `buspro:` de `configuration.yaml` enumera dispositivos físicos en
`devices:` en dos formatos:

1. **Centrado en entidades** - un dispositivo con una lista de `entities`
   (valores de sensor, movimiento, contactos secos de un multisensor o panel)
2. **Centrado en dispositivos** - un dispositivo con un `device_type` y sus
   `channels`, configurado exactamente igual que un dispositivo añadido desde
   la interfaz

Puede usar **cualquiera de los dos formatos o ambos** en la misma lista.
Primero añada la puerta de enlace desde la interfaz (**Ajustes > Dispositivos y
servicios > Añadir integración > HDL Buspro**); los dispositivos se configuran
a través de ella. Reinicie Home Assistant después de cambiar el YAML.

Las entradas de plataforma como `light:` con `platform: buspro` son un tercer
formato, más antiguo; consulte el [README](../../README.md#platform-configuration).

## Formato centrado en entidades

Define una a una las entidades de un dispositivo sensor. Solo se admiten
valores de sensor y de sensor binario.

### Características

- Una entrada por dispositivo, con una lista de sus entidades
- Cada entidad necesita `type`, `name` y `object_id` (el slug del ID de entidad)
- Tipos de entidad: `temperature`, `illuminance`, `humidity`, `motion`,
  `dry_contact_1`, `dry_contact_2`
- `profile` se toma del modelo si se omite
- Las entidades se agrupan bajo el dispositivo en el Registro de dispositivos

### Ejemplo

```yaml
buspro:
  devices:
    - address: "2.10"
      name: "Kitchen Sensor"
      model: "HDL-MSP02.4C"
      entities:
        - type: temperature
          name: "Kitchen Temperature"
          object_id: "hdl_sensor_temp_air_kitchen_ceiling"
        - type: illuminance
          name: "Kitchen Illuminance"
          object_id: "hdl_sensor_illuminance_kitchen_ceiling"
        - type: motion
          name: "Kitchen Motion"
          object_id: "hdl_sensor_motion_kitchen_ceiling"
```

Claves opcionales de entidad: `unique_id`, `device_class`,
`unit_of_measurement`, `scan_interval` (segundos, `0` = sin sondeo) y `offset`
(se suma a la temperatura).

## Formato centrado en dispositivos

Define un dispositivo completo con sus canales. Crea las mismas entidades, con
los mismos ID de entidad y ID únicos, que al añadir el dispositivo con
**Configurar > Añadir dispositivo**.

### Características

- Una entrada por módulo físico, con todos los canales juntos
- Funciona con todos los tipos de dispositivo y modelos del catálogo
- Los canales que no aparecen en la lista, o que tienen `enabled: false`, se
  crean como entidades desactivadas
- Si la misma dirección también se añade desde la interfaz, se usa la
  definición de la interfaz y se registra una advertencia

### Ejemplo

```yaml
buspro:
  devices:
    # Módulo de relés con 8 canales
    - address: "2.4"
      name: "Bathroom Relay"
      model: "HDL-MR0810.432"
      device_type: "relay"
      channels:
        - number: 1
          name: "Main Light"
          object_id: "hdl_switch_light_bathroom_main"
        - number: 2
          name: "Exhaust Fan"
          object_id: "hdl_switch_fan_bathroom_exhaust"
        - number: 3
          name: "Spare"
          enabled: false

    # Módulo regulador con 6 canales
    - address: "2.5"
      name: "Guestroom Dimmers"
      model: "HDL-MD0602.432"
      device_type: "dimmer"
      channels:
        - number: 1
          name: "Bra Okno"
          object_id: "hdl_light_guestroom_bra_window"
        - number: 2
          name: "Bra Dver"
          object_id: "hdl_light_guestroom_bra_door"
```

Esto crea `switch.hdl_switch_light_bathroom_main`,
`switch.hdl_switch_fan_bathroom_exhaust`, `light.hdl_light_guestroom_bra_window`
y `light.hdl_light_guestroom_bra_door`. Los demás canales son entidades
desactivadas llamadas `switch.hdl_buspro_relay_2_4_3` … y
`light.hdl_buspro_dimmer_2_5_3` ….

## Detalles del formato de canales centrado en dispositivos

### Campos obligatorios

```yaml
address: "2.5"                    # Dirección del dispositivo (subnet.device)
name: "Device Name"               # Nombre legible del dispositivo
model: "HDL-MD0602.432"           # Modelo del catálogo (consulte el README)
device_type: "dimmer"             # Debe coincidir con el tipo de dispositivo del modelo
```

### Campos opcionales

```yaml
channels:                         # Sin channels: todos los canales, con el nombre
                                  # "<nombre del dispositivo> <canal>"
  - number: 1                     # Número de canal (1-N) o nombre de capacidad
    name: "Channel Name"          # Nombre de la entidad; obligatorio para un canal de la lista
    enabled: true                 # false crea una entidad desactivada
    object_id: "hdl_light_guestroom_bra_window"   # Slug del ID de entidad
    unique_id: "buspro-2.5-dimmer-1"              # Identidad en el registro
```

Sin `object_id`, el ID de entidad es
`<domain>.hdl_buspro_<device_type>_<subnet>_<device>_<channel>`; sin
`unique_id`, es `buspro-<address>-<device_type>-<channel>`, igual que para un
dispositivo añadido desde la interfaz.

Números de canal:
- Módulos con un número fijo de canales (relés, reguladores, contactos secos,
  calefacción de suelo, `HDL-MW02.431`): de `1` al número de canales del
  modelo.
- Modelos con un número configurable de salidas (`HDL-MWM45.431`, las salidas
  genéricas de ventilador, `HDL Buspro Universal Switch`): solo se crean los
  números de la lista (1-64).
- Los multisensores y los controladores de aire acondicionado usan nombres de
  capacidad: `temperature`, `illuminance`, `humidity`, `motion`,
  `dry_contact_1`, `dry_contact_2`, y `climate` para los controladores de aire
  acondicionado.

## Tipos de dispositivo compatibles

**Iluminación:**
- `relay` - Salidas de encendido/apagado (entidades `switch`)
- `dimmer` - Luces regulables, 0-100 % (entidades `light`)
- `mixed_output` - Módulos con canales de regulación y de relé, como
  `HDL-MHIOU.432`; cada canal recibe la plataforma de su tipo

**Sensores y entradas:**
- `dry_contact` - Sensores binarios (contactos de puertas/ventanas)
- `multisensor` - Temperatura, iluminancia, humedad, movimiento y contactos secos
- `universal_switch` - Estados de interruptores universales como sensores binarios

**Climatización y HVAC:**
- `floor_heating` - Canales de calefacción de suelo
- `ac` - Controladores de aire acondicionado

**Motorizados:**
- `cover` - Cortinas, estores y persianas (abrir, cerrar, detener)
- `fan` - Salidas de ventilador (velocidad en porcentaje, o encendido/apagado)

El modelo debe pertenecer al tipo de dispositivo; la
[tabla de modelos del README](../../README.md#supported-models) enumera los
modelos.

## Combinar ambos enfoques

Puede usar ambos formatos en la misma lista, siempre que cada dirección se
defina una sola vez:

```yaml
buspro:
  devices:
    # Centrado en entidades: multisensor
    - address: "2.10"
      name: "Kitchen Sensor"
      model: "HDL-MSP02.4C"
      entities:
        - type: temperature
          name: "Kitchen Temperature"
          object_id: "hdl_sensor_temp_air_kitchen_ceiling"

    # Centrado en dispositivos: relé con canales
    - address: "2.4"
      name: "Bathroom Relay"
      model: "HDL-MR0810.432"
      device_type: "relay"
      channels:
        - number: 1
          name: "Main Light"
          object_id: "hdl_switch_light_bathroom_main"
```

**Importante:** Defina cada dirección una sola vez. Si aparece más de una vez,
se registra una advertencia: las entradas centradas en entidades se configuran
todas; de las entradas centradas en dispositivos, solo la última. No defina el
mismo dispositivo físico en ambos formatos, en YAML y en la interfaz, ni en
YAML centrado en dispositivos y en entradas de plataforma, porque eso crea
entidades duplicadas (solo se omite en YAML una dirección que también se ha
añadido desde la interfaz).

## Agrupación en el Registro de dispositivos

Ambos formatos agrupan las entidades bajo su dispositivo físico en el Registro
de dispositivos de Home Assistant:

- Los dispositivos se identifican por su dirección (p. ej., `2.5`), que se
  muestra como número de serie
- Todos los canales y entidades de una dirección pertenecen a ese dispositivo
- El nombre y el modelo del dispositivo provienen de la entrada YAML

### Ejemplo de jerarquía del Registro de dispositivos

```
Device: Guestroom Dimmers (2.5)
├── Entity: Bra Okno (channel 1) [light]
└── Entity: Bra Dver (channel 2) [light]

Device: Bathroom Relay (2.4)
├── Entity: Main Light (channel 1) [switch]
└── Entity: Exhaust Fan (channel 2) [switch]
```

## Dividir la configuración en archivos

Home Assistant puede combinar listas YAML de una carpeta. Cada archivo de
`buspro_devices/` contiene una lista de dispositivos en cualquiera de los dos
formatos:

```yaml
# configuration.yaml
buspro:
  devices: !include_dir_merge_list buspro_devices/
```

```
buspro_devices/
├── bathroom.yaml      # - address: "2.4" ... device_type: "relay"
├── guestroom.yaml     # - address: "2.5" ... device_type: "dimmer"
└── kitchen.yaml       # - address: "2.10" ... entities: ...
```

## Buenas prácticas

### Para el formato centrado en entidades:
- Úselo para valores de sensor cuando quiera elegir entidades individuales y
  definir su `device_class`, unidad o desplazamiento
- Elija valores de `object_id` que quiera conservar; se convierten en los ID de
  entidad

### Para el formato centrado en dispositivos:
- Úselo para módulos de salida (relés, reguladores, persianas, ventiladores,
  climatización) y para configuración guardada en control de versiones
- Incluya en la lista solo los canales que use; los demás se crean
  desactivados
- Mantenga un archivo por habitación o grupo de dispositivos

### Para ambos:
- No defina una dirección en ambos formatos, ni en YAML y en la interfaz
- Los dispositivos nuevos se añaden más fácilmente desde la interfaz; use YAML
  cuando quiera tener la configuración en archivos
