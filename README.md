# CorteCerto

> Seu horário, sem espera e sem conflito.

**Aluno:** Leonardo de Assis Melo Oliveira

## Objetivo
Sistema de agendamento online para barbearias. O cliente escolhe o serviço, o barbeiro e
um horário livre (calculado pela duração do serviço), sem ligar nem mandar mensagem. A
barbearia organiza a agenda do dia e reduz conflitos de horário e faltas.

## Principais funcionalidades
- Cadastro e login por perfil (Cliente, Barbeiro, Admin)
- Cadastro de serviços, barbeiros e horários de trabalho (Admin)
- Escolha de serviço, barbeiro e data, mostrando só horários livres
- Confirmar, cancelar e remarcar agendamentos (até 2h antes)
- Agenda do dia do barbeiro com status colorido (Confirmado, Concluído, Cancelado),
  com troca de data e botões Concluir e Marcar falta
- Painel do administrador com o resumo do dia (atendimentos, concluídos, cancelados)
  e a Agenda geral de todos os barbeiros

## Regras de negócio principais
- Sem conflito de horário para o mesmo barbeiro (RN01)
- O serviço inteiro precisa caber no expediente (RN02 e RN03)
- Antecedência mínima de 1 hora para agendar (RN04)
- Cancelar ou remarcar só até 2 horas antes; cancelar libera o horário (RN06 e RN08)
- Atendimento cancelado não pode ser concluído (RN07)
- Agendar até 30 dias à frente, com no máximo 3 agendamentos ativos por cliente (RN11 e RN12)
- Bloqueio de 15 minutos após 5 tentativas de login erradas (RN13)

## Tecnologias
Python 3 · Flask · Flask-SQLAlchemy · Flask-Login · Flask-WTF · PyMySQL ·
MySQL/MariaDB · HTML5 + Jinja2 · Bootstrap 5 · JavaScript (Fetch API) · pytest ·
Git/GitHub · Miro (planejamento) · AlwaysData (publicação)

## Perfis e telas
| Perfil | Telas |
|---|---|
| Cliente | T01 Login, T02 Cadastro, T03 Início, T04 Serviço e barbeiro, T05 Data e horário, T06 Confirmação, T07 Meus agendamentos |
| Barbeiro | T01 Login, T08 Agenda do dia |
| Admin | T01 Login, T10 Painel, T09 Serviços, T11 Barbeiros e horários, T08 Agenda geral |

## Como rodar no seu computador
1. Crie e ative um ambiente virtual:
   ```
   python -m venv .venv
   .venv\Scripts\activate        (Windows)
   source .venv/bin/activate     (Linux/Mac)
   ```
2. Instale as dependências: `pip install -r requirements.txt`
3. Copie `.env.example` para `.env` e preencha com os dados do seu MySQL/MariaDB.
4. Crie o banco `cortecerto` e rode `database/schema.sql` dentro dele
   (opcional: `database/seed.sql` para serviços de exemplo).
5. Crie o administrador: `python -m scripts.criar_admin`
6. Inicie o servidor: `python run.py` e abra http://127.0.0.1:5000
7. Testes: `pytest`

## Estrutura
```
app/            código da aplicação (models, rotas, templates, estáticos)
database/       schema.sql (tabelas) e seed.sql (dados de exemplo)
scripts/        utilitários (criar_admin)
tests/          testes automatizados (pytest)
docs/           exportação do planejamento do Miro
config.py       configurações lidas de variáveis de ambiente
run.py          servidor de desenvolvimento
wsgi.py         entrada para publicação na AlwaysData
```

## Segurança
Senhas, chaves e dados de conexão ficam no arquivo `.env`, que **não** é versionado.
As senhas dos usuários são guardadas apenas como hash.

## Planejamento
Miro: https://miro.com/welcomeonboard/a1lRUUdJWmJJUkpCZnVCYlNxNjB2Qnk3SWpSV1pYT1gxVTgyb1BZaHBPK2h5QUtXSmljUWRhZExZYW5FU2hCNGtaWWFTQjhVZlZmaWYva0MzMXJGOUJ2U21YTWw3ZzdZdFBBNVZ3TG9MOVNVbXQ1aktQc0lvV3grUWtWRlJoMkphWWluRVAxeXRuUUgwWDl3Mk1qRGVRPT0hdjE=?share_link_id=989423271915 · Cópia exportada em `docs/`.

## Uso de IA
A IA (Claude, da Anthropic) foi usada como apoio. O registro de como foi usada e das
decisões do aluno está em `docs/registro-uso-ia.md`.
