"""Seguidores en Instagram de los equipos de la LFA (y de la liga), una vez al día.

Usa la API oficial de Instagram (Business Discovery): con la cuenta profesional del sitio se puede leer
cuántos seguidores tiene otra cuenta profesional. Necesita dos secretos en GitHub:
  IG_TOKEN    token de acceso de la app de Meta (de preferencia de un usuario del sistema, que no caduca)
  IG_USER_ID  el id de la cuenta profesional de Instagram del sitio
Sin ellos no hace nada (la página se queda con el último corte guardado).
Cada corte queda en build/data/seguidores.json con su fecha, para mostrar cuánto subió cada equipo.
"""
import datetime
import json
import os
import urllib.parse
import urllib.request

P = os.path.join(os.path.dirname(__file__), 'data', 'seguidores.json')
API = 'https://graph.facebook.com/v21.0/'


def contar(uid, token, usuario):
    q = urllib.parse.urlencode({'fields': f'business_discovery.username({usuario}){{followers_count,username}}', 'access_token': token})
    with urllib.request.urlopen(API + uid + '?' + q, timeout=20) as r:
        return int(json.load(r)['business_discovery']['followers_count'])


def main():
    token, uid = os.environ.get('IG_TOKEN', '').strip(), os.environ.get('IG_USER_ID', '').strip()
    if not token or not uid:
        print('Seguidores: sin IG_TOKEN / IG_USER_ID; se queda el último corte.')
        return
    d = json.load(open(P, encoding='utf-8'))
    hoy = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=-6))).date().isoformat()  # hora del centro de México
    if d['cortes'] and d['cortes'][-1]['fecha'] == hoy and d['cortes'][-1].get('auto'):
        print('Seguidores: ya hay corte de hoy.')
        return
    cuentas = dict(d['cuentas'])
    if d.get('liga'):
        cuentas['LFA'] = d['liga']
    v, malos = {}, []
    for k, u in cuentas.items():
        try:
            v[k] = contar(uid, token, u)
        except Exception as ex:  # cuenta personal (no profesional), cambio de usuario o token vencido
            malos.append(f'{k} @{u}: {ex}')
    for m in malos:
        print('AVISO seguidores:', m)
    if not v:
        return
    ant = d['cortes'][-1]['v'] if d['cortes'] else {}
    for k in ant:  # si una cuenta falló hoy, se queda su último número para no sacarla del ranking
        v.setdefault(k, ant[k])
    d['cortes'].append({'fecha': hoy, 'fuente': 'Instagram (API oficial)', 'auto': True, 'v': v})
    d['cortes'] = d['cortes'][-400:]
    json.dump(d, open(P, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f'Seguidores: corte del {hoy} con {len(v)} cuentas.')


if __name__ == '__main__':
    main()
