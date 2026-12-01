"""Consultas reutilizadas por várias telas."""
from datetime import datetime

from sqlalchemy import and_, or_

from app.models import (STATUS_CANCELADO, STATUS_CONCLUIDO,
                        STATUS_CONFIRMADO, Agendamento)


def contar_agendamentos_futuros(**filtros) -> int:
    """Conta agendamentos Confirmados que ainda não aconteceram.

    Ex.: contar_agendamentos_futuros(servico_id=3)
    Usada nas regras RN14 / SE10 (não excluir com agendamentos futuros).
    """
    agora = datetime.now()
    consulta = Agendamento.query.filter_by(status=STATUS_CONFIRMADO, **filtros)
    consulta = consulta.filter(
        or_(
            Agendamento.data > agora.date(),
            and_(Agendamento.data == agora.date(),
                 Agendamento.hora_inicio >= agora.time()),
        )
    )
    return consulta.count()


def proximo_agendamento(cliente_id: int):
    """T03: o próximo agendamento Confirmado do cliente (ou None)."""
    agora = datetime.now()
    return (
        Agendamento.query.filter_by(cliente_id=cliente_id, status=STATUS_CONFIRMADO)
        .filter(or_(
            Agendamento.data > agora.date(),
            and_(Agendamento.data == agora.date(),
                 Agendamento.hora_inicio >= agora.time()),
        ))
        .order_by(Agendamento.data, Agendamento.hora_inicio)
        .first()
    )


def agendamentos_do_dia(dia, barbeiro_id=None):
    """T08: agendamentos de um dia, em ordem de horário (de um barbeiro ou de todos)."""
    consulta = Agendamento.query.filter_by(data=dia)
    if barbeiro_id is not None:
        consulta = consulta.filter_by(barbeiro_id=barbeiro_id)
    return consulta.order_by(Agendamento.hora_inicio, Agendamento.barbeiro_id).all()


def resumo_do_dia(dia) -> dict:
    """T10: total de atendimentos do dia, quantos foram concluídos e quantos cancelados."""
    contagem = {STATUS_CONCLUIDO: 0, STATUS_CANCELADO: 0}
    total = 0
    for a in agendamentos_do_dia(dia):
        total += 1
        if a.status in contagem:
            contagem[a.status] += 1
    return {"total": total, "concluidos": contagem[STATUS_CONCLUIDO],
            "cancelados": contagem[STATUS_CANCELADO]}
