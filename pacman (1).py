import pygame
import random
import math

pygame.init()
TAM = 32
MAPA = [
    '###################',
    '#........#........#',
    '#.##.###.#.###.##.#',
    '#.................#',
    '#.##.#.#####.#.##.#',
    '#....#...#...#....#',
    '####.###.#.###.####',
    '#.................#',
    '#.##.###.#.###.##.#',
    '#....#.......#....#',
    '####.#.##.##.#.####',
    '#.................#',
    '#.##.###.#.###.##.#',
    '#........#........#',
    '###################'
]
ANCHO = len(MAPA[0]) * TAM
ALTO = len(MAPA) * TAM
pantalla = pygame.display.set_mode((ANCHO, ALTO + 60))
pygame.display.set_caption('Pac-Man')
reloj = pygame.time.Clock()
fuente = pygame.font.SysFont('arial', 23, bold=True)
DIRECCIONES = [(1, 0), (-1, 0), (0, 1), (0, -1)]


def reiniciar():
    global puntos, pacman, fantasmas, comida, vidas, estado, direccion, deseada
    puntos = 0
    vidas = 3
    estado = 'jugando'
    pacman = [48, 48]
    direccion = (0, 0)
    deseada = (0, 0)
    fantasmas = [[560, 432, (0, 0), (255, 65, 80)],
                 [48, 432, (0, 0), (255, 150, 220)],
                 [560, 48, (0, 0), (60, 220, 255)]]
    comida = set()
    for y in range(len(MAPA)):
        for x in range(len(MAPA[y])):
            if MAPA[y][x] == '.':
                comida.add((x, y))
    comida.discard((1, 1))


def libre(x, y, d):
    return MAPA[y // TAM + d[1]][x // TAM + d[0]] != '#'


def centro(x, y):
    return x % TAM == TAM // 2 and y % TAM == TAM // 2


def mover_pacman():
    global direccion, puntos
    x, y = pacman
    if centro(x, y):
        if libre(x, y, deseada):
            direccion = deseada
        if not libre(x, y, direccion):
            direccion = (0, 0)
    pacman[0] += direccion[0] * 4
    pacman[1] += direccion[1] * 4
    casilla = (pacman[0] // TAM, pacman[1] // TAM)
    if casilla in comida:
        comida.remove(casilla)
        puntos += 10


def mover_fantasmas():
    for f in fantasmas:
        if centro(f[0], f[1]):
            opciones = []
            for d in DIRECCIONES:
                if libre(f[0], f[1], d):
                    opciones.append(d)
            contrario = (-f[2][0], -f[2][1])
            if contrario in opciones and len(opciones) > 1:
                opciones.remove(contrario)
            f[2] = random.choice(opciones)
        f[0] += f[2][0] * 2
        f[1] += f[2][1] * 2


def revisar_colision():
    global vidas, estado, direccion, deseada
    for f in fantasmas:
        if math.hypot(pacman[0] - f[0], pacman[1] - f[1]) < 22:
            vidas -= 1
            pacman[:] = [48, 48]
            direccion = deseada = (0, 0)
            for fantasma, posicion in zip(fantasmas, [(560, 432), (48, 432), (560, 48)]):
                fantasma[0], fantasma[1] = posicion
                fantasma[2] = (0, 0)
            if vidas == 0:
                estado = 'Perdiste'
            break
    if not comida and vidas > 0:
        estado = 'Ganaste!'


def dibujar():
    pantalla.fill((0, 0, 0))
    for y, fila in enumerate(MAPA):
        for x, casilla in enumerate(fila):
            if casilla == '#':
                pygame.draw.rect(pantalla, (15, 30, 105), (x*TAM+1, y*TAM+1, TAM-2, TAM-2), border_radius=5)
                pygame.draw.rect(pantalla, (45, 90, 255), (x*TAM+1, y*TAM+1, TAM-2, TAM-2), 2, border_radius=5)
    for x, y in comida:
        pygame.draw.circle(pantalla, (255, 220, 170), (x*TAM+16, y*TAM+16), 3)

    x, y = pacman
    angulo = math.atan2(direccion[1], direccion[0])
    boca = 0.12 + 0.48 * abs(math.sin(pygame.time.get_ticks() / 95))
    vertices = [(x, y)]
    for i in range(41):
        a = angulo + boca + (2*math.pi - 2*boca)*i/40
        vertices.append((x+14*math.cos(a), y+14*math.sin(a)))
    pygame.draw.polygon(pantalla, (255, 230, 0), vertices)

    for x, y, d, color in fantasmas:
        pygame.draw.circle(pantalla, color, (x, y-2), 13)
        pygame.draw.rect(pantalla, color, (x-13, y-2, 26, 13))
        for i in range(3):
            pygame.draw.circle(pantalla, color, (x-9+i*9, y+10), 5)
        for ojo in [-5, 5]:
            pygame.draw.circle(pantalla, (255, 255, 255), (x+ojo, y-3), 5)
            pygame.draw.circle(pantalla, (20, 40, 120), (x+ojo+d[0]*2, y-3+d[1]*2), 2)

    pantalla.blit(fuente.render('Puntos: ' + str(puntos), True, (255, 255, 255)), (15, ALTO+17))
    pantalla.blit(fuente.render('Vidas: ' + str(vidas), True, (255, 230, 0)), (ANCHO-115, ALTO+17))
    if estado != 'jugando':
        pygame.draw.rect(pantalla, (0, 0, 0), (0, ALTO//2-40, ANCHO, 80))
        texto = fuente.render(estado + ' - R para reiniciar', True, (255, 230, 0))
        pantalla.blit(texto, texto.get_rect(center=(ANCHO//2, ALTO//2)))
    pygame.display.flip()


reiniciar()
activo = True
while activo:
    for evento in pygame.event.get():
        if evento.type == pygame.QUIT:
            activo = False
        elif evento.type == pygame.KEYDOWN:
            if evento.key == pygame.K_LEFT:
                deseada = (-1, 0)
            elif evento.key == pygame.K_RIGHT:
                deseada = (1, 0)
            elif evento.key == pygame.K_UP:
                deseada = (0, -1)
            elif evento.key == pygame.K_DOWN:
                deseada = (0, 1)
            elif evento.key == pygame.K_r:
                reiniciar()
            elif evento.key == pygame.K_ESCAPE:
                activo = False
    if estado == 'jugando':
        mover_pacman()
        mover_fantasmas()
        revisar_colision()
    dibujar()
    reloj.tick(30)

pygame.quit()
