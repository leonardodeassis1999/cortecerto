"""T08 Agenda do dia (RF09 e RF10).

- Barbeiro: vê a própria agenda e atualiza o status (Concluir ou Marcar falta).
- Admin: "Agenda geral" com todos os barbeiros, só para consulta.
"""
from datetime import date, datetime

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user

from app.consultas import agendamentos_do_dia
from app.extensions import db
from app.models import (STATUS_CANCELADO, STATUS_CONCLUIDO, STATUS_CONFIRMADO,
                        TIPO_ADMIN, TIPO_BARBEIRO, Agendamento)
from app.routes.decoradores import perfil_exigido

bp = Blueprint("agenda_dia", __name__)


def _ler_dia() -> date:
    """Dia pedido em ?data=AAAA-MM-DD. Se faltar ou for inválido, usa hoje."""
    try:
        return datetime.strptime(request.args.get("data", ""), "%Y-%m-%d").date()
    except ValueError:
        return date.today()


@bp.route("/agenda/")
@perfil_exigido(TIPO_BARBEIRO)
def minha():
    dia = _ler_dia()
    barbeiro = current_user.barbeiro
    return render_template(
        "agenda_dia/dia.html", dia=dia, hoje=date.today(),
        agendamentos=agendamentos_do_dia(dia, barbeiro.id if barbeiro else -1),
        geral=False, endpoint="agenda_dia.minha")


@bp.route("/admin/agenda/")
@perfil_exigido(TIPO_ADMIN)
def geral():
    dia = _ler_dia()
    return render_template(
        "agenda_dia/dia.html", dia=dia, hoje=date.today(),
        agendamentos=agendamentos_do_dia(dia), geral=True, endpoint="agenda_dia.geral")


def _mudar_status(agendamento_id: int, novo_status: str, mensagem: str):
    """Troca o status de um atendimento Confirmado do próprio barbeiro (RN07)."""
    agendamento = db.get_or_404(Agendamento, agendamento_id)
    barbeiro = current_user.barbeiro
    if not barbeiro or agendamento.barbeiro_id != barbeiro.id:
        flash("Acesso negado", "danger")                                    # SE09
        return redirect(url_for("agenda_dia.minha"))

    if agendamento.status == STATUS_CONFIRMADO:
        agendamento.status = novo_status
        db.session.commit()
        flash(mensagem, "success")
    elif agendamento.status == STATUS_CANCELADO and novo_status == STATUS_CONCLUIDO:
        flash("Um atendimento cancelado não pode ser concluído", "danger")  # RN07
    else:
        flash("Este atendimento já foi finalizado", "danger")
    return redirect(url_for("agenda_dia.minha", data=agendamento.data.isoformat()))


@bp.route("/agenda/<int:agendamento_id>/concluir", methods=["POST"])
@perfil_exigido(TIPO_BARBEIRO)
def concluir(agendamento_id):
    return _mudar_status(agendamento_id, STATUS_CONCLUIDO, "Atendimento concluído.")


@bp.route("/agenda/<int:agendamento_id>/faltou", methods=["POST"])
@perfil_exigido(TIPO_BARBEIRO)
def faltou(agendamento_id):
    # Falta vira "Cancelado": é o único status que libera o horário (RN07 e RN08)
    return _mudar_status(agendamento_id, STATUS_CANCELADO,
                         "Falta registrada. O atendimento ficou como cancelado.")
