"""Historia de la LFA y de sus equipos (datos para build/lfa.py).

Fuentes: Wikipedia (artículos de la liga y de cada equipo, consultados el 1 dic 2026), Claro Sports, ESPN, Récord,
Milenio, Infobae, American Football International, Bloomberg Línea y Descubre (patrocinio de Finsus).
Temporadas: récord de temporada regular, lugar y resultado de playoffs. 2020: temporada cancelada por la pandemia tras
5 semanas; 2021: no se jugó.
"""

# temporadas: (año, nombre con que jugó, head coach, G, P, lugar, playoffs)
SEASONS = {
    'CAU': [(2023, 'Caudillos', 'Federico Landeros', 10, 0, '1°', 'Campeón: 10-0 a Dinos en el Tazón México VI'),
            (2024, 'Caudillos', 'Federico Landeros', 8, 0, '1°', 'Campeón: 34-14 a Raptors en el Tazón México VII'),
            (2025, 'Caudillos', 'Federico Landeros', 6, 2, '3°', 'Semifinal: perdió 24-27 en Monterrey ante Osos'),
            (2026, 'Caudillos', 'Federico Landeros', 5, 1, '1°', 'Campeón: 24-12 a Osos en el Tazón México IX')],
    'DIN': [(2017, 'Dinos', 'Guillermo Ruiz Burguete', 2, 5, '2° Norte', 'Ganó la final del Norte 13-10 a Raptors; perdió 18-24 ante Mayas en el Tazón México II'),
            (2018, 'Dinos', 'Carlos Cabral', 4, 3, '1° Norte', 'Final del Norte: perdió 6-21 ante Raptors'),
            (2019, 'Dinos', 'Javier Adame', 3, 5, '3° Norte', ''),
            (2020, 'Dinos', 'Javier Adame', 3, 2, '2° Norte', 'Temporada cancelada'),
            (2022, 'Dinos', 'Javier Adame', 5, 1, '1°', 'Semifinal: perdió 20-27 ante Gallos Negros'),
            (2023, 'Dinos', 'Javier Adame', 7, 3, '2°', 'Ganó 17-10 la semifinal a Reyes; perdió 0-10 ante Caudillos en el Tazón México VI'),
            (2024, 'Dinos', 'Javier Adame', 4, 4, '4°', 'Comodín: perdió 17-26 en Monterrey ante Fundidores'),
            (2025, 'Dinos', 'Javier Adame', 3, 5, '—', ''),
            (2026, 'Dinos', 'Javier Adame', 4, 2, '3°', 'Semifinal: perdió 5-33 ante Osos')],
    'GAL': [(2022, 'Gallos Negros', 'Félix Buendía', 1, 5, '6°', 'Ganó el comodín 14-7 a Mexicas y la semifinal 27-20 a Dinos; perdió 14-18 ante Fundidores en el Tazón México V'),
            (2023, 'Gallos Negros', 'Rubén Contreras', 1, 9, '9°', ''),
            (2024, 'Gallos Negros', 'Carlos Strevel', 3, 5, '7°', ''),
            (2025, 'Gallos Negros', 'Carlos Strevel', 2, 6, '7°', ''),
            (2026, 'Gallos Negros', 'Raúl Herrera', 1, 5, '6°', '')],
    'MEX': [(2016, 'Eagles', 'Antonio Sandoval', 3, 3, '3°', ''),
            (2017, 'Eagles', 'José Campuzano', 4, 3, '2° Centro', 'Final del Centro: perdió 18-48 ante Mayas'),
            (2018, 'Mexicas', 'Rafael Duk', 4, 3, '2° Centro', 'Campeón: ganó 27-17 a Mayas la final del Centro y 17-0 a Raptors el Tazón México III'),
            (2019, 'Mexicas', 'Enrique Zárate', 2, 6, '4° Centro', ''),
            (2020, 'Mexicas', 'Héctor Toxqui', 2, 3, '2° Centro', 'Temporada cancelada'),
            (2022, 'Mexicas', 'Héctor Toxqui', 4, 2, '3°', 'Comodín: perdió 7-14 ante Gallos Negros'),
            (2023, 'Mexicas', 'Héctor Toxqui', 3, 7, '8°', ''),
            (2024, 'Mexicas', 'Félix Buendía', 5, 3, '2°', 'Semifinal: perdió 17-24 ante Raptors'),
            (2025, 'Mexicas', 'Félix Buendía', 7, 1, '1°', 'Campeón: 13-12 a Osos en el Tazón México VIII'),
            (2026, 'Mexicas', 'Félix Buendía', 1, 5, '7°', '')],
    'OSO': [(2017, 'Fundidores', 'Leopoldo Treviño', 2, 5, '3° Norte', ''),
            (2018, 'Fundidores', 'Israel González', 2, 5, '3° Norte', ''),
            (2019, 'Fundidores', 'Israel González', 3, 5, '2° Norte', 'Final del Norte: perdió 47-53 en tiempo extra ante Raptors'),
            (2020, 'Fundidores', 'Carlos Strevel', 3, 2, '3° Norte', 'Temporada cancelada'),
            (2022, 'Fundidores', 'Carlos Strevel', 4, 2, '1°', 'Campeón: 30-27 a Raptors en semifinal y 18-14 a Gallos Negros en el Tazón México V'),
            (2023, 'Fundidores', 'Carlos Strevel / Jorge Valdez', 6, 4, '5°', 'Ganó el comodín 17-10 a Reds; perdió 20-34 la semifinal ante Caudillos'),
            (2024, 'Fundidores', 'Jorge Valdez', 4, 4, '5°', 'Ganó el comodín 26-17 a Dinos; perdió 12-20 la semifinal ante Caudillos'),
            (2025, 'Osos', 'Jorge Valdez', 6, 2, '2°', 'Ganó 27-24 la semifinal a Caudillos; perdió 12-13 ante Mexicas en el Tazón México VIII'),
            (2026, 'Osos', 'Jorge Valdez', 5, 1, '2°', 'Ganó 33-5 la semifinal a Dinos; perdió 12-24 ante Caudillos en el Tazón México IX')],
    'RAP': [(2016, 'Raptors', 'Rafael Duk', 4, 2, '2°', 'Perdió 13-29 ante Mayas en el Tazón México I'),
            (2017, 'Raptors', 'Rafael Duk', 5, 2, '1° Norte', 'Final del Norte: perdió 10-13 ante Dinos'),
            (2018, 'Raptors', 'Guillermo Gutiérrez', 3, 4, '2° Norte', 'Ganó 21-6 la final del Norte a Dinos; perdió 0-17 ante Mexicas en el Tazón México III'),
            (2019, 'Raptors', 'Guillermo Gutiérrez', 5, 2, '1° Norte', 'Ganó 53-47 en tiempo extra la final del Norte a Fundidores; perdió 16-20 ante Condors en el Tazón México IV'),
            (2020, 'Raptors', 'Guillermo Gutiérrez', 4, 1, '1° Norte', 'Temporada cancelada'),
            (2022, 'Raptors', 'Guillermo Gutiérrez', 4, 2, '4°', 'Ganó el comodín 26-6 a Reyes; perdió 27-30 la semifinal ante Fundidores'),
            (2023, 'Raptors', 'Guillermo Gutiérrez', 4, 6, '7°', ''),
            (2024, 'Raptors', 'Horacio García', 5, 3, '3°', 'Ganó 24-17 la semifinal a Mexicas; perdió 14-34 ante Caudillos en el Tazón México VII'),
            (2025, 'Raptors', 'Horacio García', 3, 5, '—', ''),
            (2026, 'Raptors', 'Horacio García', 3, 3, '4°', 'Semifinal: perdió 22-25 ante Caudillos')],
    'REY': [(2022, 'Reyes', 'Ernesto Alfaro', 3, 3, '5°', 'Comodín: perdió 6-26 ante Raptors'),
            (2023, 'Reyes', 'Ernesto Alfaro', 7, 3, '3°', 'Ganó el comodín 15-3 a Galgos; perdió 10-17 la semifinal ante Dinos'),
            (2024, 'Reyes', 'Carlos Rosado', 1, 7, '9°', ''),
            (2025, 'Reyes', '', 1, 7, '8°', ''),
            (2026, 'Reyes', 'Willy Valdovinos', 2, 4, '5°', '')],
}

# historia por equipo: datos y párrafos
TEAM = {
    'CAU': {'fundado': '1 de agosto de 2019', 'dueno': 'Jorge Ginther', 'antes': 'Fútbol Americano de México (FAM), 2020-2022',
            'estadios': 'Estadio Olímpico Universitario José Reyes Baeza (UACH), Chihuahua',
            'txt': ['Jorge Ginther, dueño y presidente, presentó al equipo el 1 de agosto de 2019 como expansión de la liga Fútbol Americano de México (FAM). El nombre lo eligieron los aficionados en una encuesta de Facebook, igual que los colores y el logo.',
                    'En la FAM ganaron sus cuatro juegos de 2020 antes de que la pandemia cancelara la temporada, y en 2022 fueron 5-3 con Federico Landeros como head coach. Cuando la FAM desapareció, en septiembre de 2022, entraron a la LFA para 2023.',
                    'Desde su llegada son el equipo a vencer: campeones invictos en 2023 y 2024 (ganaron sus primeros 22 partidos en la LFA, contando playoffs) y otra vez campeones en 2026. Con tres títulos, son el equipo más ganador de la liga.']},
    'DIN': {'fundado': '28 de septiembre de 2016', 'dueno': 'Francisco Javier Orozco', 'antes': '',
            'estadios': 'Olímpico Francisco I. Madero (2017-2021), Estadio de béisbol Francisco I. Madero (desde 2022, por un acuerdo con los Saraperos) y Jorge A. Castro Medina',
            'txt': ['Nacieron como expansión para la temporada 2017, en homenaje a los Dinosaurios de Saltillo que jugaron la Liga Nacional de Futbol Americano Master en 1995 y 1996. Les dicen «La Ola Morada».',
                    'En su primer año llegaron al Tazón México con récord perdedor (2-5): ganaron la final del Norte a Raptors y perdieron 18-24 ante Mayas. Volvieron a la final en 2023 y cayeron 0-10 ante Caudillos. Javier Adame, que era su coordinador de línea ofensiva, es head coach desde 2019.',
                    'Tienen dos rivalidades: el Clásico del Norte contra Fundidores/Osos, que viene de los Dinosaurios contra los Cerveceros de Monterrey en los 90, y el «Duelo Jurásico» contra Raptors.']},
    'GAL': {'fundado': '7 de diciembre de 2021', 'dueno': 'Marcelo Juaristi', 'antes': 'Condors (CDMX, 2016-2020)',
            'estadios': 'Estadio Olímpico de Querétaro',
            'txt': ['Vienen de los Condors, uno de los cuatro equipos fundadores de la LFA y campeones del Tazón México IV (2019). En noviembre de 2021 el grupo dueño del Querétaro de futbol compró la franquicia a Luis Nassar y la mudó a Querétaro; el 3 de febrero de 2022 la rebautizaron como Gallos Negros, y la liga la cuenta como un equipo nuevo.',
                    'En su primera temporada, con la base de jugadores de Condors y Félix Buendía como head coach, se metieron a playoffs con 1-5, ganaron dos partidos de visitante y llegaron al Tazón México V, que perdieron 14-18 ante Fundidores en Tijuana. Desde entonces no han vuelto a playoffs.']},
    'MEX': {'fundado': '4 de noviembre de 2015', 'dueno': 'Juan José Aguirre', 'antes': 'Eagles (2016-2017)',
            'estadios': 'Jesús Martínez «Palillo» (2016-2018, 2022-2024 y de nuevo desde 2027), Casco de Santo Tomás (2019) y Estadio ITESM CCM',
            'txt': ['Uno de los cuatro fundadores de la LFA. Empezaron como Eagles, con colores rojo y blanco pensando en la afición de las Águilas Blancas del IPN; en los dos primeros años la liga manejaba directamente a todos los equipos.',
                    'En octubre de 2017 los compró Marco Antonio Conde, director de la Universidad del Conde, y los renombró Mexicas, con rojo y negro. En 2018 ganaron su primer título, 17-0 a Raptors en el Tazón México III, en una temporada polémica: se negaron a jugar en la semana 3 contra Dinos por la lesión de un receptor y la liga los multó con 657,820 pesos.',
                    'Les dicen «La Sangre Mexica». En 2025, con Félix Buendía, terminaron primeros (7-1) y ganaron su segundo título, 13-12 a Osos en el Tazón México VIII, en Puebla.']},
    'OSO': {'fundado': '28 de septiembre de 2016 (como Fundidores)', 'dueno': 'Athlete Ownership Group (Ryan Kalil y Blake Griffin)', 'antes': 'Fundidores de Monterrey (2017-2024)',
            'estadios': 'Estadio Tecnológico (2017) y Estadio Banorte',
            'txt': ['Nacieron como Fundidores de Monterrey, en la misma expansión de 2017 que Dinos. El nombre recordaba a la Fundidora de Fierro y Acero, que operó de 1900 a 1986 donde hoy está el Parque Fundidora. En su segundo partido debutó con ellos Chad Johnson, exreceptor de la NFL, que anotó un touchdown de 41 yardas en su único juego.',
                    'Con Carlos Strevel ganaron su único título, 18-14 a Gallos Negros en el Tazón México V (2022), en Tijuana. Desde abril de 2023 el head coach es Jorge «Pelón» Valdez.',
                    'El 27 de enero de 2025 los compró el Athlete Ownership Group, encabezado por Ryan Kalil (exNFL) y Blake Griffin (exNBA), con socios como Christian McCaffrey, George Kittle, Sam Darnold y Luke Kuechly. Los renombraron Osos, en naranja y negro; los dueños anteriores, Fabián Marcos y José Luis Domene, se quedaron con una parte minoritaria. Como Osos llegaron a la final en 2025 y 2026, y perdieron las dos.']},
    'RAP': {'fundado': '4 de noviembre de 2015', 'dueno': 'Armando Zúñiga', 'antes': 'Raptors (CDMX) y Raptors de Naucalpan',
            'estadios': 'Jesús Martínez «Palillo» (2016-2017), José Ortega Martínez de la UVM Lomas Verdes (2018, 2020 y 2023), FES Acatlán (2019, 2022 y 2024) y Club Comanches, en Atizapán',
            'txt': ['Uno de los cuatro fundadores de la LFA. Les dicen «La Furia Verde». Son el equipo con más apariciones en playoffs de la liga, pero nunca han sido campeones: perdieron el Tazón México en 2016, 2018, 2019 y 2024.',
                    'Ganaron la División Norte en 2017, 2019 y 2020, y su quarterback Bruno Márquez fue el MVP de la liga en 2017 y 2019. Con Dinos juegan el «Duelo Jurásico», una de las rivalidades más importantes de la LFA.']},
    'REY': {'fundado': '20 de diciembre de 2021', 'dueno': 'Luis Orozco', 'antes': '',
            'estadios': 'La Fortaleza Azul (Zapopan) y Estadio Reyes Comude',
            'txt': ['Equipo de expansión para 2022, junto con los Galgos de Tijuana. Su primer head coach fue Ernesto Alfaro, bicampeón con Mayas, y su primer fichaje fue el pateador Gabriel Amavizca, que venía de los Hamilton Tiger-Cats de la CFL. Los colores, azul y oro, salen de la bandera y el escudo de Jalisco.',
                    'Llegaron a playoffs en sus dos primeras temporadas; en 2023 terminaron 7-3, ganaron el comodín a Galgos y perdieron la semifinal en Saltillo.']},
    'TOR': {'fundado': '11 de noviembre de 2026', 'dueno': 'Fernando Fonseca y Federico Arreola', 'antes': '', 'estadios': 'Estadio Borregos Santa Fe (Tec de Monterrey, Campus Santa Fe, CDMX)', 'txt': []},
    'PAN': {'fundado': 'diciembre de 2026', 'dueno': 'Por confirmar', 'antes': '', 'estadios': 'Por anunciar (primer tryout en el campo de los Redskins, Lomas Verdes)', 'txt': []},
    'MAK': {'fundado': '27 de noviembre de 2026', 'dueno': 'Rodrigo Chapur', 'antes': '', 'estadios': 'Coliseo Maya de la Universidad Anáhuac Cancún', 'txt': []},
}

# la liga
LEAGUE = [
    ('Cómo nació', ['La LFA fue idea de Juan Carlos Vázquez, excomentarista de Fox Sports y fan de la Liga Nacional de Futbol Americano Master de los 90. En 2015, con Edgar Zapata, juntó a un grupo de inversionistas para tener futbol americano profesional en la primavera, cuando no hay NFL, NCAA ni ONEFA. Fue la primera liga profesional del país en 20 años.',
                    'La primera temporada, 2016, tuvo cuatro equipos de la Ciudad de México: Eagles (hoy Mexicas), Raptors, Mayas y Condors, todos en el estadio «Palillo» Martínez. El primer juego fue el 21 de febrero de 2016 (Mayas 34-6 Raptors) y Mayas ganó el primer Tazón México, 29-13 a Raptors. Ese año el promedio de asistencia fue de unas 2,000 personas por partido.']),
    ('Crecimiento y pandemia', ['En 2017 llegaron Dinos de Saltillo y Fundidores de Monterrey, y la liga se dividió en Norte y Centro. En 2018 los equipos se empezaron a vender como franquicias, el Tazón México se jugó por primera vez en sede neutral (Estadio Azul) y la LFA firmó una carta de intención con la CFL de Canadá.',
                                '2019 trajo a Osos Toluca y Artilleros de Puebla, y a Alejandro Jaimes como comisionado. La temporada 2020 se suspendió tras cinco semanas por la pandemia y la de 2021 no se jugó; en ese lapso desaparecieron Mayas y Osos Toluca.',
                                'En 2022 Condors se mudó a Querétaro como Gallos Negros, entraron Reyes de Jalisco y Galgos de Tijuana, y la liga pasó a una sola tabla con seis equipos en playoffs. En 2023 llegaron Caudillos de Chihuahua, Reds y Jefes de Ciudad Juárez, que venían de la liga FAM.']),
    ('La LFA 2.0', ['En noviembre de 2025 el fondo estadounidense Global Sports Capital Partners (GSCP), de Michael MacDougall, anunció una inversión de más de 100 millones de dólares en siete años y tomó la operación diaria de la liga. En abril de 2026 Finsus se volvió el patrocinador principal por tres años, y la liga se llama LFA-Finsus (antes fue LFA Caliente).',
                    'La temporada 2026 se jugó con siete equipos; Arcángeles de Puebla quedó fuera dos días antes del Draft.']),
]
LEAGUE_FACTS = [('Fundación', '2016 (primer partido: 21 de febrero de 2016)'), ('Fundador', 'Juan Carlos Vázquez'), ('Comisionado', 'Gonzalo Sevilla (antes, Alejandro Jaimes desde 2019)'),
                ('Final', 'Tazón México'), ('Patrocinador', 'Finsus (LFA-Finsus)'), ('Operación', 'Global Sports Capital Partners (desde 2025)')]
MVP = {2016: 'Josué Martínez (WR)', 2017: 'Marco García (QB)', 2018: 'Guillermo Villalobos (WR)', 2019: 'Diego Pérez Arvizu (QB)', 2022: 'Martín Maldonado (DL)',
       2023: 'Octavio González (DE)', 2024: 'Jeremy Johnson (QB)', 2025: 'Colby Campbell (LB)', 2026: 'Dishon McNary (CB)'}
TAZON_COACH = {2016: 'Ernesto Alfaro', 2017: 'Ernesto Alfaro', 2018: 'Rafael Duk', 2019: 'Félix Buendía', 2022: 'Carlos Strevel', 2023: 'Federico Landeros',
               2024: 'Federico Landeros', 2025: 'Félix Buendía', 2026: 'Federico Landeros'}
RECORDS = [
    ('Más títulos', 'Caudillos de Chihuahua, 3 (2023, 2024 y 2026)'),
    ('Más apariciones en playoffs', 'Raptors, 7'),
    ('Más finales sin ganar', 'Raptors, 4 (2016, 2018, 2019 y 2024)'),
    ('Temporadas perfectas', 'Caudillos 2023 (10-0 y 2-0 en playoffs) y 2024 (8-0 y 2-0)'),
    ('Racha ganadora', 'Caudillos: sus primeros 22 partidos en la LFA (2023-2024)'),
    ('Coach con más títulos', 'Federico Landeros, 3 (Caudillos)'),
    ('Final más cerrada', 'Tazón México VIII (2025): Mexicas 13-12 Osos'),
    ('Paliza en la final', 'Tazón México VII (2024): Caudillos 34-14 Raptors'),
    ('Gol de campo más largo', 'Jesús «Bombas» Aguirre, 65 yardas'),
    ('MVP de la liga dos veces', 'Bruno Márquez, QB de Raptors (2017 y 2019)'),
]
GONE = [('Mayas CDMX', '2016-2019', 'Bicampeones (2016 y 2017). Desaparecieron en 2021 tras mudarse a Puebla.'),
        ('Condors CDMX', '2016-2020', 'Campeones en 2019. Se mudaron a Querétaro y hoy son Gallos Negros.'),
        ('Artilleros de Puebla', '2019-2020', 'Desaparecieron.'),
        ('Osos de Toluca', '2019-2020', 'Desaparecieron en 2021.'),
        ('Pioneros de Querétaro', '2020', 'Regresaron a la liga FAM.'),
        ('Galgos de Tijuana', '2022-2024', 'Desaparecieron.'),
        ('Jefes de Ciudad Juárez', '2023-2024', 'Desaparecieron.'),
        ('Reds CDMX', '2023', 'Desaparecieron.'),
        ('Arcángeles de Puebla', '2024-2025', 'Fuera de la temporada 2026.')]
SOURCES = [('Wikipedia (LFA)', 'https://en.wikipedia.org/wiki/Liga_de_F%C3%BAtbol_Americano_Profesional'),
           ('Claro Sports', 'https://www.clarosports.com/futbol-americano/lfa-palmares-y-campeones-liga-de-futbol-americano-profesional-de-mexico-resultados-tazon-mexico/'),
           ('Bloomberg Línea', 'https://www.bloomberglinea.com/linea-deportiva/fondo-de-capital-privado-apuesta-us100-millones-para-revitalizar-el-futbol-americano-en-mexico/'),
           ('Descubre (Finsus)', 'https://www.descubre.vc/noticia/finsus-se-convierte-en-el-patrocinador-principal-de-la-lfa-por-tres-a-os-2026-04-09'),
           ('Milenio', 'https://amp.milenio.com/deportes/americano/mexicas-de-la-ciudad-de-mexico-conquista-el-tazon-mexico-2025-de-lfa')]

# procedencia (como la escribe la LFA) -> equipo del sitio
ORIGIN = {'auténticos tigres uanl': ('14G', 'TIG'), 'itesm monterrey': ('14G', 'MTY'), 'águilas blancas ipn': ('14G', 'AGU'), 'burros blancos ipn': ('14G', 'BUR'),
          'unam cu': ('14G', 'PUM'), 'linces uvm': ('14G', 'UVM'), 'aztecas udlap': ('14G', 'UDL'), 'itesm cem': ('14G', 'CEM'), 'itesm ccm': ('14G', 'CCM'),
          'itesm guadalajara': ('14G', 'GDL'), 'itesm puebla': ('14G', 'PUE'), 'anáhuac méxico': ('14G', 'LAN'), 'anáhuac cancún': ('14G', 'LAC'),
          'lobos uac': ('NAC', 'UAC'), 'águilas uach': ('NAC', 'UCH'), 'unam acatlán': ('NAC', 'PAC'), 'búhos ipn': ('NAC', 'BUH'), 'anáhuac querétaro': ('NAC', 'LQR'),
          'tecos uag': ('NAC', 'TEC'), 'ulm': ('NAC', 'ULM'), 'frailes universidad del tepeyac': ('NAC', 'FRA'), 'universidad del tepeyac frailes': ('NAC', 'FRA')}
# otros programas mexicanos que ya no están en la Liga Mayor
OLD = {'itesm toluca': 'Borregos Toluca', 'itesm querétaro': 'Borregos Querétaro', 'leones negros udg': 'Leones Negros UdeG', 'fire gdl': 'Fire GDL'}
ROSTER_KEY = {'caudillos': 'CAU', 'dinos': 'DIN', 'gallos-negros': 'GAL', 'mexicas': 'MEX', 'osos': 'OSO', 'raptors': 'RAP', 'reyes': 'REY'}


def rosters(path):
    """Lee build/data/lfa_rosters_2026.txt -> {clave: [dict]}"""
    R, cur = {}, None
    for ln in open(path, encoding='utf-8'):
        ln = ln.rstrip('\n')
        if not ln or ln.startswith('# '):
            continue
        if ln.startswith('##'):
            cur = ROSTER_KEY[ln[2:]]
            R[cur] = []
            continue
        n, name, pos, h, w, u, nat = (ln.split('|') + [''] * 7)[:7]
        R[cur].append({'n': n, 'name': name, 'pos': pos, 'h': h, 'w': w, 'u': u if u != '-' else '', 'nat': nat})
    return R


# Línea del tiempo de la liga (pestaña Resumen de /lfa/historia/)
TIMELINE = [
    ('2015', 'La idea', 'Juan Carlos Vázquez, excomentarista de Fox Sports, junta con Edgar Zapata a un grupo de inversionistas para tener futbol americano profesional en la primavera, cuando no hay NFL, NCAA ni ONEFA.'),
    ('2016', 'Primera temporada', 'Cuatro equipos de la CDMX (Eagles, Raptors, Mayas y Condors) en el estadio «Palillo» Martínez. Primer juego: 21 de febrero, Mayas 34-6 Raptors. Mayas gana el primer Tazón México.'),
    ('2017', 'Llega el norte', 'Entran Dinos de Saltillo y Fundidores de Monterrey; la liga se divide en Norte y Centro. Mayas es bicampeón.'),
    ('2018', 'Franquicias y CFL', 'Los equipos se venden como franquicias, el Tazón México se juega por primera vez en sede neutral (Estadio Azul) y la LFA firma una carta de intención con la CFL de Canadá.'),
    ('2019', 'Más equipos', 'Llegan Osos Toluca y Artilleros de Puebla, y Alejandro Jaimes como comisionado. Condors gana su único título.'),
    ('2020–2021', 'La pandemia', 'La temporada 2020 se suspende tras cinco semanas y la de 2021 no se juega. Desaparecen Mayas y Osos Toluca.'),
    ('2022', 'Una sola tabla', 'Condors se muda a Querétaro como Gallos Negros, entran Reyes de Jalisco y Galgos de Tijuana. Seis equipos van a playoffs y Fundidores es campeón.'),
    ('2023–2024', 'La era de Caudillos', 'Caudillos de Chihuahua llega desde la liga FAM y gana sus primeros 22 partidos: campeón invicto en 2023 y 2024.'),
    ('2025', 'La LFA 2.0', 'El fondo estadounidense Global Sports Capital Partners (GSCP) anuncia una inversión de más de 100 millones de dólares en siete años y toma la operación de la liga. Mexicas gana 13-12 la final más cerrada de la historia.'),
    ('2026', 'LFA-Finsus', 'Finsus se vuelve el patrocinador principal por tres años. Se juega con siete equipos y Caudillos gana su tercer título.'),
    ('2027', 'Diez equipos', 'Llegan Toros Edomex, Makos de Cancún y Panteras CDMX, y la liga vuelve a tener diez equipos. Gonzalo Sevilla es el comisionado.'),
]


# Escudo (diseño propio) de cada equipo que ya no está en la liga
GONE_LOGO = {'Mayas CDMX': 'MAY', 'Condors CDMX': 'CON', 'Artilleros de Puebla': 'ART', 'Osos de Toluca': 'OST', 'Pioneros de Querétaro': 'PIO',
             'Galgos de Tijuana': 'GLG', 'Jefes de Ciudad Juárez': 'JEF', 'Reds CDMX': 'RED', 'Arcángeles de Puebla': 'ARC'}
