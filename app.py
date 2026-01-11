from flask import Flask, render_template, request, redirect, session
import sqlite3

# =====================
# CONFIGURAÇÃO DO APP
# =====================
app = Flask(__name__)
app.secret_key = "catole123"

# =====================
# TRATAR REQUISIÇÃO HEAD (IMPORTANTE PARA HOSPEDAGEM)
# =====================
@app.before_request
def tratar_head():
    if request.method == "HEAD":
        return "", 200

# =====================
# FUNÇÃO PARA DECIMAL (vírgula ou ponto)
# =====================
def decimal(valor):
    if not valor:
        return 0.0
    return float(valor.replace(",", "."))

# =====================
# BANCO DE DADOS
# =====================
def conectar_db():
    return sqlite3.connect("estoque.db")

def criar_tabelas():
    with conectar_db() as con:
        con.execute("""
            CREATE TABLE IF NOT EXISTS produtos (
                codigo TEXT PRIMARY KEY,
                nome TEXT,
                quantidade INTEGER,
                adicao REAL,
                olho TEXT,
                valor REAL
            )
        """)
        con.execute("""
            CREATE TABLE IF NOT EXISTS saidas (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                codigo TEXT,
                nome TEXT,
                adicao REAL,
                olho TEXT,
                quantidade INTEGER,
                tipo TEXT,
                valor REAL,
                data DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """)

criar_tabelas()

# =====================
# LOGIN
# =====================
@app.route("/", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        if request.form.get("usuario") == "alan" and request.form.get("senha") == "123":
            session["logado"] = True
            return redirect("/dashboard")
        return render_template("login.html", erro="Login inválido")

    return render_template("login.html")

# =====================
# DASHBOARD / PRODUTOS
# =====================
@app.route("/dashboard", methods=["GET", "POST"])
def dashboard():
    if not session.get("logado"):
        return redirect("/")

    con = conectar_db()
    cursor = con.cursor()

    if request.method == "POST":
        cursor.execute("""
            INSERT OR REPLACE INTO produtos
            (codigo, nome, quantidade, adicao, olho, valor)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            request.form["codigo"],
            request.form["nome"],
            int(request.form["quantidade"]),
            decimal(request.form["adicao"]),
            request.form["olho"],
            decimal(request.form["valor"])
        ))
        con.commit()

    produtos = cursor.execute("SELECT * FROM produtos").fetchall()
    con.close()

    return render_template("dashboard.html", produtos=produtos)

# =====================
# EDITAR PRODUTO
# =====================
@app.route("/editar/<codigo>", methods=["GET", "POST"])
def editar_produto(codigo):
    if not session.get("logado"):
        return redirect("/")

    con = conectar_db()
    cursor = con.cursor()

    if request.method == "POST":
        cursor.execute("""
            UPDATE produtos SET
                nome=?,
                quantidade=?,
                adicao=?,
                olho=?,
                valor=?
            WHERE codigo=?
        """, (
            request.form["nome"],
            int(request.form["quantidade"]),
            decimal(request.form["adicao"]),
            request.form["olho"],
            decimal(request.form["valor"]),
            codigo
        ))
        con.commit()
        con.close()
        return redirect("/dashboard")

    produto = cursor.execute(
        "SELECT * FROM produtos WHERE codigo=?", (codigo,)
    ).fetchone()

    con.close()
    return render_template("editar_produto.html", produto=produto)

# =====================
# SAÍDAS (VENDA / PERDA)
# =====================
@app.route("/saidas", methods=["GET", "POST"])
def saidas():
    if not session.get("logado"):
        return redirect("/")

    con = conectar_db()
    cursor = con.cursor()
    erro = None

    if request.method == "POST":
        codigo = request.form["codigo"]
        qtd_saida = int(request.form["quantidade"])
        tipo = request.form["tipo"]

        produto = cursor.execute("""
            SELECT nome, quantidade, adicao, olho, valor
            FROM produtos WHERE codigo=?
        """, (codigo,)).fetchone()

        if not produto:
            erro = "Produto não encontrado"
        elif produto[1] < qtd_saida:
            erro = "Quantidade insuficiente em estoque"
        else:
            nova_qtd = produto[1] - qtd_saida

            cursor.execute(
                "UPDATE produtos SET quantidade=? WHERE codigo=?",
                (nova_qtd, codigo)
            )

            cursor.execute("""
                INSERT INTO saidas
                (codigo, nome, adicao, olho, quantidade, tipo, valor)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                codigo,
                produto[0],
                produto[2],
                produto[3],
                qtd_saida,
                tipo,
                produto[4]
            ))

            con.commit()

    produtos = cursor.execute("SELECT * FROM produtos").fetchall()
    con.close()

    return render_template("saidas.html", produtos=produtos, erro=erro)

# =====================
# RELATÓRIOS
# =====================
@app.route("/relatorios")
def relatorios():
    if not session.get("logado"):
        return redirect("/")

    con = conectar_db()
    cursor = con.cursor()

    vendas = cursor.execute("""
        SELECT * FROM saidas WHERE tipo='Venda'
        ORDER BY data DESC
    """).fetchall()

    perdas = cursor.execute("""
        SELECT * FROM saidas WHERE tipo='Perda'
        ORDER BY data DESC
    """).fetchall()

    total_vendas = cursor.execute("""
        SELECT SUM(quantidade * valor)
        FROM saidas WHERE tipo='Venda'
    """).fetchone()[0] or 0

    con.close()

    return render_template(
        "relatorios.html",
        vendas=vendas,
        perdas=perdas,
        total_vendas=total_vendas
    )

# =====================
# EXCLUIR PRODUTO
# =====================
@app.route("/excluir/<codigo>")
def excluir_produto(codigo):
    if not session.get("logado"):
        return redirect("/")

    con = conectar_db()
    con.execute("DELETE FROM produtos WHERE codigo=?", (codigo,))
    con.commit()
    con.close()

    return redirect("/dashboard")

# =====================
# LOGOUT
# =====================
@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")

# =====================
# EXECUÇÃO
# =====================
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)
