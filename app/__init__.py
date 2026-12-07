import os
from datetime import datetime
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, flash
from flask_wtf.csrf import CSRFProtect
from .models import db, Usuario, Pedido, ItemPedido, Insumo

csrf = CSRFProtect()
FLUXO_STATUS = ["Recebido", "Em preparo", "Pronto/Saiu", "Entregue"]


def login_obrigatorio(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if "usuario_id" not in session:
            return redirect(url_for("login"))
        return fn(*args, **kwargs)
    return wrapper


def create_app(test_config=None):
    app = Flask(__name__)
    app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-sabor-na-marmita-2026")
    app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get("DATABASE_URL", "sqlite:///sabor_marmita.db")
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

    if test_config:
        app.config.update(test_config)

    db.init_app(app)
    csrf.init_app(app)

    with app.app_context():
        db.create_all()
        if not Usuario.query.filter_by(username="operador.almoco").first():
            op = Usuario(username="operador.almoco")
            op.definir_senha(os.environ.get("DEMO_PASSWORD", "Marmita@2026"))
            db.session.add(op)
        if Insumo.query.count() == 0:
            db.session.add_all([
                Insumo(nome="Embalagem quentinha M", unidade="un", saldo_atual=12, estoque_minimo=20),
                Insumo(nome="Arroz branco", unidade="kg", saldo_atual=18, estoque_minimo=10),
            ])
        db.session.commit()

    @app.route("/", methods=["GET", "POST"])
    def login():
        if request.method == "POST":
            user = request.form.get("username", "").strip()
            senha = request.form.get("password", "")
            usuario = Usuario.query.filter_by(username=user).first()
            if usuario and usuario.verificar_senha(senha):
                session["usuario_id"] = usuario.id
                session["username"] = usuario.username
                return redirect(url_for("pedidos"))
            flash("Usuário ou senha inválidos.", "erro")
        return render_template("login.html")

    @app.route("/logout", methods=["POST"])
    @login_obrigatorio
    def logout():
        session.clear()
        return redirect(url_for("login"))

    @app.route("/pedidos", methods=["GET", "POST"])
    @login_obrigatorio
    def pedidos():
        if request.method == "POST":
            cliente = request.form.get("cliente", "").strip()
            canal = request.form.get("canal", "").strip()
            pagamento = request.form.get("pagamento", "").strip()
            descricao = request.form.get("descricao", "").strip()
            tamanho = request.form.get("tamanho", "").strip()
            observacao = request.form.get("observacao", "").strip()
            try:
                quantidade = int(request.form.get("quantidade", "0"))
            except ValueError:
                quantidade = 0

            if not all([cliente, canal, pagamento, descricao, tamanho]) or quantidade <= 0:
                flash("Preencha os campos obrigatórios. Quantidade deve ser maior que zero.", "erro")
            else:
                pedido = Pedido(cliente=cliente, canal=canal, pagamento=pagamento, status="Recebido")
                db.session.add(pedido)
                db.session.flush()
                db.session.add(ItemPedido(
                    id_pedido=pedido.id, descricao=descricao, tamanho=tamanho,
                    quantidade=quantidade, observacao=observacao
                ))
                db.session.commit()
                flash("Pedido registrado na fila de preparo.", "sucesso")
                return redirect(url_for("pedidos"))

        filtro = request.args.get("status", "Todos")
        query = Pedido.query.filter(Pedido.status.notin_(["Entregue", "Cancelado"]))
        if filtro != "Todos":
            query = query.filter_by(status=filtro)
        lista = query.order_by(Pedido.id.desc()).all()
        return render_template("pedidos.html", pedidos=lista, filtro=filtro)

    @app.route("/pedidos/<int:pedido_id>/avancar", methods=["POST"])
    @login_obrigatorio
    def avancar_status(pedido_id):
        pedido = db.session.get(Pedido, pedido_id)
        if pedido and pedido.status in FLUXO_STATUS:
            idx = FLUXO_STATUS.index(pedido.status)
            if idx + 1 < len(FLUXO_STATUS):
                pedido.status = FLUXO_STATUS[idx + 1]
                pedido.atualizado_em = datetime.now()
                db.session.commit()
        return redirect(url_for("pedidos"))

    @app.route("/pedidos/<int:pedido_id>/cancelar", methods=["POST"])
    @login_obrigatorio
    def cancelar_pedido(pedido_id):
        pedido = db.session.get(Pedido, pedido_id)
        if pedido:
            pedido.status = "Cancelado"
            pedido.atualizado_em = datetime.now()
            db.session.commit()
        return redirect(url_for("pedidos"))

    @app.route("/insumos", methods=["GET"])
    @login_obrigatorio
    def insumos():
        ativos = Pedido.query.filter(Pedido.status.notin_(["Entregue", "Cancelado"])).all()
        consolidado = {}
        total_marmitas = 0
        for p in ativos:
            for item in p.itens:
                chave = f"{item.descricao} ({item.tamanho})"
                consolidado[chave] = consolidado.get(chave, 0) + item.quantidade
                total_marmitas += item.quantidade
        lista_insumos = Insumo.query.order_by(Insumo.id.asc()).all()
        alertas = sum(1 for i in lista_insumos if i.em_alerta)
        return render_template(
            "insumos.html",
            consolidado=consolidado,
            total_marmitas=total_marmitas,
            insumos=lista_insumos,
            alertas=alertas,
        )

    @app.route("/insumos/<int:insumo_id>/saldo", methods=["POST"])
    @login_obrigatorio
    def atualizar_saldo(insumo_id):
        insumo = db.session.get(Insumo, insumo_id)
        try:
            novo_saldo = int(request.form.get("novo_saldo", "-1"))
        except ValueError:
            novo_saldo = -1
        if insumo and novo_saldo >= 0:
            insumo.saldo_atual = novo_saldo
            db.session.commit()
            flash("Saldo do insumo atualizado.", "sucesso")
        else:
            flash("Informe um saldo inteiro maior ou igual a zero.", "erro")
        return redirect(url_for("insumos"))

    return app
