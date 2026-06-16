import fdb
import os

DB_HOST = 'localhost'
DB_NAME = r"C:\Users\Aluno\Downloads\otavio\Back_otavio-main\BANCO.FDB"
DB_USER = 'SYSDBA'
DB_PASSWORD = 'sysdba'

try:
    con = fdb.connect(
        host=DB_HOST,
        database=DB_NAME,
        user=DB_USER,
        password=DB_PASSWORD
    )
    cur = con.cursor()
    cur.execute("SELECT ID_USUARIO, NOME, EMAIL, SENHA, ATIVO, CONTA_CONFIRMADA, BLOQUEADO FROM USUARIO")
    rows = cur.fetchall()
    print("\n=== Usuários cadastrados ===")
    for row in rows:
        print(f"ID: {row[0]}, Nome: {row[1]}, Email: {row[2]}, ATIVO: {row[4]}, CONFIRMADO: {row[5]}, BLOQUEADO: {row[6]}")
    con.close()
except Exception as e:
    print(f"Erro: {e}")