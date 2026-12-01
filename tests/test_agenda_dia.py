"""Testes da T08 (agenda do dia) e da T10 (resumo do admin), com SQLite em memória."""
from datetime import date, datetime, time, timedelta

import pytest
from flask import g

from app import create_app
from app.agenda import calcular_livres
from app.consultas import resumo_do_dia
from app.extensions import db
from app.models import (TIPO_ADMIN, TIPO_BARBEIRO, TIPO_CLIENTE, Agendamento,
                        Barbeiro, HorarioTrabalho, Servico, Usuario)
from config import Config


class ConfigTeste(Config):
    TESTING = True
    SECRET_KEY = "chave-de-teste"
    SQLALCHEMY_DATABASE_URI = "sqlite://"
    WTF_CSRF_ENABLED = False


def _usuario(nome, email, tipo):
    u = Usuario(nome=nome, email=email, telefone="49988887777", tipo=tipo)
    u.definir_senha("123456")
    return u


@pytest.fixture()
def app():
    app = create_app(ConfigTeste)

    @app.before_request
    def _isolar_requisicoes():
        g.pop("_login_user", None)       # só no teste: evita o login "vazar" entre requisições

    with app.app_context():
        db.create_all()
        db.session.add_all([
            _usuario("Admin", "admin@teste.com", TIPO_ADMIN),
            _usuario("Ana", "ana@teste.com", TIPO_CLIENTE),
            _usuario("Bia", "bia@teste.com", TIPO_CLIENTE),
            Barbeiro(usuario=_usuario("Alex", "alex@teste.com", TIPO_BARBEIRO)),
            Barbeiro(usuario=_usuario("Beto", "beto@teste.com", TIPO_BARBEIRO)),
            Servico(nome="Corte", duracao_minutos=30, preco=35),
        ])
        db.session.commit()
        yield app
        db.session.remove()
        db.drop_all()


def entrar(app, email):
    c = app.test_client()
    c.post("/login", data={"email": email, "senha": "123456"})
    return c


def texto(r):
    return r.get_data(as_text=True)


def criar(barbeiro_email, cliente_email, hora, dia=None, status="Confirmado"):
    barbeiro = Barbeiro.query.join(Usuario).filter(Usuario.email == barbeiro_email).one()
    cliente = Usuario.query.filter_by(email=cliente_email).one()
    servico = Servico.query.one()
    h = datetime.strptime(hora, "%H:%M").time()
    a = Agendamento(cliente_id=cliente.id, barbeiro_id=barbeiro.id, servico_id=servico.id,
                    data=dia or date.today(), hora_inicio=h,
                    hora_fim=(datetime.combine(date.today(), h) + timedelta(minutes=30)).time(),
                    status=status)
    db.session.add(a)
    db.session.commit()
    return a


# ------------------------------------------------------------ acesso

def test_barbeiro_entra_direto_na_agenda_do_dia(app):
    r = app.test_client().post("/login", data={"email": "alex@teste.com", "senha": "123456"})
    assert r.status_code == 302 and r.headers["Location"].endswith("/agenda/")


def test_cliente_nao_acessa_agenda_se09(app):
    assert entrar(app, "ana@teste.com").get("/agenda/").status_code == 302
    assert entrar(app, "ana@teste.com").get("/admin/agenda/").status_code == 302


def test_barbeiro_nao_acessa_agenda_geral(app):
    assert entrar(app, "alex@teste.com").get("/admin/agenda/").status_code == 302


# ------------------------------------------------------------ T08 do barbeiro

def test_barbeiro_ve_so_a_propria_agenda_em_ordem_de_horario(app):
    criar("alex@teste.com", "bia@teste.com", "11:00")
    criar("alex@teste.com", "ana@teste.com", "09:00")
    criar("beto@teste.com", "bia@teste.com", "10:00")
    html = texto(entrar(app, "alex@teste.com").get("/agenda/"))
    assert "Ana - Corte" in html and "Bia - Corte" in html
    assert html.index("09:00") < html.index("11:00")
    assert html.count("Concluir") == 2          # só os 2 do Alex; o do Beto não aparece
    assert "10:00" not in html


def test_status_aparecem_e_botoes_so_nos_confirmados(app):
    criar("alex@teste.com", "ana@teste.com", "09:00", status="Concluído")
    criar("alex@teste.com", "ana@teste.com", "10:00", status="Confirmado")
    criar("alex@teste.com", "ana@teste.com", "11:00", status="Cancelado")
    html = texto(entrar(app, "alex@teste.com").get("/agenda/"))
    assert "Concluído" in html and "Confirmado" in html and "Cancelado" in html
    assert html.count(">Concluir<") == 1 and html.count(">Marcar falta<") == 1


def test_dia_sem_agendamentos(app):
    assert "Nenhum agendamento neste dia" in texto(entrar(app, "alex@teste.com").get("/agenda/"))


def test_trocar_data_mostra_outro_dia(app):
    amanha = date.today() + timedelta(days=1)
    criar("alex@teste.com", "ana@teste.com", "15:00", dia=amanha)
    c = entrar(app, "alex@teste.com")
    assert "15:00" not in texto(c.get("/agenda/"))
    html = texto(c.get(f"/agenda/?data={amanha.isoformat()}"))
    assert "15:00" in html and amanha.strftime("%d/%m/%Y") in html


def test_data_invalida_cai_em_hoje(app):
    html = texto(entrar(app, "alex@teste.com").get("/agenda/?data=abc"))
    assert "Hoje" in html and date.today().strftime("%d/%m/%Y") in html


# ------------------------------------------------------------ RF10: status

def test_concluir_muda_o_status(app):
    a = criar("alex@teste.com", "ana@teste.com", "09:00")
    r = entrar(app, "alex@teste.com").post(f"/agenda/{a.id}/concluir", follow_redirects=True)
    assert "Atendimento concluído" in texto(r)
    db.session.refresh(a)
    assert a.status == "Concluído"


def test_marcar_falta_vira_cancelado_e_libera_o_horario(app):
    amanha = date.today() + timedelta(days=1)
    a = criar("alex@teste.com", "ana@teste.com", "09:00", dia=amanha)
    entrar(app, "alex@teste.com").post(f"/agenda/{a.id}/faltou")
    db.session.refresh(a)
    assert a.status == "Cancelado"
    # sem expediente cadastrado o cálculo seria vazio; cadastra para provar a liberação
    barbeiro = a.barbeiro
    barbeiro.horarios = [HorarioTrabalho(dia_semana=amanha.weekday(),
                                         hora_inicio=time(8), hora_fim=time(12))]
    db.session.commit()
    assert time(9, 0) in calcular_livres(barbeiro, Servico.query.one(), amanha,
                                          agora=datetime.now() - timedelta(days=2))


def test_cancelado_nao_pode_ser_concluido_rn07(app):
    a = criar("alex@teste.com", "ana@teste.com", "09:00", status="Cancelado")
    r = entrar(app, "alex@teste.com").post(f"/agenda/{a.id}/concluir", follow_redirects=True)
    assert "cancelado não pode ser concluído" in texto(r)
    db.session.refresh(a)
    assert a.status == "Cancelado"


def test_concluido_nao_muda_de_novo(app):
    a = criar("alex@teste.com", "ana@teste.com", "09:00", status="Concluído")
    c = entrar(app, "alex@teste.com")
    assert "já foi finalizado" in texto(c.post(f"/agenda/{a.id}/faltou", follow_redirects=True))
    db.session.refresh(a)
    assert a.status == "Concluído"


def test_barbeiro_nao_mexe_no_atendimento_de_outro(app):
    a = criar("beto@teste.com", "ana@teste.com", "09:00")
    r = entrar(app, "alex@teste.com").post(f"/agenda/{a.id}/concluir", follow_redirects=True)
    assert "Acesso negado" in texto(r)
    db.session.refresh(a)
    assert a.status == "Confirmado"


def test_cliente_nao_muda_status(app):
    a = criar("alex@teste.com", "ana@teste.com", "09:00")
    assert entrar(app, "ana@teste.com").post(f"/agenda/{a.id}/concluir").status_code == 302
    db.session.refresh(a)
    assert a.status == "Confirmado"


# ------------------------------------------------------------ T08 geral e T10

def test_agenda_geral_mostra_todos_os_barbeiros_sem_botoes(app):
    criar("alex@teste.com", "ana@teste.com", "09:00")
    criar("beto@teste.com", "bia@teste.com", "10:00")
    html = texto(entrar(app, "admin@teste.com").get("/admin/agenda/"))
    assert "Barbeiro: Alex" in html and "Barbeiro: Beto" in html
    assert "Concluir" not in html and "Marcar falta" not in html


def test_resumo_do_dia(app):
    criar("alex@teste.com", "ana@teste.com", "09:00", status="Concluído")
    criar("alex@teste.com", "ana@teste.com", "10:00", status="Concluído")
    criar("beto@teste.com", "bia@teste.com", "11:00", status="Cancelado")
    criar("beto@teste.com", "bia@teste.com", "12:00", status="Confirmado")
    criar("beto@teste.com", "bia@teste.com", "13:00", dia=date.today() + timedelta(days=1))
    assert resumo_do_dia(date.today()) == {"total": 4, "concluidos": 2, "cancelados": 1}


def test_t10_mostra_os_numeros_do_resumo(app):
    criar("alex@teste.com", "ana@teste.com", "09:00", status="Concluído")
    criar("alex@teste.com", "ana@teste.com", "10:00", status="Cancelado")
    criar("alex@teste.com", "ana@teste.com", "11:00")
    html = texto(entrar(app, "admin@teste.com").get("/admin"))
    assert 'id="resumo-total">3<' in html
    assert 'id="resumo-concluidos">1<' in html
    assert 'id="resumo-cancelados">1<' in html
    assert "Agenda geral" in html
