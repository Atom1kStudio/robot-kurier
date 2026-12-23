# -*- coding: utf-8 -*-
import pygame, math, random, os, json, io, struct, wave
from datetime import date

# SDL не должен превращать касания в дублирующие клики мыши
os.environ.setdefault('SDL_TOUCH_MOUSE_EVENTS', '0')

pygame.init()
# Включаем системный текстовый ввод (виртуальная клавиатура на Android)
if hasattr(pygame.key, 'start_text_input'):
    pygame.key.start_text_input()

# ---------- НАСТРОЙКИ ----------
W, H = 720, 1280
FPS = 60

PLAYER_SPEED  = 280.0
MAGNET_RADIUS = 130.0
BATTERY_MAX   = 100.0
BATTERY_DRAIN = 0.85
CORES_NEEDED  = 5
ENEMY_EVERY   = 11.0
JOY_RADIUS    = 110.0
MAX_LEVEL     = 1000
CORE_TARGET_CAP = 60      # выше не растёт, иначе уровень 1000 нельзя пройти

GAME_VERSION = "1.0"
FOOTER_TEXT = "© 2026 Atom1ks studio"

DASH_SPEED   = 3.4
DASH_TIME    = 0.18
DASH_CD      = 0.5
INVULN_TIME  = 0.45

PLAYER_HP    = 3
FIRE_CD      = 0.32
BULLET_SPEED = 560.0
AIM_RANGE    = 720.0
MAG_SIZE     = 6          # патронов в магазине
RELOAD_TIME  = 1.6        # секунд на перезарядку

WEAPONS = {
    'basic':  {'name': 'БАЗОВЫЙ',  'desc': 'одиночные выстрелы',
               'price': 0,    'cd': 1.0,  'shots': 1, 'pierce': False},
    'rapid':  {'name': 'СКОРОСТРЕЛ', 'desc': 'стреляет почти вдвое чаще',
               'price': 300,  'cd': 0.55, 'shots': 1, 'pierce': False},
    'duplet': {'name': 'ДУПЛЕТ',   'desc': 'две пули веером за выстрел',
               'price': 800,  'cd': 0.75, 'shots': 2, 'pierce': False},
    'triplet':{'name': 'ТРИПЛЕТ',  'desc': 'три пули веером за выстрел',
               'price': 1800, 'cd': 0.9,  'shots': 3, 'pierce': False},
    'laser':  {'name': 'ЛАЗЕР',    'desc': 'пробивает врагов насквозь',
               'price': 3000, 'cd': 0.7,  'shots': 1, 'pierce': True},
}
SKINS = {
    'cyan':   {'name': 'КЛАССИКА', 'price': 0,
               'body': (80, 220, 255),   'accent': (240, 240, 255)},
    'gold':   {'name': 'ЗОЛОТОЙ',  'price': 150,
               'body': (255, 210, 60),   'accent': (255, 250, 200)},
    'green':  {'name': 'ТОКСИК',   'price': 250,
               'body': (90, 230, 140),   'accent': (220, 255, 230)},
    'purple': {'name': 'НЕОН',     'price': 400,
               'body': (190, 110, 255),  'accent': (245, 220, 255)},
    'pink':   {'name': 'РОЗА',     'price': 600,
               'body': (255, 110, 180),  'accent': (255, 220, 235)},
}

# ---------- БОССЫ ----------
BOSSES = {
    'mini':  {'name': 'МИНИ-БОСС',       'r': 38, 'speed': 110,
              'shoot_cd': 1.6, 'burst': 0,  'coins': 40,   'score': 400,
              'color': (255, 150, 40)},
    'boss':  {'name': 'БОСС',            'r': 52, 'speed': 88,
              'shoot_cd': 1.2, 'burst': 6,  'coins': 120,  'score': 1200,
              'color': (190, 110, 255)},
    'mega':  {'name': 'МЕГА-БОСС',       'r': 68, 'speed': 96,
              'shoot_cd': 0.95, 'burst': 10, 'coins': 400, 'score': 5000,
              'color': (255, 80, 80)},
    'final': {'name': 'СУПЕР ПУПЕР БОСС','r': 86, 'speed': 108,
              'shoot_cd': 0.8, 'burst': 12, 'coins': 2500, 'score': 30000,
              'color': (240, 240, 255)},
}

def boss_kind(level):
    if level >= MAX_LEVEL: return 'final'
    if level % 50 == 0:    return 'mega'
    if level % 10 == 0:    return 'boss'
    if level % 5 == 0:     return 'mini'
    return None

def boss_hp(kind, level):
    if kind == 'mini':  return int(12 + level * 0.6)
    if kind == 'boss':  return int(26 + level * 1.2)
    if kind == 'mega':  return int(70 + level * 2.5)
    return 450

def core_target_for(level):
    return min(CORES_NEEDED + (level - 1) * 5, CORE_TARGET_CAP)

# ---------- ГЕОМЕТРИЯ ЭКРАНА ----------
# ---------- ПЕРСОНАЖИ, ИНСТРУКТОР И СЮЖЕТ ----------
CHARS = {
    'borg':  {'name': 'БОРГ',            'color': (80, 220, 255)},
    'maya':  {'name': 'МАЙЯ',            'color': (255, 150, 40)},
    'grom':  {'name': 'ГРОМ',            'color': (255, 80, 80)},
    'echo':  {'name': 'ЭХО',             'color': (190, 110, 255)},
    'king':  {'name': 'СТАЛЬНОЙ КОРОЛЬ', 'color': (240, 240, 255)},
}

STORY = {
    1: [
        ('borg', "Приём, {N}! Я БОРГ, инструктор станции. Ты наш новый робот-курьер, и увольнять тебя рано, так что слушай внимательно."),
        ('borg', "Задача простая: собираешь энергоядра, тащишь на базу, получаешь монеты и апгрейды. На телефоне джойстик слева, кнопки справа."),
        ('borg', "МАГНИТ притягивает ядра, если они рядом. Держи его, когда летишь мимо россыпи."),
        ('borg', "РЫВОК — резкий рывок и миг неуязвимости. Им же можно таранить врагов. Заряд занимает полсекунды."),
        ('borg', "ОГОНЬ — пушка. Она сама целится в ближайшего дрона. Жми смело, только помни: батарея одна на всё."),
        ('borg', "Ну всё, {N}. Ядра уже в пути. За работу!"),
    ],
    2: [('borg', "День второй, {N}. Слушай новость: ремонтные дроны с соседних башен сошли с ума и воюют против курьеров. Не знаю, кто их перепрошил, но стрелять они умеют.")],
    3: [('borg', "Сегодня работаем на пределе. Помни: сдавай ядра порциями, не жадничай — чем больше несёшь, тем дольше ты под огнём.")],
    4: [('maya', "{N}, это МАЙЯ, инженер с ремонтной платформы! На башни-накопители напали — дроны сбивают наши ядра прямо из воздуха. Вот почему в поле так пусто.")],
    5: [('borg', "Тревожная сводка, {N}: за рассыпанными ядрами следит ВЕСТНИК Короля. Сдашь все ядра на этом уровне — он придёт за тобой.")],
    6: [('maya', "Мини-боссов будем видеть каждые пять уровней. Я передала БОРГУ чертежи апгрейдов — после каждого уровня выбирай один из четырёх.")],
    7: [('grom', "Я ГРОМ, бывший дрон-охранник. Я не с ними, {N}. Я видел, кто командует этой жестью, — и это хуже, чем ты думаешь.")],
    8: [('borg', "Гром тебе и врал, и не врал одновременно. Пока он врёт меньше, чем местные дроны, — лети рядом с ним.")],
    10: [('borg', "Чую тяжёлый сигнал, {N}: кто-то большой идёт за нашими ядрами. Каждые десять уровней такие будут — держи пушку наготове.")],
    12: [('grom', "Их штаб — Обломки, старый городской квартал. Там сидит СТАЛЬНОЙ КОРОЛЬ. До него тысяча уровней пути. Ты дойдёшь, {N}.")],
    15: [('maya', "Загляни в магазин, {N}! Монеты капают за каждое ядро, а я спаяла пару огнестрельных штук, которые стыдно продавать даром.")],
    20: [('echo', "...{N}... я слышу город под пеплом... я ЭХО, память старой станции... ваши башни всё ещё поют...")],
    25: [('borg', "ЭХО — ИИ старой станции. Он помнит, кем дроны были до падения. Иногда отвечает, чаще молчит. Не навязывайся.")],
    30: [('grom', "Король собирает армию. Я считал: к сотому уровню у него будет не меньше сотни боссов. Магазин существует не просто так.")],
    40: [('maya', "Каждое ядро, что ты сдаёшь, — из-под носа Короля. Он это заметил. МЕГА-БОССЫ на пятидесятых уровнях — его ответ.")],
    49: [('borg', "Сводка, {N}: впереди первый МЕГА-БОСС. Толстая шкура, круговой залп. Держись края и врывайся сразу после вспышки.")],
    51: [('maya', "Ты жив?! Я уже собиралась продавать твою память на аукционе. Шучу. Почти.")],
    75: [('echo', "Три башни молчат... две — наши. Стекло и сталь помнят курьеров, {N}.")],
    100: [('borg', "Сотня, {N}! Старые курьеры до сотни не доезжали. Я гордился бы тобой, если бы умел гордиться.")],
    150: [('grom', "Я видел Короля вблизи. Знаешь что? Он не всегда был врагом. Когда-то он тоже возил ядра.")],
    200: [('echo', "Память возвращается... город назывался СТЕЛОПОЛИС. Падение началось с одного ядра, которое никто не доставил.")],
    250: [('maya', "Гром передал коды шлюзов Обломков. До тысячи далеко, но каждый уровень приближает этот день.")],
    300: [('borg', "Три сотни, {N}. Обломки уже видны с базы ночью — белый силуэт среди руин.")],
    400: [('echo', "Король знает, что ты идёшь. Он ставит ловушки на излюбленных курьерами уровнях.")],
    500: [('grom', "Половина пути, {N}. И половина шансов, что тебе крышка... но я на тебя поставил свои шестерни.")],
    600: [('maya', "Спаяла тебе последнее, что было в мастерской. Держи крепче: больше делать не из чего.")],
    700: [('echo', "Башни снова поют. Они говорят: спасибо, курьер.")],
    800: [('borg', "Восемь сотен. Я, металл и провода, не должен был в это верить... но верю, {N}. Дойдёшь.")],
    900: [('echo', "Врата Обломков открываются на тысяче. За ними — Король. За тобой — прошлое города.")],
    950: [('grom', "Последний патруль разбит. Дорога свободна, {N}. Дальше — только ты и он.")],
    999: [('borg', "Завтра — Обломки. Ложись на зарядку, {N}. Хотя ты и так не спал все эти девятьсот девяносто девять уровней.")],
    1000: [('echo', "Врата открыты. Всё решится сегодня, {N}. Я подключаюсь к башням — держи мою частоту.")],
}

BOSS_LINES = {
    'mini': ('borg', "Мини-босс! Разведчик Короля. Мелкий, шустрый, стреляет редко — расстреляй или тарань."),
    'boss': ('borg', "БОСС! Стреляет веером — ищи зазор в залпе и уходи рывком."),
    'mega': ('maya', "МЕГА-БОСС! Десять пуль по кругу разом. Держись по краю, врывайся сразу после залпа!"),
    'final': ('king', "Значит, это ты — курьер, который крал мою империю по одному ядру. Я — СТАЛЬНОЙ КОРОЛЬ. Умри красиво, железка."),
}

BOSS_DONE = {
    'mini': ('borg', "Вестник уничтожен. Король это заметит, {N}. Держись."),
    'boss': ('maya', "Ты свалил полноценного босса! Я аж уронила паяльник."),
    'mega': ('grom', "Таких я видел только в охране Короля. Теперь их на одну меньше."),
}


def wrap_text(text, font, maxw):
    words = text.split(' ')
    out, cur = [], ''
    for w in words:
        t = (cur + ' ' + w).strip()
        if font.size(t)[0] <= maxw:
            cur = t
        else:
            if cur:
                out.append(cur)
            cur = w
    if cur:
        out.append(cur)
    return [font.render(l, True, WHITE) for l in out]


def draw_avatar(s, key, center):
    c = pygame.Vector2(center)
    body = CHARS[key]['color']
    if key == 'borg':
        pygame.draw.rect(s, (60, 70, 90), (c.x - 34, c.y - 26, 68, 56),
                         border_radius=10)
        pygame.draw.rect(s, body, (c.x - 34, c.y - 26, 68, 56), 3,
                         border_radius=10)
        pygame.draw.line(s, body, (c.x, c.y - 26), (c.x, c.y - 44), 3)
        pygame.draw.circle(s, body, (c.x, c.y - 48), 5)
        for dx in (-14, 14):
            pygame.draw.circle(s, (20, 30, 40), (c.x + dx, c.y - 4), 8)
            pygame.draw.circle(s, (120, 255, 200), (c.x + dx, c.y - 4), 4)
        pygame.draw.line(s, (20, 30, 40), (c.x - 12, c.y + 14),
                         (c.x + 12, c.y + 14), 3)
    elif key == 'maya':
        pygame.draw.circle(s, (90, 60, 40), c, 30)
        pygame.draw.circle(s, body, c, 30, 3)
        pygame.draw.rect(s, (40, 60, 90), (c.x - 22, c.y - 12, 44, 14),
                         border_radius=6)
        pygame.draw.circle(s, (150, 220, 255), (c.x, c.y - 5), 8)
        pygame.draw.rect(s, (90, 60, 40), (c.x - 34, c.y + 8, 68, 10),
                         border_radius=4)
    elif key == 'grom':
        pts = [c + pygame.Vector2(math.cos(a), math.sin(a)) * 30
               for a in (0.0, 2.1, 4.2)]
        pts[1] += pygame.Vector2(0, -14)
        pygame.draw.polygon(s, (60, 20, 25), pts)
        pygame.draw.polygon(s, body, pts, 3)
        pygame.draw.circle(s, (255, 240, 120), c + pygame.Vector2(0, -6), 7)
        pygame.draw.line(s, (120, 120, 140), (c.x + 8, c.y + 16),
                         (c.x + 20, c.y + 26), 3)
    elif key == 'echo':
        for r in (30, 22, 14):
            pygame.draw.circle(s, body, c, r, 2)
        pygame.draw.circle(s, (240, 220, 255), c, 6)
    else:
        pygame.draw.rect(s, (60, 60, 75), (c.x - 30, c.y - 18, 60, 38),
                         border_radius=6)
        pygame.draw.polygon(s, body,
                            [(c.x - 30, c.y - 18), (c.x - 15, c.y - 34),
                             (c.x, c.y - 16), (c.x + 15, c.y - 34),
                             (c.x + 30, c.y - 18)])
        for dx in (-14, 0, 14):
            pygame.draw.circle(s, (255, 60, 60), (c.x + dx, c.y + 2), 4)


def draw_dialogue(s, g):
    ch, text = g.dlg[0]
    overlay = pygame.Surface((W, H), pygame.SRCALPHA)
    overlay.fill((0, 0, 10, 110))
    s.blit(overlay, (0, 0))
    ph = 330
    pr = pygame.Rect(30, H - ph - 30, W - 60, ph)
    pygame.draw.rect(s, (24, 26, 48), pr, border_radius=18)
    pygame.draw.rect(s, CHARS[ch]['color'], pr, 4, border_radius=18)
    draw_avatar(s, ch, (pr.x + 62, pr.y + 66))
    nm = FONT.render(CHARS[ch]['name'], True, CHARS[ch]['color'])
    s.blit(nm, (pr.x + 130, pr.y + 16))
    y = pr.y + 60
    for ln in wrap_text(text, FONT_XS, pr.width - 160):
        s.blit(ln, (pr.x + 130, y))
        y += 30
    if int(pygame.time.get_ticks() / 400) % 2 == 0:
        nx = FONT_S.render("ДАЛЕЕ >", True, YELLOW)
        s.blit(nx, nx.get_rect(bottomright=(pr.right - 16, pr.bottom - 12)))
    if len(g.dlg) > 1:
        cnt = FONT_S.render(f"осталось: {len(g.dlg) - 1}", True, GREY)
        s.blit(cnt, cnt.get_rect(topright=(pr.right - 14, pr.y + 12)))


BASE_RECT    = pygame.Rect(W // 2 - 75, H // 2 - 75, 150, 150)
DELIVER_RECT = BASE_RECT.inflate(50, 100)
MAGNET_BTN   = pygame.Vector2(W - 110, H - 160)
MAGNET_BTN_R = 72
DASH_BTN     = pygame.Vector2(W - 255, H - 105)
DASH_BTN_R   = 54
FIRE_BTN     = pygame.Vector2(W - 120, H - 330)
FIRE_BTN_R   = 62

# Платформа: на Android управление сенсорное, на ПК - клавиатура
IS_ANDROID = bool(os.environ.get('ANDROID_ARGUMENT')
                  or os.environ.get('ANDROID_PRIVATE'))

info = pygame.display.Info()
K = min((info.current_w - 24) / W, (info.current_h - 80) / H, 1.0)
K = max(K, 0.3)
try:
    WIN = pygame.display.set_mode((int(W * K), int(H * K)), pygame.RESIZABLE)
except Exception:
    WIN = pygame.display.set_mode((int(W * K), int(H * K)))
SURF = pygame.Surface((W, H))
pygame.display.set_caption("Робот-курьер 1.0")
CLOCK = pygame.time.Clock()

FONT   = pygame.font.Font(None, 44)
FONT_S = pygame.font.Font(None, 32)
FONT_BIG = pygame.font.Font(None, 72)
FONT_XS = pygame.font.Font(None, 28)

WHITE  = (240, 240, 255)
YELLOW = (255, 210, 60)
CYAN   = (80, 220, 255)
RED    = (255, 80, 80)
GREEN  = (90, 230, 140)
PURPLE = (190, 110, 255)
ORANGE = (255, 150, 40)
BLUE   = (70, 110, 220)
GREY   = (120, 120, 150)
DARK   = (16, 14, 38)

# ---------- ЗВУК ----------
try:
    import numpy as np
    MIXER_OK = False
    for cfg in ((22050, -16, 1, 512), (22050, -16, 2, 512),
                (44100, -16, 2, 1024), (None,)):
        try:
            if cfg[0]:
                pygame.mixer.init(*cfg)
            else:
                pygame.mixer.init()
            MIXER_OK = True
            break
        except Exception:
            continue
    if MIXER_OK:
        pygame.mixer.set_num_channels(24)
except Exception:
    MIXER_OK = False

def make_tone(f0, f1, dur, vol=0.35):
    if not MIXER_OK:
        return None
    try:
        mi = pygame.mixer.get_init()
        sr = mi[0] if mi else 22050
        n = int(sr * dur)
        t = np.arange(n) / sr
        f = np.linspace(f0, f1, n)
        wave = np.sin(2 * np.pi * np.cumsum(f) / sr)
        env = np.minimum(1, np.linspace(0, 1, n) * 8) * np.linspace(1, 0, n) ** 2
        arr = (wave * env * vol * 32767).astype(np.int16)
        return pygame.mixer.Sound(array=arr)
    except Exception:
        return None

SND = {
    'pickup':  make_tone(880, 1400, 0.09),
    'deliver': make_tone(523, 1046, 0.25),
    'dash':    make_tone(320, 110, 0.16),
    'kill':    make_tone(220, 70, 0.18),
    'battery': make_tone(660, 990, 0.12),
    'levelup': make_tone(523, 1568, 0.35),
    'over':    make_tone(400, 90, 0.6),
    'shoot':   make_tone(1300, 500, 0.07, 0.22),
    'hit':     make_tone(300, 120, 0.22),
    'coin':    make_tone(990, 1480, 0.1),
    'buy':     make_tone(700, 1200, 0.2),
    'boss':    make_tone(180, 60, 0.7, 0.4),
    'win':     make_tone(523, 2093, 0.9, 0.4),
    'click':   make_tone(620, 880, 0.06, 0.25),
    'open':    make_tone(400, 900, 0.14, 0.25),
    'dlg':     make_tone(760, 620, 0.07, 0.2),
    'spawn':   make_tone(300, 700, 0.12, 0.18),
    'ehit':    make_tone(950, 500, 0.05, 0.16),
    'eshoot':  make_tone(480, 260, 0.09, 0.12),
    'deny':    make_tone(260, 180, 0.2, 0.25),
    'reload':  make_tone(420, 180, 0.3, 0.2),
    'ready':   make_tone(600, 1400, 0.14, 0.25),
}

SOUND_ON = True

def play(name):
    if MIXER_OK and SOUND_ON and SND.get(name):
        try:
            SND[name].play()
        except Exception:
            pass

# ---------- ФОНОВАЯ МУЗЫКА ----------
def _note_freq(m):
    return 440.0 * 2 ** ((m - 69) / 12.0)

def _blip(freq, dur, sr, vol, kind):
    n = int(sr * dur)
    t = np.arange(n) / sr
    ph = 2 * np.pi * freq * t
    if kind == 'square':
        w = np.sign(np.sin(ph)) * 0.45
    else:
        w = np.sin(ph) + 0.2 * np.sin(2 * ph)
    env = np.minimum(1.0, np.arange(n) / max(1, sr * 0.012)) * \
          np.exp(-np.arange(n) / (sr * dur * 0.75))
    return w * env * vol

def _wav_bytes(arr, sr):
    buf = io.BytesIO()
    w = wave.open(buf, 'wb')
    w.setnchannels(1)
    w.setsampwidth(2)
    w.setframerate(sr)
    w.writeframes(arr.tobytes())
    w.close()
    return buf.getvalue()

def make_track(kind):
    '''Генерирует 8-тактовый луп: бас + арпеджио + бочка.'''
    if not MIXER_OK:
        return False
    try:
        mi = pygame.mixer.get_init()
        sr = mi[0] if mi else 22050
        bpm = 88 if kind == 'menu' else 128
        step = 60.0 / bpm / 2.0          # восьмая нота
        n_steps = 32
        total = int(sr * step * n_steps) + sr // 2
        buf = np.zeros(total)
        if kind == 'menu':
            prog = [[57, 60, 64], [53, 57, 60], [48, 52, 55], [55, 59, 62]]
        else:
            prog = [[45, 48, 52], [45, 48, 52], [41, 45, 48], [43, 47, 50]]
        for s in range(n_steps):
            chord = prog[(s // 8) % 4]
            t0 = int(s * step * sr)
            if s % 2 == 0:
                seg = _blip(_note_freq(chord[0] - 24), step * 1.9, sr,
                            0.40 if kind == 'menu' else 0.5, 'sine')
                e = min(t0 + len(seg), total)
                buf[t0:e] += seg[:e - t0]
            arp = chord[(s * 3) % 3] + (12 if s % 4 == 2 else 0)
            seg = _blip(_note_freq(arp), step * 0.85, sr, 0.16, 'square')
            e = min(t0 + len(seg), total)
            buf[t0:e] += seg[:e - t0]
            if kind != 'menu' and s % 4 == 0:
                n = int(0.09 * sr)
                t = np.arange(n) / sr
                f = 120 * np.exp(-t * 30) + 40
                th = np.sin(2 * np.pi * np.cumsum(f) / sr) * np.exp(-t * 24) * 0.5
                e = min(t0 + n, total)
                buf[t0:e] += th[:e - t0]
        buf = np.clip(buf, -0.9, 0.9)
        data = _wav_bytes((buf * 32767).astype(np.int16), sr)
        return data
    except Exception:
        return None

TRACKS = {}
def ensure_tracks():
    for kind in ('menu', 'battle'):
        if kind not in TRACKS:
            TRACKS[kind] = make_track(kind)

def set_music(kind, vol):
    if not MIXER_OK:
        return
    try:
        ensure_tracks()
        data = TRACKS.get(kind)
        if not data:
            return
        pygame.mixer.music.load(io.BytesIO(data))
        pygame.mixer.music.set_volume(vol if SOUND_ON else 0.0)
        pygame.mixer.music.play(loops=-1)
    except Exception:
        pass

def music_off():
    if MIXER_OK:
        try:
            pygame.mixer.music.stop()
        except Exception:
            pass

STARS = [(random.randint(0, W), random.randint(0, H), random.randint(1, 3),
          random.random() * 6.28) for _ in range(120)]

# Фон со звёздами рисуем один раз и просто копируем (экономия FPS)
BG_STARS = pygame.Surface((W, H))
BG_STARS.fill(DARK)
for _x, _y, _r, _ph in STARS:
    pygame.draw.circle(BG_STARS, (60, 60, 105), (_x, _y), _r)

# ---------- ИКОНКА ----------
def make_icon():
    s = pygame.Surface((64, 64), pygame.SRCALPHA)
    s.fill(DARK)
    for ang in (30, -30):
        orb = pygame.Surface((64, 64), pygame.SRCALPHA)
        r = pygame.Rect(5, 22, 54, 20)
        pygame.draw.ellipse(orb, CYAN, r, 2)
        orb = pygame.transform.rotate(orb, ang)
        s.blit(orb, (0, 0))
    pygame.draw.circle(s, CYAN, (32, 32), 13, 2)
    pygame.draw.polygon(s, YELLOW, [(28, 16), (38, 30), (33, 30),
                                    (37, 48), (26, 34), (31, 34)])
    return s

ICON = make_icon()
pygame.display.set_icon(ICON)

def save_icon_files():
    """Пишет icon.png и icon.ico рядом с игрой — для ярлыка на рабочем столе."""
    try:
        base = os.path.dirname(os.path.abspath(__file__))
        png = io.BytesIO()
        pygame.image.save(ICON, png, "icon.png")
        data = png.getvalue()
        with open(os.path.join(base, "icon.png"), "wb") as f:
            f.write(data)
        ico = (struct.pack('<HHH', 0, 1, 1)
               + struct.pack('<BBBBHHII', 64, 64, 0, 0, 1, 32, len(data), 22)
               + data)
        with open(os.path.join(base, "icon.ico"), "wb") as f:
            f.write(ico)
    except Exception:
        pass

save_icon_files()

# ---------- СОХРАНЕНИЯ ----------
def _save_dir():
    d = os.environ.get('ANDROID_PRIVATE')
    if d:
        return d
    appdata = os.environ.get('APPDATA') or os.environ.get('XDG_DATA_HOME')
    if appdata:
        p = os.path.join(appdata, "RobotKurier")
        try:
            os.makedirs(p, exist_ok=True)
            return p
        except Exception:
            pass
    return os.path.dirname(os.path.abspath(__file__))

SAVE_PATH   = os.path.join(_save_dir(), "save.json")
LEGACY_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "save.json")

def fresh_profile():
    return {'coins': 0, 'best': 0, 'last_daily': '', 'daily_today': False,
            'weapons': ['basic'], 'skins': ['cyan'],
            'weapon': 'basic', 'skin': 'cyan', 'kills': 0,
            'max_level': 1, 'mid': None, 'name': None, 'seen': [],
            'sound': True}

def load_save():
    for path in (SAVE_PATH, LEGACY_PATH):
        try:
            with open(path, encoding='utf-8') as f:
                d = json.load(f)
            if isinstance(d, dict):
                d.setdefault('max_level', max(1, int(d.get('level', 1))))
                d.setdefault('mid', None)
                d.setdefault('name', None)
                if not isinstance(d.get('seen'), list):
                    d['seen'] = []
                d.setdefault('sound', True)
                return d
        except Exception:
            pass
    return None

def write_save(d):
    try:
        with open(SAVE_PATH, "w", encoding='utf-8') as f:
            json.dump(d, f, ensure_ascii=False)
    except Exception:
        pass

BEST = int((load_save() or fresh_profile()).get('best', 0))


class Particle:
    __slots__ = ('p', 'v', 'color', 'life', 'max_life', 'r')
    def __init__(self, pos, vel, color, life, r=3):
        self.p = pygame.Vector2(pos)
        self.v = pygame.Vector2(vel)
        self.color = color
        self.life = self.max_life = life
        self.r = r

    def update(self, dt):
        self.p += self.v * dt
        self.v *= 0.92
        self.life -= dt
        return self.life > 0

    def draw(self, s):
        a = max(self.life / self.max_life, 0.0)
        r = max(int(self.r * a), 1)
        pygame.draw.circle(s, self.color, self.p, r)


class FloatText:
    __slots__ = ('p', 'text', 'color', 'life', 'surf', 'size')
    def __init__(self, pos, text, color, size=44):
        self.p = pygame.Vector2(pos)
        self.text = text
        self.color = color
        self.life = 1.0
        self.size = size
        try:
            self.surf = pygame.font.Font(None, size).render(text, True, color)
        except Exception:
            self.surf = None

    def update(self, dt):
        self.p.y -= 40 * dt
        self.life -= dt
        return self.life > 0

    def draw(self, s):
        if self.surf:
            surf = self.surf
            surf.set_alpha(int(max(self.life, 0) * 255))
            s.blit(surf, surf.get_rect(center=self.p))


class Game:
    def __init__(self, save=None, fresh=False, start_level=None,
                 resume_mid=False):
        self.P = save or fresh_profile()
        self.name = str(self.P.get('name') or 'КУРЬЕР')
        self.dlg = []
        self.dlg_btn_rect = pygame.Rect(W - 250, H - 80, 210, 60)
        self.level = 1
        self.speed = PLAYER_SPEED
        self.magnet_r = MAGNET_RADIUS
        self.battery_max = BATTERY_MAX
        self.fire_mult = float(self.P.get('fire_mult', 1.0))
        self.score = 0
        self.total_delivered = int(self.P.get('total_delivered', 0))
        self.kills = int(self.P.get('kills', 0))
        self.best = int(self.P.get('best', 0))
        self.state = 'play'        # play | boss | upgrade | over | win
        self.touches = {}
        self.joy = {}
        self.mag_ids = set()
        self.dash_ids = set()
        self.fire_ids = set()
        self.upg_rects = [pygame.Rect(60, 330 + i * 180, W - 120, 140)
                          for i in range(4)]
        self.pending_save = False
        self.over_saved = False
        self.want_menu = False
        self.menu_rect = pygame.Rect(16, 130, 118, 48)

        self.coins = int(self.P.get('coins', 0))
        self.daily_mult = 2 if self.P.get('daily_today') else 1
        self.weapon = self.P.get('weapon', 'basic')
        if self.weapon not in WEAPONS:
            self.weapon = 'basic'
        sk = self.P.get('skin', 'cyan')
        if sk not in SKINS:
            sk = 'cyan'
        self.skin = sk
        self.skin_body = SKINS[sk]['body']
        self.skin_accent = SKINS[sk]['accent']
        self.trail_col = tuple(min(255, int(c * 0.9)) for c in self.skin_body)

        if not fresh:
            try:
                self.level = int(self.P.get('level', 1))
                self.speed = float(self.P.get('speed', PLAYER_SPEED))
                self.magnet_r = float(self.P.get('magnet_r', MAGNET_RADIUS))
                self.battery_max = float(self.P.get('battery_max', BATTERY_MAX))
                self.fire_mult = float(self.P.get('fire_mult', 1.0))
                self.score = int(self.P.get('score', 0))
                self.total_delivered = int(self.P.get('total_delivered', 0))
                self.kills = int(self.P.get('kills', 0))
            except Exception:
                pass
        if start_level is not None:
            self.level = int(start_level)
            self.score = 0

        self.particles = []
        self.texts = []
        self.shake = 0.0
        self.trail = []

        self.dash_cd = 0.0
        self.dash_time = 0.0
        self.invuln = 1.0

        self.hp = PLAYER_HP
        self.fire_cd = 0.0
        self.ammo = MAG_SIZE
        self.reloading = 0.0
        self.bullets = []
        self.ebullets = []
        self.aim = None
        self.aim_t = 0.0

        self.combo = 1
        self.combo_timer = 0.0

        self.boss = None
        self.over_reason = ""
        self.reset_level()

        # продолжение с середины уровня
        m = self.P.get('mid') if resume_mid else None
        if isinstance(m, dict):
            self.delivered = max(0, int(m.get('delivered', 0)))
            self.core_spawned = max(self.delivered, int(m.get('spawned',
                                                              self.delivered)))
            self.battery = max(self.battery, float(m.get('battery', 0)))
            for _ in range(max(0, self.core_spawned - self.delivered)):
                self.cores.append(self.free_spot())
        self.queue_story()

    # ---------- уровень ----------
    def reset_level(self):
        self.pos = pygame.Vector2(W / 2, H - 200)
        self.battery = self.battery_max
        self.carried = 0
        self.delivered = 0
        self.hp = PLAYER_HP
        self.ammo = MAG_SIZE
        self.reloading = 0.0
        self.enemies = []
        self.enemy_timer = 3.0
        self.battery_timer = 10.0
        self.batteries = []
        self.invuln = 1.0
        self.bullets = []
        self.ebullets = []
        self.cores = []
        self.rings = []
        self.boss = None
        self.core_target = core_target_for(self.level)
        self.core_spawned = 0
        self.core_spawn_timer = 3.0
        self.texts.append(FloatText((W / 2, H / 2 + 160),
                                    f"УРОВЕНЬ {self.level}", YELLOW, 64))

    # ---------- инструктор и диалоги ----------
    def say(self, ch, text):
        self.dlg.append((ch, text))

    def dlg_advance(self):
        if self.dlg:
            self.dlg.pop(0)
            play('dlg')

    def queue_story(self):
        seen = self.P.setdefault('seen', [])
        for lvl in sorted(STORY):
            if lvl != self.level:
                continue
            key = 'l%d' % lvl
            if key in seen:
                continue
            seen.append(key)
            for ch, txt in STORY[lvl]:
                self.say(ch, txt.format(N=self.name))

    def free_spot(self):
        while True:
            p = pygame.Vector2(random.randint(60, W - 60),
                               random.randint(180, H - 120))
            if not DELIVER_RECT.collidepoint(p) and p.distance_to(self.pos) > 150:
                return p

    def spawn_core(self):
        p = self.free_spot()
        self.cores.append(p)
        self.core_spawned += 1
        self.rings.append([pygame.Vector2(p), 0.6])
        self.add_burst(p, YELLOW, 8, 130, 2)
        play('spawn')

    def edge_spot(self):
        p = pygame.Vector2(W / 2, H / 2)
        for _ in range(20):
            side = random.randint(0, 3)
            if side == 0:   p = pygame.Vector2(random.randint(40, W - 40), 30)
            elif side == 1: p = pygame.Vector2(random.randint(40, W - 40), H - 40)
            elif side == 2: p = pygame.Vector2(40, random.randint(180, H - 40))
            else:           p = pygame.Vector2(W - 40, random.randint(180, H - 40))
            if p.distance_to(self.pos) > 350 and p.distance_to(BASE_RECT.center) > 320:
                return p
        return p

    def spawn_enemy(self):
        kind = 'chaser'
        if self.level >= 2 and random.random() < min(0.25 + 0.1 * self.level, 0.6):
            kind = 'spinner'
        p = self.edge_spot()
        if kind == 'chaser':
            hp = 2 + (1 if self.level >= 5 else 0)
            st = 2.0
            self.enemies.append([pygame.Vector2(p), pygame.Vector2(0, 0),
                                 'chaser', 0.0, hp, st])
        else:
            ang = random.uniform(0, 6.28)
            v = pygame.Vector2(math.cos(ang), math.sin(ang)) * (170 + 14 * self.level)
            hp = 3 + self.level // 3
            self.enemies.append([pygame.Vector2(p), v, 'spinner',
                                 random.uniform(0, 6.28), hp, 0.0])

    def add_burst(self, pos, color, n=12, spd=180, r=3):
        if len(self.particles) > 400:
            return
        for _ in range(n):
            a = random.uniform(0, 6.28)
            v = pygame.Vector2(math.cos(a), math.sin(a)) * random.uniform(0.3, 1.0) * spd
            self.particles.append(Particle(pos, v, color,
                                           random.uniform(0.3, 0.7), r))

    # ---------- ввод ----------
    def pointer_down(self, pid, pos):
        if self.menu_rect.collidepoint(pos):
            self.want_menu = True
            return
        self.touches[pid] = pos
        if pos.x < W / 2 and pos.y > H * 0.35:
            self.joy[pid] = [pygame.Vector2(pos), pygame.Vector2(pos)]
        elif (IS_ANDROID
              and pos.distance_to(MAGNET_BTN) < MAGNET_BTN_R + 25):
            self.mag_ids.add(pid)
        elif (IS_ANDROID
              and pos.distance_to(DASH_BTN) < DASH_BTN_R + 20):
            self.dash_ids.add(pid)
            self.try_dash()
        elif (IS_ANDROID
              and pos.distance_to(FIRE_BTN) < FIRE_BTN_R + 25):
            self.fire_ids.add(pid)

    def pointer_move(self, pid, pos):
        self.touches[pid] = pos
        if pid in self.joy:
            self.joy[pid][1] = pygame.Vector2(pos)

    def pointer_up(self, pid):
        self.touches.pop(pid, None)
        self.joy.pop(pid, None)
        self.mag_ids.discard(pid)
        self.dash_ids.discard(pid)
        self.fire_ids.discard(pid)

    def move_vector(self, keys):
        v = pygame.Vector2(0, 0)
        if keys[pygame.K_a] or keys[pygame.K_LEFT]:  v.x -= 1
        if keys[pygame.K_d] or keys[pygame.K_RIGHT]: v.x += 1
        if keys[pygame.K_w] or keys[pygame.K_UP]:    v.y -= 1
        if keys[pygame.K_s] or keys[pygame.K_DOWN]:  v.y += 1
        for base, cur in self.joy.values():
            d = cur - base
            if d.length() > 1:
                t = min(d.length(), JOY_RADIUS) / JOY_RADIUS
                v += d.normalize() * t
        if v.length() > 1:
            v = v.normalize()
        return v

    def magnet_active(self, keys):
        return bool(self.mag_ids) or keys[pygame.K_SPACE]

    def fire_pressed(self, keys):
        if bool(self.fire_ids) or keys[pygame.K_f] or keys[pygame.K_j]:
            return True
        # ПК: огонь левой кнопкой мыши (на телефоне ЛКМ не эмулируется)
        if not IS_ANDROID:
            mouse = pygame.mouse.get_pressed()
            return bool(mouse) and mouse[0]
        return False

    def try_dash(self):
        if self.state not in ('play', 'boss') or self.dash_cd > 0 or self.dash_time > 0:
            return
        self.dash_time = DASH_TIME
        self.dash_cd = DASH_CD
        self.invuln = max(self.invuln, INVULN_TIME)
        self.shake = max(self.shake, 6)
        play('dash')

    def nearest_enemy(self):
        best = None
        bd = AIM_RANGE
        for e in self.enemies:
            d = e[0].distance_to(self.pos)
            if d < bd:
                bd = d
                best = e
        if self.boss:
            d = self.boss['pos'].distance_to(self.pos)
            if d < bd:
                bd = d
                best = self.boss
        return best

    def try_fire(self, keys):
        if self.fire_cd > 0 or not self.fire_pressed(keys):
            return
        if self.reloading > 0:
            return
        if self.ammo <= 0:
            self.reloading = RELOAD_TIME
            play('reload')
            return
        target = self.nearest_enemy()
        if target is None:
            return
        tpos = target['pos'] if self.boss is target else target[0]
        d = tpos - self.pos
        if d.length() < 1:
            return
        wp = WEAPONS[self.weapon]
        base_a = math.atan2(d.y, d.x)
        for i in range(wp['shots']):
            a = base_a + (i - (wp['shots'] - 1) / 2.0) * 0.14
            vel = pygame.Vector2(math.cos(a), math.sin(a)) * BULLET_SPEED
            self.bullets.append([pygame.Vector2(self.pos), vel, wp['pierce'], set()])
        self.fire_cd = FIRE_CD * self.fire_mult * wp['cd']
        self.ammo -= 1
        if self.ammo <= 0:
            self.reloading = RELOAD_TIME
            play('reload')
        self.aim = pygame.Vector2(tpos)
        self.aim_t = 0.12
        self.add_burst(self.pos + d.normalize() * 24, self.skin_accent, 4, 120, 2)
        play('shoot')

    def choose_upgrade(self, pos):
        if self.level >= MAX_LEVEL:
            return
        labels = [
            lambda: setattr(self, 'speed', self.speed * 1.18),
            lambda: setattr(self, 'magnet_r', self.magnet_r * 1.25),
            lambda: setattr(self, 'battery_max', self.battery_max + 25),
            lambda: setattr(self, 'fire_mult', self.fire_mult * 0.78),
        ]
        for i, r in enumerate(self.upg_rects):
            if r.collidepoint(pos):
                labels[i]()
                self.level = min(self.level + 1, MAX_LEVEL)
                self.battery = self.battery_max
                self.reset_level()
                self.queue_story()
                play('levelup')
                self.state = 'play'
                self.pending_save = True
                return

    def damage_player(self, n=1):
        self.hp -= n
        self.invuln = 1.2
        self.shake = max(self.shake, 9)
        self.add_burst(self.pos, self.skin_accent, 16, 220)
        if self.hp <= 0:
            self.over_reason = "Ремонтные дроны уничтожили робота!"
            play('over')
            self.state = 'over'
            return True
        play('hit')
        return False

    # ---------- боссы ----------
    def start_boss(self, kind):
        self.state = 'boss'
        self.enemies = []
        self.ebullets = []
        info = BOSSES[kind]
        self.boss = {'kind': kind,
                     'pos': pygame.Vector2(W / 2, 320),
                     'vel': pygame.Vector2(0, 0),
                     'hp': boss_hp(kind, self.level),
                     'max_hp': boss_hp(kind, self.level),
                     't': 0.0, 'cd': 1.5}
        self.texts.append(FloatText((W / 2, H / 2 - 200),
                                    f"{info['name']}!", RED, 72))
        self.shake = max(self.shake, 10)
        play('boss')
        bk = 'bs' + kind
        if bk not in self.P.setdefault('seen', []):
            self.P['seen'].append(bk)
            ch, txt = BOSS_LINES[kind]
            self.say(ch, txt.format(N=self.name))

    def boss_dead(self):
        b = self.boss
        info = BOSSES[b['kind']]
        gain_c = info['coins'] * self.daily_mult
        self.coins += gain_c
        self.score += info['score']
        self.add_burst(b['pos'], info['color'], 60, 420, 4)
        self.texts.append(FloatText(b['pos'], f"+{info['score']}", YELLOW, 56))
        self.texts.append(FloatText((b['pos'].x, b['pos'].y + 50),
                                    f"+{gain_c} МОНЕТ", ORANGE, 44))
        self.shake = max(self.shake, 14)
        self.boss = None
        play('kill')
        dk = 'bd' + b['kind']
        if dk in BOSS_DONE and dk not in self.P.setdefault('seen', []):
            self.P['seen'].append(dk)
            ch, txt = BOSS_DONE[b['kind']]
            self.say(ch, txt.format(N=self.name))
        if b['kind'] == 'final':
            self.state = 'win'
            play('win')
        else:
            self.state = 'upgrade'
        self.pending_save = True

    def update_boss_state(self, dt, keys):
        b = self.boss
        info = BOSSES[b['kind']]
        b['t'] += dt
        d = self.pos - b['pos']
        if d.length() > 1:
            if d.length() > 200:
                b['vel'] = d.normalize() * info['speed']
            else:
                b['vel'] = d.normalize() * info['speed'] * 0.35
        b['pos'] += b['vel'] * dt
        b['pos'].x = max(info['r'], min(W - info['r'], b['pos'].x))
        b['pos'].y = max(info['r'] + 60, min(H - info['r'], b['pos'].y))

        b['cd'] -= dt
        if b['cd'] <= 0:
            b['cd'] = info['shoot_cd']
            dd = self.pos - b['pos']
            play('eshoot')
            if dd.length() > 1:
                for _ in range(1 if b['kind'] == 'mini' else 3):
                    a = math.atan2(dd.y, dd.x) + random.uniform(-0.2, 0.2)
                    sp = 300 + 8 * self.level
                    self.ebullets.append(
                        [pygame.Vector2(b['pos']),
                         pygame.Vector2(math.cos(a), math.sin(a)) * sp])
            if info['burst']:
                for k in range(info['burst']):
                    a = 2 * math.pi * k / info['burst'] + b['t'] * 1.7
                    self.ebullets.append(
                        [pygame.Vector2(b['pos']),
                         pygame.Vector2(math.cos(a), math.sin(a)) * 240])

        if b['pos'].distance_to(self.pos) < info['r'] + 20 and self.invuln <= 0:
            self.damage_player()

    # ---------- логика ----------
    def update(self, dt):
        self.particles = [pt for pt in self.particles if pt.update(dt)]
        self.texts = [tx for tx in self.texts if tx.update(dt)]
        self.shake = max(0.0, self.shake - 30 * dt)
        self.aim_t = max(0.0, self.aim_t - dt)
        if self.dlg:
            return
        if self.state not in ('play', 'boss'):
            return

        keys = pygame.key.get_pressed()

        self.battery -= BATTERY_DRAIN * dt
        if self.battery <= 0:
            self.battery = 0
            self.over_reason = "Батарея села!"
            play('over')
            self.state = 'over'
            return

        self.dash_cd = max(0.0, self.dash_cd - dt)
        self.dash_time = max(0.0, self.dash_time - dt)
        self.invuln = max(0.0, self.invuln - dt)
        self.fire_cd = max(0.0, self.fire_cd - dt)
        if self.reloading > 0:
            self.reloading = max(0.0, self.reloading - dt)
            if self.reloading == 0:
                self.ammo = MAG_SIZE
                play('ready')
        self.combo_timer = max(0.0, self.combo_timer - dt)
        if self.combo_timer == 0:
            self.combo = 1

        if keys[pygame.K_LSHIFT] or keys[pygame.K_RSHIFT]:
            self.try_dash()
        self.try_fire(keys)

        v = self.move_vector(keys)
        spd = self.speed * (DASH_SPEED if self.dash_time > 0 else 1.0)
        if v.length() > 0:
            self.pos += v * spd * dt
            self.trail.append(pygame.Vector2(self.pos))
            if len(self.trail) > 14:
                self.trail.pop(0)
        else:
            if self.trail:
                self.trail.pop(0)
        self.pos.x = max(20, min(W - 20, self.pos.x))
        self.pos.y = max(20, min(H - 20, self.pos.y))

        if self.state == 'play':
            self.update_play(dt, keys)
        else:
            self.update_boss_state(dt, keys)
        if self.state not in ('play', 'boss'):
            return
        self.update_bullets(dt)

    def update_play(self, dt, keys):
        # магнит
        if self.magnet_active(keys):
            for c in self.cores:
                d = self.pos - c
                dist = d.length()
                if 1 < dist < self.magnet_r:
                    pull = 230 + 520 * (1 - dist / self.magnet_r)
                    c += d.normalize() * pull * dt

        # сбор ядер
        kept = []
        for c in self.cores:
            if c.distance_to(self.pos) < 26:
                if self.combo_timer > 0:
                    self.combo = min(self.combo + 1, 5)
                else:
                    self.combo = 1
                self.combo_timer = 2.5
                self.carried += 1
                gain = 10 * self.combo
                self.score += gain
                col = YELLOW if self.combo < 3 else ORANGE
                self.texts.append(FloatText(c, f"+{gain}", col))
                self.add_burst(c, YELLOW, 10, 160)
                play('pickup')
            else:
                kept.append(c)
        self.cores = kept

        # доставка
        if DELIVER_RECT.collidepoint(self.pos) and self.carried:
            coin_gain = 5 * self.carried * self.daily_mult
            self.coins += coin_gain
            gain = 100 * self.combo * self.carried
            self.score += gain
            self.add_burst(BASE_RECT.center, GREEN, 20, 220)
            self.texts.append(FloatText((W / 2, H / 2 - 120), f"+{gain}", GREEN, 56))
            self.texts.append(FloatText((W / 2, H / 2 + 130),
                                        f"+{coin_gain} МОНЕТ", ORANGE, 48))
            self.shake = max(self.shake, 5)
            play('deliver')
            self.delivered += self.carried
            self.total_delivered += self.carried
            self.carried = 0
            if self.delivered >= self.core_target:
                kind = boss_kind(self.level)
                if kind:
                    self.start_boss(kind)
                else:
                    self.state = 'upgrade'
                    self.pending_save = True
                return

        # батарейки-призы
        self.battery_timer -= dt
        if self.battery_timer <= 0 and len(self.batteries) < 2:
            self.batteries.append(self.free_spot())
            self.battery_timer = random.uniform(9, 13)
        kept = []
        for b in self.batteries:
            if b.distance_to(self.pos) < 30:
                self.battery = min(self.battery_max, self.battery + 18)
                self.texts.append(FloatText(b, "+18 БАТАРЕЯ", GREEN, 40))
                self.add_burst(b, GREEN, 14, 180)
                play('battery')
            else:
                kept.append(b)
        self.batteries = kept

        # постепенное появление ядер
        self.core_spawn_timer -= dt
        if self.core_spawn_timer <= 0 and self.core_spawned < self.core_target:
            self.spawn_core()
            self.core_spawn_timer = random.uniform(5, 10)
        self.rings = [[r[0], r[1] - dt] for r in self.rings if r[1] - dt > 0]

        # враги
        self.enemy_timer -= dt
        if self.enemy_timer <= 0:
            self.spawn_enemy()
            if self.level >= 2 and random.random() < 0.5 and len(self.enemies) < 24:
                self.spawn_enemy()
            self.enemy_timer = max(1.5, 9.0 - (self.level - 1) * 1.2)

        dead = []
        for e in self.enemies:
            pos, vel, kind, ang, hp, st = e
            if kind == 'chaser':
                d = self.pos - pos
                if d.length() > 1:
                    vel = d.normalize() * (100 + 16 * self.level)
                pos += vel * dt
                st -= dt
                if st <= 0 and d.length() < 640 and d.length() > 120:
                    sp = 260 + 18 * self.level
                    a = math.atan2(d.y, d.x) + random.uniform(-0.08, 0.08)
                    self.ebullets.append([pygame.Vector2(pos),
                                          pygame.Vector2(math.cos(a), math.sin(a)) * sp])
                    st = max(1.2, 2.3 - self.level * 0.1)
                    play('eshoot')
            else:
                e[3] += 4.0 * dt
                pos += vel * dt
                if pos.x < 30 or pos.x > W - 30:
                    vel.x *= -1
                    pos.x = max(30, min(W - 30, pos.x))
                if pos.y < 190 or pos.y > H - 30:
                    vel.y *= -1
                    pos.y = max(190, min(H - 30, pos.y))
            e[0], e[1], e[5] = pos, vel, st

            dist = pos.distance_to(self.pos)
            if self.dash_time > 0 and dist < 48:
                if e not in dead:
                    dead.append(e)
                self.score += 50
                self.coins += 3 * self.daily_mult
                self.kills += 1
                self.add_burst(pos, RED, 18, 260)
                self.texts.append(FloatText(pos, "+50", RED))
                self.shake = max(self.shake, 8)
                play('kill')
            elif dist < 34 and self.invuln <= 0:
                if self.damage_player():
                    return
                d2 = pos - self.pos
                if d2.length() > 1:
                    e[0] = pos + d2.normalize() * 50
        for e in dead:
            if e in self.enemies:
                self.enemies.remove(e)

    def update_bullets(self, dt):
        # пули игрока
        kept = []
        for b in self.bullets:
            b[0] += b[1] * dt
            if not (-20 < b[0].x < W + 20 and -20 < b[0].y < H + 20):
                continue
            hit = False
            # босс
            if self.boss:
                info = BOSSES[self.boss['kind']]
                if b[0].distance_to(self.boss['pos']) < info['r'] + 6:
                    self.boss['hp'] -= 1
                    self.add_burst(b[0], info['color'], 6, 160, 2)
                    self.score += 10
                    play('ehit')
                    if self.boss['hp'] <= 0:
                        self.boss_dead()
                        return
                    if not b[2]:
                        hit = True
            if not hit:
                for idx, e in enumerate(self.enemies):
                    if idx in b[3]:
                        continue
                    if e[0].distance_to(b[0]) < 26:
                        e[4] -= 1
                        b[3].add(idx)
                        self.add_burst(b[0], YELLOW, 6, 160, 2)
                        play('ehit')
                        if e[4] <= 0:
                            self.score += 40
                            self.coins += 3 * self.daily_mult
                            self.kills += 1
                            self.add_burst(e[0], RED, 16, 240)
                            self.texts.append(FloatText(e[0], "+40", ORANGE))
                            self.shake = max(self.shake, 6)
                            play('kill')
                            self.enemies.remove(e)
                        if not b[2]:
                            hit = True
                            break
            if not hit:
                kept.append(b)
        self.bullets = kept

        # пули врагов
        kept = []
        for b in self.ebullets:
            b[0] += b[1] * dt
            if not (-20 < b[0].x < W + 20 and -20 < b[0].y < H + 20):
                continue
            if b[0].distance_to(self.pos) < 24 and self.invuln <= 0:
                self.add_burst(b[0], ORANGE, 8, 180, 2)
                if self.damage_player():
                    return
                continue
            kept.append(b)
        self.ebullets = kept

    # ---------- отрисовка ----------
    def draw_ghost_btn(self, s, center, radius, color, label, active,
                       text_col=WHITE):
        fill = tuple(color) + (70 if active else 36,)
        surf = pygame.Surface((radius * 2, radius * 2), pygame.SRCALPHA)
        pygame.draw.circle(surf, fill, (radius, radius), radius)
        pygame.draw.circle(surf, (240, 240, 255, 190), (radius, radius),
                           radius, 3)
        s.blit(surf, (int(center.x - radius), int(center.y - radius)))
        txt = FONT.render(label, True, text_col)
        s.blit(txt, txt.get_rect(center=center))

    def draw(self, s):
        t = pygame.time.get_ticks() / 1000.0
        s.fill(DARK)
        s.blit(BG_STARS, (0, 0))

        glow = 4 + self.carried * 3 + int(3 * math.sin(t * 5))
        base_fx = pygame.Surface(BASE_RECT.size, pygame.SRCALPHA)
        pygame.draw.rect(base_fx, (90, 230, 140, 60),
                         base_fx.get_rect(), border_radius=16)
        pygame.draw.rect(base_fx, (150, 255, 190, 210),
                         base_fx.get_rect(), 4, border_radius=16)
        s.blit(base_fx, BASE_RECT.topleft)
        pygame.draw.rect(s, (150, 255, 190), BASE_RECT.inflate(glow, glow),
                         3, border_radius=18)
        txt = FONT.render(f"БАЗА {self.delivered}/{self.core_target}", True,
                          (150, 255, 190))
        s.blit(txt, txt.get_rect(center=BASE_RECT.center))
        if self.carried:
            pul = 3 + int(3 * math.sin(t * 6))
            pygame.draw.rect(s, YELLOW, DELIVER_RECT.inflate(pul, pul), 3,
                             border_radius=20)

        for c in self.cores:
            r = 10 + 2 * math.sin(t * 3 + c.x)
            pygame.draw.circle(s, (60, 50, 10), c, int(r + 6))
            pygame.draw.circle(s, YELLOW, c, r)
            pygame.draw.circle(s, (255, 250, 200), c, int(r * 0.4))

        for rpos, life in self.rings:
            k = 1 - life / 0.6
            pygame.draw.circle(s, (255, 250, 190), rpos, int(6 + 36 * k), 2)

        for b in self.batteries:
            pulse = 4 + int(3 * math.sin(t * 6))
            pygame.draw.rect(s, GREEN, (b.x - 12, b.y - 16, 24, 32),
                             border_radius=6)
            pygame.draw.rect(s, (200, 255, 220),
                             (b.x - 12 - pulse // 2, b.y - 16 - pulse // 2,
                              24 + pulse, 32 + pulse), 2, border_radius=7)
            pygame.draw.rect(s, DARK, (b.x - 4, b.y - 21, 8, 5))

        if self.aim_t > 0 and self.aim:
            pygame.draw.line(s, (120, 200, 255), self.pos, self.aim, 2)
            pygame.draw.circle(s, CYAN, self.aim, 8, 2)

        # враги
        for pos, vel, kind, ang, hp, st in self.enemies:
            if kind == 'chaser':
                d = self.pos - pos
                a = math.atan2(d.y, d.x) if d.length() else 0
                pts = [pos + pygame.Vector2(math.cos(a + k), math.sin(a + k)) * 20
                       for k in (0, 2.4, -2.4)]
                pygame.draw.polygon(s, RED, pts)
                if st < 0.5:
                    m = pos + pygame.Vector2(math.cos(a), math.sin(a)) * 14
                    pygame.draw.circle(s, ORANGE, m, 5)
                pygame.draw.circle(s, (255, 200, 200),
                                   pos + pygame.Vector2(math.cos(a), math.sin(a)) * 6, 4)
            else:
                sz = 16
                pts = [pos + pygame.Vector2(math.cos(ang + k * math.pi / 2),
                                            math.sin(ang + k * math.pi / 2)) * sz
                       for k in range(4)]
                pygame.draw.polygon(s, PURPLE, pts)
                pygame.draw.polygon(s, (240, 200, 255), pts, 3)
            if hp < (5 if kind == 'spinner' else 3):
                wbar = 30
                frac = hp / (5 if kind == 'spinner' else 3)
                pygame.draw.rect(s, GREY, (pos.x - wbar / 2, pos.y - 30, wbar, 5),
                                 border_radius=2)
                pygame.draw.rect(s, ORANGE, (pos.x - wbar / 2, pos.y - 30,
                                             int(wbar * frac), 5), border_radius=2)

        # босс
        if self.boss:
            b = self.boss
            info = BOSSES[b['kind']]
            pulse = int(4 * math.sin(t * 5))
            pygame.draw.circle(s, (40, 20, 30), b['pos'], info['r'] + pulse + 8)
            pygame.draw.circle(s, info['color'], b['pos'], info['r'] + pulse)
            pygame.draw.circle(s, WHITE, b['pos'], info['r'] + pulse, 3)
            eye = b['pos'] + (self.pos - b['pos']).normalize() * (info['r'] * 0.4)
            pygame.draw.circle(s, (20, 20, 30), eye, int(info['r'] * 0.22))
            pygame.draw.circle(s, RED, eye, int(info['r'] * 0.1))
            bw = 420
            frac = max(b['hp'] / b['max_hp'], 0.0)
            pygame.draw.rect(s, (50, 40, 50), (W / 2 - bw / 2, 62, bw, 18),
                             border_radius=8)
            pygame.draw.rect(s, info['color'], (W / 2 - bw / 2, 62,
                                                int(bw * frac), 18),
                             border_radius=8)
            lbl = FONT_S.render(f"{info['name']}  {max(b['hp'],0)}/{b['max_hp']}",
                                True, WHITE)
            s.blit(lbl, lbl.get_rect(center=(W / 2, 96)))

        for pt in self.particles:
            pt.draw(s)

        for i, p in enumerate(self.trail):
            a = i / max(len(self.trail), 1)
            pygame.draw.circle(s, self.trail_col, p, int(14 * a))

        if self.state in ('play', 'boss', 'upgrade', 'over', 'win'):
            for i in range(self.carried):
                a = t * 3 + i * 2 * math.pi / max(self.carried, 1)
                p = self.pos + pygame.Vector2(math.cos(a), math.sin(a)) * 30
                pygame.draw.circle(s, YELLOW, p, 6)
            if self.invuln <= 0 or int(t * 12) % 2 == 0:
                pygame.draw.circle(s, self.skin_body, self.pos, 20)
                pygame.draw.circle(s, self.skin_accent,
                                   self.pos + pygame.Vector2(6, -6), 6)
            if self.dash_time > 0:
                pygame.draw.circle(s, WHITE, self.pos, 26, 3)
            keys = pygame.key.get_pressed()
            if self.magnet_active(keys):
                r = int(self.magnet_r + 3 * math.sin(t * 8))
                pygame.draw.circle(s, (80, 220, 255), self.pos, r, 2)
                pygame.draw.circle(s, (60, 170, 220), self.pos, r // 2, 1)
            for b in self.bullets:
                d = b[1].normalize()
                p2 = b[0] - d * 16
                pygame.draw.line(s, CYAN, b[0], p2, 4)
                pygame.draw.circle(s, WHITE, b[0], 3)
            for b in self.ebullets:
                pygame.draw.circle(s, (120, 60, 0), b[0], 8)
                pygame.draw.circle(s, ORANGE, b[0], 5)

        for base, cur in self.joy.values():
            pygame.draw.circle(s, GREY, base, int(JOY_RADIUS), 3)
            d = cur - base
            if d.length() > JOY_RADIUS:
                cur = base + d.normalize() * JOY_RADIUS
            pygame.draw.circle(s, self.skin_body, cur, 40)

        if self.state in ('play', 'boss'):
            keys = pygame.key.get_pressed()
            mag_on = self.magnet_active(keys)
            if IS_ANDROID:
                self.draw_ghost_btn(s, MAGNET_BTN, MAGNET_BTN_R,
                                    CYAN if mag_on else BLUE, "МАГНИТ", mag_on)
                ready = self.dash_cd <= 0
                self.draw_ghost_btn(s, DASH_BTN, DASH_BTN_R,
                                    CYAN if ready else GREY, "РЫВОК", ready)
                if not ready:
                    frac = 1 - self.dash_cd / DASH_CD
                    rect = pygame.Rect(0, 0, DASH_BTN_R * 2, DASH_BTN_R * 2)
                    rect.center = DASH_BTN
                    pygame.draw.arc(s, YELLOW, rect, -math.pi / 2,
                                    -math.pi / 2 + frac * 2 * math.pi, 5)
                firing = self.fire_pressed(keys)
                self.draw_ghost_btn(s, FIRE_BTN, FIRE_BTN_R,
                                    ORANGE if firing else (150, 60, 40),
                                    "ОГОНЬ", firing)
                if self.reloading > 0:
                    frac = 1 - self.reloading / RELOAD_TIME
                elif self.fire_cd > 0:
                    eff_cd = FIRE_CD * self.fire_mult * WEAPONS[self.weapon]['cd']
                    frac = self.fire_cd / max(eff_cd, 0.01)
                else:
                    frac = 0.0
                if frac > 0:
                    rect = pygame.Rect(0, 0, FIRE_BTN_R * 2, FIRE_BTN_R * 2)
                    rect.center = FIRE_BTN
                    pygame.draw.arc(s, WHITE, rect, -math.pi / 2,
                                    -math.pi / 2 + frac * 2 * math.pi, 4)
                if self.reloading > 0:
                    pct = int(100 * (1 - self.reloading / RELOAD_TIME))
                    txt = FONT_S.render(f"ПЕРЕЗАРЯДКА {pct}%", True, YELLOW)
                    s.blit(txt, txt.get_rect(midtop=(int(FIRE_BTN.x),
                                                     int(FIRE_BTN.y - FIRE_BTN_R - 26))))
            else:
                txt = FONT_S.render("ПРОБЕЛ - магнит   SHIFT - рывок   ЛКМ - огонь",
                                    True, GREY)
                s.blit(txt, (16, H - 40))

            bw = 340
            frac = max(self.battery / self.battery_max, 0)
            pygame.draw.rect(s, GREY, (W / 2 - bw / 2, 24, bw, 24), border_radius=10)
            col = GREEN if frac > 0.3 else RED
            pygame.draw.rect(s, col, (W / 2 - bw / 2, 24, int(bw * frac), 24),
                             border_radius=10)
            txt = FONT_S.render(f"УРОВЕНЬ {self.level}", True, WHITE)
            s.blit(txt, (16, 16))
            pygame.draw.rect(s, (50, 50, 80), self.menu_rect, border_radius=8)
            pygame.draw.rect(s, GREY, self.menu_rect, 2, border_radius=8)
            txt = FONT_S.render("МЕНЮ", True, WHITE)
            s.blit(txt, txt.get_rect(center=self.menu_rect.center))
            for i in range(PLAYER_HP):
                c = CYAN if i < self.hp else (60, 60, 80)
                pygame.draw.circle(s, c, (30 + i * 40, 100), 14)
                pygame.draw.circle(s, WHITE, (30 + i * 40, 100), 14, 2)
            for i in range(MAG_SIZE):
                c = YELLOW if i < self.ammo else (60, 60, 80)
                pygame.draw.rect(s, c, (16 + i * 18, 128, 14, 10),
                                 border_radius=3)
            if self.reloading > 0 and (pygame.time.get_ticks() // 300) % 2 == 0:
                txt = FONT_S.render("ПЕРЕЗАРЯДКА...", True, YELLOW)
                s.blit(txt, (16, 148))
            txt = FONT.render(f"{self.score}", True, YELLOW)
            s.blit(txt, txt.get_rect(topright=(W - 16, 16)))
            coins_txt = f"{self.coins} МОНЕТ" + (" x2" if self.daily_mult > 1 else "")
            txt = FONT.render(coins_txt, True, ORANGE)
            s.blit(txt, txt.get_rect(topright=(W - 16, 60)))
            if self.carried:
                txt = FONT_S.render(f"несу: {self.carried}", True, YELLOW)
                s.blit(txt, txt.get_rect(topright=(W - 16, 104)))
            left = self.core_target - self.core_spawned
            if left and len(self.cores) < 4:
                txt = FONT_S.render(f"ядер в полёте: {left}", True, GREY)
                s.blit(txt, txt.get_rect(topright=(W - 16, 144)))
            if self.combo_timer > 0 and self.combo > 1:
                col = ORANGE if self.combo >= 3 else WHITE
                txt = FONT.render(f"x{self.combo} КОМБО", True, col)
                s.blit(txt, txt.get_rect(center=(W / 2, 64)))
                cw = int(200 * self.combo_timer / 2.5)
                pygame.draw.rect(s, col, (W / 2 - cw // 2, 88, cw, 6),
                                 border_radius=3)

        for tx in self.texts:
            tx.draw(s)

        if self.state == 'upgrade':
            overlay = pygame.Surface((W, H), pygame.SRCALPHA)
            overlay.fill((0, 0, 20, 200))
            s.blit(overlay, (0, 0))
            title = FONT_BIG.render("Уровень пройден!", True, YELLOW)
            s.blit(title, title.get_rect(center=(W / 2, 220)))
            sub = FONT.render(f"Счёт: {self.score}   Монет: {self.coins}"
                              f"   Выбери апгрейд:", True, WHITE)
            s.blit(sub, sub.get_rect(center=(W / 2, 295)))
            labels = ["СКОРОСТЬ +18%", "МАГНИТ +25%",
                      "БАТАРЕЯ +25", "ОРУЖИЕ: стрельба чаще"]
            for r, lab in zip(self.upg_rects, labels):
                pygame.draw.rect(s, BLUE, r, border_radius=16)
                pygame.draw.rect(s, CYAN, r, 3, border_radius=16)
                txt = FONT.render(lab, True, WHITE)
                s.blit(txt, txt.get_rect(center=r.center))

        if self.state == 'over':
            overlay = pygame.Surface((W, H), pygame.SRCALPHA)
            overlay.fill((30, 0, 0, 190))
            s.blit(overlay, (0, 0))
            t1 = FONT_BIG.render("ИГРА ОКОНЧЕНА", True, RED)
            t2 = FONT.render(self.over_reason or "Робот сломался", True, WHITE)
            t3 = FONT.render(f"Счёт: {self.score}   Рекорд: {max(BEST, self.score)}",
                             True, WHITE)
            t4 = FONT.render(f"Уровень {self.level}, доставлено: "
                             f"{self.total_delivered}, монет: {self.coins}",
                             True, ORANGE)
            t5 = FONT.render("Коснись экрана или нажми клавишу", True, GREY)
            s.blit(t1, t1.get_rect(center=(W / 2, H / 2 - 150)))
            s.blit(t2, t2.get_rect(center=(W / 2, H / 2 - 70)))
            s.blit(t3, t3.get_rect(center=(W / 2, H / 2 - 10)))
            s.blit(t4, t4.get_rect(center=(W / 2, H / 2 + 50)))
            s.blit(t5, t5.get_rect(center=(W / 2, H / 2 + 130)))

        if self.state == 'win':
            overlay = pygame.Surface((W, H), pygame.SRCALPHA)
            overlay.fill((0, 30, 10, 200))
            s.blit(overlay, (0, 0))
            t1 = FONT_BIG.render("ПОБЕДА!", True, YELLOW)
            t2 = FONT.render("1000 уровней пройдены!", True, WHITE)
            t3 = FONT.render("СУПЕР ПУПЕР БОСС побеждён!", True, GREEN)
            t4 = FONT.render(f"Счёт: {self.score}   Монет: {self.coins}", True, ORANGE)
            t5 = FONT.render("Коснись экрана или нажми клавишу", True, GREY)
            s.blit(t1, t1.get_rect(center=(W / 2, H / 2 - 150)))
            s.blit(t2, t2.get_rect(center=(W / 2, H / 2 - 60)))
            s.blit(t3, t3.get_rect(center=(W / 2, H / 2)))
            s.blit(t4, t4.get_rect(center=(W / 2, H / 2 + 60)))
            s.blit(t5, t5.get_rect(center=(W / 2, H / 2 + 140)))

        if self.dlg:
            draw_dialogue(s, self)


# ---------- ЗАСТАВКА И ПОДПИСЬ ----------
def draw_footer(s):
    txt = FONT_S.render(f"{FOOTER_TEXT}   |   версия {GAME_VERSION}", True,
                        (200, 200, 220))
    txt.set_alpha(150)
    s.blit(txt, txt.get_rect(midbottom=(W // 2, H - 10)))


def make_orbit(color, size=150, tilt=30):
    surf = pygame.Surface((size, size), pygame.SRCALPHA)
    r = pygame.Rect(size * 0.06, size * 0.3, size * 0.88, size * 0.4)
    pygame.draw.ellipse(surf, color, r, 3)
    return pygame.transform.rotate(surf, tilt)


def draw_splash(s, t, app):
    s.fill(DARK)
    for x, y, r, ph in STARS:
        tw = 0.5 + 0.5 * math.sin(t * 2 + ph)
        c = (int(40 + 40 * tw), int(40 + 40 * tw), int(70 + 60 * tw))
        pygame.draw.circle(s, c, (x, y), r)

    el = (pygame.time.get_ticks() - app.splash_start) / 1000.0
    if el < 2.5:
        st = el
    else:
        st = el - 2.5
    if st < 0.8:
        alpha = st / 0.8
    elif st > 2.0:
        alpha = max(0.0, 1.0 - (st - 2.0) / 0.5)
    else:
        alpha = 1.0
    c = int(255 * max(0.0, min(1.0, alpha)))

    if el < 2.5:
        cx, cy = W // 2, 300
        pulse = int(4 * math.sin(t * 3))
        for ang, col in ((30, CYAN), (-30, PURPLE)):
            orb = make_orbit((col[0], col[1], col[2], 200), 170, ang)
            orb.set_alpha(c)
            s.blit(orb, orb.get_rect(center=(cx, cy)))
        pygame.draw.circle(s, CYAN, (cx, cy), 52 + pulse, 3)
        bolt = [(cx - 12, cy - 40), (cx + 14, cy - 6), (cx - 2, cy - 6),
                (cx + 10, cy + 40), (cx - 16, cy + 2), (cx - 2, cy + 2)]
        bolt_c = (YELLOW[0] * c // 255, YELLOW[1] * c // 255,
                  YELLOW[2] * c // 255)
        pygame.draw.polygon(s, bolt_c, bolt)
        for a in range(0, 360, 45):
            dx, dy = math.cos(math.radians(a)), math.sin(math.radians(a))
            pygame.draw.line(s, (100, 180, 220), (cx + dx * 60, cy + dy * 60),
                             (cx + dx * 74, cy + dy * 74), 2)
        studio = FONT_BIG.render("ATOM1KS STUDIO", True, (c, c, c))
        s.blit(studio, studio.get_rect(center=(W / 2, 460)))
        tag = FONT.render("presents", True, (c // 2, c // 2, c // 2))
        s.blit(tag, tag.get_rect(center=(W / 2, 525)))
    else:
        title = FONT_BIG.render("РОБОТ-КУРЬЕР", True,
                                (255, 60 + c * 60 // 255, 214))
        s.blit(title, title.get_rect(center=(W / 2, 340)))
        sub = FONT.render("энергоядра  •  дроны  •  база  •  боссы", True, (c, c, c))
        s.blit(sub, sub.get_rect(center=(W / 2, 420)))
    if el > 1.0:
        hint = FONT_S.render("тап или клавиша — продолжить", True, GREY)
        hint.set_alpha(200)
        s.blit(hint, hint.get_rect(center=(W / 2, 620)))

    vs = FONT_S.render(f"версия {GAME_VERSION}", True, (110, 190, 255))
    s.blit(vs, (W - vs.get_width() - 14, 10))
    draw_footer(s)


# ---------- МЕНЮ И МАГАЗИН ----------
def draw_btn(s, rect, label, enabled, base=BLUE, small=False):
    col = base if enabled else (55, 55, 75)
    pygame.draw.rect(s, col, rect, border_radius=16)
    pygame.draw.rect(s, CYAN if enabled else GREY, rect, 3, border_radius=16)
    fnt = FONT_S if small else FONT
    txt = fnt.render(label, True, WHITE if enabled else GREY)
    s.blit(txt, txt.get_rect(center=rect.center))


def draw_menu(s, t, app):
    s.fill(DARK)
    for x, y, r, ph in STARS:
        tw = 0.5 + 0.5 * math.sin(t * 2 + ph)
        c = (int(40 + 40 * tw), int(40 + 40 * tw), int(70 + 60 * tw))
        pygame.draw.circle(s, c, (x, y), r)

    ty = 200 + 12 * math.sin(t * 2)
    title = FONT_BIG.render("РОБОТ-КУРЬЕР", True, CYAN)
    s.blit(title, title.get_rect(center=(W / 2, ty)))
    sub = FONT.render("собирай ядра, уворачивайся от дронов", True, GREY)
    s.blit(sub, sub.get_rect(center=(W / 2, 262)))
    nm = app.save.get('name') or 'КУРЬЕР'
    txt = FONT.render(f"Курьер: {nm}", True, CYAN)
    s.blit(txt, txt.get_rect(center=(W / 2, 300)))

    sv = app.save
    m = sv.get('mid') if isinstance(sv.get('mid'), dict) else None
    if m:
        tg = core_target_for(int(m.get('level', 1)))
        line = (f"Продолжить: уровень {m.get('level', 1)}, "
                f"сдано {int(m.get('delivered', 0))}/{tg}")
        txt = FONT_S.render(line, True, GREEN)
        s.blit(txt, txt.get_rect(center=(W / 2, 316)))

    has_run = bool(sv.get('level', 0) >= 1)
    draw_btn(s, app.cont_rect, "ПРОДОЛЖИТЬ", has_run, GREEN)
    draw_btn(s, app.sel_rect, "ВЫБОР УРОВНЯ", True, BLUE)
    draw_btn(s, app.new_rect, "НОВАЯ ИГРА", True, BLUE)
    draw_btn(s, app.shop_rect, "МАГАЗИН", True, PURPLE)
    draw_btn(s, app.inv_rect, "ИНВЕНТАРЬ", True, GREEN)
    lbl = "ТАПНИ ЕЩЁ РАЗ - УДАЛИТЬ!" if app.confirm_reset > 0 \
          else "СБРОСИТЬ ПРОГРЕСС И РЕКОРД"
    draw_btn(s, app.reset_rect, lbl, True,
             ORANGE if app.confirm_reset > 0 else (110, 60, 60), small=True)
    snd_lbl = ("ЗВУК: ВКЛ  (M)" if SOUND_ON else "ЗВУК: ВЫКЛ  (M)")
    draw_btn(s, app.sound_rect, snd_lbl, True,
             GREEN if SOUND_ON else (90, 90, 110), small=True)

    txt = FONT.render(f"МОНЕТЫ: {int(sv.get('coins', 0))}", True, ORANGE)
    s.blit(txt, txt.get_rect(center=(W / 2, 948)))
    mx = int(sv.get('max_level', 1))
    txt = FONT_S.render(f"Открыто уровней: {mx} из {MAX_LEVEL}", True, WHITE)
    s.blit(txt, txt.get_rect(center=(W / 2, 988)))
    if sv.get('daily_today'):
        banner = "СЕГОДНЯ ДЕЙСТВУЕТ: x2 МОНЕТЫ"
        txt = FONT_S.render(banner, True, YELLOW)
        s.blit(txt, txt.get_rect(center=(W / 2, 1024)))
    if app.daily_msg_t > 0:
        txt = FONT.render(app.daily_msg, True, GREEN)
        s.blit(txt, txt.get_rect(center=(W / 2, 1062)))
    if sv.get('best', 0):
        txt = FONT.render(f"Рекорд: {int(sv.get('best', 0))}", True, YELLOW)
        s.blit(txt, txt.get_rect(center=(W / 2, 1100)))

    h1 = FONT_S.render("ПК: WASD/стрелки - движение, ПРОБЕЛ - магнит,", True, GREY)
    h2 = FONT_S.render("ЛКМ - огонь, SHIFT - рывок, ESC - меню", True, GREY)
    h3 = FONT_S.render("Телефон: джойстик слева, кнопки справа", True, GREY)
    s.blit(h1, h1.get_rect(center=(W / 2, H - 150)))
    s.blit(h2, h2.get_rect(center=(W / 2, H - 105)))
    s.blit(h3, h3.get_rect(center=(W / 2, H - 60)))
    draw_footer(s)


def draw_select(s, t, app):
    s.fill(DARK)
    for x, y, r, ph in STARS:
        tw = 0.5 + 0.5 * math.sin(t * 2 + ph)
        c = (int(40 + 40 * tw), int(40 + 40 * tw), int(70 + 60 * tw))
        pygame.draw.circle(s, c, (x, y), r)

    title = FONT_BIG.render("ВЫБОР УРОВНЯ", True, CYAN)
    s.blit(title, title.get_rect(center=(W / 2, 80)))
    mx = int(app.save.get('max_level', 1))
    pg = FONT.render(f"Уровни {app.sel_page * 50 + 1}-"
                     f"{min(app.sel_page * 50 + 50, MAX_LEVEL)}"
                     f"   (открыто: {mx})", True, WHITE)
    s.blit(pg, pg.get_rect(center=(W / 2, 150)))

    draw_btn(s, app.sel_left_rect, "<", app.sel_page > 0, small=True)
    draw_btn(s, app.sel_right_rect, ">", True, small=True)

    app.sel_rects = {}
    x0, y0, cw, ch, gap = 53, 220, 118, 60, 6
    for i in range(50):
        n = app.sel_page * 50 + i + 1
        if n > MAX_LEVEL:
            break
        col, row = i % 5, i // 5
        r = pygame.Rect(x0 + col * (cw + gap), y0 + row * (ch + gap), cw, ch)
        unlocked = n <= mx
        is_boss = boss_kind(n) is not None
        base = ORANGE if is_boss else BLUE
        draw_btn(s, r, str(n), unlocked, base, small=True)
        app.sel_rects[n] = r

    draw_btn(s, app.sel_back_rect, "НАЗАД", True, small=True)
    draw_footer(s)


def draw_shop(s, t, app):
    s.fill(DARK)
    for x, y, r, ph in STARS:
        tw = 0.5 + 0.5 * math.sin(t * 2 + ph)
        c = (int(40 + 40 * tw), int(40 + 40 * tw), int(70 + 60 * tw))
        pygame.draw.circle(s, c, (x, y), r)

    title = FONT_BIG.render("МАГАЗИН", True, ORANGE)
    s.blit(title, title.get_rect(center=(W / 2, 90)))
    txt = FONT.render(f"МОНЕТЫ: {int(app.save.get('coins', 0))}", True, ORANGE)
    s.blit(txt, txt.get_rect(center=(W / 2, 160)))

    sec = FONT.render("ОРУЖИЕ", True, CYAN)
    s.blit(sec, sec.get_rect(center=(W / 2, 210)))
    for key, r in app.wpn_rects.items():
        wp = WEAPONS[key]
        owned = key in app.save.get('weapons', [])
        equipped = app.save.get('weapon') == key
        pygame.draw.rect(s, (40, 40, 70), r, border_radius=12)
        pygame.draw.rect(s, YELLOW if equipped else CYAN, r, 3, border_radius=12)
        nm = FONT.render(wp['name'], True, WHITE)
        s.blit(nm, (r.x + 20, r.y + 10))
        ds = FONT_S.render(wp['desc'], True, GREY)
        s.blit(ds, (r.x + 20, r.y + 46))
        if equipped:
            st = FONT_S.render("НАДЕТО", True, YELLOW)
            s.blit(st, st.get_rect(midright=(r.right - 20, r.centery)))
        elif owned:
            st = FONT_S.render("НАДЕТЬ", True, GREEN)
            s.blit(st, st.get_rect(midright=(r.right - 20, r.centery)))
        else:
            st = FONT_S.render(f"{wp['price']} МОНЕТ", True, ORANGE)
            s.blit(st, st.get_rect(midright=(r.right - 20, r.centery)))

    sec = FONT.render("СКИНЫ РОБОТА", True, CYAN)
    s.blit(sec, sec.get_rect(center=(W / 2, 668)))
    for key, r in app.skin_rects.items():
        sk = SKINS[key]
        owned = key in app.save.get('skins', [])
        equipped = app.save.get('skin') == key
        pygame.draw.rect(s, (40, 40, 70), r, border_radius=12)
        pygame.draw.rect(s, YELLOW if equipped else sk['body'], r, 3, border_radius=12)
        pygame.draw.circle(s, sk['body'], (r.x + 40, r.centery), 20)
        pygame.draw.circle(s, sk['accent'], (r.x + 47, r.centery - 7), 6)
        nm = FONT.render(sk['name'], True, WHITE)
        s.blit(nm, (r.x + 80, r.y + 8))
        if equipped:
            st = FONT_S.render("НАДЕТО", True, YELLOW)
            s.blit(st, st.get_rect(midright=(r.right - 20, r.centery)))
        elif owned:
            st = FONT_S.render("НАДЕТЬ", True, GREEN)
            s.blit(st, st.get_rect(midright=(r.right - 20, r.centery)))
        else:
            st = FONT_S.render(f"{sk['price']} МОНЕТ", True, ORANGE)
            s.blit(st, st.get_rect(midright=(r.right - 20, r.centery)))

    draw_btn(s, app.shop_back_rect, "НАЗАД", True)
    draw_footer(s)


# ---------- ИНВЕНТАРЬ ----------
def draw_inventory(s, t, app):
    s.fill(DARK)
    for x, y, r, ph in STARS:
        tw = 0.5 + 0.5 * math.sin(t * 2 + ph)
        c = (int(40 + 40 * tw), int(40 + 40 * tw), int(70 + 60 * tw))
        pygame.draw.circle(s, c, (x, y), r)

    sv = app.save
    title = FONT_BIG.render("ИНВЕНТАРЬ", True, CYAN)
    s.blit(title, title.get_rect(center=(W / 2, 90)))
    txt = FONT.render(f"МОНЕТЫ: {int(sv.get('coins', 0))}", True, ORANGE)
    s.blit(txt, txt.get_rect(center=(W / 2, 156)))

    panel = pygame.Rect(60, 196, W - 120, 156)
    pygame.draw.rect(s, (40, 40, 70), panel, border_radius=12)
    pygame.draw.rect(s, GREY, panel, 2, border_radius=12)
    m = sv.get('mid') if isinstance(sv.get('mid'), dict) else None
    if m:
        prog = f"Уровень {m.get('level', 1)}: сдано {int(m.get('delivered', 0))}" \
               f"/{core_target_for(int(m.get('level', 1)))}"
    else:
        prog = f"Открыто уровней: {int(sv.get('max_level', 1))} из {MAX_LEVEL}"
    stats = [
        f"Рекорд: {int(sv.get('best', 0))}",
        f"Доставлено ядер: {int(sv.get('total_delivered', 0))}   "
        f"Убито дронов: {int(sv.get('kills', 0))}",
        f"Уровень сохранения: {int(sv.get('level', 1))}   "
        f"Счёт: {int(sv.get('score', 0))}",
        prog,
    ]
    for i, line in enumerate(stats):
        txt = FONT_S.render(line, True, WHITE)
        s.blit(txt, txt.get_rect(center=(W / 2, panel.y + 30 + i * 36)))

    sec = FONT_S.render("ОРУЖИЕ", True, CYAN)
    s.blit(sec, sec.get_rect(center=(W / 2, 384)))
    app.inv_wpn_rects = {}
    y = 412
    for key in WEAPONS:
        if key not in sv.get('weapons', []):
            continue
        r = pygame.Rect(60, y, W - 120, 58)
        wp = WEAPONS[key]
        equipped = sv.get('weapon') == key
        pygame.draw.rect(s, (40, 40, 70), r, border_radius=12)
        pygame.draw.rect(s, YELLOW if equipped else CYAN, r, 3, border_radius=12)
        nm = FONT_S.render(wp['name'], True, WHITE)
        s.blit(nm, (r.x + 20, r.y + 4))
        ds = FONT_S.render(wp['desc'], True, GREY)
        s.blit(ds, (r.x + 20, r.y + 33))
        st = FONT_S.render("НАДЕТО" if equipped else "НАДЕТЬ", True,
                           YELLOW if equipped else GREEN)
        s.blit(st, st.get_rect(midright=(r.right - 20, r.centery)))
        app.inv_wpn_rects[key] = r
        y += 64

    sec = FONT_S.render("СКИНЫ", True, CYAN)
    s.blit(sec, sec.get_rect(center=(W / 2, y + 10)))
    app.inv_skin_rects = {}
    y += 42
    for key in SKINS:
        if key not in sv.get('skins', []):
            continue
        r = pygame.Rect(60, y, W - 120, 58)
        sk = SKINS[key]
        equipped = sv.get('skin') == key
        pygame.draw.rect(s, (40, 40, 70), r, border_radius=12)
        pygame.draw.rect(s, YELLOW if equipped else sk['body'], r, 3,
                         border_radius=12)
        pygame.draw.circle(s, sk['body'], (r.x + 32, r.centery), 16)
        pygame.draw.circle(s, sk['accent'], (r.x + 38, r.centery - 5), 5)
        nm = FONT_S.render(sk['name'], True, WHITE)
        s.blit(nm, (r.x + 62, r.centery - 14))
        st = FONT_S.render("НАДЕТО" if equipped else "НАДЕТЬ", True,
                           YELLOW if equipped else GREEN)
        s.blit(st, st.get_rect(midright=(r.right - 20, r.centery)))
        app.inv_skin_rects[key] = r
        y += 64

    draw_btn(s, app.inv_back_rect, "НАЗАД", True)
    draw_footer(s)


def draw_name(s, t, app):
    s.fill(DARK)
    for x, y, r, ph in STARS:
        tw = 0.5 + 0.5 * math.sin(t * 2 + ph)
        c = (int(40 + 40 * tw), int(40 + 40 * tw), int(70 + 60 * tw))
        pygame.draw.circle(s, c, (x, y), r)

    title = FONT_BIG.render("НОВЫЙ КУРЬЕР", True, CYAN)
    s.blit(title, title.get_rect(center=(W / 2, 120)))
    draw_avatar(s, 'borg', (W / 2, 250))
    bubble = pygame.Rect(50, 330, W - 100, 150)
    pygame.draw.rect(s, (24, 26, 48), bubble, border_radius=16)
    pygame.draw.rect(s, CYAN, bubble, 3, border_radius=16)
    yy = bubble.y + 20
    for ln in wrap_text("Приём! Я БОРГ, инструктор станции. Как к тебе "
                        "обращаться, курьер?", FONT_XS, bubble.width - 40):
        s.blit(ln, (bubble.x + 20, yy))
        yy += 30
    inp = pygame.Rect(110, 512, W - 220, 84)
    pygame.draw.rect(s, (40, 40, 70), inp, border_radius=12)
    pygame.draw.rect(s, YELLOW, inp, 3, border_radius=12)
    shown = app.typed or ''
    cur = '|' if int(t * 2) % 2 == 0 else ' '
    txt = FONT.render(shown + cur, True, WHITE)
    s.blit(txt, txt.get_rect(midleft=(inp.x + 20, inp.centery)))
    hint = FONT_S.render("печатай имя на клавиатуре, Enter или кнопка ОК",
                         True, GREY)
    s.blit(hint, hint.get_rect(center=(W / 2, 622)))
    draw_btn(s, app.name_ok_rect, "ОК", bool(app.typed.strip()), GREEN)
    draw_btn(s, app.name_skip_rect, "НАЗВАТЬ КУРЬЕРОМ", True, BLUE, small=True)
    draw_footer(s)


class App:
    def __init__(self):
        self.mode = 'splash'   # splash | name | menu | select | shop | inv | game
        self.splash_start = pygame.time.get_ticks()
        self.game = None
        s = load_save()
        if s is None:
            s = fresh_profile()
            write_save(s)
        self.save = s
        self.daily_msg = ""
        self.daily_msg_t = 0.0
        global SOUND_ON
        SOUND_ON = bool(self.save.get('sound', True))
        self.music_kind = None
        self.check_daily()
        if SOUND_ON:
            self.play_music('menu')

        self.cont_rect = pygame.Rect(W // 2 - 200, 340, 400, 78)
        self.sel_rect  = pygame.Rect(W // 2 - 200, 436, 400, 78)
        self.new_rect  = pygame.Rect(W // 2 - 200, 532, 400, 78)
        self.shop_rect = pygame.Rect(W // 2 - 200, 628, 400, 78)
        self.inv_rect  = pygame.Rect(W // 2 - 200, 724, 400, 78)
        self.reset_rect = pygame.Rect(W // 2 - 200, 820, 400, 66)
        self.confirm_reset = 0.0
        self.sound_rect = pygame.Rect(W // 2 - 200, 896, 400, 46)

        self.wpn_rects = {key: pygame.Rect(60, 240 + i * 84, W - 120, 76)
                          for i, key in enumerate(WEAPONS)}
        self.skin_rects = {key: pygame.Rect(60, 700 + i * 84, W - 120, 76)
                           for i, key in enumerate(SKINS)}
        self.shop_back_rect = pygame.Rect(W // 2 - 150, 1140, 300, 76)
        self.inv_back_rect = pygame.Rect(W // 2 - 150, 1150, 300, 70)
        self.inv_wpn_rects = {}
        self.inv_skin_rects = {}

        self.sel_page = 0
        self.sel_left_rect  = pygame.Rect(W // 2 - 190, 150, 120, 52)
        self.sel_right_rect = pygame.Rect(W // 2 + 70, 150, 120, 52)
        self.sel_back_rect  = pygame.Rect(W // 2 - 150, H - 130, 300, 70)
        self.sel_rects = {}
        self.typed = ''
        self.name_ok_rect = pygame.Rect(W // 2 - 170, 700, 340, 80)
        self.name_skip_rect = pygame.Rect(W // 2 - 170, 800, 340, 80)
        if not self.save.get('name'):
            self.mode = 'name'

    def confirm_name(self):
        nm = (self.typed or '').strip()
        if not nm:
            nm = 'КУРЬЕР'
        self.save['name'] = nm[:14]
        write_save(self.save)
        play('buy')
        self.typed = ''
        self.mode = 'menu'

    def check_daily(self):
        today = date.today().isoformat()
        if self.save.get('last_daily') != today:
            self.save['last_daily'] = today
            self.save['daily_today'] = True
            self.save['coins'] = int(self.save.get('coins', 0)) + 100
            self.daily_msg = "ЕЖЕДНЕВНАЯ НАГРАДА: +100 монет, сегодня x2!"
            self.daily_msg_t = 6.0
            write_save(self.save)

    def sync_best(self):
        global BEST
        BEST = int((self.save or {}).get('best', 0))

    def play_music(self, kind):
        if not MIXER_OK:
            return
        if kind != self.music_kind:
            self.music_kind = kind
            set_music(kind, 0.5 if kind == 'battle' else 0.32)

    def toggle_sound(self):
        global SOUND_ON
        SOUND_ON = not SOUND_ON
        self.save['sound'] = SOUND_ON
        write_save(self.save)
        if MIXER_OK:
            try:
                if SOUND_ON:
                    pygame.mixer.unpause()
                    self.play_music('menu' if self.mode != 'game' else 'battle')
                    # перезапустить, если трек не сменился
                    if not pygame.mixer.music.get_busy():
                        set_music(self.music_kind,
                                  0.5 if self.music_kind == 'battle' else 0.32)
                else:
                    music_off()
                    pygame.mixer.pause()
            except Exception:
                pass
        if SOUND_ON:
            play('coin')

    def write_game_save(self, mid=None, keep_mid=False):
        g = self.game
        d = dict(self.save)
        if g:
            d.update({'level': g.level, 'speed': g.speed, 'magnet_r': g.magnet_r,
                      'battery_max': g.battery_max, 'fire_mult': g.fire_mult,
                      'score': g.score, 'total_delivered': g.total_delivered,
                      'best': max(int(d.get('best', 0)), g.score),
                      'coins': g.coins, 'kills': g.kills,
                      'weapon': g.weapon, 'skin': g.skin,
                      'max_level': max(int(d.get('max_level', 1)), g.level)})
        if not keep_mid:
            d['mid'] = mid
        write_save(d)
        self.save = d
        self.sync_best()

    def snapshot_mid(self):
        g = self.game
        if not g or g.state not in ('play', 'boss'):
            return None
        return {'level': g.level, 'delivered': g.delivered,
                'spawned': g.core_spawned, 'battery': round(g.battery, 1)}

    def start_new(self):
        self.game = Game(save=self.save, fresh=True)
        self.mode = 'game'
        self.write_game_save()

    def start_continue(self):
        if self.save.get('level', 0) >= 1:
            self.game = Game(save=self.save, resume_mid=True)
            self.mode = 'game'

    def start_level(self, n):
        self.game = Game(save=self.save, fresh=True, start_level=n)
        self.mode = 'game'
        self.write_game_save()

    def to_menu(self):
        self.write_game_save(mid=self.snapshot_mid())
        self.game = None
        self.mode = 'menu'
        self.check_daily()

    def game_over_saved(self):
        self.write_game_save(mid=None)
        self.game.over_saved = True

    def buy(self, cat, key, price):
        slot, folder = ('weapon', 'weapons') if cat == 'weapons' else ('skin', 'skins')
        owned = self.save.setdefault(folder, [])
        if key in owned:
            self.save[slot] = key
            write_save(self.save)
            play('coin')
            return
        if self.save.get('coins', 0) >= price:
            self.save['coins'] = int(self.save.get('coins', 0)) - price
            owned.append(key)
            self.save[slot] = key
            write_save(self.save)
            play('buy')
        else:
            self.daily_msg = "Не хватает монет!"
            self.daily_msg_t = 2.0
            play('deny')

    def click(self, pos):
        if self.mode in ('menu', 'select', 'shop', 'inv', 'name'):
            play('click')
        if self.mode == 'name':
            if self.name_ok_rect.collidepoint(pos) and \
                    (self.typed or '').strip():
                self.confirm_name()
            elif self.name_skip_rect.collidepoint(pos):
                self.confirm_name()
        elif self.mode == 'menu':
            has_run = self.save.get('level', 0) >= 1
            if self.cont_rect.collidepoint(pos) and has_run:
                self.start_continue()
            elif self.sel_rect.collidepoint(pos):
                self.mode = 'select'
                self.sel_page = min((self.save.get('max_level', 1) - 1) // 50, 19)
                play('open')
            elif self.new_rect.collidepoint(pos):
                self.start_new()
            elif self.shop_rect.collidepoint(pos):
                self.mode = 'shop'
                play('open')
            elif self.inv_rect.collidepoint(pos):
                self.mode = 'inv'
                play('open')
            elif self.sound_rect.collidepoint(pos):
                self.toggle_sound()
            elif self.reset_rect.collidepoint(pos):
                global BEST
                if self.confirm_reset > 0:
                    keep_name = self.save.get('name')
                    self.save = fresh_profile()
                    if keep_name:
                        self.save['name'] = keep_name
                    self.save['last_daily'] = date.today().isoformat()
                    self.save['daily_today'] = True
                    write_save(self.save)
                    BEST = 0
                    self.confirm_reset = 0.0
                else:
                    self.confirm_reset = 1.5
        elif self.mode == 'select':
            if self.sel_back_rect.collidepoint(pos):
                self.mode = 'menu'
            elif self.sel_left_rect.collidepoint(pos) and self.sel_page > 0:
                self.sel_page -= 1
            elif self.sel_right_rect.collidepoint(pos) and self.sel_page < 19:
                self.sel_page += 1
            else:
                mx = int(self.save.get('max_level', 1))
                for n, r in self.sel_rects.items():
                    if n <= mx and r.collidepoint(pos):
                        self.start_level(n)
                        return
        elif self.mode == 'shop':
            if self.shop_back_rect.collidepoint(pos):
                self.mode = 'menu'
                return
            for key, r in self.wpn_rects.items():
                if r.collidepoint(pos):
                    self.buy('weapons', key, WEAPONS[key]['price'])
                    return
            for key, r in self.skin_rects.items():
                if r.collidepoint(pos):
                    self.buy('skins', key, SKINS[key]['price'])
                    return
        elif self.mode == 'inv':
            if self.inv_back_rect.collidepoint(pos):
                self.mode = 'menu'
                return
            for key, r in self.inv_wpn_rects.items():
                if r.collidepoint(pos) and key != self.save.get('weapon'):
                    self.save['weapon'] = key
                    write_save(self.save)
                    play('coin')
                    return
            for key, r in self.inv_skin_rects.items():
                if r.collidepoint(pos) and key != self.save.get('skin'):
                    self.save['skin'] = key
                    write_save(self.save)
                    play('coin')
                    return

    def update(self, dt):
        self.daily_msg_t = max(0.0, self.daily_msg_t - dt)
        if self.mode == 'splash':
            el = (pygame.time.get_ticks() - self.splash_start) / 1000.0
            if el > 5.4:
                self.mode = 'menu' if self.save.get('name') else 'name'
            return
        if self.mode == 'name':
            return
        if self.mode in ('menu', 'select'):
            self.check_daily()
            self.confirm_reset = max(0.0, self.confirm_reset - dt)
            return
        if self.mode != 'game':
            self.play_music('menu')
            return
        self.play_music('battle')
        g = self.game
        if g.want_menu:
            g.want_menu = False
            self.to_menu()
            return
        if g.pending_save:
            g.pending_save = False
            self.write_game_save(mid=None, keep_mid=(g.state == 'upgrade'))
            if g.state != 'upgrade':
                g.texts.append(FloatText((W / 2, H / 2 - 90),
                                         "ПРОГРЕСС СОХРАНЁН", GREEN, 40))
        if g.state != 'over':
            g.update(dt)
        if g.state == 'over' and not g.over_saved:
            self.game_over_saved()

    def draw(self, s, t):
        if self.mode == 'game':
            self.game.draw(s)
        elif self.mode == 'select':
            draw_select(s, t, self)
        elif self.mode == 'shop':
            draw_shop(s, t, self)
        elif self.mode == 'inv':
            draw_inventory(s, t, self)
        elif self.mode == 'splash':
            draw_splash(s, t, self)
        elif self.mode == 'name':
            draw_name(s, t, self)
        else:
            draw_menu(s, t, self)


def main():
    app = App()
    app.sync_best()

    def to_surf(pos):
        """Точка окна -> координаты игровой поверхности (учёт поворота и полос)."""
        sx, sy = float(pos[0]), float(pos[1])
        ww, wh = WIN.get_size()
        if ww >= wh:
            sc = min(ww / H, wh / W)
            ox = (ww - H * sc) / 2.0
            oy = (wh - W * sc) / 2.0
            return pygame.Vector2((sy - oy) / sc, H - (sx - ox) / sc)
        sc = min(ww / W, wh / H)
        ox = (ww - W * sc) / 2.0
        oy = (wh - H * sc) / 2.0
        return pygame.Vector2((sx - ox) / sc, (sy - oy) / sc)

    running = True
    while running:
        dt = CLOCK.tick(FPS) / 1000.0
        ww, wh = WIN.get_size()
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                if app.mode == 'game' and app.game and not app.game.over_saved:
                    app.write_game_save(mid=app.snapshot_mid())
                running = False
            elif e.type == pygame.VIDEORESIZE:
                # поворот экрана: пересоздаём окно под новый размер,
                # иначе Android отдаёт старую поверхность и экран темнеет
                try:
                    WIN = pygame.display.set_mode((e.w, e.h), pygame.RESIZABLE)
                except Exception:
                    WIN = pygame.display.set_mode((e.w, e.h))
            elif (e.type in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP,
                             pygame.MOUSEMOTION)
                  and getattr(e, 'touch', False)):
                continue  # дубль касания: палец обрабатываем через FINGER-события
            elif app.mode == 'splash':
                if e.type in (pygame.KEYDOWN, pygame.MOUSEBUTTONDOWN,
                              pygame.FINGERDOWN):
                    app.mode = 'menu' if app.save.get('name') else 'name'
            elif app.mode == 'name':
                if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                    app.click(to_surf(e.pos))
                elif e.type == pygame.FINGERDOWN:
                    app.click(to_surf((e.x * ww, e.y * wh)))
                elif e.type == pygame.TEXTINPUT:
                    ch = e.text.strip()
                    if ch and len(app.typed) < 14:
                        app.typed += ch
                elif e.type == pygame.KEYDOWN:
                    if e.key == pygame.K_BACKSPACE:
                        app.typed = app.typed[:-1]
                    elif e.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                        if (app.typed or '').strip():
                            app.confirm_name()
            elif app.mode in ('menu', 'select', 'shop', 'inv'):
                if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                    app.click(to_surf(e.pos))
                elif e.type == pygame.FINGERDOWN:
                    app.click(to_surf((e.x * ww, e.y * wh)))
                elif (e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE
                      and app.mode in ('select', 'shop', 'inv')):
                    app.mode = 'menu'
                elif (e.type == pygame.KEYDOWN and e.key == pygame.K_LEFT
                      and app.mode == 'select'):
                    app.sel_page = max(0, app.sel_page - 1)
                elif (e.type == pygame.KEYDOWN and e.key == pygame.K_RIGHT
                      and app.mode == 'select'):
                    app.sel_page = min(19, app.sel_page + 1)
                elif (e.type == pygame.KEYDOWN and e.key == pygame.K_m):
                    app.toggle_sound()
                elif (e.type == pygame.KEYDOWN and e.key == pygame.K_RETURN
                      and app.mode == 'menu'):
                    if app.save.get('level', 0) >= 1:
                        app.start_continue()
                    else:
                        app.start_new()
            else:
                g = app.game
                if g.dlg:
                    if e.type in (pygame.KEYDOWN, pygame.MOUSEBUTTONDOWN,
                                  pygame.FINGERDOWN):
                        g.dlg_advance()
                    continue
                if g.state in ('play', 'boss'):
                    if e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE:
                        app.to_menu()
                    elif e.type == pygame.KEYDOWN and e.key == pygame.K_m:
                        app.toggle_sound()
                    elif e.type == pygame.FINGERDOWN:
                        g.pointer_down(e.finger_id, to_surf((e.x * ww, e.y * wh)))
                    elif e.type == pygame.FINGERMOTION:
                        g.pointer_move(e.finger_id, to_surf((e.x * ww, e.y * wh)))
                    elif e.type == pygame.FINGERUP:
                        g.pointer_up(e.finger_id)
                    elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                        g.pointer_down('m', to_surf(e.pos))
                    elif e.type == pygame.MOUSEMOTION and e.buttons[0]:
                        g.pointer_move('m', to_surf(e.pos))
                    elif e.type == pygame.MOUSEBUTTONUP and e.button == 1:
                        g.pointer_up('m')
                elif g.state == 'upgrade':
                    if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                        g.choose_upgrade(to_surf(e.pos))
                    elif e.type == pygame.FINGERDOWN:
                        g.choose_upgrade(to_surf((e.x * ww, e.y * wh)))
                elif g.state in ('over', 'win'):
                    if e.type in (pygame.KEYDOWN, pygame.MOUSEBUTTONDOWN,
                                  pygame.FINGERDOWN):
                        app.to_menu()
        app.update(dt)
        app.draw(SURF, pygame.time.get_ticks() / 1000.0)
        # Рендер: при широком окне игра поворачивается в альбомный режим
        ww, wh = WIN.get_size()
        frame = pygame.transform.rotate(SURF, -90) if ww >= wh else SURF
        sc = min(ww / frame.get_width(), wh / frame.get_height())
        fs = (max(1, int(frame.get_width() * sc)),
              max(1, int(frame.get_height() * sc)))
        scaled = pygame.transform.scale(frame, fs)
        ox = (ww - fs[0]) // 2
        oy = (wh - fs[1]) // 2
        if app.mode == 'game' and app.game.shake > 0.5:
            ox += random.randint(-int(app.game.shake), int(app.game.shake))
            oy += random.randint(-int(app.game.shake), int(app.game.shake))
        WIN.fill((0, 0, 0))
        WIN.blit(scaled, (ox, oy))
        pygame.display.flip()
    pygame.quit()


if __name__ == "__main__":
    main()
