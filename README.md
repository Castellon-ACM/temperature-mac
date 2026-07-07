# Temperature Mac

App de escritorio para macOS que muestra la temperatura de tu Mac junto a un Pokémon que representa lo caliente que está, hecha con Python y Pygame.

## Características

- Lee la temperatura real del CPU/GPU/SoC directamente vía IOKit (sin necesidad de `sudo` ni contraseña de administrador).
- Muestra un Pokémon distinto según el rango de temperatura:
  - **Frío** (< 42°C): Snorunt
  - **Templado** (42-48°C): Squirtle
  - **Caliente** (48-55°C): Charmander
  - **Muy caliente** (≥ 55°C): Magcargo
- Se actualiza automáticamente cada 5 segundos.
- Compatible con Apple Silicon (M1/M2/M3).

## Requisitos

- Python 3.9+
- [Pygame](https://www.pygame.org/)
- Xcode Command Line Tools (para compilar `thermal_reader.swift`)

## Ejecutar desde código fuente

```bash
python3 -m venv venv
source venv/bin/activate
pip install pygame
swiftc thermal_reader.swift -o thermal_reader
python3 mac_temp.py
```

## Generar la app de macOS (.app)

```bash
source venv/bin/activate
pip install py2app
python3 setup.py py2app
```

La app resultante estará en `dist/Temperatura Mac.app`.

> Nota: al no estar firmada con una cuenta de Apple Developer, macOS puede
> mostrar un aviso de seguridad al abrirla. Haz clic derecho → "Abrir" la
> primera vez, o ve a Ajustes del Sistema → Privacidad y Seguridad → "Abrir
> de todas formas".
