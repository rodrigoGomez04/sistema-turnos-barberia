import requests

def obtener_feriados(anio):

    url = f"https://api.argentinadatos.com/v1/feriados/{anio}"
    
    try:
        respuesta = requests.get(url, timeout=5)

        if respuesta.status_code == 200:
            feriados = respuesta.json()
            return feriados

        else:
            return None
    except requests.RequestException:
        return None
        
def es_feriado(fecha):

    feriados = obtener_feriados(fecha.year)

    if feriados is None:
        return None

    for feriado in feriados:
        if feriado["fecha"] == fecha.strftime("%Y-%m-%d"):
            return True

    return False