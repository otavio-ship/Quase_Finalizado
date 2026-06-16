import fdb
from flask import Flask
from flask_cors import CORS

# Cria o app UMA VEZ
app = Flask(__name__)

# Configurações
app.config.from_pyfile('config.py')

# CORS
CORS(
    app,
    supports_credentials=True,
    origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:5174",
        "http://127.0.0.1:5174",
        "http://localhost:3000",
        "http://127.0.0.1:3000"
    ]
)

# Teste da conexão
try:
    con = fdb.connect(
        host=app.config['DB_HOST'],
        database=app.config['DB_NAME'],
        user=app.config['DB_USER'],
        password=app.config['DB_PASSWORD']
    )
    print("Conectado com sucesso")
    con.close()
except Exception as e:
    print(f"Erro na conexão: {e}")

# Importa rotas por último
from view import *  # noqa: F401,F403
from lanche_routes import *  # noqa: F401,F403


if __name__ == '__main__':
    app.run(
        host='0.0.0.0',
        port=5000,
        debug=True
    )