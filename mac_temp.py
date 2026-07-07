import os
import sys
import subprocess
import threading
import traceback

import pygame

REFRESH_MS = 5000
WIDTH, HEIGHT = 340, 380
FPS = 30


def find_resource(name):
    candidates = []
    if getattr(sys, "frozen", False):
        macos_dir = os.path.dirname(sys.executable)
        candidates.append(os.path.normpath(os.path.join(macos_dir, "..", "Resources", name)))
        candidates.append(os.path.normpath(os.path.join(macos_dir, "..", "Resources", "assets", name)))
    here = os.path.dirname(os.path.abspath(__file__))
    candidates.append(os.path.join(here, name))
    candidates.append(os.path.join(here, "assets", name))
    for candidate in candidates:
        if os.path.exists(candidate):
            return candidate
    return name


def find_thermal_reader():
    return find_resource("thermal_reader")


# Tiers calibrated to real Apple Silicon idle/light-load ranges (~40-55C),
# not desktop-PC temps: (max_temp_exclusive, label, pokemon_ref, bg_top, bg_bottom, body_color, accent_color, sprite_file)
TIERS = [
    (42, "FRIO", "Tipo Hielo (como Snorunt / Lapras)", "#0b2340", "#123a63", "#bfe9ff", "#eaffff", "snorunt.png"),
    (48, "TEMPLADO", "Tipo Agua (como Squirtle / Totodile)", "#062a3a", "#0c4a63", "#7fd0ff", "#d8f4ff", "squirtle.png"),
    (55, "CALIENTE", "Tipo Fuego pequeño (como Charmander / Cyndaquil)", "#3a1406", "#63280c", "#ff9d4d", "#ffe0b3", "charmander.png"),
    (999, "MUY CALIENTE", "Tipo Fuego Lava (como Slugma / Magcargo)", "#2b0503", "#5c0f04", "#ff5722", "#ffcc80", "magcargo.png"),
]


def get_tier(temp):
    for limit, label, ref, bg_top, bg_bottom, body, accent, sprite in TIERS:
        if temp < limit:
            return label, ref, bg_top, bg_bottom, body, accent, sprite
    return TIERS[-1][1:]


def read_sensors():
    binary = find_thermal_reader()
    try:
        result = subprocess.run([binary], capture_output=True, text=True, timeout=10)
    except FileNotFoundError:
        return None, "No se encontró el lector de sensores"
    except subprocess.TimeoutExpired:
        return None, "Tiempo de espera agotado"
    except Exception:
        return None, "Error al lanzar el lector de sensores"

    raw = {}
    for line in result.stdout.splitlines():
        if ":" not in line:
            continue
        name, _, value = line.rpartition(":")
        try:
            temp = float(value.strip())
        except ValueError:
            continue
        if -20 < temp < 130:
            raw[name.strip()] = temp

    if not raw:
        return None, "No se encontraron sensores de temperatura"

    def avg(predicate):
        values = [v for k, v in raw.items() if predicate(k)]
        return sum(values) / len(values) if values else None

    sensors = {}
    cpu = avg(lambda k: "ACC" in k)
    gpu = avg(lambda k: "GPU" in k)
    soc = avg(lambda k: "SOC Die" in k)

    sensors["CPU"] = cpu if cpu is not None else sum(raw.values()) / len(raw)
    if gpu is not None:
        sensors["GPU"] = gpu
    if soc is not None:
        sensors["SOC"] = soc

    return sensors, None


def hex_color(value):
    value = value.lstrip("#")
    return tuple(int(value[i:i + 2], 16) for i in (0, 2, 4))


def blend(c1, c2, t):
    r1, g1, b1 = c1
    r2, g2, b2 = c2
    return (
        int(r1 + (r2 - r1) * t),
        int(g1 + (g2 - g1) * t),
        int(b1 + (b2 - b1) * t),
    )


def draw_text(surface, font, text, color, center):
    surface.blit(font.render(text, True, color), font.render(text, True, color).get_rect(center=center))


def draw_background(surface, top, bottom):
    top_rgb, bottom_rgb = hex_color(top), hex_color(bottom)
    for y in range(HEIGHT):
        t = y / HEIGHT
        pygame.draw.line(surface, blend(top_rgb, bottom_rgb, t), (0, y), (WIDTH, y))


SPRITE_SIZE = 130
_sprite_cache = {}


def load_sprite(filename):
    if filename in _sprite_cache:
        return _sprite_cache[filename]
    image = None
    try:
        path = find_resource(filename)
        image = pygame.image.load(path).convert_alpha()
        image = pygame.transform.smoothscale(image, (SPRITE_SIZE, SPRITE_SIZE))
    except Exception:
        image = None
    _sprite_cache[filename] = image
    return image


def draw_creature(surface, cx, cy, sprite_file):
    image = load_sprite(sprite_file)
    if image is None:
        pygame.draw.circle(surface, (200, 200, 200), (cx, cy), 70)
        return
    surface.blit(image, image.get_rect(center=(cx, cy)))


class TempApp:
    def __init__(self):
        pygame.init()
        pygame.display.set_caption("Temperatura del Mac")
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        self.clock = pygame.time.Clock()

        self.title_font = pygame.font.SysFont("Helvetica", 16, bold=True)
        self.big_font = pygame.font.SysFont("Helvetica", 44, bold=True)
        self.med_font = pygame.font.SysFont("Helvetica", 14, bold=True)
        self.small_font = pygame.font.SysFont("Helvetica", 11)

        self.state = {"loading": True, "sensors": None, "error": None}
        self.lock = threading.Lock()
        self.running = True
        self._refresh_async()

    def _refresh_async(self):
        threading.Thread(target=self._fetch_in_background, daemon=True).start()

    def _fetch_in_background(self):
        try:
            sensors, error = read_sensors()
        except Exception:
            sensors, error = None, "Error interno: " + traceback.format_exc().splitlines()[-1]
        with self.lock:
            self.state = {"loading": False, "sensors": sensors, "error": error}

    def render_loading(self):
        self.screen.fill(hex_color("#111111"))
        draw_text(self.screen, self.med_font, "Leyendo sensores...", (255, 255, 255), (WIDTH // 2, HEIGHT // 2))

    def render(self, cpu_temp, sensors, tier_label, ref, bg_top, bg_bottom, accent_color, sprite):
        draw_background(self.screen, bg_top, bg_bottom)
        draw_text(self.screen, self.title_font, "Temperatura del Mac", (255, 255, 255), (WIDTH // 2, 22))
        draw_creature(self.screen, WIDTH // 2, 105, sprite)
        draw_text(self.screen, self.big_font, f"{cpu_temp:.0f}°C", (255, 255, 255), (WIDTH // 2, 200))
        draw_text(self.screen, self.med_font, tier_label.replace("-", " "), hex_color(accent_color), (WIDTH // 2, 234))
        draw_text(self.screen, self.small_font, ref, (255, 255, 255), (WIDTH // 2, 252))

        detail_lines = "   ".join(f"{name}: {value:.1f}°C" for name, value in sensors.items())
        draw_text(self.screen, self.small_font, detail_lines, (221, 221, 221), (WIDTH // 2, 278))
        draw_text(self.screen, self.small_font, "Actualizado", (170, 170, 170), (WIDTH // 2, HEIGHT - 14))

    def render_error(self, message):
        self.screen.fill(hex_color("#1a0000"))
        draw_text(self.screen, self.med_font, "No se pudo leer la temperatura", hex_color("#ff8a80"), (WIDTH // 2, HEIGHT // 2 - 20))
        draw_text(self.screen, self.small_font, message, (238, 238, 238), (WIDTH // 2, HEIGHT // 2 + 20))
        draw_text(self.screen, self.small_font, "Reintentando pronto...", (170, 170, 170), (WIDTH // 2, HEIGHT - 25))

    def run(self):
        next_refresh = pygame.time.get_ticks() + REFRESH_MS
        while self.running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False

            now = pygame.time.get_ticks()
            with self.lock:
                state = dict(self.state)

            if state["loading"]:
                self.render_loading()
            elif state["error"]:
                self.render_error(state["error"])
            else:
                sensors = state["sensors"]
                cpu_temp = sensors.get("CPU") or next(iter(sensors.values()))
                tier_label, ref, bg_top, bg_bottom, _body_color, accent_color, sprite = get_tier(cpu_temp)
                self.render(cpu_temp, sensors, tier_label, ref, bg_top, bg_bottom, accent_color, sprite)

            pygame.display.flip()
            self.clock.tick(FPS)

            if now >= next_refresh and not state["loading"]:
                with self.lock:
                    self.state["loading"] = True
                self._refresh_async()
                next_refresh = now + REFRESH_MS

        pygame.quit()


def main():
    TempApp().run()


if __name__ == "__main__":
    main()
