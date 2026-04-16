from flask import Flask, render_template, request, jsonify
import requests

app = Flask(__name__)

POKEAPI_URL = "https://pokeapi.co/api/v2/pokemon/"

TYPE_CHART = {
    "normal":   {"rock": 0.5, "ghost": 0, "steel": 0.5},
    "fire":     {"fire": 0.5, "water": 0.5, "grass": 2, "ice": 2, "bug": 2, "rock": 0.5, "dragon": 0.5, "steel": 2},
    "water":    {"fire": 2, "water": 0.5, "grass": 0.5, "ground": 2, "rock": 2, "dragon": 0.5},
    "electric": {"water": 2, "electric": 0.5, "grass": 0.5, "ground": 0, "flying": 2, "dragon": 0.5},
    "grass":    {"fire": 0.5, "water": 2, "grass": 0.5, "poison": 0.5, "ground": 2, "flying": 0.5, "bug": 0.5, "rock": 2, "dragon": 0.5, "steel": 0.5},
    "ice":      {"water": 0.5, "grass": 2, "ice": 0.5, "ground": 2, "flying": 2, "dragon": 2, "steel": 0.5},
    "fighting": {"normal": 2, "ice": 2, "poison": 0.5, "flying": 0.5, "psychic": 0.5, "bug": 0.5, "rock": 2, "ghost": 0, "dark": 2, "steel": 2, "fairy": 0.5},
    "poison":   {"grass": 2, "poison": 0.5, "ground": 0.5, "rock": 0.5, "ghost": 0.5, "steel": 0, "fairy": 2},
    "ground":   {"fire": 2, "electric": 2, "grass": 0.5, "poison": 2, "flying": 0, "bug": 0.5, "rock": 2, "steel": 2},
    "flying":   {"electric": 0.5, "grass": 2, "fighting": 2, "bug": 2, "rock": 0.5, "steel": 0.5},
    "psychic":  {"fighting": 2, "poison": 2, "psychic": 0.5, "dark": 0, "steel": 0.5},
    "bug":      {"fire": 0.5, "grass": 2, "fighting": 0.5, "flying": 0.5, "psychic": 2, "ghost": 0.5, "dark": 2, "steel": 0.5, "fairy": 0.5},
    "rock":     {"fire": 2, "ice": 2, "fighting": 0.5, "ground": 0.5, "flying": 2, "bug": 2, "steel": 0.5},
    "ghost":    {"normal": 0, "psychic": 2, "ghost": 2, "dark": 0.5},
    "dragon":   {"dragon": 2, "steel": 0.5, "fairy": 0},
    "dark":     {"fighting": 0.5, "psychic": 2, "ghost": 2, "dark": 0.5, "fairy": 0.5},
    "steel":    {"fire": 0.5, "water": 0.5, "electric": 0.5, "ice": 2, "rock": 2, "steel": 0.5, "fairy": 2},
    "fairy":    {"fire": 0.5, "fighting": 2, "poison": 0.5, "dragon": 2, "dark": 2, "steel": 0.5},
}

def get_pokemon_data(nombre):
    r = requests.get(f"{POKEAPI_URL}{nombre.lower().strip()}")
    if r.status_code != 200:
        return None
    d = r.json()
    return {
        "nombre": d["name"].capitalize(),
        "id": d["id"],
        "imagen": d["sprites"]["other"]["official-artwork"]["front_default"],
        "sprite": d["sprites"]["front_default"],
        "tipos": [t["type"]["name"] for t in d["types"]],
        "altura": d["height"] / 10,
        "peso": d["weight"] / 10,
        "stats": {s["stat"]["name"]: s["base_stat"] for s in d["stats"]},
        "habilidades": [a["ability"]["name"].replace("-", " ").capitalize() for a in d["abilities"]],
        "hp": next(s["base_stat"] for s in d["stats"] if s["stat"]["name"] == "hp"),
        "ataque": next(s["base_stat"] for s in d["stats"] if s["stat"]["name"] == "attack"),
        "defensa": next(s["base_stat"] for s in d["stats"] if s["stat"]["name"] == "defense"),
        "sp_atk": next(s["base_stat"] for s in d["stats"] if s["stat"]["name"] == "special-attack"),
        "sp_def": next(s["base_stat"] for s in d["stats"] if s["stat"]["name"] == "special-defense"),
        "velocidad": next(s["base_stat"] for s in d["stats"] if s["stat"]["name"] == "speed"),
    }

def calcular_efectividad(tipo_ataque, tipos_defensor):
    mult = 1.0
    chart = TYPE_CHART.get(tipo_ataque, {})
    for t in tipos_defensor:
        mult *= chart.get(t, 1.0)
    return mult

def simular_batalla(p1, p2):
    turnos = []
    hp1 = p1["hp"] * 2
    hp2 = p2["hp"] * 2
    ronda = 0
    while hp1 > 0 and hp2 > 0 and ronda < 30:
        ronda += 1
        ef1 = max(calcular_efectividad(t, p2["tipos"]) for t in p1["tipos"])
        dano1 = max(1, int((p1["ataque"] / p2["defensa"]) * 20 * ef1))
        hp2 -= dano1
        turnos.append({"atacante": p1["nombre"], "defensor": p2["nombre"], "dano": dano1, "efectividad": ef1, "hp_restante": max(0, hp2), "hp_max": p2["hp"] * 2})
        if hp2 <= 0:
            break
        ef2 = max(calcular_efectividad(t, p1["tipos"]) for t in p2["tipos"])
        dano2 = max(1, int((p2["ataque"] / p1["defensa"]) * 20 * ef2))
        hp1 -= dano2
        turnos.append({"atacante": p2["nombre"], "defensor": p1["nombre"], "dano": dano2, "efectividad": ef2, "hp_restante": max(0, hp1), "hp_max": p1["hp"] * 2})
    ganador = p1["nombre"] if hp2 <= 0 else p2["nombre"]
    return turnos, ganador

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/pokemon")
def pokemon():
    nombre = request.args.get("nombre", "").strip()
    if not nombre:
        return render_template("index.html", error="Ingresa un nombre o número.")
    data = get_pokemon_data(nombre)
    if not data:
        return render_template("index.html", error=f"No se encontró '{nombre}'.")
    return render_template("pokemon.html", pokemon=data)

@app.route("/batalla")
def batalla():
    return render_template("batalla.html")

@app.route("/api/batalla", methods=["POST"])
def api_batalla():
    body = request.json
    p1 = get_pokemon_data(body.get("pokemon1", ""))
    p2 = get_pokemon_data(body.get("pokemon2", ""))
    if not p1 or not p2:
        return jsonify({"error": "Uno o ambos Pokémon no encontrados"}), 400
    turnos, ganador = simular_batalla(p1, p2)
    return jsonify({"p1": p1, "p2": p2, "turnos": turnos, "ganador": ganador})

@app.route("/calculadora")
def calculadora():
    tipos = sorted(TYPE_CHART.keys())
    return render_template("calculadora.html", tipos=tipos)

@app.route("/api/dano", methods=["POST"])
def api_dano():
    body = request.json
    atk_tipo = body.get("tipo_ataque", "").lower()
    def_tipos = [t.lower() for t in body.get("tipos_defensor", [])]
    mult = 1.0
    chart = TYPE_CHART.get(atk_tipo, {})
    for t in def_tipos:
        mult *= chart.get(t, 1.0)
    if mult == 0:
        msg = "¡No tiene efecto!"
    elif mult >= 4:
        msg = "¡Súper efectivo x4! 💥💥"
    elif mult >= 2:
        msg = "¡Súper efectivo! 💥"
    elif mult == 1:
        msg = "Daño normal ⚔️"
    else:
        msg = "Poco efectivo... 🛡️"
    return jsonify({"multiplicador": mult, "mensaje": msg})

if __name__ == "__main__":
    app.run(debug=True)
