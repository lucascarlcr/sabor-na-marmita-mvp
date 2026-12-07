import pytest
from app import create_app
from app.models import Usuario, Insumo


@pytest.fixture
def client():
    app = create_app({
        "TESTING": True,
        "WTF_CSRF_ENABLED": False,
        "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
    })
    with app.test_client() as client:
        yield client


def test_hash_senha_usuario():
    u = Usuario(username="teste")
    u.definir_senha("SenhaForte@123")
    assert u.senha_hash != "SenhaForte@123"
    assert u.senha_hash.startswith("pbkdf2:sha256:")
    assert u.verificar_senha("SenhaForte@123") is True


def test_regra_alerta_insumo():
    insumo_baixo = Insumo(nome="Embalagem", unidade="un", saldo_atual=12, estoque_minimo=20)
    insumo_ok = Insumo(nome="Arroz", unidade="kg", saldo_atual=18, estoque_minimo=10)
    assert insumo_baixo.em_alerta is True
    assert insumo_ok.em_alerta is False


def test_fluxo_login_pedido_fila_e_insumo(client):
    resp_login = client.post("/", data={"username": "operador.almoco", "password": "Marmita@2026"}, follow_redirects=True)
    assert resp_login.status_code == 200
    assert b"Novo Pedido Direto" in resp_login.data

    resp_pedido = client.post("/pedidos", data={
        "cliente": "Carla M.",
        "canal": "WhatsApp",
        "pagamento": "Pix",
        "descricao": "Frango assado + arroz/feijão",
        "tamanho": "M",
        "quantidade": "2",
        "observacao": "Sem cebola",
    }, follow_redirects=True)
    assert b"Carla M." in resp_pedido.data
    assert b"Recebido" in resp_pedido.data

    resp_avanco = client.post("/pedidos/1/avancar", follow_redirects=True)
    assert b"Em preparo" in resp_avanco.data

    resp_insumos = client.get("/insumos")
    assert b"ALERTA DE REPOSI" in resp_insumos.data
    assert b"12 un" in resp_insumos.data
