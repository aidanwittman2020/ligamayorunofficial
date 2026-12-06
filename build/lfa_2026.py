"""Temporada 2026 de la LFA: resultados y líderes, tomados de stats.lfa.mx (calendario 2026 y «All stats», consultados el 5 de diciembre de 2026)."""
# (ronda, fecha, visitante, pts visitante, pts local, local, estadio)
RES = [
    ('1', '9 abr', 'DIN', 19, 21, 'OSO', 'Estadio Banorte'), ('1', '11 abr', 'REY', 14, 9, 'GAL', 'Olímpico de Querétaro'), ('1', '11 abr', 'RAP', 21, 38, 'CAU', 'Olímpico UACH'),
    ('2', '18 abr', 'GAL', 7, 30, 'DIN', 'Jorge A. Castro'), ('2', '18 abr', 'MEX', 0, 21, 'RAP', 'Club Comanches'), ('2', '18 abr', 'OSO', 20, 27, 'CAU', 'Olímpico UACH'),
    ('3', '25 abr', 'MEX', 3, 33, 'GAL', 'Olímpico de Querétaro'), ('3', '25 abr', 'DIN', 40, 29, 'RAP', 'Club Comanches'), ('3', '26 abr', 'OSO', 24, 14, 'REY', 'Tec Guadalajara'),
    ('4', '2 may', 'MEX', 10, 34, 'OSO', 'Estadio Banorte'), ('4', '2 may', 'GAL', 20, 31, 'RAP', 'Club Comanches'), ('4', '3 may', 'CAU', 20, 6, 'REY', 'Tec Guadalajara'),
    ('5', '9 may', 'GAL', 6, 54, 'CAU', 'Olímpico UACH'), ('5', '9 may', 'DIN', 31, 23, 'MEX', 'Tec CCM'), ('5', '9 may', 'RAP', 25, 16, 'REY', 'Tec Guadalajara'),
    ('6', '16 may', 'CAU', 25, 14, 'DIN', 'Jorge A. Castro'), ('6', '16 may', 'REY', 45, 16, 'MEX', 'Tec CCM'), ('6', '16 may', 'RAP', 18, 44, 'OSO', 'Estadio Banorte'),
    ('7', '23 may', 'OSO', 26, 14, 'GAL', 'Olímpico de Querétaro'), ('7', '23 may', 'REY', 22, 25, 'DIN', 'Olímpico de Saltillo'), ('7', '23 may', 'CAU', 23, 24, 'MEX', 'Tec CCM'),
    ('SF', '30 may', 'RAP', 22, 25, 'CAU', 'Olímpico UACH'), ('SF', '30 may', 'DIN', 5, 33, 'OSO', 'Estadio Gaspar Mass'),
    ('F', '7 jun', 'OSO', 12, 24, 'CAU', 'Olímpico UACH'),
]
RONDA = {'SF': 'Semifinales', 'F': 'Tazón México IX'}

# Líderes de toda la temporada 2026 (incluye playoffs): (categoría, unidad, [(jugador, equipo, valor)])
LIDERES = [
    ('Yardas por pase', 'yds', [('Shelton Ross Eppler', 'OSO', 2366), ('Jeremy Lamar Johnson', 'CAU', 2326), ('Erick Javier Niño de la Rosa', 'DIN', 1476), ('Silas Graham Cruse', 'RAP', 1179), ('Abel Alejandro García Rosado', 'REY', 1049)]),
    ('Touchdowns de pase', 'TD', [('Jeremy Lamar Johnson', 'CAU', 22), ('Shelton Ross Eppler', 'OSO', 20), ('Erick Javier Niño de la Rosa', 'DIN', 13), ('Silas Graham Cruse', 'RAP', 9), ('Brandon Lee Kyles', 'MEX', 6)]),
    ('Yardas por tierra', 'yds', [('Chance Leon Bell', 'DIN', 439), ('Timothy Howard Whitfield', 'OSO', 369), ('Julio César Covarrubias Elizondo', 'CAU', 325), ('Lee-Parker Chancellor', 'GAL', 289), ('Brandon Walter Calzoncit Hernández', 'DIN', 257)]),
    ('Touchdowns por tierra', 'TD', [('Timothy Howard Whitfield', 'OSO', 6), ('Abel Alejandro García Rosado', 'REY', 5), ('Chance Leon Bell', 'DIN', 4), ('Julio César Covarrubias Elizondo', 'CAU', 3), ('Lee-Parker Chancellor', 'GAL', 3)]),
    ('Yardas por recepción', 'yds', [('Keyon Jacobe Lesane Sr.', 'CAU', 806), ('Torin Miles Justice', 'OSO', 613), ('Kelvin Michel McKnight Jr.', 'OSO', 607), ('Juwan Anthony Manigo', 'CAU', 534), ('Naseim Sayf Zaidi Brantley', 'CAU', 461)]),
    ('Recepciones', 'rec', [('Torin Miles Justice', 'OSO', 50), ('Keyon Jacobe Lesane Sr.', 'CAU', 46), ('Juwan Anthony Manigo', 'CAU', 42), ('Kelvin Michel McKnight Jr.', 'OSO', 39), ('Terryon Lionel Robinson', 'CAU', 38)]),
    ('Touchdowns por recepción', 'TD', [('Keyon Jacobe Lesane Sr.', 'CAU', 12), ('Kelvin Michel McKnight Jr.', 'OSO', 6), ('David Zorrilla Arango', 'DIN', 5), ('Thomas Gene Auger', 'OSO', 5), ('Juwan Anthony Manigo', 'CAU', 4)]),
    ('Tackles totales', 'tac', [('Vincent Charles Paige Sullivan', 'DIN', 68), ('Esteban Hidekel Solares Orozco', 'RAP', 60), ('Leondre Darnell Crosby', 'CAU', 58), ('Alexis Sebastián Ramos Rubio', 'CAU', 53), ('Keenan Samuel Wolf', 'GAL', 53)]),
    ('Sacks', 'sacks', [('Yohanna Ibrahim Ghaifan', 'CAU', 5), ('Bryan Austin Rice', 'REY', 4), ('Rakweon Ramsey', 'REY', 4), ("Tramel O'Bryant Logan Jr.", 'MEX', 4), ('Máximo Guillermo González Sánchez', 'CAU', 3)]),
    ('Intercepciones', 'INT', [('Cornelius Rishad Goode', 'CAU', 3), ('Marquise Daevion Manning', 'GAL', 3), ('Michael Roshon Brewer', 'RAP', 3), ('Jorge Luis Revuelto González', 'CAU', 2), ('Kenneth Geron Solomon II', 'DIN', 2)]),
]


def standings():
    """Tabla de la temporada regular 2026 calculada con los resultados."""
    T = {}
    for r, d, a, sa, sh, h, _ in RES:
        if not r.isdigit():
            continue
        for k, pf, pa in ((a, sa, sh), (h, sh, sa)):
            t = T.setdefault(k, [0, 0, 0, 0])
            t[0 if pf > pa else 1] += 1
            t[2] += pf
            t[3] += pa
    return T
