# Importamos las herramientas necesarias e importamos db
import os
from dotenv import load_dotenv

# cargamos las variables de entorno
load_dotenv()

from flask import Flask, render_template, redirect, url_for
import db
from routes.auth import bp_auth
from routes.admin import bp_admin
from routes.reserva import bp_reserva
from routes.cliente import bp_cliente
from routes.barbero import bp_barbero
import decoradores
from extensiones import oauth
from services.usuarios import crear_admin_inicial

app = Flask(__name__)

app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY")

oauth.init_app(app)

oauth.register(
    name="google",
    client_id=os.getenv("GOOGLE_CLIENT_ID"),
    client_secret=os.getenv("GOOGLE_CLIENT_SECRET"),
    server_metadata_url="https://accounts.google.com/.well-known/openid-configuration",
    client_kwargs={"scope": "openid email profile"},
)
# creamos las tablas de la db
db.crear_tablas()

# creamos un usuario inicial
resultado, mensaje = crear_admin_inicial()
print(mensaje)

app.register_blueprint(bp_auth)
app.register_blueprint(bp_admin)
app.register_blueprint(bp_reserva)
app.register_blueprint(bp_cliente)
app.register_blueprint(bp_barbero)


# Direccionamos a login para que el usuario inicie sesion y acceda al sistema
@app.route("/")
def index():
    return redirect(url_for("auth.login"))


@app.route("/inicio")
@decoradores.login_required
def inicio():

    return render_template("inicio.html")


if __name__ == "__main__":
    app.run(debug=True)
