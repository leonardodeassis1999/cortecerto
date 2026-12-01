"""Telas iniciais do cliente (T03) e do administrador (T10)."""
from datetime import date

from flask import Blueprint, render_template
from flask_login import current_user

from app.consultas import proximo_agendamento, resumo_do_dia
from app.models import TIPO_ADMIN, TIPO_CLIENTE
from app.routes.decoradores import perfil_exigido

bp = Blueprint("paineis", __name__)


@bp.route("/inicio")
@perfil_exigido(TIPO_CLIENTE)
def inicio_cliente():              # T03
    return render_template("paineis/inicio_cliente.html",
                           proximo=proximo_agendamento(current_user.id))


@bp.route("/admin")
@perfil_exigido(TIPO_ADMIN)
def painel_admin():                # T10
    return render_template("paineis/painel_admin.html",
                           resumo=resumo_do_dia(date.today()))
