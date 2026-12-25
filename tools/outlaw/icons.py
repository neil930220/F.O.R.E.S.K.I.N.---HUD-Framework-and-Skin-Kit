"""The small pictures as SVG, all in a 64 x 64 square, white; `K` cuts a hole."""
import math


def hole(shape, cut):
    """shape with cut taken out of it"""
    hole.n += 1
    return ('<mask id="m%d"><rect x="-10" y="-10" width="200" height="200" fill="#fff"/><g fill="#000" stroke="#000">%s</g></mask><g mask="url(#m%d)">%s</g>' % (hole.n, cut, hole.n, shape))


hole.n = 0


def star(n, r, q, cx=32, cy=32, turn=-90):
    p = []
    for i in range(2 * n):
        a = math.radians(turn + 180 * i / n)
        k = r if i % 2 == 0 else q
        p.append('%.2f,%.2f' % (cx + k * math.cos(a), cy + k * math.sin(a)))
    return '<polygon points="%s"/>' % ' '.join(p)


def path(d, w=None, **k):
    if w is None:
        return '<path d="%s"/>' % d
    return '<path d="%s" fill="none" stroke="#fff" stroke-width="%g" stroke-linecap="%s" stroke-linejoin="round"/>' % (d, w, k.get('cap', 'round'))


def cutpath(d, w):
    return '<path d="%s" fill="none" stroke-width="%g" stroke-linecap="round" stroke-linejoin="round"/>' % (d, w)


HEART = 'M32 55 C20 45 8 36 8 23 C8 14 15 9 21.5 9 C26.5 9 30 12 32 16 C34 12 37.5 9 42.5 9 C49 9 56 14 56 23 C56 36 44 45 32 55 Z'
CORES = {
    'heart': path(HEART),
    'eye': hole(path('M3 32 C12 18 22 13 32 13 C42 13 52 18 61 32 C52 46 42 51 32 51 C22 51 12 46 3 32 Z'), cutpath('M25 25 L39 39 M39 25 L25 39', 5.5)),
    'bolt': path('M38 5 L15 36 L29 36 L22 59 L49 25 L34 25 Z'),
    'rads': '<circle cx="32" cy="32" r="5.5"/>' + ''.join(
        '<path d="M%.2f %.2f A10 10 0 0 1 %.2f %.2f L%.2f %.2f A27 27 0 0 0 %.2f %.2f Z"/>' % sum((
            (32 + 10 * math.cos(math.radians(a - 30)), 32 + 10 * math.sin(math.radians(a - 30))),
            (32 + 10 * math.cos(math.radians(a + 30)), 32 + 10 * math.sin(math.radians(a + 30))),
            (32 + 27 * math.cos(math.radians(a + 30)), 32 + 27 * math.sin(math.radians(a + 30))),
            (32 + 27 * math.cos(math.radians(a - 30)), 32 + 27 * math.sin(math.radians(a - 30)))), ()) for a in (-90, 30, 150)),
    'lungs': path('M29 8 L35 8 L35 24 C38 25 40 24 41 20 C43 15 47 15 51 21 C57 30 60 42 59 51 C58 56 53 56 47 52 C41 48 37 44 36 32 L35 29 L32 27 L29 29 L28 32 C27 44 23 48 17 52 C11 56 6 56 5 51 '
                  'C4 42 7 30 13 21 C17 15 21 15 23 20 C24 24 26 25 29 24 Z'),
}
HAT = 'M4 27 C12 31 18 30 20 27 C20 18 22 8 28 8 C30 8 31 10 32 10 C33 10 34 8 36 8 C42 8 44 18 44 27 C46 30 52 31 60 27 C58 35 46 39 32 39 C18 39 6 35 4 27 Z'
HATMAN = hole(path(HAT) + path('M18 40 C22 42 27 43 32 43 C37 43 42 42 46 40 C46 50 40 58 32 58 C24 58 18 50 18 40 Z'),
              cutpath('M20 29 C28 32 36 32 44 29', 2.2) + cutpath('M23 45 L28 46 M41 45 L36 46', 2.6) + '<path d="M25 53 C28 49 31 50 32 51 C33 50 36 49 39 53 C36 53 34 53 32 54 C30 53 28 53 25 53 Z"/>')
# the messages' own pictures: the category 0 .. 8, 10 done, 11 failed
GLYPHS = [
    # 0 a word from the wire: telegraph key ... kept simple: a speaking hand bill
    hole(path('M14 6 L46 6 L54 14 L54 58 L14 58 Z'), cutpath('M22 20 L44 20 M22 29 L46 29 M22 38 L46 38 M22 47 L36 47', 3.4)),
    # 1 saved: a pocket watch
    hole('<circle cx="32" cy="38" r="22"/><rect x="28" y="9" width="8" height="8"/>' + path('M25 8 C25 1 39 1 39 8', 3.2), '<circle cx="32" cy="38" r="16.5"/>') +
    path('M32 38 L32 27 M32 38 L40 42', 3.6) + '<circle cx="32" cy="38" r="2.6"/>',
    # 2 warning
    hole(path('M32 5 L61 57 L3 57 Z'), cutpath('M32 24 L32 40', 6) + '<circle cx="32" cy="49" r="3.4"/>'),
    # 3 picked up, 4 gone: a satchel with an arrow
    hole(path('M8 26 C8 20 12 18 16 18 L48 18 C52 18 56 20 56 26 L56 50 C56 55 53 58 48 58 L16 58 C11 58 8 55 8 50 Z') + path('M20 18 C20 4 44 4 44 18', 4), cutpath('M8 32 C20 40 44 40 56 32', 2.6) + '<path d="M28 34 h8 v9 h-8 z"/>'),
    hole(path('M8 26 C8 20 12 18 16 18 L48 18 C52 18 56 20 56 26 L56 50 C56 55 53 58 48 58 L16 58 C11 58 8 55 8 50 Z') + path('M20 18 C20 4 44 4 44 18', 4), cutpath('M22 38 L42 38', 6)),
    # 5 a place: a sign post
    '<rect x="29" y="4" width="6" height="56"/>' + path('M10 10 L48 10 L58 18 L48 26 L10 26 Z') + path('M54 31 L20 31 L10 38 L20 45 L54 45 Z'),
    # 6 karma
    HATMAN,
    # 7 challenge: a star badge
    hole(star(5, 28, 12.5) + ''.join('<circle cx="%.1f" cy="%.1f" r="4.4"/>' % (32 + 28 * math.cos(math.radians(-90 + 72 * i)), 32 + 28 * math.sin(math.radians(-90 + 72 * i))) for i in range(5)),
         '<circle cx="32" cy="32" r="7.5"/>') + '<circle cx="32" cy="32" r="4"/>',
    # 8 a quest: a scroll
    hole(path('M14 10 C14 5 20 5 20 10 L20 48 L52 48 C52 55 48 58 44 58 L18 58 C13 58 12 54 12 50 Z M20 6 L48 6 C52 6 54 9 54 13 L48 13 L48 45 L20 45 Z'), cutpath('M27 18 L42 18 M27 26 L42 26 M27 34 L37 34', 3.2)),
    # 9 spare: a horseshoe
    path('M16 56 C8 36 8 10 32 10 C56 10 56 36 48 56', 9, cap='butt'),
    # 10 done
    path('M10 34 L26 50 L55 14', 8.5),
    # 11 failed
    path('M14 14 L50 50 M50 14 L14 50', 8.5),
]
STATUS = {
    'armor': path('M20 6 L27 10 C30 12 34 12 37 10 L44 6 L56 14 L51 26 L49 25 L49 57 L15 57 L15 25 L13 26 L8 14 Z'),
    'helmet': hole(path('M8 44 C6 22 16 8 34 8 C50 8 58 20 58 36 L58 44 L46 44 L46 38 C40 36 32 38 30 48 L12 48 C9 48 8 47 8 44 Z'), cutpath('M16 28 C22 18 32 15 42 17', 3)),
    'load': path('M24 14 a8 8 0 1 1 16 0 a8 8 0 0 1 -2 5 L50 19 L58 57 L6 57 L14 19 L26 19 a8 8 0 0 1 -2 -5 Z M28.5 14 a3.5 3.5 0 1 0 7 0 a3.5 3.5 0 1 0 -7 0 Z'.replace(' M28.5', ' M28.5')),
    'shield': path('M32 5 C40 11 48 13 56 13 C56 36 50 50 32 60 C14 50 8 36 8 13 C16 13 24 11 32 5 Z'),
}
STATUS['load'] = hole(path('M14 21 L50 21 L58 57 L6 57 Z') + '<circle cx="32" cy="14" r="9"/>', '<circle cx="32" cy="14" r="4"/>' + cutpath('M24 48 L24 32 M24 32 L20 36 M24 32 L28 36', 0.01) +
                      cutpath('M32 31 L32 48 M25 41 L32 48 L39 41', 4.5))
# whose company you are in: a person, a dog, a machine
MATES = [
    HATMAN,
    hole(path('M10 30 L16 6 L28 17 L40 17 L52 6 L56 30 C54 40 48 44 44 48 C41 56 37 59 33 59 C28 59 24 56 21 48 C16 44 11 40 10 30 Z'), '<circle cx="24" cy="31" r="3"/><circle cx="42" cy="31" r="3"/><path d="M28 47 L38 47 L33 52 Z"/>'),
    hole('<circle cx="32" cy="34" r="19"/>' + path('M32 16 L32 3 M18 22 L6 8 M46 22 L58 8 M14 40 L3 48 M50 40 L61 48', 3), '<circle cx="32" cy="34" r="7.5"/>' + cutpath('M17 27 L22 29 M47 27 L42 29 M24 47 L40 47', 2.4)) + '<circle cx="32" cy="34" r="3.6"/>',
]
SKULL = hole(path('M32 5 C15 5 7 16 7 29 C7 37 11 41 16 44 L17 56 L25 58 L27 52 L30 52 L30 59 L34 59 L34 52 L37 52 L39 58 L47 56 L48 44 C53 41 57 37 57 29 C57 16 49 5 32 5 Z'),
             '<ellipse cx="21" cy="30" rx="7" ry="7.5"/><ellipse cx="43" cy="30" rx="7" ry="7.5"/><path d="M32 36 L28 45 L36 45 Z"/>')
