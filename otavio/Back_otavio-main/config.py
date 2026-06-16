import fdb

SECRET_KEY = 'chave_secreta_projeto_vendas'

DB_HOST = 'localhost'
DB_NAME = r"C:\Users\Aluno\Downloads\otavio\Back_otavio-main\BANCO.FDB"
DB_USER = 'SYSDBA'
DB_PASSWORD = 'sysdba'

def get_db_connection():
    try:
        conn = fdb.connect(
            host=DB_HOST,
            database=DB_NAME,
            user=DB_USER,
            password=DB_PASSWORD,
        )
        return conn
    except Exception as e:
        print(f"Erro ao conectar no banco: {e}")
        return None