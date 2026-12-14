import pygame  # ventana, dibujo y teclado
import random  # decisiones al azar
import math  # distancias y ángulos
import os  # rutas de archivos
from collections import deque  # cola para buscar el camino más corto
from datetime import datetime  # fecha de cada puntaje guardado

pygame.init()  # inicia Pygame
TAM = 20  # tamaño de casilla (más pequeño para que el mapa quepa en pantalla)
MEDIO = TAM // 2  # mitad de una casilla
FPS = 30  # fotogramas por segundo
MAPA = [  # '#' pared, '.' punto, 'o' bola grande, '-' vacío, '*' puerta de fantasmas
    '############################',
    '#............##............#',
    '#.####.#####.##.#####.####.#',
    '#o####.#####.##.#####.####o#',
    '#.####.#####.##.#####.####.#',
    '#..........................#',
    '#.####.##.########.##.####.#',
    '#.####.##.########.##.####.#',
    '#......##....##....##......#',
    '######.#####-##-#####.######',
    '-----#.#####-##-#####.######',
    '-----#.##----------##.######',
    '-----#.##-###**###-##.######',
    '######.##-#------#-##.######',
    '------.---#------#---.------',
    '######.##-#------#-##.######',
    '-----#.##-########-##.#-----',
    '-----#.##----------##.#-----',
    '-----#.##-########-##.#-----',
    '######.##-########-##.######',
    '#............##............#',
    '#.####.#####.##.#####.####.#',
    '#.####.#####.##.#####.####.#',
    '#o..##................##..o#',
    '###.##.##.########.##.##.###',
    '###.##.##.########.##.##.###',
    '#......##....##....##......#',
    '#.##########.##.##########.#',
    '#.##########.##.##########.#',
    '#..........................#',
    '############################'
]
COLUMNAS = len(MAPA[0])  # número de columnas
FILAS = len(MAPA)  # número de filas
ANCHO = COLUMNAS * TAM  # ancho del laberinto en píxeles
ALTO = FILAS * TAM  # alto del laberinto en píxeles
pantalla = pygame.display.set_mode((ANCHO, ALTO + 60))  # ventana con espacio para el marcador
pygame.display.set_caption('Pac-Man')  # título
reloj = pygame.time.Clock()  # controla la velocidad
fuente = pygame.font.SysFont('arial', 20, bold=True)  # letra de los textos
DIRECCIONES = [(1, 0), (-1, 0), (0, 1), (0, -1)]  # derecha, izquierda, abajo, arriba

INICIO_PACMAN = (13, 23)  # casilla inicial de Pac-Man (columna, fila)
SALIDA = (13, 11)  # casilla justo encima de la puerta
# cada fantasma: (casilla inicial, color, tipo de comportamiento)
DATOS_FANTASMAS = [
    ((11, 14), (255, 0, 0), 'persigue'),  # rojo: va directo a Pac-Man
    ((13, 14), (255, 150, 220), 'adelante'),  # rosado: 2 casillas adelante
    ((14, 14), (255, 165, 50), 'azar'),  # naranja: al azar
    ((16, 14), (60, 220, 255), 'atras'),  # celeste: 2 casillas atrás
]
ESPERA_SALIDA = 15 * FPS  # sale un fantasma cada 15 segundos
DURACION_PODER = 7 * FPS  # los fantasmas están azules 7 segundos
ARCHIVO = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'puntajes.txt')  # donde se guardan los puntos


def cargar_record():  # lee el mejor puntaje guardado
    mejor = 0  # si no hay archivo, el récord es 0
    if os.path.exists(ARCHIVO):  # si el archivo existe
        with open(ARCHIVO, encoding='utf-8') as archivo:  # lo abre
            for linea in archivo:  # revisa cada partida
                dato = linea.strip().split(';')[-1]  # toma el puntaje
                if dato.isdigit():  # si es un número
                    mejor = max(mejor, int(dato))  # se queda con el mayor
    return mejor


def guardar_puntos():  # guarda el puntaje de la partida (una sola vez)
    global guardado, record
    if not guardado and puntos > 0:
        with open(ARCHIVO, 'a', encoding='utf-8') as archivo:  # 'a' agrega sin borrar lo anterior
            archivo.write(datetime.now().strftime('%Y-%m-%d %H:%M') + ';' + str(puntos) + '\n')
        record = max(record, puntos)  # actualiza el récord
        guardado = True


def pixel(casilla):  # convierte una casilla en su centro en píxeles
    return [casilla[0] * TAM + MEDIO, casilla[1] * TAM + MEDIO]


def casilla_de(x, y):  # convierte píxeles en casilla
    return (x // TAM, y // TAM)


def vecina(casilla, d):  # casilla de al lado; si se sale del mapa aparece al otro lado
    return ((casilla[0] + d[0]) % COLUMNAS, (casilla[1] + d[1]) % FILAS)


def libre(casilla, d, puerta=False):  # ¿se puede avanzar? puerta=True deja pasar por '*'
    x, y = vecina(casilla, d)
    if MAPA[y][x] == '#':  # pared
        return False
    return puerta or MAPA[y][x] != '*'  # la puerta solo la cruzan los fantasmas que salen


def distancias(destino, puerta=False):  # pasos desde cada casilla hasta el destino
    pasos = {destino: 0}
    cola = deque([destino])
    while cola:  # explora el laberinto en orden de cercanía
        actual = cola.popleft()
        for d in DIRECCIONES:
            siguiente = vecina(actual, d)
            if siguiente not in pasos and libre(actual, d, puerta):
                pasos[siguiente] = pasos[actual] + 1
                cola.append(siguiente)
    return pasos


ZONA_JUEGO = list(distancias(INICIO_PACMAN))  # casillas a las que Pac-Man puede llegar


def mas_cercana(objetivo):  # si el objetivo es pared, busca la casilla válida más cercana
    return min(ZONA_JUEGO, key=lambda c: abs(c[0] - objetivo[0]) + abs(c[1] - objetivo[1]))


def colocar_personajes():  # pone a todos en su posición inicial
    global pacman, direccion, deseada, mirada, fantasmas, tiempo, poder
    pacman = pixel(INICIO_PACMAN)
    direccion = deseada = (0, 0)  # quieto
    mirada = (-1, 0)  # hacia dónde mira
    tiempo = 0  # fotogramas desde que empezó la ronda
    poder = 0  # fotogramas que quedan de bola grande
    fantasmas = []
    for i, (inicio, color, tipo) in enumerate(DATOS_FANTASMAS):
        x, y = pixel(inicio)
        fantasmas.append({'x': x,
                         'y': y,
                         'dir': (0, 0),
                         'color': color,
                         'tipo': tipo,
                         'inicio': inicio,
                         'modo': 'casa',
                         'sale_en': i * ESPERA_SALIDA,
                         'asustado': False})


def reiniciar():  # empieza una partida nueva
    global puntos, vidas, estado, comida, bolas, guardado, combo
    puntos = 0
    vidas = 3
    estado = 'jugando'
    guardado = False
    combo = 0  # fantasmas comidos con la misma bola
    comida = {(x, y) for y in range(FILAS) for x in range(COLUMNAS) if MAPA[y][x] == '.'}
    bolas = {(x, y) for y in range(FILAS) for x in range(COLUMNAS) if MAPA[y][x] == 'o'}
    comida.discard(INICIO_PACMAN)
    colocar_personajes()


def mover_pacman():
    global direccion, mirada, puntos, poder, combo
    x, y = pacman
    if x % TAM == MEDIO and y % TAM == MEDIO:  # solo gira en el centro de una casilla
        if libre(casilla_de(x, y), deseada):
            direccion = deseada
        if not libre(casilla_de(x, y), direccion):
            direccion = (0, 0)
    if direccion != (0, 0):
        mirada = direccion  # recuerda hacia dónde mira aunque se detenga
    pacman[0] = (x + direccion[0] * 4) % ANCHO  # el % hace que aparezca al otro lado
    pacman[1] = (y + direccion[1] * 4) % ALTO
    casilla = casilla_de(*pacman)
    if casilla in comida:  # punto pequeño
        comida.remove(casilla)
        puntos += 10
    if casilla in bolas:  # bola grande
        bolas.remove(casilla)
        puntos += 50
        poder = DURACION_PODER
        combo = 0
        for f in fantasmas:
            f['asustado'] = True  # todos se ponen azules


def elegir_direccion(f):  # decide hacia dónde va un fantasma
    actual = casilla_de(f['x'], f['y'])
    if f['modo'] == 'casa':
        if tiempo < f['sale_en']:  # todavía le toca esperar
            return (0, 0)
        f['modo'] = 'saliendo'
    if f['modo'] == 'saliendo':
        if actual == SALIDA:
            f['modo'] = 'fuera'  # ya salió, no puede volver a entrar
        else:
            pasos = distancias(SALIDA, True)
            opciones = [d for d in DIRECCIONES if libre(actual, d, True)]
            return min(opciones, key=lambda d: pasos.get(vecina(actual, d), 9999))

    opciones = [d for d in DIRECCIONES if libre(actual, d)]
    if f['asustado'] or f['tipo'] == 'azar':  # al azar, sin devolverse si hay otra opción
        contrario = (-f['dir'][0], -f['dir'][1])
        if contrario in opciones and len(opciones) > 1:
            opciones.remove(contrario)
        return random.choice(opciones)

    presa = casilla_de(*pacman)
    objetivo = presa
    if f['tipo'] != 'persigue' and distancias(presa).get(actual, 9999) > 2:  # si ya está cerca, ataca directo
        n = 2 if f['tipo'] == 'adelante' else -2
        objetivo = mas_cercana((presa[0] + mirada[0] * n, presa[1] + mirada[1] * n))
        if objetivo == actual:
            objetivo = presa
    pasos = distancias(objetivo)
    return min(opciones, key=lambda d: pasos.get(vecina(actual, d), 9999))  # el camino más corto


def mover_fantasmas():
    for f in fantasmas:
        if f['x'] % TAM == MEDIO and f['y'] % TAM == MEDIO:
            f['dir'] = elegir_direccion(f)
        f['x'] = (f['x'] + f['dir'][0] * 2) % ANCHO  # también usan el túnel
        f['y'] = (f['y'] + f['dir'][1] * 2) % ALTO


def revisar_colision():
    global vidas, estado, puntos, combo
    for f in fantasmas:
        dx = abs(pacman[0] - f['x'])
        dy = abs(pacman[1] - f['y'])
        if math.hypot(min(dx, ANCHO - dx), dy) < 14:  # se están tocando
            if f['asustado']:  # Pac-Man se lo come
                puntos += 200 * 2 ** combo  # 200, 400, 800, 1600
                combo += 1
                f['x'], f['y'] = pixel(f['inicio'])  # vuelve a la casa
                f['dir'] = (0, 0)
                f['modo'] = 'casa'
                f['sale_en'] = tiempo + 5 * FPS  # sale de nuevo en 5 segundos
                f['asustado'] = False
            else:  # el fantasma atrapa a Pac-Man
                vidas -= 1
                if vidas == 0:
                    estado = 'Perdiste'
                else:
                    colocar_personajes()
                break
    if not comida and not bolas and vidas > 0:
        estado = 'Ganaste!'
    if estado != 'jugando':
        guardar_puntos()  # guarda al terminar la partida


def actualizar_tiempo():  # avanza los relojes
    global tiempo, poder
    tiempo += 1
    if poder > 0:
        poder -= 1
        if poder == 0:  # se acabó el efecto
            for f in fantasmas:
                f['asustado'] = False


def dibujar():
    pantalla.fill((0, 0, 0))
    for y, fila in enumerate(MAPA):
        for x, casilla in enumerate(fila):
            if casilla == '#':
                pygame.draw.rect(pantalla, (15, 30, 105), (x*TAM+1, y*TAM+1, TAM-2, TAM-2), border_radius=4)
                pygame.draw.rect(pantalla, (45, 90, 255), (x*TAM+1, y*TAM+1, TAM-2, TAM-2), 2, border_radius=4)
            elif casilla == '*':  # puerta rosada
                pygame.draw.rect(pantalla, (255, 180, 220), (x*TAM, y*TAM+MEDIO-2, TAM, 4))
    for c in comida:
        pygame.draw.circle(pantalla, (255, 220, 170), pixel(c), 2)
    for c in bolas:
        pygame.draw.circle(pantalla, (255, 220, 170), pixel(c), 7)  # bola grande

    x, y = pacman
    angulo = math.atan2(mirada[1], mirada[0])
    boca = 0.12 + 0.48 * abs(math.sin(pygame.time.get_ticks() / 95))
    vertices = [(x, y)]
    for i in range(31):
        a = angulo + boca + (2*math.pi - 2*boca)*i/30
        vertices.append((x + 9*math.cos(a), y + 9*math.sin(a)))
    pygame.draw.polygon(pantalla, (255, 230, 0), vertices)

    for f in fantasmas:
        x, y, d = f['x'], f['y'], f['dir']
        color = f['color']
        if f['asustado']:
            parpadea = poder < 2 * FPS and poder // 5 % 2 == 0  # avisa que se acaba
            color = (255, 255, 255) if parpadea else (30, 50, 230)
        pygame.draw.circle(pantalla, color, (x, y-1), 8)
        pygame.draw.rect(pantalla, color, (x-8, y-1, 16, 8))
        for i in range(3):
            pygame.draw.circle(pantalla, color, (x-5+i*5, y+7), 3)
        for ojo in [-3, 3]:
            pygame.draw.circle(pantalla, (255, 255, 255), (x+ojo, y-2), 3)
            pygame.draw.circle(pantalla, (20, 40, 120), (x+ojo+d[0], y-2+d[1]), 1)

    pantalla.blit(fuente.render('Puntos: ' + str(puntos), True, (255, 255, 255)), (15, ALTO+18))
    texto = fuente.render('Récord: ' + str(max(record, puntos)), True, (255, 255, 255))
    pantalla.blit(texto, texto.get_rect(midtop=(ANCHO//2, ALTO+18)))
    pantalla.blit(fuente.render('Vidas: ' + str(vidas), True, (255, 230, 0)), (ANCHO-100, ALTO+18))
    if estado != 'jugando':
        pygame.draw.rect(pantalla, (0, 0, 0), (0, ALTO//2-35, ANCHO, 70))
        texto = fuente.render(estado + ' - R para reiniciar', True, (255, 230, 0))
        pantalla.blit(texto, texto.get_rect(center=(ANCHO//2, ALTO//2)))
    pygame.display.flip()


def main():
    global record, deseada
    record = cargar_record()
    reiniciar()
    teclas = {pygame.K_LEFT: (-1, 0), pygame.K_RIGHT: (1, 0),
              pygame.K_UP: (0, -1), pygame.K_DOWN: (0, 1)}
    activo = True
    while activo:  # bucle principal
        for evento in pygame.event.get():
            if evento.type == pygame.QUIT:
                activo = False
            elif evento.type == pygame.KEYDOWN:
                if evento.key in teclas:
                    deseada = teclas[evento.key]
                elif evento.key == pygame.K_r:
                    guardar_puntos()  # guarda antes de reiniciar
                    reiniciar()
                elif evento.key == pygame.K_ESCAPE:
                    activo = False
        if estado == 'jugando':
            mover_pacman()
            mover_fantasmas()
            revisar_colision()
            actualizar_tiempo()
        dibujar()
        reloj.tick(FPS)
    guardar_puntos()  # guarda si cierras a mitad de partida
    pygame.quit()


if __name__ == '__main__':
    main()
